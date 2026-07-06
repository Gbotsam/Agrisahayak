import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.db import Base
from database.repository import SqliteRepository

# Set up in-memory sqlite for fast, isolated tests
@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    try:
        yield session
    finally:
        session.close()

def test_save_and_get_chat_history(db_session):
    repo = SqliteRepository(db_session)
    session_id = "test-session-123"
    
    # Save messages
    repo.save_chat_message(session_id, "user", "Hello AgriSahayak!", "en")
    repo.save_chat_message(session_id, "assistant", "Hello Farmer, how can I help?", "en", agent_used="Orchestrator")
    
    # Fetch history
    history = repo.get_chat_history(session_id)
    
    assert len(history) == 2
    assert history[0]["role"] == "user"
    assert history[0]["content"] == "Hello AgriSahayak!"
    assert history[1]["role"] == "assistant"
    assert history[1]["agent_used"] == "Orchestrator"

def test_disease_detection_logging(db_session):
    repo = SqliteRepository(db_session)
    
    details = {
        "disease_name": "Rice Blast",
        "confidence": 0.95,
        "prevention": "Avoid over-fertilizing"
    }
    
    repo.log_disease_detection(
        crop="rice",
        disease_name="Rice Blast",
        confidence=0.95,
        details=details,
        session_id="test-session",
        image_path="leaf.jpg"
    )
    
    detections = repo.get_recent_disease_detections(limit=5)
    assert len(detections) == 1
    assert detections[0]["crop"] == "Rice"
    assert detections[0]["disease_name"] == "Rice Blast"
    assert detections[0]["confidence"] == 0.95

def test_yield_prediction_logging(db_session):
    repo = SqliteRepository(db_session)
    
    repo.log_yield_prediction(
        crop="wheat",
        area=5.0,
        rainfall=600.0,
        temperature=18.0,
        predicted_yield=17.5,
        confidence=0.88,
        soil_type="Loamy"
    )
    
    predictions = repo.get_recent_yield_predictions(limit=5)
    assert len(predictions) == 1
    assert predictions[0]["crop"] == "Wheat"
    assert predictions[0]["predicted_yield"] == 17.5
    assert predictions[0]["area"] == 5.0

def test_market_price_caching(db_session):
    repo = SqliteRepository(db_session)
    
    records = [
        {
            "commodity": "maize",
            "market_name": "Karnal Mandi",
            "state": "Haryana",
            "min_price": 1800.0,
            "max_price": 2000.0,
            "modal_price": 1900.0,
            "predicted_next_month_price": 1950.0
        }
    ]
    
    repo.cache_market_prices(records)
    
    prices = repo.get_market_prices(commodity="maize", state="Haryana")
    assert len(prices) == 1
    assert prices[0]["commodity"] == "maize"
    assert prices[0]["market_name"] == "Karnal Mandi"
    assert prices[0]["modal_price"] == 1900.0
