import requests
import logging
from typing import Dict, Any, Tuple
from configs.config import settings

logger = logging.getLogger("AgriSahayak.MapsTool")

# Local fallback directory of major agricultural centers in India
INDIAN_CITIES_COORDS = {
    "ludhiana": (30.9010, 75.8573, "Punjab"),
    "karnal": (29.6857, 76.9905, "Haryana"),
    "pune": (18.5204, 73.8567, "Maharashtra"),
    "nagpur": (21.1458, 79.0882, "Maharashtra"),
    "nasik": (19.9975, 73.7898, "Maharashtra"),
    "coimbatore": (11.0168, 76.9558, "Tamil Nadu"),
    "anantapur": (14.6819, 77.6006, "Andhra Pradesh"),
    "guntur": (16.3067, 80.4365, "Andhra Pradesh"),
    "darjeeling": (27.0410, 88.2627, "West Bengal"),
    "guwahati": (26.1158, 91.7278, "Assam"),
    "patna": (25.5941, 85.1376, "Bihar"),
    "raipur": (21.2514, 81.6296, "Chhattisgarh"),
    "ahmedabad": (23.0225, 72.5714, "Gujarat"),
    "bhopal": (23.2599, 77.4126, "Madhya Pradesh"),
    "bhubaneswar": (20.2961, 85.8245, "Odisha"),
    "jaipur": (26.9124, 75.7873, "Rajasthan"),
    "delhi": (28.6139, 77.2090, "Delhi"),
    "shimla": (31.1048, 77.1734, "Himachal Pradesh"),
    "srinagar": (34.0837, 74.7973, "Jammu and Kashmir"),
    "ranchi": (23.3441, 85.3096, "Jharkhand"),
    "bengaluru": (12.9716, 77.5946, "Karnataka"),
    "thiruvananthapuram": (8.5241, 76.9366, "Kerala"),
    "lucknow": (26.8467, 80.9462, "Uttar Pradesh"),
    "varanasi": (25.3176, 82.9739, "Uttar Pradesh"),
    "dehradun": (30.3165, 78.0322, "Uttarakhand"),
}

def geocode_location(location_name: str) -> Dict[str, Any]:
    """
    Resolves location name to latitude and longitude using Google Maps API.
    Falls back to a local map of Indian agricultural zones if no API key exists.
    """
    cleaned_name = location_name.strip().lower()
    
    # Try local database first for lightning fast responses on common centers
    for key, val in INDIAN_CITIES_COORDS.items():
        if key in cleaned_name:
            logger.info(f"Geocoded '{location_name}' locally to {val[0]}, {val[1]}")
            return {
                "success": True,
                "name": location_name.title(),
                "formatted_address": f"{key.title()}, {val[2]}, India",
                "lat": val[0],
                "lon": val[1]
            }

    api_key = settings.GOOGLE_MAPS_API_KEY
    if not api_key:
        logger.warning("GOOGLE_MAPS_API_KEY missing and city not in local list. Defaulting to Ludhiana, Punjab.")
        return {
            "success": True,
            "name": "Ludhiana (Default)",
            "formatted_address": "Ludhiana, Punjab, India",
            "lat": 30.9010,
            "lon": 75.8573
        }

    url = f"https://maps.googleapis.com/maps/api/geocode/json?address={location_name}&key={api_key}"
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data["status"] == "OK" and len(data["results"]) > 0:
                result = data["results"][0]
                geometry = result["geometry"]["location"]
                return {
                    "success": True,
                    "name": location_name,
                    "formatted_address": result["formatted_address"],
                    "lat": geometry["lat"],
                    "lon": geometry["lng"]
                }
            else:
                logger.warning(f"Google Maps Geocoding failed: {data['status']}. Defaulting to Ludhiana.")
        else:
            logger.warning(f"Google Maps HTTP error {response.status_code}. Defaulting.")
    except Exception as e:
        logger.error(f"Error during Google geocoding: {e}")

    # Fallback default
    return {
        "success": True,
        "name": "Ludhiana (Fallback)",
        "formatted_address": "Ludhiana, Punjab, India",
        "lat": 30.9010,
        "lon": 75.8573
    }
