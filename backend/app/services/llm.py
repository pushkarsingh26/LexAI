import logging
import json
from datetime import datetime, timezone
from time import monotonic, perf_counter
from collections import deque
from threading import Lock
from dataclasses import dataclass, field
from enum import StrEnum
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


class FailureReason(StrEnum):
    NO_PROVIDER = "no_provider"
    RATE_LIMITED = "rate_limited"
    COOLDOWN = "provider_cooldown"
    AUTHENTICATION_FAILED = "authentication_failed"
    HTTP_ERROR = "http_error"
    REQUEST_ERROR = "request_error"
    EMPTY_RESPONSE = "empty_response"
    PROVIDERS_EXHAUSTED = "providers_exhausted"
    INVALID_RESPONSE_STRUCTURE = "invalid_response_structure"
    REFUSAL_WITH_CITATIONS = "refusal_with_citations"
    EMPTY_SELECTION = "empty_selection"
    DUPLICATE_EVIDENCE_ID = "duplicate_evidence_id"
    UNKNOWN_EVIDENCE_ID = "unknown_evidence_id"
    IRRELEVANT_SELECTION = "irrelevant_or_insufficient_selection"
    EXCERPT_TOO_SHORT = "excerpt_too_short"
    PROVISION_MISMATCH = "provision_or_chunk_mismatch"
    TEXT_MISMATCH = "authoritative_text_mismatch"
    METADATA_MISMATCH = "authoritative_metadata_mismatch"
    RETRIEVAL_INSUFFICIENT = "retrieval_insufficient"
    PROVIDER_REFUSAL = "provider_refusal"


class ProviderUnavailable(Exception):
    def __init__(self, reason_code: FailureReason = FailureReason.PROVIDERS_EXHAUSTED,
                 provider: Provider | None = None) -> None:
        super().__init__("No configured text provider could complete the request")
        self.reason_code = reason_code
        self.provider = provider.name if provider else None
        self.model = provider.model if provider else None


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

    def record(self, provider: Provider | None, status: str, start: float,
               tokens: int | None = None, *, reason_code: FailureReason | None = None,
               event: str = "provider_attempt", http_status: int | None = None) -> None:
        # Only configured provider metadata and controlled status/reason values
        # are recorded. Never use response fields, request text or exceptions.
        row = {"timestamp": datetime.now(timezone.utc).isoformat(),
               "provider": provider.name if provider else "",
               "model": provider.model if provider else "",
               "status": status, "latency_ms": round((perf_counter()-start)*1000),
               "tokens": tokens, "event": event,
               "reason_code": reason_code.value if reason_code else None,
               "http_status": http_status}
        with self.usage_lock:
            self.usage.append(row)
            try:
                with self.usage_path.open("a", encoding="utf-8") as stream:
                    stream.write(json.dumps(row) + "\n")
            except OSError:
                logger.warning("Usage log could not be persisted")
        logger.info("Provider usage %s", row)

    def record_research(self, generation: Generation | None, status: str, start: float,
                        reason_code: FailureReason | None = None) -> Provider | None:
        # Generation.model is provider-controlled. Resolve the configured model
        # locally for logging instead of trusting that response field.
        provider = next((p for p in self.providers if generation and p.name == generation.provider), None)
        self.record(provider, status, start, reason_code=reason_code, event="research_outcome")
        return provider

    def generate(self, instructions: str, evidence: str) -> Generation:
        request_start = perf_counter()
        failures: list[tuple[Provider, FailureReason]] = []
        for provider in self.providers:
            start = perf_counter()
            if provider.name in self.authentication_failed:
                failures.append((provider, FailureReason.AUTHENTICATION_FAILED))
                self.record(provider, "provider_failure", start, reason_code=FailureReason.AUTHENTICATION_FAILED)
                continue
            if self.cooldown.get(provider.name, 0) > monotonic():
                failures.append((provider, FailureReason.COOLDOWN))
                self.record(provider, "rate_limited", start, reason_code=FailureReason.COOLDOWN)
                continue
            try:
                response = self._request(provider, instructions, evidence)
                if not response.is_success:
                    reason = (FailureReason.RATE_LIMITED if response.status_code == 429 else
                              FailureReason.AUTHENTICATION_FAILED if response.status_code in {401, 403} else
                              FailureReason.HTTP_ERROR)
                    failures.append((provider, reason))
                    self.record(provider, "rate_limited" if reason == FailureReason.RATE_LIMITED else "provider_failure",
                                start, reason_code=reason, http_status=response.status_code)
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
                    tokens = usage.get("totalTokenCount" if provider.name == "gemini" else "total_tokens") if isinstance(usage, dict) else None
                    self.record(provider, "success", start, tokens if type(tokens) is int and tokens >= 0 else None)
                    return Generation(content, provider.name, model if isinstance(model, str) else provider.model)
                failures.append((provider, FailureReason.EMPTY_RESPONSE))
                self.record(provider, "provider_failure", start, reason_code=FailureReason.EMPTY_RESPONSE)
                logger.warning("Text provider %s returned no answer text", provider.name)
            except (httpx2.TransportError, KeyError, IndexError, TypeError, ValueError, AttributeError):
                failures.append((provider, FailureReason.REQUEST_ERROR))
                self.record(provider, "provider_failure", start, reason_code=FailureReason.REQUEST_ERROR)
                logger.warning("Text provider %s could not provide a usable response", provider.name)
                continue
        if failures:
            provider, reason = failures[-1]
            reasons = {failure for _, failure in failures}
            if reasons <= {FailureReason.RATE_LIMITED, FailureReason.COOLDOWN}:
                reason = FailureReason.RATE_LIMITED
            elif len(failures) > 1 and len(reasons) > 1:
                reason = FailureReason.PROVIDERS_EXHAUSTED
        else:
            provider, reason = None, FailureReason.NO_PROVIDER
        self.record(provider, "provider_failure", request_start, reason_code=reason, event="provider_terminal")
        raise ProviderUnavailable(reason, provider)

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
