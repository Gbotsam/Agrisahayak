from fastapi.testclient import TestClient
import pytest
from backend.main import app

@pytest.fixture(scope="module")
def client():
    from database.db import init_db
    init_db()
    with TestClient(app) as c:
        yield c

def test_read_root(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "online"
    assert response.json()["app"] == "AgriSahayak"

def test_weather_endpoint(client):
    response = client.get("/weather", params={"location": "Pune"})
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "temperature" in data
    assert "rain_probability" in data
    assert "forecast" in data

def test_market_endpoint(client):
    response = client.get("/market", params={"commodity": "wheat", "state": "Punjab"})
    assert response.status_code == 200
    data = response.json()
    assert data["commodity"] == "Wheat"
    assert len(data["mandis"]) > 0
    assert "modal_price" in data["mandis"][0]
    assert "price_history_6m" in data

def test_schemes_endpoint(client):
    response = client.get("/schemes", params={"query": "kcc"})
    assert response.status_code == 200
    data = response.json()
    # Should find Kisan Credit Card
    assert len(data) > 0
    assert any("KCC" in s["name"] or "Credit Card" in s["name"] for s in data)

def test_fertilizer_recommendation_endpoint(client):
    payload = {
        "crop": "maize",
        "soil_type": "Clayey",
        "n": 50.0,
        "p": 40.0,
        "k": 30.0,
        "moisture": 60.0,
        "weather_rain_prob": 10
    }
    response = client.post("/fertilizer", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["crop"] == "Maize"
    assert "n_deficit" in data
    assert len(data["recommended_fertilizers"]) > 0
    assert "timing_advice" not in data or "application_timing" in data

def test_yield_estimation_endpoint(client):
    payload = {
        "crop": "potato",
        "area": 4.5,
        "rainfall": 600.0,
        "temperature": 20.0,
        "soil_type": "Sandy"
    }
    response = client.post("/yield", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["crop"] == "Potato"
    assert data["total_predicted_production"] > 0
    assert "scenarios" in data
    assert data["confidence_score"] > 0.4
