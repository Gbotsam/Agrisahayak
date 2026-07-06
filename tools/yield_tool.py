import logging
from typing import Dict, Any
from configs.config import settings

logger = logging.getLogger("AgriSahayak.YieldTool")

# Empirical crop factors (average yield in Metric Tons per Hectare under ideal conditions)
CROP_YIELD_FACTORS = {
    "rice": {"base_yield": 4.0, "temp_opt": 25.0, "rain_opt": 1200.0},
    "wheat": {"base_yield": 3.4, "temp_opt": 18.0, "rain_opt": 600.0},
    "maize": {"base_yield": 3.0, "temp_opt": 24.0, "rain_opt": 800.0},
    "tomato": {"base_yield": 25.0, "temp_opt": 22.0, "rain_opt": 700.0},
    "potato": {"base_yield": 20.0, "temp_opt": 19.0, "rain_opt": 650.0},
    "cotton": {"base_yield": 2.2, "temp_opt": 28.0, "rain_opt": 800.0},
    "sugarcane": {"base_yield": 70.0, "temp_opt": 30.0, "rain_opt": 1500.0},
    "banana": {"base_yield": 35.0, "temp_opt": 27.0, "rain_opt": 1800.0},
    "mango": {"base_yield": 8.0, "temp_opt": 26.0, "rain_opt": 1000.0}
}

def calculate_yield(crop: str, area: float, rainfall: float, temp: float, soil_type: str = "Loamy") -> Dict[str, Any]:
    """
    Calculates estimated crop production in Metric Tons and confidence score
    using biological response curves for temperature and water availability.
    """
    crop_clean = crop.strip().lower()
    
    # Try finding the crop match
    matched_crop = None
    for name in CROP_YIELD_FACTORS.keys():
        if name in crop_clean:
            matched_crop = name
            break
            
    if not matched_crop:
        matched_crop = "rice" # Default fallback
        
    factors = CROP_YIELD_FACTORS[matched_crop]
    base_yield = factors["base_yield"]
    opt_temp = factors["temp_opt"]
    opt_rain = factors["rain_opt"]
    
    # Temperature penalty: Gaussian decay as temp deviates from optimum
    temp_deviation = abs(temp - opt_temp)
    temp_factor = max(0.4, 1.0 - (temp_deviation ** 2) / 150.0)
    
    # Rainfall penalty: Quadratic decay as rainfall deviates from optimum
    rain_ratio = rainfall / opt_rain if opt_rain > 0 else 1.0
    if rain_ratio < 0.2:
        rain_factor = 0.2
    elif rain_ratio < 1.0:
        rain_factor = 0.5 + 0.5 * rain_ratio
    else: # Excessive rain penalty
        rain_factor = max(0.3, 1.0 - (rain_ratio - 1.0) * 0.3)
        
    # Soil type adjustments
    soil_clean = soil_type.lower()
    soil_factor = 1.0
    if "clay" in soil_clean:
        soil_factor = 0.95 if matched_crop != "rice" else 1.1 # Rice loves clayey water retaining soil
    elif "sandy" in soil_clean:
        soil_factor = 0.8 if matched_crop in ["rice", "sugarcane"] else 0.95 # Potatoes tolerate sandy soil
    elif "black" in soil_clean or "loamy" in soil_clean:
        soil_factor = 1.05
        
    # Final estimated yield per hectare
    yield_per_hectare = base_yield * temp_factor * rain_factor * soil_factor
    total_production = yield_per_hectare * area
    
    # Confidence estimation
    # High deviation in temperature or water reduces prediction confidence
    confidence = max(0.5, min(0.95, 1.0 - (temp_deviation / 40.0) - (abs(rain_ratio - 1.0) / 4.0)))

    # Historical yield scenarios for charts
    scenarios = [
        {"name": "Drought Scenario (-30% Rain)", "production": round(total_production * 0.7, 2)},
        {"name": "Ideal Scenario (Optimum Weather)", "production": round(base_yield * soil_factor * area, 2)},
        {"name": "Predicted Production", "production": round(total_production, 2)},
        {"name": "Excessive Rainfall (+30% Rain)", "production": round(total_production * 0.85, 2)}
    ]

    return {
        "crop": matched_crop.title(),
        "area": area,
        "rainfall": rainfall,
        "temperature": temp,
        "soil_type": soil_type,
        "yield_per_hectare": round(yield_per_hectare, 2),
        "total_predicted_production": round(total_production, 2),
        "confidence_score": round(confidence, 2),
        "scenarios": scenarios,
        "unit": "Metric Tons"
    }
