"""Application configuration for the Thrombosis Copilot backend."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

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
