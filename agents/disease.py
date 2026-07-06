import logging
from typing import Dict, Any, List
from agents.base import BaseAgent
from tools.disease_tool import diagnose_plant_disease

logger = logging.getLogger("AgriSahayak.CropDiseaseAgent")

DISEASE_INSTRUCTION = """
You are the Crop Disease Diagnostic Agent. 
Your responsibility is to analyze images or descriptions of diseased plants, diagnose the likely disease, explain its causes, and recommend prevention methods, chemical treatment, organic alternatives, and exact pesticide suggestions.
When providing chemical solutions, always include precautions and dosage instructions.
If no plant issues are found, confirm that the crop appears healthy.
"""

class CropDiseaseAgent(BaseAgent):
    """Diagnoses crop illnesses, insects, and nutrient deficiencies and suggests remedies."""
    
    def __init__(self, model: str = None):
        super().__init__(
            name="CropDiseaseAgent",
            instruction=DISEASE_INSTRUCTION,
            tools=[diagnose_plant_disease],
            model=model
        )
        
    def diagnose(self, image_bytes: bytes, crop_name: str) -> Dict[str, Any]:
        """Exposes direct diagnosis helper."""
        return diagnose_plant_disease(image_bytes, crop_name)
