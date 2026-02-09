"""
Application Configuration

Centralized configuration management for the InterceptX application.
"""

from pydantic_settings import BaseSettings
from typing import Optional, Union
import os
from pathlib import Path
from pydantic import field_validator


# Get the project root directory (parent of backend)
PROJECT_ROOT = Path(__file__).parent.parent.parent
ENV_FILE = PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application
    APP_NAME: str = "InterceptX"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    ENVIRONMENT: str = "development"
    
    # Session Monitoring Thresholds
    SUSPICIOUS_THRESHOLD: float = 0.4
    COMPROMISED_THRESHOLD: float = 0.7
    
    # Timing Analysis
    RTT_WINDOW_SIZE: int = 50  
    RTT_ANOMALY_MULTIPLIER: float = 2.5
    
    # API Configuration
    API_V1_PREFIX: str = "/api/v1"
    
    # CORS
    CORS_ORIGINS: Union[str, list] = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://localhost:5000"
    
    @field_validator('CORS_ORIGINS', mode='before')
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(',')]
        return v
    
    # Database
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/intercept_db"
    
    # Security / JWT
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # KeyBridge Integration
    KEYBRIDGE_URL: str = "http://localhost:5000"
    KEYBRIDGE_ENABLED: bool = True
    KEYBRIDGE_TIMEOUT: int = 5
    KEYBRIDGE_AUTO_SYNC: bool = True
    KEYBRIDGE_SYNC_INTERVAL: int = 15
    KEYBRIDGE_AUTO_SUSPEND: bool = False
    
    class Config:
        env_file = str(ENV_FILE)
        case_sensitive = True
        extra = "ignore"  # Ignore extra fields from .env file


# Global settings instance
settings = Settings()
