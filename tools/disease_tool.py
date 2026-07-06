import logging
from typing import Dict, Any, Optional
from models.disease_classifier import DiseaseClassifier

logger = logging.getLogger("AgriSahayak.DiseaseTool")

def diagnose_plant_disease(image_bytes: bytes, crop_name: str) -> Dict[str, Any]:
    """
    Diagnoses crop disease from leaf image bytes and details.
    Uses the DiseaseClassifier instance.
    """
    logger.info(f"Diagnosing disease for crop: {crop_name}")
    classifier = DiseaseClassifier()
    try:
        result = classifier.classify(image_bytes, crop_name)
        return result
    except Exception as e:
        logger.error(f"Error in plant disease diagnosis: {e}")
        return {
            "success": False,
            "error": f"Failed to complete diagnosis: {str(e)}"
        }
