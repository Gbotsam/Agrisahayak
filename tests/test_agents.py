import pytest
from agents.master import MasterAgent
from agents.synthesizer import ResponseSynthesizer

def test_master_agent_mock_planning():
    agent = MasterAgent()
    
    # Query raising weather and price
    plan1 = agent.plan_workflow("Will it rain tomorrow in Ludhiana and what is the rice mandi price?")
    assert "weather" in plan1["agents_to_invoke"]
    assert "market" in plan1["agents_to_invoke"]
    assert plan1["extracted_entities"].get("crop") == "rice"
    assert plan1["extracted_entities"].get("location") == "Ludhiana"

    # Query raising disease
    plan2 = agent.plan_workflow("Why do my tomato leaves have dark circular brown spots?")
    assert "crop_disease" in plan2["agents_to_invoke"]
    assert plan2["extracted_entities"].get("crop") == "tomato"

def test_response_synthesizer_mocking():
    synthesizer = ResponseSynthesizer()
    original_query = "What is the weather and rate for rice?"
    
    payloads = [
        {
            "agent": "WeatherAgent",
            "response": "Temp is 28C, Clear Sky. Rain probability: 10%."
        },
        {
            "agent": "MarketIntelligenceAgent",
            "response": "Rice modal price is Rs 2500/Quintal in Ludhiana."
        }
    ]
    
    final_output = synthesizer.synthesize_response(original_query, payloads)
    
    assert "Weather Forecast" in final_output
    assert "Market Rates" in final_output
    assert "Rice modal price" in final_output
    assert "Temp is 28C" in final_output


def test_master_agent_rasa_planning(monkeypatch):
    from agents import master as master_module
    from configs.config import settings

    class _FakeRasaResponse:
        status_code = 200

        def json(self):
            return {
                "intent": {"name": "fertilizer", "confidence": 0.91},
                "entities": [
                    {"entity": "crop", "value": "rice"},
                    {"entity": "location", "value": "Guwahati"},
                ],
            }

    monkeypatch.setattr(settings, "CHAT_PROVIDER", "rasa")
    monkeypatch.setattr(settings, "RASA_API_URL", "http://localhost:5005")
    monkeypatch.setattr(
        master_module.requests, "post", lambda url, json=None, timeout=4: _FakeRasaResponse()
    )

    agent = MasterAgent()
    plan = agent.plan_workflow("What fertilizer for rice in Guwahati?")
    assert plan["agents_to_invoke"] == ["fertilizer"]
    assert plan["extracted_entities"] == {"crop": "rice", "location": "Guwahati"}
    assert plan["nlu_provider"] == "rasa"
