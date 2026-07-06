import logging
from typing import Dict, Any, List
from agents.base import BaseAgent

logger = logging.getLogger("AgriSahayak.MasterAgent")

MASTER_INSTRUCTION = """
You are the Master Orchestration Agent of AgriSahayak. 
Your task is to analyze farmer queries, detect their intent, and create a structured plan specifying which specialized agents need to be invoked to address the user request.

The available specialized agents are:
1. Crop Disease Agent (Key: crop_disease) - Diagnose plant illnesses or visual issues.
2. Weather Agent (Key: weather) - Retrieve local temperature, humidity, rain updates, and predict storm/rain timelines.
3. Yield Prediction Agent (Key: yield) - Predict crop yields or harvest quantities based on area, rainfall, and inputs.
4. Market Intelligence Agent (Key: market) - Fetch market prices (mandi rates), demand trends, and sell timing recommendations.
5. Fertilizer Recommendation Agent (Key: fertilizer) - Prescribe organic and chemical fertilizer dosages (NPK) and application instructions.
6. Government Scheme Agent (Key: government_schemes) - Identify and explain subsidies, credits, or benefits (like PM-KISAN, PMFBY, KCC).

You must analyze the query and respond in a structured format containing:
- primary_intent: The primary agricultural topic.
- agents_to_invoke: List of keys of specialized agents to invoke.
- extracted_entities: Dictionary of identified parameters like "crop", "location", "area", "n_value", "p_value", "k_value", "moisture", "soil_type".

Ensure you only request agents that are highly relevant to the query. If multiple topics are raised (e.g. weather and price), list both agents.
"""

class MasterAgent(BaseAgent):
    """The central agent responsible for intent detection, entity extraction, and task routing."""
    
    def __init__(self, model: str = None):
        super().__init__(
            name="MasterAgent",
            instruction=MASTER_INSTRUCTION,
            tools=[],
            model=model
        )

    def plan_workflow(self, query: str) -> Dict[str, Any]:
        """
        Analyzes the query and generates a routing plan of sub-agents to trigger.
        Returns a dictionary containing intent, agents_to_trigger, and extracted parameters.
        """
        # If running in mock/offline mode or Gemini API fails, use a rule-based backup planner
        if not self.api_key or not self.client:
            return self._plan_workflow_mock(query)
            
        try:
            from google.genai import types
            
            prompt = (
                f"Analyze the user query: '{query}'\n"
                "Return a JSON response containing these exact fields:\n"
                "- primary_intent: string\n"
                "- agents_to_invoke: list of strings (subset of ['crop_disease', 'weather', 'yield', 'market', 'fertilizer', 'government_schemes'])\n"
                "- extracted_entities: object mapping parameters to values (e.g. {'crop': 'rice', 'location': 'Pune'})\n"
                "Response must be valid JSON only."
            )
            
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=self.instruction,
                    response_mime_type="application/json",
                    temperature=0.1
                )
            )
            
            import json
            json_str = response.text.strip()
            if json_str.startswith("```json"):
                json_str = json_str.split("```json")[1].split("```")[0].strip()
            elif json_str.startswith("```"):
                json_str = json_str.split("```")[1].split("```")[0].strip()
                
            return json.loads(json_str)
            
        except Exception as e:
            logger.error(f"Failed to generate structured plan using Gemini: {e}. Running fallback planner.")
            return self._plan_workflow_mock(query)

    def _plan_workflow_mock(self, query: str) -> Dict[str, Any]:
        """Rule-based backup router to parsing queries offline."""
        q_lower = query.lower()
        agents = []
        entities = {}
        
        # Intent checking
        if any(w in q_lower for w in ["disease", "spot", "leaf", "rot", "sick", "bug", "pest", "yellow", "blast", "rust"]):
            agents.append("crop_disease")
        if any(w in q_lower for w in ["weather", "rain", "temperature", "temp", "monsoon", "hot", "cold"]):
            agents.append("weather")
        if any(w in q_lower for w in ["yield", "production", "ton", "hectare", "harvest", "grow", "produce"]):
            agents.append("yield")
        if any(w in q_lower for w in ["price", "market", "mandi", "cost", "sell", "rate", "worth"]):
            agents.append("market")
        if any(w in q_lower for w in ["fertilizer", "urea", "npk", "potash", "manure", "soil", "nitrogen"]):
            agents.append("fertilizer")
        if any(w in q_lower for w in ["scheme", "pm-kisan", "pmfby", "kcc", "subsidy", "benefit", "government", "loan"]):
            agents.append("government_schemes")

        # Entity parsing
        for crop in ["rice", "wheat", "maize", "tomato", "potato", "cotton", "sugarcane", "banana", "mango"]:
            if crop in q_lower:
                entities["crop"] = crop
                break
                
        # Look for location strings
        for city in ["ludhiana", "karnal", "pune", "nagpur", "nasik", "coimbatore", "anantapur", "guntur", "darjeeling", "guwahati", "patna"]:
            if city in q_lower:
                entities["location"] = city.title()
                break

        # Fallback to general advisory chat if no specific keyword matched
        if not agents:
            agents.append("weather")  # Weather is a safe default to show live info
            agents.append("market")   # Market is also generally useful

        return {
            "primary_intent": "General Inquiry" if not agents else f"Farming {agents[0].title()}",
            "agents_to_invoke": agents,
            "extracted_entities": entities
        }
