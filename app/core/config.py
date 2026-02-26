from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Telegram
    bot_token: str

    # Gemini (не используется)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"

    # OpenRouter
    open_router: str = ""
    openrouter_model: str = "google/gemini-2.0-flash-exp:free"

    # Supabase
    supabase_url: str
    supabase_anon_key: str
    supabase_service_role_key: str = ""

    # App
    debug: bool = False
    log_level: str = "INFO"

    # Rate limiting
    rate_limit_requests: int = 10
    rate_limit_window: int = 60  # seconds

    # Subscription
    subscription_price_stars: int = 200
    subscription_days: int = 30
    subscription_reminder_days: int = 3


@lru_cache
def get_settings() -> Settings:
    return Settings()
