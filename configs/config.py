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
        extra="ignore",
    )

    # 1. Gemini & AI APIs
    GEMINI_API_KEY: Optional[str] = None
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"

    # 2. Weather & Market Data API Settings
    OPENWEATHER_API_KEY: Optional[str] = None
    DATA_GOV_API_KEY: Optional[str] = None  # data.gov.in Agmarknet live mandi prices

    # 3. OpenStreetMap + Leaflet Settings (replaces Google Maps API)
    MAP_PROVIDER: str = "openstreetmap"
    MAP_TILE_URL: str = "https://tile.openstreetmap.org/{z}/{x}/{y}.png"
    MAP_ATTRIBUTION: str = "OpenStreetMap contributors"
    MAP_MAX_ZOOM: int = 19
    NOMINATIM_URL: str = "https://nominatim.openstreetmap.org/search"
    NOMINATIM_USER_AGENT: str = "AgriSahayak/1.0 (open-source-agri-assistant)"

    # 4. IndicTrans2 Translation Settings (replaces Google Translate API)
    TRANSLATION_PROVIDER: str = "indictrans2"
    INDICTRANS2_MODEL: str = "ai4bharat/indictrans2-en-indic-dist-200M"
    INDICTRANS2_API_URL: str = "http://localhost:8001/translate"
    TRANSLATION_DEFAULT_SOURCE: str = "eng_Latn"
    TRANSLATION_DEFAULT_TARGET: str = "asm_Beng"
    TRANSLATION_DEVICE: str = "cpu"

    # 5. Rasa Chat / NLU Settings (optional open-source NLU & dialogue engine)
    CHAT_PROVIDER: str = "gemini"  # "gemini" or "rasa"
    RASA_API_URL: str = "http://localhost:5005"
    RASA_CONFIDENCE_THRESHOLD: float = 0.55

    # 6. App Settings
    DATABASE_URL: str = "sqlite:///./agrisahayak.db"
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    BACKEND_URL: str = "http://localhost:8000"
    CORS_ORIGINS: str = "*"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"

    # 7. Security Settings
    RATE_LIMIT_PER_MINUTE: int = 60
    SECRET_KEY: str = "agri-sahayak-super-secret-key-change-in-production"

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
