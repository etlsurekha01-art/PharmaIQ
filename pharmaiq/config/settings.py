"""Configuration (Pydantic settings) for PharmaIQ."""
from pydantic import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    GEMINI_API_KEY: Optional[str]
    GEMINI_ENDPOINT: Optional[str]
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"


settings = Settings()
