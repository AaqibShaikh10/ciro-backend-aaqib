"""
Real weather data from Open-Meteo.
Saad's file. No API key required. Completely free.
Aaqib's Reasoning Agent (Agent 3) calls get_weather() directly.
"""

import httpx
from typing import Optional

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

# Weather code → human description mapping
WEATHER_CODES = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Foggy", 51: "Light drizzle", 61: "Slight rain", 63: "Moderate rain",
    65: "Heavy rain", 71: "Slight snow", 80: "Slight showers",
    81: "Moderate showers", 82: "Violent showers", 95: "Thunderstorm",
    96: "Thunderstorm with hail", 99: "Heavy thunderstorm with hail",
}


async def get_weather(lat: float, lon: float) -> dict:
    """
    Fetch current weather for a location.
    Returns structured dict with temperature, rain, description.
    Falls back to empty dict on error so agents don't crash.
    """
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,precipitation,rain,weathercode,windspeed_10m,relative_humidity_2m",
        "hourly": "precipitation_probability",
        "forecast_days": 1,
        "timezone": "Asia/Karachi",
    }
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.get(OPEN_METEO_URL, params=params)
            response.raise_for_status()
            raw = response.json()
            current = raw.get("current", {})
            code = current.get("weathercode", 0)
            rain_mm = current.get("rain", 0) or current.get("precipitation", 0)
            return {
                "temperature_c": current.get("temperature_2m"),
                "rain_mm_per_hr": rain_mm,
                "weather_code": code,
                "weather_description": WEATHER_CODES.get(code, "Unknown"),
                "wind_speed_kmh": current.get("windspeed_10m"),
                "humidity_percent": current.get("relative_humidity_2m"),
                "is_raining": rain_mm > 0,
                "flood_risk_weather": rain_mm >= 30,  # >30mm/hr = flood risk
            }
    except Exception as e:
        print(f"[WeatherService] Error fetching weather: {e}")
        return {
            "temperature_c": None,
            "rain_mm_per_hr": 0,
            "weather_description": "Unavailable",
            "is_raining": False,
            "flood_risk_weather": False,
            "error": str(e),
        }


async def get_weather_for_city(city_name: str) -> dict:
    """Helper: get weather using city name by looking up coords from cities data."""
    import json, os
    cities_path = os.path.join(os.path.dirname(__file__), "../data/pakistan_cities.json")
    with open(cities_path) as f:
        cities = json.load(f)
    city = cities.get(city_name.lower())
    if not city:
        return {"error": f"City '{city_name}' not found in Pakistan cities data"}
    return await get_weather(city["lat"], city["lon"])
