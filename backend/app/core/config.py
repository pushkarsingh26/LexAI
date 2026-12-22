from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, PydanticBaseSettingsSource, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="LEXAI_", env_file=PROJECT_ROOT / ".env", extra="ignore"
    )

    session_seconds: int = Field(default=28800, ge=60, le=604800)
    database_path: Path = Path("data/lexai.sqlite3")
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    llm_provider: str = "gemini"
    llm_model: str = ""
    llm_base_url: str = ""
    llm_timeout_seconds: float = Field(default=30, ge=1, le=60)
    llm_fallback_providers: str = ""
    llm_free_quota_providers: str = ""
    groq_model: str = ""
    openrouter_model: str = "openrouter/free"
    nvidia_model: str = ""
    gemini_key_source: Literal["environment", "dotenv"] = "environment"
    gemini_api_key: SecretStr = Field(default=SecretStr(""), validation_alias="GEMINI_API_KEY")
    groq_api_key: SecretStr = Field(default=SecretStr(""), validation_alias="GROQ_API_KEY")
    openrouter_api_key: SecretStr = Field(default=SecretStr(""), validation_alias="OPENROUTER_API_KEY")
    nvidia_api_key: SecretStr = Field(default=SecretStr(""), validation_alias="NVIDIA_API_KEY")
    retrieval_limit: int = Field(default=4, ge=1, le=8)
    retrieval_chars_per_provision: int = Field(default=3200, ge=500, le=6000)

    @classmethod
    def settings_customise_sources(
        cls, settings_cls: type[BaseSettings], init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource, dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple:
        def explicit_gemini_file_key() -> dict:
            file_values = dotenv_settings()
            mode = env_settings().get("gemini_key_source", file_values.get("gemini_key_source"))
            if init_settings().get("gemini_key_source", mode) == "dotenv":
                return {"GEMINI_API_KEY": file_values.get("GEMINI_API_KEY", "")}
            return {}

        return init_settings, explicit_gemini_file_key, env_settings, dotenv_settings, file_secret_settings

    @field_validator("cors_origins")
    @classmethod
    def require_explicit_origins(cls, origins: list[str]) -> list[str]:
        if "*" in origins:
            raise ValueError("Use explicit CORS origins")
        return origins
