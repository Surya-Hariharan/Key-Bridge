import os
from pathlib import Path
from pydantic import Field, ValidationError
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load environment from .env file
project_root = Path(__file__).parent.parent.parent  # Go up to Key-Bridge root
env_path = project_root / '.env'

if env_path.exists():
    load_dotenv(env_path)
else:
    # Fallback to config/dev.env for backward compatibility
    fallback_path = project_root / 'config' / 'dev.env'
    if fallback_path.exists():
        load_dotenv(fallback_path)


class Settings(BaseSettings):
    APP_ENV: str = Field(default="development", alias="ENV")
    APP_NAME: str = Field(default="Key-Bridge")
    APP_PORT: int = Field(default=5000)
    JWT_SECRET: str = Field(default="dev-secret-key-change-in-production")
    MASTER_KEY: str | None = None  # Master key for split-key encryption
    SIGNING_KEY_PATH: str | None = None
    SIGNING_KID: str = Field(default="local")
    SMTP_HOST: str = Field(default="localhost")
    SMTP_PORT: int = Field(default=1025)
    SMTP_USER: str | None = None
    SMTP_PASS: str | None = None
    SMTP_USE_TLS: bool = Field(default=False)
    DB_URL: str = Field(default="postgresql://keybridge_user:keybridge_pass@localhost:5432/keybridge")
    REDIS_URL: str = Field(default="redis://localhost:6379/0")
    TOKEN_EXPIRY_SECONDS: int = Field(default=300)
    LOG_LEVEL: str = Field(default="INFO")
    ENCRYPTED_FILES_DIR: str = Field(default="./data/encrypted_messages")
    MAX_UPLOAD_SIZE_MB: int = Field(default=100)
    DEFAULT_KEY_EXPIRY_HOURS: int = Field(default=24)
    DEFAULT_MAX_DOWNLOADS: int = Field(default=-1)

    # InterceptX Integration
    INTERCEPTX_URL: str = Field(default="http://localhost:8001")
    INTERCEPTX_ENABLED: bool = Field(default=True)
    INTERCEPTX_TIMEOUT: int = Field(default=5)
    INTERCEPTX_RTT_AUTO_FEED: bool = Field(default=True)
    INTERCEPTX_RTT_INTERVAL: int = Field(default=10)

    class Config:
        extra = "ignore"
        populate_by_name = True  # Allow alias names


settings = Settings()

# Fail fast for production if secrets are missing
if settings.APP_ENV == "production":
    missing = []
    if not settings.JWT_SECRET:
        missing.append("JWT_SECRET")
    if not settings.SIGNING_KEY_PATH:
        missing.append("SIGNING_KEY_PATH")
    if missing:
        raise ValidationError(f"Missing required production secrets: {', '.join(missing)}", Settings)
