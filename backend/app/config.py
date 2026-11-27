"""Application configuration loaded strictly from environment variables."""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    app_name: str = "ECE PhD Research Assistant API"
    app_version: str = "1.0.0"
    app_env: str = os.getenv("APP_ENV", "development")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./ece_phd_local.db")
    redis_url: str = os.getenv("REDIS_URL", "")
    admin_api_key: str = os.getenv("ADMIN_API_KEY", "dev-admin-key-change-in-prod")
    ai_provider: str = os.getenv("AI_PROVIDER", "none").lower()
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    anthropic_model: str = os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-latest")
    openalex_email: str = os.getenv("OPENALEX_CONTACT_EMAIL", "")
    crossref_email: str = os.getenv("CROSSREF_CONTACT_EMAIL", "")
    semantic_scholar_api_key: str = os.getenv("SEMANTIC_SCHOLAR_API_KEY", "")
    ieee_xplore_api_key: str = os.getenv("IEEE_XPLORE_API_KEY", "")
    ncbi_pubmed_api_key: str = os.getenv("NCBI_PUBMED_API_KEY", "")
    firebase_credentials_path: str = os.getenv("FIREBASE_CREDENTIALS_PATH", "")
    rate_limit_per_minute: int = int(os.getenv("RATE_LIMIT_REQUESTS_PER_MINUTE", "120"))
    enable_scheduler: bool = os.getenv("ENABLE_BACKGROUND_SCHEDULER", "false").lower() == "true"


settings = Settings()
