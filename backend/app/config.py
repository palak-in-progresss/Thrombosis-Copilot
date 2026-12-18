"""Application configuration for the Thrombosis Copilot backend."""

from functools import lru_cache
import json
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables when provided."""

    app_name: str = "Thrombosis Copilot"
    app_version: str = "0.1.0"
    environment: str = "development"
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    log_format: Literal["json", "text"] = "json"
    research_notice: str = (
        "Research prototype only. Not intended for clinical use or autonomous prescribing."
    )
    database_url: str | None = None
    database_echo: bool = False
    database_pool_pre_ping: bool = True
    database_connect_timeout_seconds: int = Field(default=5, ge=1, le=60)
    require_pgvector: bool = False
    llm_provider_id: str | None = "mock"
    llm_model_id: str = "mock-non-clinical-v0"
    llm_model_revision: str = "local-mock"
    llm_prompt_version: str = "0.0.0-placeholder"
    llm_api_base_url: str | None = None
    llm_timeout_seconds: int = Field(default=30, ge=1, le=300)
    rules_version: str = "0.0.0-placeholder"
    corpus_version: str = "0.0.0-placeholder"
    verifier_version: str = "0.0.0-placeholder"
    enable_mock_pipeline_only: bool = True
    enable_licensed_corpus_retrieval: bool = False
    enable_database_readiness_check: bool = True
    enable_clinical_rules_execution: bool = False
    enable_external_llm_calls: bool = False
    enable_api_docs: bool = False
    expose_public_readiness_details: bool = False
    auth_session_cookie_name: str = "tc_session"
    auth_session_ttl_minutes: int = Field(default=480, ge=5, le=10080)
    auth_session_cookie_secure: bool = True
    auth_session_cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    auth_login_rate_limit_max_attempts: int = Field(default=5, ge=1, le=100)
    auth_login_per_user_max_attempts: int = Field(default=10, ge=1, le=500)
    auth_login_global_max_attempts: int = Field(default=30, ge=1, le=5000)
    auth_login_rate_limit_window_seconds: int = Field(default=300, ge=10, le=3600)
    auth_rate_limit_max_buckets: int = Field(default=10000, ge=100, le=500000)
    auth_trust_proxy_headers: bool = False
    auth_trusted_origins: Annotated[list[str], NoDecode] = Field(default_factory=list)
    cors_allowed_origins: Annotated[list[str], NoDecode] = Field(default_factory=list)

    @field_validator("log_level", mode="before")
    @classmethod
    def _normalize_log_level(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @field_validator("log_format", mode="before")
    @classmethod
    def _normalize_log_format(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("auth_session_cookie_samesite", mode="before")
    @classmethod
    def _normalize_cookie_samesite(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @classmethod
    def _parse_origin_list(cls, value: object, *, setting_name: str) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return []
            if stripped.startswith("["):
                parsed_json = json.loads(stripped)
                if not isinstance(parsed_json, list):
                    raise ValueError(f"{setting_name} JSON must be a list of origins.")
                raw_items = [str(item) for item in parsed_json]
            else:
                raw_items = stripped.split(",")
        elif isinstance(value, (list, tuple)):
            raw_items = [str(item) for item in value]
        else:
            raise ValueError(f"{setting_name} must be a list or comma-separated string.")

        cleaned: list[str] = []
        for item in raw_items:
            raw_origin = item.strip().rstrip("/")
            if not raw_origin:
                continue
            if raw_origin == "*":
                raise ValueError(f"Wildcard '*' is forbidden in {setting_name}.")
            if not (raw_origin.startswith("https://") or raw_origin.startswith("http://")):
                raise ValueError(
                    f"Origin '{raw_origin}' in {setting_name} must start with http:// or https://."
                )
            parts = urlsplit(raw_origin)
            if (
                not parts.netloc
                or parts.username is not None
                or parts.password is not None
                or parts.path not in {"", "/"}
                or parts.query
                or parts.fragment
            ):
                raise ValueError(
                    f"Origin '{raw_origin}' in {setting_name} must be an exact scheme://host[:port] origin."
                )
            normalized = f"{parts.scheme.lower()}://{parts.netloc.lower()}"
            if normalized not in cleaned:
                cleaned.append(normalized)
        return cleaned

    @field_validator("auth_trusted_origins", mode="before")
    @classmethod
    def _normalize_auth_trusted_origins(cls, value: object) -> list[str]:
        return cls._parse_origin_list(value, setting_name="TC_AUTH_TRUSTED_ORIGINS")

    @field_validator("cors_allowed_origins", mode="before")
    @classmethod
    def _normalize_cors_origins(cls, value: object) -> list[str]:
        return cls._parse_origin_list(value, setting_name="TC_CORS_ALLOWED_ORIGINS")

    @model_validator(mode="after")
    def _validate_auth_cookie_policy(self) -> "Settings":
        cookie_name = self.auth_session_cookie_name.strip()
        if not cookie_name or any(ch.isspace() for ch in cookie_name):
            raise ValueError("TC_AUTH_SESSION_COOKIE_NAME must be a non-empty token without spaces.")
        self.auth_session_cookie_name = cookie_name
        if self.auth_session_cookie_samesite == "none" and not self.auth_session_cookie_secure:
            raise ValueError(
                "TC_AUTH_SESSION_COOKIE_SAMESITE='none' requires TC_AUTH_SESSION_COOKIE_SECURE=true."
            )
        return self

    model_config = SettingsConfigDict(
        env_prefix="TC_",
        env_file=(REPO_ROOT / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
