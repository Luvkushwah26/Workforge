"""
Central application settings.

Everything environment-specific (secrets, database location, upload limits)
lives here and is read from a .env file.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator
from zoneinfo import ZoneInfo


class Settings(BaseSettings):
    # --- Auth ---
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480  # 8 hour workday

    # --- Database ---
    # Postgres only (e.g. a Neon connection string). Required - no default,
    # so a missing .env fails loudly at startup instead of silently
    # connecting to the wrong thing.
    database_url: str

    # --- Uploads ---
    upload_dir: str = "../uploads"
    max_upload_mb: int = 10
    business_timezone: str = "Asia/Kolkata"

    @field_validator("business_timezone")
    @classmethod
    def valid_business_timezone(cls, value):
        ZoneInfo(value)
        return value

    # --- CORS ---
    # Comma-separated list, e.g. "http://localhost:5173,https://your-app.netlify.app"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
