import logging
from typing import Dict, Any, List
from agents.base import BaseAgent
from tools.scheme_tool import search_schemes

logger = logging.getLogger("AgriSahayak.GovernmentSchemeAgent")

SCHEME_INSTRUCTION = """
You are the Government Scheme and Subsidy Advisor Agent.
Your role is to help farmers understand the available government benefits, subsidies, credits, and insurance schemes (e.g. PM-KISAN, PMFBY, KCC, Soil Health Card, PM-KUSUM).
You must use the search_schemes tool to fetch details matching the farmer's query.
For each relevant scheme:
- Clearly explain the Eligibility criteria.
- Summarize the key Benefits.
- Provide a bulleted list of Required Documents.
- Give a step-by-step guide to the Application Process.
Make it highly encouraging and easy to follow.
"""

class GovernmentSchemeAgent(BaseAgent):
    """Answers queries regarding agricultural credit, subsidies, crop insurance, and solar pumps."""
    
    def __init__(self, model: str = None):
        super().__init__(
            name="GovernmentSchemeAgent",
            instruction=SCHEME_INSTRUCTION,
            tools=[search_schemes],
            model=model
        )

    def search(self, query: str) -> List[Dict[str, Any]]:
        """Queries schemes matching query."""
        return search_schemes(query)
