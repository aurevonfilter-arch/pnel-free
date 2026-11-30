from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "VPN Panel"
    database_url: str = "sqlite:///./dev.db"
    secret_key: str = "dev-only-change-me"
    encryption_key: str = ""  # base64 urlsafe, 32 bytes. Required in production.
    public_base_url: str = "http://localhost:8000"
    session_cookie_secure: bool = False
    owner_email: str = "owner@example.com"
    owner_initial_password: str = ""  # used only once, on first boot, if owner does not exist
    telegram_bot_token: str = ""  # از متغیر محیطی؛ هرگز در سورس قرار نمی‌گیرد
    telegram_webhook_secret: str = ""
    railway_environment: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
