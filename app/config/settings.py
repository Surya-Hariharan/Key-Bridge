import os
from pathlib import Path
from pydantic import Field, ValidationError
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load environment from config/dev.env by default
env_file = os.getenv('ENV_FILE', 'config/dev.env')
project_root = Path(__file__).parent.parent.parent  # Go up to Key-Bridge root
env_path = project_root / env_file

if env_path.exists():
    load_dotenv(env_path)


class Settings(BaseSettings):
    APP_ENV: str = Field(default="development", alias="ENV")
    APP_PORT: int = Field(default=5000)
    JWT_SECRET: str = Field(default="dev-secret-key-change-in-production")
    SIGNING_KEY_PATH: str | None = None
    SIGNING_KID: str = Field(default="local")
    SMTP_HOST: str = Field(default="localhost")
    SMTP_PORT: int = Field(default=1025)
    SMTP_USER: str | None = None
    SMTP_PASS: str | None = None
    DB_URL: str = Field(default="postgresql://keybridge_user:keybridge_pass@localhost:5432/keybridge_db")
    REDIS_URL: str = Field(default="redis://localhost:6379/0")
    TOKEN_EXPIRY_SECONDS: int = Field(default=300)
    LOG_LEVEL: str = Field(default="DEBUG")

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
