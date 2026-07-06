import logging
from typing import Dict, Any
from agents.base import BaseAgent
from tools.fertilizer_tool import recommend_fertilizer

logger = logging.getLogger("AgriSahayak.FertilizerRecommendationAgent")

FERTILIZER_INSTRUCTION = """
You are the Fertilizer Recommendation Agent.
Your role is to guide farmers on soil health and fertilizer applications. You analyze crop needs, soil types, NPK readings, moisture content, and local rain risks.
You must use the recommend_fertilizer tool to calculate deficits and retrieve standard chemical and organic treatments.
Explain the recommendations:
- The exact deficits in Nitrogen, Phosphorus, and Potassium.
- Standard chemical fertilizer dosage (like Urea, DAP, MOP, SSP).
- Healthy organic alternatives (compost, green manure, bone meal).
- Critical weather cautions: highlight if they must delay fertilization because rain is forecasted.
"""

class FertilizerRecommendationAgent(BaseAgent):
    """Provides recommendations on soil nutrients, chemical inputs, organic manures, and weather warnings."""
    
    def __init__(self, model: str = None):
        super().__init__(
            name="FertilizerRecommendationAgent",
            instruction=FERTILIZER_INSTRUCTION,
            tools=[recommend_fertilizer],
            model=model
        )

    def recommend(
        self, 
        crop: str, 
        soil_type: str, 
        n: float, 
        p: float, 
        k: float, 
        moisture: float, 
        weather_rain_prob: int = 0
    ) -> Dict[str, Any]:
        """Provides direct recommendations using the fertilizer calculation tool."""
        return recommend_fertilizer(crop, soil_type, n, p, k, moisture, weather_rain_prob)
