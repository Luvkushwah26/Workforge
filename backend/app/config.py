"""
Central application settings.

Everything environment-specific (secrets, database location, upload limits)
lives here and is read from a .env file. This is the only file you should
need to touch when moving from local SQLite to a real Postgres deployment.
"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- Auth ---
    secret_key: str = "dev-only-secret-change-me"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480  # 8 hour workday

    # --- Database ---
    # Swapping SQLite -> Postgres later is just changing this URL, e.g.
    # "postgresql://user:password@host:5432/workforge"
    database_url: str = "sqlite:///./workforge.db"

    # --- Uploads ---
    upload_dir: str = "../uploads"
    max_upload_mb: int = 10

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
