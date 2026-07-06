import logging
from typing import Dict, Any
from agents.base import BaseAgent
from tools.yield_tool import calculate_yield

logger = logging.getLogger("AgriSahayak.YieldPredictionAgent")

YIELD_INSTRUCTION = """
You are the Yield Prediction and Harvest Estimation Agent.
Your role is to estimate crop output in Metric Tons based on crop type, cultivation area (hectares), average temperature, average rainfall, and soil type.
You must use the calculate_yield tool to run the scientific calculation.
Analyze the output and summarize:
- The predicted yield and production range.
- The limiting factors (e.g. if the temperature is too high, or if there is water stress).
- Recommendations to optimize yield (e.g. mulching for temperature control, micro-irrigation for dry conditions).
"""

class YieldPredictionAgent(BaseAgent):
    """Predicts crop yields and provides agronomic suggestions to improve production efficiency."""
    
    def __init__(self, model: str = None):
        super().__init__(
            name="YieldPredictionAgent",
            instruction=YIELD_INSTRUCTION,
            tools=[calculate_yield],
            model=model
        )

    def estimate(self, crop: str, area: float, rainfall: float, temp: float, soil_type: str = "Loamy") -> Dict[str, Any]:
        """Calculates yield directly using the yield calculation tool."""
        return calculate_yield(crop, area, rainfall, temp, soil_type)
