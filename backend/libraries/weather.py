"""
Weather client service using Open-Meteo REST API.
Does not require any third-party API keys.
"""
import os
import requests
from dotenv import load_dotenv

load_dotenv()
DEFAULT_CITY = os.getenv("DEFAULT_CITY", "Kolkata")

def get_weather(city: str = None) -> str:
    """Fetches live temperature and humidity for any city worldwide."""
    city = city or DEFAULT_CITY
    try:
        # 1. Convert City Name to Coordinates (Latitude & Longitude)
        geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1"
        geo_data = requests.get(geo_url, timeout=5).json()

        if not geo_data.get("results"):
            return f"Sorry, I couldn't find the location for {city}."

        lat = geo_data["results"][0]["latitude"]
        lon = geo_data["results"][0]["longitude"]
        city_name = geo_data["results"][0]["name"]

        # 2. Fetch live temperature and humidity
        weather_url = (
            f"https://api.open-meteo.com/v1/forecast?"
            f"latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m"
        )
        w_data = requests.get(weather_url, timeout=5).json()

        temp = w_data["current"]["temperature_2m"]
        humidity = w_data["current"]["relative_humidity_2m"]

        return f"The current temperature in {city_name} is {temp} degrees Celsius, with {humidity} percent humidity."

    except Exception:
        return "Sorry, I am having trouble connecting to the weather service right now."
