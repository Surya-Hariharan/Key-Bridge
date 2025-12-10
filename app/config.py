"""
Application configuration using Pydantic Settings
"""

import os
from typing import Optional

from pydantic import Field, validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings with environment variable support"""
    
    # App Configuration
    app_env: str = Field(default="development", env="APP_ENV")
    app_debug: bool = Field(default=False, env="APP_DEBUG")
    app_host: str = Field(default="0.0.0.0", env="APP_HOST")
    app_port: int = Field(default=8000, env="APP_PORT")
    
    # Database Configuration
    database_url: str = Field(env="DATABASE_URL")
    
    # JWT Configuration
    jwt_secret: str = Field(env="JWT_SECRET")
    jwt_algorithm: str = Field(default="HS256", env="JWT_ALGO")
    access_token_expire_minutes: int = Field(default=60, env="ACCESS_TOKEN_EXPIRE_MINUTES")
    access_token_expire_hours: int = Field(default=1, env="ACCESS_TOKEN_EXPIRE_HOURS")
    refresh_token_expire_days: int = Field(default=30, env="REFRESH_TOKEN_EXPIRE_DAYS")
    
    # Redis Configuration
    redis_url: str = Field(env="REDIS_URL")
    
    # Email Configuration
    mail_host: str = Field(default="mailhog", env="MAIL_HOST")
    mail_port: int = Field(default=1025, env="MAIL_PORT")
    mail_username: Optional[str] = Field(default=None, env="MAIL_USERNAME")
    mail_password: Optional[str] = Field(default=None, env="MAIL_PASSWORD")
    mail_from: str = Field(default="noreply@dh-research.local", env="MAIL_FROM")
    
    # Cryptography Configuration
    server_master_key: str = Field(env="SERVER_MASTER_KEY")
    dh_prime_bits: int = Field(default=2048, env="DH_PRIME_BITS")
    
    # AI/Agent Configuration (Groq)
    groq_api_key: str = Field(env="GROQ_API_KEY")
    groq_model: str = Field(default="llama3-70b-8192", env="GROQ_MODEL")
    ai_provider: str = Field(default="groq", env="AI_PROVIDER")
    ai_max_retries: int = Field(default=3, env="AI_MAX_RETRIES")
    ai_timeout_seconds: int = Field(default=30, env="AI_TIMEOUT_SECONDS")
    anomaly_threshold: float = Field(default=0.6, env="ANOMALY_THRESHOLD")
    enable_agent_actions: bool = Field(default=True, env="ENABLE_AGENT_ACTIONS")
    
    # Celery Configuration
    celery_broker_url: str = Field(env="CELERY_BROKER_URL")
    celery_result_backend: str = Field(env="CELERY_RESULT_BACKEND")
    
    # Session Configuration
    session_default_expiry_minutes: int = Field(default=60, env="SESSION_DEFAULT_EXPIRY_MINUTES")
    session_max_expiry_minutes: int = Field(default=1440, env="SESSION_MAX_EXPIRY_MINUTES")
    
    # Security Configuration
    bcrypt_rounds: int = Field(default=12, env="BCRYPT_ROUNDS")
    cors_origins: list[str] = Field(default=["http://localhost:8080", "http://localhost:3000"], env="CORS_ORIGINS")
    
    # Logging Configuration
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_file: Optional[str] = Field(default=None, env="LOG_FILE")
    
    @validator("server_master_key")
    def validate_master_key(cls, v):
        """Validate that master key is not the default value in production"""
        if v == "dev-server-master-key-change-this-immediately-for-production":
            import warnings
            warnings.warn(
                "Using default master key! Change SERVER_MASTER_KEY in production!",
                UserWarning
            )
        return v
    
    @validator("jwt_secret")
    def validate_jwt_secret(cls, v):
        """Validate JWT secret is not default"""
        if v in ["super-secret-change-this-in-production", "dev-secret-key-change-in-prod"]:
            import warnings
            warnings.warn(
                "Using default JWT secret! Change JWT_SECRET in production!",
                UserWarning
            )
        return v
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get settings instance"""
    return settings