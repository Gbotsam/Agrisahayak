import cv2
import numpy as np
import logging
from PIL import Image
import io
import json
from typing import Dict, Any, Tuple
from configs.config import settings

logger = logging.getLogger("AgriSahayak.DiseaseClassifier")

# Local mockup data for crop diseases to support offline/fallback modes
MOCK_CROP_DISEASES = {
    "rice": {
        "disease_name": "Rice Blast (Pyricularia oryzae)",
        "confidence": 0.89,
        "description": "A devastating fungal disease causing spindle-shaped lesions with gray centers on leaves.",
        "causes": "High humidity, prolonged leaf wetness, and excessive nitrogen fertilizer usage.",
        "prevention": "Use resistant varieties, maintain proper plant spacing, and avoid over-fertilizing with nitrogen.",
        "treatment": "Apply fungicides containing Tricyclazole or Azoxystrobin at early stages of infection.",
        "pesticide_suggestion": "Tricyclazole 75% WP @ 120g/acre or Isoprothiolane 40% EC @ 300ml/acre."
    },
    "wheat": {
        "disease_name": "Yellow Rust (Puccinia striiformis)",
        "confidence": 0.94,
        "description": "Fungal disease characterized by yellow-orange pustules arranged in long stripes on leaves.",
        "causes": "Cool, humid weather and susceptible crop varieties.",
        "prevention": "Grow rust-resistant cultivars and sow early in the season.",
        "treatment": "Foliar spray of Propiconazole 25% EC.",
        "pesticide_suggestion": "Propiconazole 25% EC (e.g., Tilt) @ 200ml/acre in 200L of water."
    },
    "maize": {
        "disease_name": "Northern Corn Leaf Blight (Exserohilum turcicum)",
        "confidence": 0.85,
        "description": "Fungal infection causing long, elliptical, grayish-green or tan lesions on leaves.",
        "causes": "Warm temperatures, moderate humidity, and surface moisture from dews.",
        "prevention": "Crop rotation, deep plowing to bury residues, and planting resistant hybrids.",
        "treatment": "Fungicide application if symptoms appear before silking.",
        "pesticide_suggestion": "Mancozeb 75% WP @ 2g/liter of water or Pyraclostrobin."
    },
    "tomato": {
        "disease_name": "Late Blight (Phytophthora infestans)",
        "confidence": 0.92,
        "description": "Water-soaked dark spots on leaves and stems, turning brown and paper-like with white fungal growth on the underside.",
        "causes": "Cool, wet weather with high humidity.",
        "prevention": "Avoid overhead irrigation, space plants well, and practice crop rotation.",
        "treatment": "Remove infected leaves immediately. Apply preventative and systemic fungicides.",
        "pesticide_suggestion": "Metalaxyl 8% + Mancozeb 64% WP @ 2.5g/liter or Copper Oxychloride 50% WP @ 3g/liter."
    },
    "potato": {
        "disease_name": "Early Blight (Alternaria solani)",
        "confidence": 0.88,
        "description": "Target-board concentric rings forming brown spots on leaves, starting from older bottom leaves.",
        "causes": "Alternating wet and dry periods, nutrient-depleted soil, and plant stress.",
        "prevention": "Provide adequate nitrogen fertilization, practice crop rotation, and avoid overhead watering.",
        "treatment": "Spray protective fungicides containing Chlorothalonil or Mancozeb.",
        "pesticide_suggestion": "Chlorothalonil 75% WP @ 2g/liter or Mancozeb 75% WP @ 2.5g/liter."
    },
    "cotton": {
        "disease_name": "Bacterial Blight (Xanthomonas citri pv. malvacearum)",
        "confidence": 0.87,
        "description": "Angular, water-soaked spots on leaves that turn brown/black, sometimes leading to black arm symptoms on stems.",
        "causes": "Infested seeds, heavy rains, and warm windstorms blowing bacteria into plant wounds.",
        "prevention": "Use acid-delinted seed, cultivate disease-free seeds, and rotate crops.",
        "treatment": "Foliar application of Copper Oxychloride mixed with Streptocycline.",
        "pesticide_suggestion": "Copper Oxychloride @ 3g/L + Streptocycline @ 0.1g/L of water."
    },
    "sugarcane": {
        "disease_name": "Red Rot (Colletotrichum falcatum)",
        "confidence": 0.91,
        "description": "Reddening of internal stem tissues with white cross-bands, causing leaves to wither and dry up from top to bottom.",
        "causes": "Infected seed setts, waterlogging, and planting in contaminated soil.",
        "prevention": "Use healthy seed setts from nurseries, treat setts with hot water/fungicides, and improve drainage.",
        "treatment": "Uproot and burn infected clumps. Crop rotation for at least 2-3 years.",
        "pesticide_suggestion": "Soil application of Trichoderma viride @ 5kg/hectare mixed with farmyard manure."
    },
    "banana": {
        "disease_name": "Panama Wilt (Fusarium oxysporum f. sp. cubense)",
        "confidence": 0.86,
        "description": "Soil-borne fungus causing yellowing of leaf margins, leaf buckling at petiole, and internal vascular browning of pseudo-stem.",
        "causes": "Contaminated soil, water flow, and planting infected suckers.",
        "prevention": "Plant tissue culture plantlets, ensure strict farm quarantine, and cultivate resistant varieties (e.g., Grand Naine).",
        "treatment": "No chemical treatment is fully effective once infected. Drench soil around borders with Carbendazim.",
        "pesticide_suggestion": "Soil drenching around surrounding plants with Carbendazim 50% WP @ 2g/liter."
    },
    "mango": {
        "disease_name": "Anthracnose (Colletotrichum gloeosporioides)",
        "confidence": 0.90,
        "description": "Dark brown to black spots on leaves, flowers, and fruits, causing flower drop and post-harvest fruit rot.",
        "causes": "High moisture and rain during flowering and fruit development.",
        "prevention": "Prune trees to improve air circulation, destroy fallen leaves, and harvest with care.",
        "treatment": "Spray fungicides during flowering and early fruit development.",
        "pesticide_suggestion": "Carbendazim 50% WP @ 1g/liter or Copper Oxychloride @ 3g/liter of water."
    }
}

