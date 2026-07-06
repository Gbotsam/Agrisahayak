import os
import logging
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("AgriSahayak.Config")

class Settings(BaseSettings):
    """AgriSahayak configuration settings."""
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    # Gemini & AI APIs
    GEMINI_API_KEY: Optional[str] = os.getenv("GEMINI_API_KEY", None)
    GEMINI_MODEL: str = "gemini-1.5-flash"  # Default model for standard fast inferences

    # Weather & Geocoding
    OPENWEATHER_API_KEY: Optional[str] = os.getenv("OPENWEATHER_API_KEY", None)
    GOOGLE_MAPS_API_KEY: Optional[str] = os.getenv("GOOGLE_MAPS_API_KEY", None)

    # Translation
    GOOGLE_TRANSLATION_API_KEY: Optional[str] = os.getenv("GOOGLE_TRANSLATION_API_KEY", None)

    # App Settings
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./agrisahayak.db")
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    BACKEND_URL: str = os.getenv("BACKEND_URL", "http://localhost:8000")
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # Security
    RATE_LIMIT_PER_MINUTE: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))
    SECRET_KEY: str = os.getenv("SECRET_KEY", "agri-sahayak-super-secret-key-change-in-production")

    @property
    def is_sqlite(self) -> bool:
        return self.DATABASE_URL.startswith("sqlite")

# Instantiate settings
settings = Settings()

# Update log level based on environment
logging.getLogger().setLevel(settings.LOG_LEVEL.upper())
logger.info(f"Configuration loaded. Environment: {settings.ENVIRONMENT}")
if not settings.GEMINI_API_KEY:
    logger.warning("GEMINI_API_KEY is not set. AI Agents will operate in mock mode!")
