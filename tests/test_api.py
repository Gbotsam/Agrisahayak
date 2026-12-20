import io
import uuid
import pytest
from PIL import Image
from fastapi.testclient import TestClient

from backend.main import app


@pytest.fixture(scope="module")
def client():
    from database.db import init_db

    init_db()
    with TestClient(app) as c:
        yield c


def _make_test_png_bytes() -> bytes:
    """Create a tiny valid PNG image in memory for upload tests."""
    buf = io.BytesIO()
    img = Image.new("RGB", (32, 32), color=(34, 139, 34))
    img.save(buf, format="PNG")
    return buf.getvalue()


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


def test_weather_missing_params_returns_400(client):
    response = client.get("/weather")
    assert response.status_code == 400


def test_map_config_endpoint(client):
    response = client.get("/map-config", params={"location": "Guwahati"})
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "leaflet" in data
    assert "tile_url" in data["leaflet"]
    assert "center" in data["leaflet"]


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
        "weather_rain_prob": 10,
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
        "soil_type": "Sandy",
    }
    response = client.post("/yield", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["crop"] == "Potato"
    assert data["total_predicted_production"] > 0
    assert "scenarios" in data
    assert data["confidence_score"] > 0.4


def test_chat_endpoint(client):
    session_id = f"test-chat-{uuid.uuid4().hex[:8]}"
    payload = {
        "query": "What is the weather in Pune today?",
        "session_id": session_id,
        "language": "en",
    }
    response = client.post("/chat", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == session_id
    assert "response" in data
    assert isinstance(data["agents_run"], list)


def test_translate_endpoint(client):
    payload = {
        "text": "Current Weather",
        "target_lang": "hi",
        "source_lang": "en",
    }
    response = client.post("/translate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "translated_text" in data
    assert len(data["translated_text"]) > 0


def test_indictrans2_provider_with_mocked_service(client, monkeypatch):
    from configs.config import settings
    from tools import translation_tool

    class _FakeResponse:
        status_code = 200

        def json(self):
            return {"translated_text": "বতৰৰ আগলি বতৰা"}

    captured = {}

    def _fake_post(url, json=None, timeout=5):
        captured["url"] = url
        captured["payload"] = json
        return _FakeResponse()

    monkeypatch.setattr(settings, "TRANSLATION_PROVIDER", "indictrans2")
    monkeypatch.setattr(settings, "INDICTRANS2_API_URL", "http://localhost:8001/translate")
    monkeypatch.setattr(translation_tool.requests, "post", _fake_post)

    response = client.post(
        "/translate",
        json={"text": "Weather forecast", "target_lang": "as", "source_lang": "en"},
    )
    assert response.status_code == 200
    assert response.json()["translated_text"] == "বতৰৰ আগলি বতৰা"
    assert captured["payload"]["source_lang"] == "eng_Latn"
    assert captured["payload"]["target_lang"] == "asm_Beng"


def test_predict_disease_valid_and_invalid_type(client):
    png_bytes = _make_test_png_bytes()
    response = client.post(
        "/predict-disease",
        data={"crop": "tomato", "session_id": f"test-dis-{uuid.uuid4().hex[:8]}"},
        files={"image": ("leaf.png", png_bytes, "image/png")},
    )
    assert response.status_code == 200
    assert response.json().get("success") is True

    bad_response = client.post(
        "/predict-disease",
        data={"crop": "tomato"},
        files={"image": ("notes.txt", b"not an image", "text/plain")},
    )
    assert bad_response.status_code == 400


def test_report_endpoints(client):
    session_id = f"test-report-{uuid.uuid4().hex[:8]}"
    chat_resp = client.post(
        "/chat",
        json={
            "query": "Tell me about wheat market prices <test> & tips",
            "session_id": session_id,
            "language": "en",
        },
    )
    assert chat_resp.status_code == 200

    json_resp = client.post("/report", json={"session_id": session_id, "format": "json"})
    assert json_resp.status_code == 200
    assert json_resp.json()["session_id"] == session_id
    assert len(json_resp.json()["conversations"]) > 0

    csv_resp = client.post("/report", json={"session_id": session_id, "format": "csv"})
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers.get("content-type", "")

    pdf_post_resp = client.post("/report", json={"session_id": session_id, "format": "pdf"})
    assert pdf_post_resp.status_code == 200
    assert pdf_post_resp.headers.get("content-type") == "application/pdf"
    assert pdf_post_resp.content.startswith(b"%PDF")

    pdf_get_resp = client.get(f"/report/{session_id}", params={"format": "pdf"})
    assert pdf_get_resp.status_code == 200
    assert pdf_get_resp.content.startswith(b"%PDF")

    missing_resp = client.post("/report", json={"session_id": "nonexistent-session", "format": "json"})
    assert missing_resp.status_code == 404