from __future__ import annotations

import os
from functools import lru_cache

from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError


load_dotenv()


class Settings(BaseModel):
    app_name: str = "Student Research Chatbot API"
    app_version: str = "0.1.0"
    api_prefix: str = "/api/v1"
    environment: str = "development"
    debug: bool = True
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5433/student_research_chatbot"
    openai_api_key: str = ""
    gemini_api_key: str = ""
    llm_provider: str = "mock"
    llm_model: str = "gpt-4.1-mini"
    gemini_base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    ollama_base_url: str = "http://127.0.0.1:11434"
    auth_session_ttl_hours: int = 24
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://localhost:5173",
        ]
    )


def _parse_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_origins(value: str | None) -> list[str]:
    if not value:
        return ["http://localhost:3000", "http://localhost:5173"]
    return [origin.strip() for origin in value.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    raw_settings = {
        "app_name": os.getenv("APP_NAME", "Student Research Chatbot API"),
        "app_version": os.getenv("APP_VERSION", "0.1.0"),
        "api_prefix": os.getenv("API_PREFIX", "/api/v1"),
        "environment": os.getenv("ENVIRONMENT", "development"),
        "debug": _parse_bool(os.getenv("DEBUG"), True),
        "database_url": os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg://postgres:postgres@localhost:5433/student_research_chatbot",
        ),
        "openai_api_key": os.getenv("OPENAI_API_KEY", ""),
        "gemini_api_key": os.getenv("GEMINI_API_KEY", os.getenv("OPENAI_API_KEY", "")),
        "llm_provider": os.getenv("LLM_PROVIDER", "mock"),
        "llm_model": os.getenv("LLM_MODEL", "gpt-4.1-mini"),
        "gemini_base_url": os.getenv(
            "GEMINI_BASE_URL",
            "https://generativelanguage.googleapis.com/v1beta",
        ),
        "ollama_base_url": os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
        "auth_session_ttl_hours": int(os.getenv("AUTH_SESSION_TTL_HOURS", "24")),
        "cors_origins": _parse_origins(os.getenv("CORS_ORIGINS")),
    }
    try:
        return Settings(**raw_settings)
    except ValidationError as exc:
        raise RuntimeError(f"Invalid application settings: {exc}") from exc
