import datetime
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, JSON
from sqlalchemy.orm import sessionmaker, declarative_base
from configs.config import settings


def utc_now() -> datetime.datetime:
    """Return timezone-aware UTC timestamp (replaces deprecated utcnow)."""
    return datetime.datetime.now(datetime.timezone.utc)


# Database Engine & Session setup
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if settings.is_sqlite else {},
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class ConversationHistory(Base):
    """Stores chat histories for the farmer assistant."""

    __tablename__ = "conversation_histories"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), index=True)
    role = Column(String(50))  # user, assistant, system
    content = Column(Text)
    language = Column(String(10), default="en")
    agent_used = Column(String(50), nullable=True)  # Which agent responded
    timestamp = Column(DateTime, default=utc_now)


class DiseaseDetectionLog(Base):
    """Logs disease detections uploaded by farmers."""

    __tablename__ = "disease_detection_logs"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), index=True, nullable=True)
    crop = Column(String(50))
    disease_name = Column(String(100))
    confidence = Column(Float)
    image_path = Column(String(255), nullable=True)
    details = Column(JSON)  # Store description, causes, prevention, treatment, pesticide suggestion
    timestamp = Column(DateTime, default=utc_now)


class YieldPredictionLog(Base):
    """Logs yield predictions calculated for crops."""

    __tablename__ = "yield_prediction_logs"

    id = Column(Integer, primary_key=True, index=True)
    crop = Column(String(50))
    area = Column(Float)  # In hectares
    rainfall = Column(Float)  # In mm
    temperature = Column(Float)  # In Celsius
    soil_type = Column(String(50), nullable=True)
    predicted_yield = Column(Float)  # In metric tons
    confidence = Column(Float)
    timestamp = Column(DateTime, default=utc_now)


class MarketPriceCache(Base):
    """Caches fetched mandi prices to minimize external API hits."""

    __tablename__ = "market_price_cache"

    id = Column(Integer, primary_key=True, index=True)
    commodity = Column(String(50), index=True)
    market_name = Column(String(100))
    state = Column(String(50))
    min_price = Column(Float)
    max_price = Column(Float)
    modal_price = Column(Float)
    predicted_next_month_price = Column(Float, nullable=True)
    price_unit = Column(String(20), default="INR/Quintal")
    updated_date = Column(DateTime, default=utc_now)


def init_db():
    """Initializes schema and tables."""
    Base.metadata.create_all(bind=engine)


def get_db():
    """Database dependency generator."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()