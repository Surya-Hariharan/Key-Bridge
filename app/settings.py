import os
from hashlib import sha256
from pathlib import Path
from secrets import token_urlsafe
from typing import Literal

from dotenv import load_dotenv
from pydantic import AliasChoices, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = Path(os.getenv("ENV_FILE", ".env"))
if not ENV_FILE.is_absolute():
    ENV_FILE = PROJECT_ROOT / ENV_FILE
load_dotenv(ENV_FILE)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        extra="ignore",
        populate_by_name=True,
        hide_input_in_errors=True,
    )

    APP_ENV: Literal["development", "dev", "test", "staging", "production"] = Field(
        default="development", validation_alias=AliasChoices("ENV", "APP_ENV")
    )
    APP_NAME: str = Field(default="Key-Bridge")
    APP_PORT: int = Field(default=5000, validation_alias=AliasChoices("PORT", "APP_PORT"), ge=1, le=65535)
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:5173"
    FRONTEND_URL: str = "http://localhost:3000"
    RATE_LIMIT_STORAGE_URI: str = "memory://"
    ENABLE_MAINTENANCE: bool = False
    TRUSTED_PROXY_HOPS: int = Field(default=0, ge=0, le=5)
    JWT_SECRET: str | None = Field(default=None, repr=False)
    SESSION_SECRET: str | None = Field(default=None, repr=False)
    MASTER_KEY: str | None = Field(default=None, repr=False)
    MASTER_KEY_ID: str = 'v1'
    PREVIOUS_MASTER_KEYS: dict[str, str] = Field(default_factory=dict, repr=False)
    MAX_FILES_PER_SESSION: int = Field(default=5, ge=1, le=20)
    MAX_TOTAL_STORAGE_MB: int = Field(default=500, ge=1)
    SMTP_HOST: str = Field(default="localhost")
    SMTP_PORT: int = Field(default=1025)
    SMTP_USER: str | None = Field(default=None, validation_alias=AliasChoices("SMTP_USERNAME", "SMTP_USER"), repr=False)
    SMTP_PASS: str | None = Field(default=None, validation_alias=AliasChoices("SMTP_PASSWORD", "SMTP_PASS"), repr=False)
    SMTP_FROM_EMAIL: str = "noreply@keybridge.invalid"
    SMTP_FROM_NAME: str = "Key-Bridge"
    SMTP_TIMEOUT: int = Field(default=10, ge=1, le=30)
    SMTP_USE_TLS: bool = Field(default=False)
    DB_URL: str = Field(default="postgresql:///keybridge", repr=False)
    REDIS_URL: str = Field(default="redis://localhost:6379/0")
    TOKEN_EXPIRY_SECONDS: int = Field(default=300)
    LOG_LEVEL: str = Field(default="INFO")
    ENCRYPTED_FILES_DIR: str = Field(default="./data/encrypted_messages")
    MAX_UPLOAD_SIZE_MB: int = Field(default=100)
    DEFAULT_KEY_EXPIRY_HOURS: int = Field(default=24)
    DEFAULT_MAX_DOWNLOADS: int = Field(default=-1)

    # InterceptX Integration
    INTERCEPTX_URL: str = Field(default="http://localhost:8001")
    INTERCEPTX_ENABLED: bool = False
    INTERCEPTX_TIMEOUT: int = Field(default=5, ge=1, le=30)
    INTERCEPTX_TOKEN: str | None = Field(default=None, repr=False)

    @model_validator(mode="after")
    def validate_security_settings(self):
        deployed = self.APP_ENV in {"staging", "production"}
        for name in ("JWT_SECRET", "SESSION_SECRET"):
            value = getattr(self, name)
            if not value and not deployed:
                setattr(self, name, token_urlsafe(48))
                continue
            if not value or len(value.encode()) < 32 or any(
                marker in value.lower() for marker in ("change-me", "change-in", "placeholder", "your-")
            ):
                raise ValueError(f"{name} must be an independent secret of at least 32 bytes")

        if self.JWT_SECRET == self.SESSION_SECRET:
            raise ValueError("JWT_SECRET and SESSION_SECRET must be different")

        if bool(self.SMTP_USER) != bool(self.SMTP_PASS):
            raise ValueError("Provide both SMTP username and password")
        if deployed and not self.FRONTEND_URL.startswith("https://"):
            raise ValueError("The deployed frontend URL must use HTTPS")
        if deployed and not self.SMTP_USE_TLS:
            raise ValueError("SMTP TLS is required in staging and production")
        if deployed and self.INTERCEPTX_ENABLED and (
            not self.INTERCEPTX_URL.startswith("https://") or not self.INTERCEPTX_TOKEN
        ):
            raise ValueError("Deployed InterceptX requires HTTPS and a service token")
        if deployed and self.RATE_LIMIT_STORAGE_URI == "memory://":
            raise ValueError("Shared rate-limit storage is required in staging and production")
        if deployed and "DB_URL" not in self.model_fields_set:
            raise ValueError("DB_URL is required in staging and production")
        if deployed and not self.MASTER_KEY:
            raise ValueError("MASTER_KEY is required in staging and production")
        if self.MASTER_KEY:
            try:
                key = bytes.fromhex(self.MASTER_KEY)
            except ValueError:
                raise ValueError("MASTER_KEY must be a 32-byte hexadecimal key") from None
            if len(key) != 32:
                raise ValueError("MASTER_KEY must be a 32-byte hexadecimal key")
            if deployed and sha256(key).hexdigest() == "e35c5c5f54e41c8e18e03155bb6d2ff7f446fbe7e020bb38108d5e88b7564a62":
                raise ValueError("MASTER_KEY was published in a previous configuration")
        if self.MASTER_KEY_ID in self.PREVIOUS_MASTER_KEYS:
            raise ValueError('The active key ID cannot also be a previous key ID')
        for value in self.PREVIOUS_MASTER_KEYS.values():
            try:
                if len(bytes.fromhex(value)) != 32:
                    raise ValueError
            except ValueError:
                raise ValueError('Previous wrapping keys must be 32-byte hexadecimal keys') from None
        return self


settings = Settings()
