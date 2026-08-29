"""
Central application configuration.

All configuration is loaded from environment variables (via a .env file in
development). Nothing in this module should ever contain a hard-coded
secret or credential — see .env.example for the full list of supported
variables.
"""
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- Application ---
    app_env: str = "development"
    debug: bool = True
    app_name: str = "OSINT Threat Analysis Backend"
    api_v1_prefix: str = "/api/v1"

    # --- CORS ---
    cors_origins: str = "http://localhost:3000"

    # --- MongoDB ---
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_database: str = "osint_threat_db"

    # --- Gemini / LLM ---
    gemini_api_key: str = ""

    # --- Reddit ---
    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    reddit_user_agent: str = ""

    # --- Telegram ---
    telegram_api_id: str = ""
    telegram_api_hash: str = ""

    # --- Web Search ---
    web_search_api_key: str = ""
    web_search_provider: str = "duckduckgo"
    web_search_google_cx: str = ""

    # --- Facebook ---
    facebook_access_token: str = ""

    # --- Mock mode toggles ---
    use_mock_keyword_service: bool = True
    use_mock_reddit: bool = True
    use_mock_telegram: bool = True
    use_mock_web: bool = True
    use_mock_facebook: bool = True
    use_mock_nlp: bool = True
    use_mock_ai: bool = True

    # --- Languages ---
    target_languages: str = "urdu,sindhi,pashto,punjabi,saraiki"

    # --- Auth / Security ---
    jwt_secret: str = "osint-jwt-secret-change-in-production"
    salt: str = "osint_salt_change_in_production"

    # --- Pagination ---
    default_page_size: int = 20
    max_page_size: int = 100

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def target_languages_list(self) -> List[str]:
        return [lang.strip() for lang in self.target_languages.split(",") if lang.strip()]


@lru_cache
def get_settings() -> Settings:
    """Cached settings accessor so the .env file is parsed only once."""
    return Settings()
