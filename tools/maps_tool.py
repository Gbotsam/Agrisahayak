import logging
from typing import Dict, Any, Optional
import requests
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


def get_leaflet_config(
    lat: Optional[float] = None,
    lon: Optional[float] = None,
    label: Optional[str] = None,
) -> Dict[str, Any]:
    """Return OpenStreetMap + Leaflet tile configuration for frontend map clients."""
    config: Dict[str, Any] = {
        "provider": settings.MAP_PROVIDER,
        "tile_url": settings.MAP_TILE_URL,
        "attribution": settings.MAP_ATTRIBUTION,
        "max_zoom": settings.MAP_MAX_ZOOM,
    }
    if lat is not None and lon is not None:
        config["center"] = {"lat": lat, "lon": lon}
        if label:
            config["marker_label"] = label
    return config


def geocode_location(location_name: str) -> Dict[str, Any]:
    """
    Resolves location name to latitude and longitude using the local agricultural
    hub index first, then OpenStreetMap Nominatim (no Google Maps API key required).
    """
    cleaned_name = location_name.strip().lower()

    # Fast local match for common Indian agricultural centers
    for key, val in INDIAN_CITIES_COORDS.items():
        if key in cleaned_name:
            logger.info(f"Geocoded '{location_name}' locally to {val[0]}, {val[1]}")
            return {
                "success": True,
                "name": location_name.title(),
                "formatted_address": f"{key.title()}, {val[2]}, India",
                "lat": val[0],
                "lon": val[1],
                "leaflet": get_leaflet_config(val[0], val[1], location_name.title()),
            }

    # OpenStreetMap Nominatim lookup when MAP_PROVIDER == "openstreetmap"
    if settings.MAP_PROVIDER.lower() == "openstreetmap":
        try:
            response = requests.get(
                settings.NOMINATIM_URL,
                params={"q": location_name, "format": "json", "limit": 1},
                headers={"User-Agent": settings.NOMINATIM_USER_AGENT},
                timeout=8,
            )
            if response.status_code == 200:
                results = response.json()
                if isinstance(results, list) and len(results) > 0:
                    hit = results[0]
                    lat = float(hit["lat"])
                    lon = float(hit["lon"])
                    display_name = hit.get("display_name", location_name.title())
                    return {
                        "success": True,
                        "name": location_name.title(),
                        "formatted_address": display_name,
                        "lat": lat,
                        "lon": lon,
                        "leaflet": get_leaflet_config(lat, lon, display_name),
                    }
                logger.warning(f"Nominatim returned no results for '{location_name}'.")
            else:
                logger.warning(f"Nominatim HTTP {response.status_code}. Using fallback.")
        except Exception as e:
            logger.error(f"Error during OpenStreetMap Nominatim geocoding: {e}")

    # Fallback default
    return {
        "success": True,
        "name": "Ludhiana (Fallback)",
        "formatted_address": "Ludhiana, Punjab, India",
        "lat": 30.9010,
        "lon": 75.8573,
        "leaflet": get_leaflet_config(30.9010, 75.8573, "Ludhiana, Punjab, India"),
    }
