"""
Central application settings.

Everything environment-specific (secrets, database location, upload limits)
lives here and is read from a .env file.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator
from typing import Literal
from zoneinfo import ZoneInfo


class Settings(BaseSettings):
    # --- Auth ---
    secret_key: str
    algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    access_token_expire_minutes: int = Field(default=480, ge=1, le=1440)

    # --- Database ---
    # Postgres only (e.g. a Neon connection string). Required - no default,
    # so a missing .env fails loudly at startup instead of silently
    # connecting to the wrong thing.
    database_url: str

    # --- Uploads ---
    upload_dir: str = "../uploads"
    max_upload_mb: int = Field(default=10, ge=1, le=100)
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
