import logging
from typing import Dict, Any
from agents.base import BaseAgent
from tools.weather_tool import get_weather_forecast
from tools.maps_tool import geocode_location

logger = logging.getLogger("AgriSahayak.WeatherAgent")

WEATHER_INSTRUCTION = """
You are the Weather and Climate Advisory Agent.
Your role is to check current weather conditions, temperature, humidity, wind, and forecast for a given location.
You must use the geocode_location tool to find coordinates (lat, lon) for a location, and then use get_weather_forecast to fetch weather data.
Always provide a plain-text farmer-friendly summary, explaining whether it will rain today, the rainfall probability, and if any storms are expected.
Provide warnings if conditions are extreme (e.g. temperatures above 40°C or rain probability above 70% which impacts irrigation).
"""

class WeatherAgent(BaseAgent):
    """Retrieves local weather details and alerts farmers to precipitation and extreme events."""
    
    def __init__(self, model: str = None):
        super().__init__(
            name="WeatherAgent",
            instruction=WEATHER_INSTRUCTION,
            tools=[geocode_location, get_weather_forecast],
            model=model
        )

    def fetch_weather_report(self, location_name: str) -> Dict[str, Any]:
        """Runs the coordinate resolution and weather lookup sequentially."""
        geo = geocode_location(location_name)
        if geo["success"]:
            weather = get_weather_forecast(geo["lat"], geo["lon"])
            weather["formatted_address"] = geo["formatted_address"]
            weather["location_name"] = geo["name"]
            return weather
        return {
            "success": False,
            "error": f"Could not geocode location '{location_name}'."
        }
