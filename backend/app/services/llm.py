import logging
import json
from datetime import datetime, timezone
from time import monotonic, perf_counter
from collections import deque
from threading import Lock
from dataclasses import dataclass, field
from urllib.parse import quote, urlsplit

import httpx2

from app.core.config import PROJECT_ROOT, Settings

DEFAULT_GEMINI = "gemini-4-hydrogen"
FREE_GEMINI_MODELS = {DEFAULT_GEMINI, "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"}
logger = logging.getLogger("lexai.llm")
ENDPOINTS = {
    "gemini": "https://generativelanguage.googleapis.com/v1beta",
    "groq": "https://api.groq.com/openai/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "nvidia": "https://integrate.api.nvidia.com/v1",
}


@dataclass(frozen=True)
class Provider:
    name: str
    model: str
    base_url: str
    key: str = field(repr=False)


@dataclass(frozen=True)
class Generation:
    text: str
    provider: str
    model: str


class ProviderUnavailable(Exception):
    pass


def configured_providers(settings: Settings) -> list[Provider]:
    primary = settings.llm_provider.strip().lower() or "gemini"
    names = [primary, *(name.strip().lower() for name in settings.llm_fallback_providers.split(","))]
    free_quota = {name.strip().lower() for name in settings.llm_free_quota_providers.split(",")}
    alternatives = {
        "gemini": DEFAULT_GEMINI, "groq": settings.groq_model,
        "openrouter": settings.openrouter_model, "nvidia": settings.nvidia_model,
    }
    providers = []
    for name in dict.fromkeys(names):
        if name not in ENDPOINTS:
            continue
        key = getattr(settings, f"{name}_api_key").get_secret_value().strip()
        override = settings.llm_model.strip() if name == primary else ""
        model = (override or alternatives[name]).strip().removeprefix("models/")
        if not key or not model:
            continue
        if name == "gemini" and model not in FREE_GEMINI_MODELS:
            continue
        if name == "openrouter" and not (model == "openrouter/free" or model.endswith(":free")):
            continue
        if name in {"groq", "nvidia"} and name not in free_quota:
            continue
        default_url = ENDPOINTS[name]
        base_url = (settings.llm_base_url.strip() if name == primary else "") or default_url
        parsed = urlsplit(base_url)
        if (parsed.scheme != "https" or parsed.hostname != urlsplit(default_url).hostname
            or parsed.username or parsed.password or parsed.query or parsed.fragment):
            continue
        providers.append(Provider(name, model, base_url.rstrip("/"), key))
    return providers


class TextModel:
    def __init__(self, settings: Settings, client: httpx2.Client | None = None) -> None:
        self.providers = configured_providers(settings)
        self.usage = deque(maxlen=500)
        self.usage_path = (PROJECT_ROOT / settings.database_path).with_suffix(".usage.log")
        if self.usage_path.exists():
            with self.usage_path.open(encoding="utf-8") as stream:
                for line in stream:
                    try:
                        self.usage.append(json.loads(line))
                    except ValueError:
                        continue
        self.usage_lock = Lock()
        self.cooldown: dict[str, float] = {}
        self.authentication_failed: set[str] = set()
        self.client = client if client is not None else httpx2.Client(
            timeout=httpx2.Timeout(settings.llm_timeout_seconds, connect=5),
            follow_redirects=False,
        )

    def close(self) -> None:
        self.client.close()

    def record(self, provider: Provider, status: str, start: float, tokens: int | None = None) -> None:
        row = {"timestamp": datetime.now(timezone.utc).isoformat(), "provider": provider.name,
               "model": provider.model, "status": status, "latency_ms": round((perf_counter()-start)*1000),
               "tokens": tokens}
        with self.usage_lock:
            self.usage.append(row)
            try:
                with self.usage_path.open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps(row) + "\n")
            except OSError:
                logger.warning("Usage log could not be persisted")
        logger.info("Provider usage %s", row)

    def generate(self, instructions: str, evidence: str) -> Generation:
        for provider in self.providers:
            if provider.name in self.authentication_failed or self.cooldown.get(provider.name, 0) > monotonic():
                continue
            start = perf_counter()
            try:
                response = self._request(provider, instructions, evidence)
                if not response.is_success:
                    self.record(provider, f"HTTP {response.status_code}", start)
                    if response.status_code == 429:
                        self.cooldown[provider.name] = monotonic() + 30
                    logger.warning("Text provider %s returned HTTP %s", provider.name, response.status_code)
                    if response.status_code in {401, 403}:
                        self.authentication_failed.add(provider.name)
                    if response.status_code in {400, 401, 403, 404, 408, 409, 410, 429} or response.status_code >= 500:
                        continue
                    break
                payload = response.json()
                if provider.name == "gemini":
                    choice = payload["candidates"][0]
                    content = "".join(
                        part.get("text", "") for part in choice["content"]["parts"] if not part.get("thought")
                    )
                    model = payload.get("modelVersion", provider.model)
                else:
                    content = payload["choices"][0]["message"]["content"]
                    model = payload.get("model", provider.model)
                if isinstance(content, str) and content.strip():
                    usage = payload.get("usageMetadata", {}) if provider.name == "gemini" else payload.get("usage", {})
                    tokens = usage.get("totalTokenCount" if provider.name == "gemini" else "total_tokens")
                    self.record(provider, "success", start, tokens if isinstance(tokens, int) else None)
                    return Generation(content, provider.name, model)
                self.record(provider, "empty_response", start)
                logger.warning("Text provider %s returned no answer text", provider.name)
            except (httpx2.TransportError, KeyError, IndexError, TypeError, ValueError):
                self.record(provider, "request_error", start)
                logger.warning("Text provider %s could not provide a usable response", provider.name)
                continue
        raise ProviderUnavailable("No configured text provider could complete the request")

    def _request(self, provider: Provider, instructions: str, evidence: str) -> httpx2.Response:
        if provider.name == "gemini":
            return self.client.post(
                f"{provider.base_url}/models/{quote(provider.model, safe='')}:generateContent",
                headers={"x-goog-api-key": provider.key},
                json={
                    "systemInstruction": {"parts": [{"text": instructions}]},
                    "contents": [{"role": "user", "parts": [{"text": evidence}]}],
                    "generationConfig": {
                        "temperature": 0, "responseMimeType": "application/json",
                        "maxOutputTokens": 1400,
                    },
                },
            )
        parameters = {
            "model": provider.model, "temperature": 0, "max_tokens": 1400,
            "messages": [
                {"role": "system", "content": instructions},
                {"role": "user", "content": evidence},
            ],
        }
        if provider.name == "openrouter":
            parameters["reasoning"] = {"effort": "low", "exclude": True}
            parameters["max_tokens"] = 2200
        if provider.name == "nvidia" and provider.model.startswith("nvidia/nemotron-3.5-"):
            parameters["chat_template_kwargs"] = {"enable_thinking": False}
            parameters["response_format"] = {"type": "json_object"}
        return self.client.post(
            f"{provider.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {provider.key}"},
            json=parameters,
        )
