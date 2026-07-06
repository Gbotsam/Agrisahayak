import logging
from typing import Dict, Any, List
from configs.config import settings

logger = logging.getLogger("AgriSahayak.FertilizerTool")

# Target N-P-K values (mg/kg or ratio guidelines) for various crops
CROP_NPK_TARGETS = {
    "rice": {"N": 80, "P": 40, "K": 40, "dosage": "120 kg/acre Urea, 50 kg/acre SSP, 30 kg/acre MOP"},
    "wheat": {"N": 120, "P": 60, "K": 40, "dosage": "100 kg/acre DAP, 80 kg/acre Urea, 30 kg/acre MOP"},
    "maize": {"N": 120, "P": 60, "K": 50, "dosage": "120 kg/acre Urea, 75 kg/acre Single Super Phosphate, 40 kg/acre MOP"},
    "tomato": {"N": 100, "P": 100, "K": 100, "dosage": "150 kg/acre NPK 19-19-19 compound"},
    "potato": {"N": 120, "P": 120, "K": 120, "dosage": "200 kg/acre NPK 12-32-16, 50 kg/acre MOP"},
    "cotton": {"N": 100, "P": 50, "K": 50, "dosage": "100 kg/acre Urea, 60 kg/acre Superphosphate, 40 kg/acre MOP"},
    "sugarcane": {"N": 150, "P": 80, "K": 80, "dosage": "250 kg/acre Urea, 100 kg/acre DAP, 80 kg/acre MOP"},
    "banana": {"N": 200, "P": 100, "K": 300, "dosage": "300g Urea, 250g Single Super Phosphate, 400g MOP per plant"},
    "mango": {"N": 100, "P": 50, "K": 100, "dosage": "1kg Urea, 1.5kg Single Super Phosphate, 1kg MOP per tree (bearing tree)"}
}

def recommend_fertilizer(
    crop: str, 
    soil_type: str, 
    n: float, 
    p: float, 
    k: float, 
    moisture: float, 
    weather_rain_prob: int = 0
) -> Dict[str, Any]:
    """
    Computes soil nutrient deficits, recommends organic and chemical fertilizers,
    prescribes dosage details, and advises on application timing based on soil moisture and weather.
    """
    crop_clean = crop.strip().lower()
    
    # Match crop
    matched_crop = None
    for name in CROP_NPK_TARGETS.keys():
        if name in crop_clean:
            matched_crop = name
            break
            
    if not matched_crop:
        matched_crop = "rice" # Default fallback
        
    targets = CROP_NPK_TARGETS[matched_crop]
    target_n = targets["N"]
    target_p = targets["P"]
    target_k = targets["K"]
    
    # Calculate deficits
    deficit_n = max(0.0, target_n - n)
    deficit_p = max(0.0, target_p - p)
    deficit_k = max(0.0, target_k - k)
    
    # Determine fertilizer recommendations
    chemical_recommendations = []
    organic_alternatives = []
    
    if deficit_n > 20:
        chemical_recommendations.append("Urea (46% N) to quickly restore nitrogen levels.")
        organic_alternatives.append("Well-rotted farmyard manure (FYM) or Compost (10-15 tons/acre).")
        organic_alternatives.append("Vermicompost (2-3 tons/acre) or grow green manures like Dhaincha/Sunnhemp.")
    if deficit_p > 15:
        chemical_recommendations.append("Single Super Phosphate (SSP, 16% P2O5) or Diammonium Phosphate (DAP, 46% P, 18% N).")
        organic_alternatives.append("Bone meal (contains high phosphorus) or Rock Phosphate.")
    if deficit_k > 15:
        chemical_recommendations.append("Muriate of Potash (MOP, 60% K2O).")
        organic_alternatives.append("Wood ash (spread lightly) or Potassium-rich organic kelp meal.")

    # If deficits are minimal
    if not chemical_recommendations:
        chemical_recommendations.append("Apply standard maintenance dosage of balanced NPK 19-19-19 fertilizer.")
        organic_alternatives.append("Maintain organic carbon content with bi-annual farmyard manure application.")

    # Soil moisture advice
    moisture_advice = ""
    if moisture < 30:
        moisture_advice = "Soil moisture is critically low. Irrigate the field lightly prior to fertilizer application to ensure root absorption."
    elif moisture > 80:
        moisture_advice = "Soil moisture is very high. Avoid application to prevent leaching and run-off of nutrients."
    else:
        moisture_advice = "Soil moisture is optimal for nutrient uptake."

    # Weather safety rule (leaching warning)
    timing_advice = "Apply fertilizer in the morning or late afternoon when temperatures are cooler to minimize ammonia volatilization."
    warning_flag = False
    
    if weather_rain_prob > 60:
        timing_advice = "CRITICAL WARNING: High probability of rain forecasted. DELAY fertilizer application to prevent rain wash-off and environmental leaching."
        warning_flag = True
    elif weather_rain_prob > 30:
        timing_advice = "CAUTION: Moderate rain risk. If applying, focus on top-dressing instead of broad broadcasting, or wait for clearer weather."

    return {
        "crop": matched_crop.title(),
        "soil_type": soil_type,
        "n_deficit": round(deficit_n, 2),
        "p_deficit": round(deficit_p, 2),
        "k_deficit": round(deficit_k, 2),
        "recommended_fertilizers": chemical_recommendations,
        "organic_alternatives": organic_alternatives,
        "standard_dosage": targets["dosage"],
        "moisture_status": f"{moisture}% ( {moisture_advice} )",
        "application_timing": timing_advice,
        "rain_warning_active": warning_flag
    }
