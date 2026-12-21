"""Application configuration loaded from environment variables.

Model names and secrets are never hardcoded at call sites: everything flows
through :class:`Settings`. The defaults mirror ``.env.example`` so the app can
start in development, while deployments override them via the environment.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Self

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from wcag_assistant.schemas import Locale

_KNOWN_LOCALES: frozenset[str] = frozenset(locale.value for locale in Locale)


class Settings(BaseSettings):
    """Runtime settings assembled from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # LLM provider (OpenAI-compatible). Required at runtime, empty by default so
    # importing settings for tooling/tests does not fail.
    llm_base_url: str = "https://openrouter.ai/api/v1"
    llm_api_key: SecretStr = SecretStr("")
    llm_model: str = ""
    judge_model: str = ""
    llm_timeout_seconds: float = Field(default=30.0, gt=0.0)

    # Models.
    embed_model: str = "intfloat/multilingual-e5-small"
    rerank_model: str = "ms-marco-MiniLM-L-12-v2"

    # Localization.
    supported_locales: str = "ru,ua,en"
    default_locale: Locale = Locale.UA

    # Retrieval.
    enable_query_translation: bool = True
    retrieve_k: int = Field(default=20, gt=0)
    rerank_top_n: int = Field(default=5, gt=0)
    refuse_below_score: float = 0.0
    enable_query_rewrite: bool = False

    # Input/output limits (tokens, characters, bytes).
    max_question_chars: int = Field(default=500, gt=0)
    max_context_tokens: int = Field(default=3500, gt=0)
    max_output_tokens: int = Field(default=500, gt=0)
    max_body_bytes: int = Field(default=16384, gt=0)
    rate_limit_per_minute: int = Field(default=20, gt=0)
    llm_temperature: float = Field(default=0.1, ge=0.0, le=2.0)

    # Static HTML audit (Phase 2).
    audit_max_html_chars: int = Field(default=12000, gt=0)
    audit_timeout_seconds: float = Field(default=20.0, gt=0.0)
    audit_max_violations: int = Field(default=5, gt=0)

    # API.
    cors_origins: str = "http://localhost:5173"
    log_question_text: bool = False
    # Built frontend directory. Mounted only when ``index.html`` exists, so local
    # development keeps using the Vite dev server and tests stay unaffected.
    frontend_dir: str = "frontend/dist"

    # Observability (optional).
    langfuse_public_key: str = ""
    langfuse_secret_key: SecretStr = SecretStr("")
    langfuse_host: str = "https://cloud.langfuse.com"
    price_input_per_1m: float = Field(default=0.0, ge=0.0)
    price_output_per_1m: float = Field(default=0.0, ge=0.0)

    @field_validator("supported_locales")
    @classmethod
    def _normalize_locales(cls, value: str) -> str:
        parts = [part.strip().lower() for part in value.split(",") if part.strip()]
        if not parts:
            raise ValueError("supported_locales must list at least one locale")
        unknown = sorted(set(parts) - _KNOWN_LOCALES)
        if unknown:
            raise ValueError(f"unsupported locales: {', '.join(unknown)}")
        # Deduplicate while preserving the configured order.
        return ",".join(dict.fromkeys(parts))

    @model_validator(mode="after")
    def _default_locale_is_supported(self) -> Self:
        if self.default_locale not in self.locales:
            raise ValueError("default_locale must be one of supported_locales")
        if self.rerank_top_n > self.retrieve_k:
            raise ValueError("rerank_top_n must not exceed retrieve_k")
        return self

    @property
    def locales(self) -> tuple[Locale, ...]:
        """Supported locales, in configured order."""
        return tuple(Locale(part) for part in self.supported_locales.split(","))

    @property
    def cors_origin_list(self) -> tuple[str, ...]:
        """Allowed CORS origins parsed from the comma-separated setting."""
        return tuple(part.strip() for part in self.cors_origins.split(",") if part.strip())


@lru_cache
def get_settings() -> Settings:
    """Return a cached settings instance for dependency injection."""
    return Settings()
