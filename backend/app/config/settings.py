import os

class Settings:
    APP_NAME = "Enhanced DH"
    ENV = os.getenv("ENV", "dev")
    SMTP_CONFIG_PATH = os.getenv("SMTP_CONFIG_PATH", "config/smtp.json")

settings = Settings()
