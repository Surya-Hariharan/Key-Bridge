from pydantic import Field, ValidationError
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_ENV: str = Field(default="development")
    APP_PORT: int = Field(default=8000)
    JWT_SECRET: str | None = None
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
        env_file = ".env"
        extra = "ignore"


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
