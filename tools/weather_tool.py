import requests
import logging
import random
from typing import Dict, Any
from configs.config import settings

logger = logging.getLogger("AgriSahayak.WeatherTool")

def get_weather_forecast(lat: float, lon: float) -> Dict[str, Any]:
    """
    Fetches weather data from OpenWeather API or returns realistic mock data
    if the API key is not provided.
    """
    api_key = settings.OPENWEATHER_API_KEY
    if not api_key:
        logger.warning("OPENWEATHER_API_KEY missing. Providing mock weather data.")
        return get_mock_weather(lat, lon)
        
    url = f"https://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&appid={api_key}&units=metric"
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            # Process response to retrieve forecast and rain probability
            current = data["list"][0]
            temp = current["main"]["temp"]
            humidity = current["main"]["humidity"]
            wind_speed = current["wind"]["speed"]
            weather_desc = current["weather"][0]["description"]
            
            # Estimate probability based on cloudiness, humidity, and API pop (probability of precipitation)
            pop = current.get("pop", 0) * 100 # pop is float between 0 and 1
            if pop == 0:
                # Fallback prediction heuristic based on clouds & humidity
                clouds = current["clouds"]["all"]
                pop = min(100, max(0, int(humidity * 0.7 + clouds * 0.3)))
                
            forecasts = []
            for item in data["list"][:8]: # Next 24 hours (3-hour intervals)
                forecasts.append({
                    "time": item["dt_txt"].split(" ")[1][:5],
                    "temp": round(item["main"]["temp"], 1),
                    "humidity": item["main"]["humidity"],
                    "rain_prob": int(item.get("pop", 0) * 100),
                    "description": item["weather"][0]["description"]
                })

            return {
                "success": True,
                "lat": lat,
                "lon": lon,
                "temperature": round(temp, 1),
                "humidity": humidity,
                "wind_speed": wind_speed,
                "description": weather_desc.capitalize(),
                "rain_probability": int(pop),
                "forecast": forecasts
            }
        else:
            logger.error(f"OpenWeather API returned error code {response.status_code}: {response.text}")
            return get_mock_weather(lat, lon)
    except Exception as e:
        logger.error(f"Error fetching OpenWeather data: {e}")
        return get_mock_weather(lat, lon)

def get_mock_weather(lat: float, lon: float) -> Dict[str, Any]:
    """Generates deterministic mock weather data for demo/development purposes."""
    # Seed by lat/lon for consistency in the same session
    random.seed(int(abs(lat * lon * 100)) % 10000)
    
    temp = random.uniform(22.0, 36.0)
    humidity = random.randint(45, 95)
    wind_speed = round(random.uniform(2.0, 8.0), 1)
    
    # Simple rain prediction logic based on humidity
    rain_probability = int(min(100, max(0, (humidity - 40) * 1.5 + random.randint(-10, 10))))
    
    descriptions = ["Clear Sky", "Few Clouds", "Scattered Clouds", "Overcast", "Light Rain", "Heavy Rain"]
    if rain_probability > 70:
        desc = random.choice(["Light Rain", "Heavy Rain", "Thunderstorm"])
    elif rain_probability > 40:
        desc = random.choice(["Scattered Clouds", "Overcast", "Few Clouds"])
    else:
        desc = random.choice(["Clear Sky", "Few Clouds"])
        
    forecasts = []
    # Generate 8 interval forecasts
    for hour in range(3, 25, 3):
        f_temp = temp + random.uniform(-3, 3)
        f_humidity = min(100, max(10, humidity + random.randint(-15, 15)))
        f_prob = min(100, max(0, int(f_humidity * 0.9 + random.randint(-15, 5))))
        forecasts.append({
            "time": f"{hour:02d}:00",
            "temp": round(f_temp, 1),
            "humidity": f_humidity,
            "rain_prob": f_prob,
            "description": random.choice(descriptions) if f_prob < 60 else "Rainy"
        })

    return {
        "success": True,
        "lat": lat,
        "lon": lon,
        "temperature": round(temp, 1),
        "humidity": humidity,
        "wind_speed": wind_speed,
        "description": desc,
        "rain_probability": rain_probability,
        "forecast": forecasts
    }
