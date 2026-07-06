import logging
from typing import Dict, Any, Optional
from agents.base import BaseAgent
from tools.market_tool import get_market_prices_data

logger = logging.getLogger("AgriSahayak.MarketIntelligenceAgent")

MARKET_INSTRUCTION = """
You are the Market Intelligence Agent.
Your role is to help farmers discover market rates (mandi prices) for their produce, analyze price trends, assess demand, and give strategic advice on when and where to sell.
You must use the get_market_prices_data tool to fetch prices and forecasting data.
Interpret the tool output:
- Explain what the current min, max, and modal prices are in local mandis.
- Outline the predicted price direction for the next month.
- Advise whether the farmer should sell now or hold, citing demand levels and price dynamics.
- Present prices clearly in INR per Quintal (or standard local unit).
"""

class MarketIntelligenceAgent(BaseAgent):
    """Provides pricing metrics, price predictions, and commercial advice on when to sell produce."""
    
    def __init__(self, model: str = None):
        super().__init__(
            name="MarketIntelligenceAgent",
            instruction=MARKET_INSTRUCTION,
            tools=[get_market_prices_data],
            model=model
        )

    def fetch_market_prices(self, commodity: str, state: Optional[str] = None) -> Dict[str, Any]:
        """Direct pricing lookup helper."""
        return get_market_prices_data(commodity, state)
