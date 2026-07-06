import logging
from typing import Dict, Any, List
from agents.base import BaseAgent

logger = logging.getLogger("AgriSahayak.ResponseSynthesizer")

SYNTHESIZER_INSTRUCTION = """
You are the Response Synthesizer Agent for AgriSahayak.
Your job is to receive reports from multiple specialized agricultural agents and merge them into a single, beautifully formatted, comprehensive farmer advisory response.

Guidelines:
1. Address the farmer with respect and encouragement.
2. Structure the response clearly using Markdown headings, bold text, and bullet points.
3. If weather data is present, present a quick summary of the current conditions and rain risk.
4. If disease diagnostics is present, explain the diagnosis, causes, and action plan (pesticide/organic treatment).
5. If market details are present, list mandi prices and advice on selling times.
6. If fertilizer or yield details are present, clearly structure the application rates or harvest estimation.
7. Maintain a highly professional, compassionate, and practical tone. Avoid jargon where simple terms work.
8. Respond in English. (Translation will be handled as a separate final workflow step).
"""

class ResponseSynthesizer(BaseAgent):
    """Aggregates sub-agent JSON outputs into a unified agricultural response."""
    
    def __init__(self, model: str = None):
        super().__init__(
            name="ResponseSynthesizer",
            instruction=SYNTHESIZER_INSTRUCTION,
            tools=[],
            model=model
        )

    def synthesize_response(self, original_query: str, agent_payloads: List[Dict[str, Any]]) -> str:
        """
        Synthesizes replies from list of agent outputs.
        """
        if not self.api_key or not self.client:
            return self._synthesize_mock(original_query, agent_payloads)

        try:
            from google.genai import types
            
            prompt = (
                f"Original Farmer Question: '{original_query}'\n\n"
                f"Sub-Agent Payload Execution Logs:\n{agent_payloads}\n\n"
                "Please compile these inputs into a single, cohesive farmer response."
            )
            
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=self.instruction,
                    temperature=0.3
                )
            )
            return response.text.strip()
            
        except Exception as e:
            logger.error(f"Failed to synthesize response using Gemini: {e}")
            return self._synthesize_mock(original_query, agent_payloads)

    def _synthesize_mock(self, original_query: str, agent_payloads: List[Dict[str, Any]]) -> str:
        """Heuristic-based clean builder for offline/mock synthesizer execution."""
        response = "🌾 **AgriSahayak Farmer Advisory Service** 🌾\n\n"
        response += "Dear Farmer, here is the consolidated advice based on your request:\n\n"
        
        for p in agent_payloads:
            agent_name = p.get("agent")
            payload = p.get("response", "")
            
            if agent_name == "WeatherAgent":
                response += "### 🌤️ Weather Forecast & Rain Alert\n"
                response += f"{payload}\n\n"
            elif agent_name == "CropDiseaseAgent":
                response += "### 🔍 Crop Health & Disease Diagnosis\n"
                response += f"{payload}\n\n"
            elif agent_name == "MarketIntelligenceAgent":
                response += "### 📈 Market Rates & Mandi Intelligence\n"
                response += f"{payload}\n\n"
            elif agent_name == "FertilizerRecommendationAgent":
                response += "### 🧪 Soil Health & Fertilizer Advisory\n"
                response += f"{payload}\n\n"
            elif agent_name == "YieldPredictionAgent":
                response += "### 📊 Yield Estimation & Harvest Outlook\n"
                response += f"{payload}\n\n"
            elif agent_name == "GovernmentSchemeAgent":
                response += "### 📜 Government Benefits & Subsidies\n"
                response += f"{payload}\n\n"
            else:
                response += f"### ℹ️ Advisory Note ({agent_name})\n"
                response += f"{payload}\n\n"

        response += "---\n*For further details or support, feel free to ask another question. Happy Farming!*"
        return response