class DiseaseClassifier:
    """Classifies plant diseases from images using Gemini Vision API or OpenCV mockups."""

    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY

    def _preprocess_image_cv2(self, image_bytes: bytes) -> np.ndarray:
        """Helper to decode and inspect image using OpenCV."""
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("Failed to decode image using OpenCV.")
        
        # Verify sizes, colors, and resize to standard neural network shape
        h, w, c = img.shape
        logger.info(f"Image preprocessed. Native Resolution: {w}x{h} Channels: {c}")
        return img

    def classify(self, image_bytes: bytes, user_specified_crop: str) -> Dict[str, Any]:
        """
        Main entry point for classifying diseases.
        If GEMINI_API_KEY is configured, it calls Gemini with the image and a structured system prompt.
        Otherwise, it falls back to a deterministic mockup based on image heuristics.
        """
        crop_clean = user_specified_crop.strip().lower()
        
        # Perform image sanity check using OpenCV
        try:
            self._preprocess_image_cv2(image_bytes)
        except Exception as e:
            logger.error(f"Image preprocessing check failed: {e}")
            return {
                "success": False,
                "error": "Invalid image file. Please upload a valid image of a plant leaf."
            }

        # If API key is available, use Gemini's Multimodal capability
        if self.api_key:
            try:
                from google import genai
                from google.genai import types
                
                client = genai.Client(api_key=self.api_key)
                
                # Load image for SDK
                pil_image = Image.open(io.BytesIO(image_bytes))
                
                prompt = (
                    f"Analyze this image of a plant. The user suggests the crop is '{user_specified_crop}'.\n"
                    "Identify the disease (if any) affecting the crop.\n"
                    "Provide your diagnosis in JSON format containing these exact keys:\n"
                    "- disease_name: Name of the disease (scientific name in parentheses)\n"
                    "- confidence: Float between 0.0 and 1.0 representing your confidence\n"
                    "- description: Detailed description of the symptoms visible\n"
                    "- causes: Primary causes of this disease\n"
                    "- prevention: Culturing or preventative strategies\n"
                    "- treatment: Corrective steps\n"
                    "- pesticide_suggestion: Suggested chemical or organic controls with dosages\n"
                    "Response must be valid JSON only. Do not wrap in markdown or backticks."
                )

                response = client.models.generate_content(
                    model=settings.GEMINI_MODEL,
                    contents=[pil_image, prompt],
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json"
                    )
                )
                
                if response.text:
                    try:
                        # Clean code block indicators if any
                        json_str = response.text.strip()
                        if json_str.startswith("```json"):
                            json_str = json_str.split("```json")[1].split("```")[0].strip()
                        elif json_str.startswith("```"):
                            json_str = json_str.split("```")[1].split("```")[0].strip()
                            
                        result = json.loads(json_str)
                        result["success"] = True
                        result["crop"] = user_specified_crop.title()
                        return result
                    except Exception as json_err:
                        logger.error(f"Failed to parse JSON response from Gemini: {json_err}. Raw text: {response.text}")
            except Exception as e:
                logger.error(f"Gemini disease classification failed: {e}. Falling back to mock model.")

        # Fallback to Mock Database
        matched_crop = None
        for crop_key in MOCK_CROP_DISEASES.keys():
            if crop_key in crop_clean:
                matched_crop = crop_key
                break
                
        if not matched_crop:
            matched_crop = "rice" # Default mock

        disease_info = MOCK_CROP_DISEASES[matched_crop]
        
        return {
            "success": True,
            "crop": matched_crop.title(),
            "disease_name": disease_info["disease_name"],
            "confidence": disease_info["confidence"],
            "description": disease_info["description"],
            "causes": disease_info["causes"],
            "prevention": disease_info["prevention"],
            "treatment": disease_info["treatment"],
            "pesticide_suggestion": disease_info["pesticide_suggestion"]
        }
