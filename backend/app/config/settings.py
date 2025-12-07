from pydantic import BaseSettings


class Settings(BaseSettings):
    APP_ENV: str = "dev"
    APP_PORT: int = 8000
    DB_URL: str = "sqlite:///./local.db"
    REDIS_URL: str = "redis://localhost:6379/0"
    SIGNING_KID: str = "local"
    SMTP_HOST: str = "localhost"
    SMTP_PORT: int = 1025
    SMTP_USER: str | None = None
    SMTP_PASS: str | None = None

    class Config:
        env_file = ".env"


settings = Settings()
from pydantic import BaseSettings, Field, ValidationError

class Settings(BaseSettings):
    APP_ENV: str = Field(default="development")
    APP_PORT: int = Field(default=8000)
    JWT_SECRET: str | None = None
    SIGNING_KEY_PATH: str | None = None
    SIGNING_KID: str | None = None
    SMTP_HOST: str = Field(default="smtp.gmail.com")
    SMTP_PORT: int = Field(default=587)
    SMTP_USER: str | None = None
    DB_URL: str = Field(default="postgresql+psycopg2://admin:password@localhost:5432/secure_project")
    REDIS_URL: str = Field(default="redis://localhost:6379/0")
    TOKEN_EXPIRY_SECONDS: int = Field(default=300)
    LOG_LEVEL: str = Field(default="DEBUG")

    class Config:
        env_file = ".env"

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
