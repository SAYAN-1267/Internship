import os
from typing import Any

import requests
from dotenv import load_dotenv

API_URL = "https://api.openweathermap.org/data/2.5/weather"
TIMEOUT_SECONDS = 10

load_dotenv()


class WeatherError(Exception):
    """A user-facing error while requesting or reading weather data."""


def fetch_weather(city: str) -> dict[str, Any]:
    """Fetch current weather for a city and return normalized metric values."""
    city = city.strip()
    if not city:
        raise WeatherError("Enter a city name to search.")

    api_key = os.getenv("OPENWEATHER_API_KEY", "").strip()
    if not api_key or api_key == "your_openweather_api_key_here":
        raise WeatherError("API key is missing. Add OPENWEATHER_API_KEY to the .env file.")

    try:
        response = requests.get(
            API_URL,
            params={"q": city, "appid": api_key, "units": "metric"},
            timeout=TIMEOUT_SECONDS,
        )
    except requests.exceptions.Timeout as exc:
        raise WeatherError("The weather request timed out. Please try again.") from exc
    except requests.exceptions.ConnectionError as exc:
        raise WeatherError("Could not connect to the weather service. Check your internet connection.") from exc
    except requests.exceptions.RequestException as exc:
        raise WeatherError("Could not complete the weather request. Please try again.") from exc

    if response.status_code == 401:
        raise WeatherError("The OpenWeather API key is invalid or not active.")
    if response.status_code == 404:
        raise WeatherError(f"City '{city}' was not found. Check the spelling and try again.")
    if response.status_code == 429:
        raise WeatherError("The weather service rate limit was reached. Try again later.")
    if not response.ok:
        raise WeatherError(f"Weather service returned an error (HTTP {response.status_code}).")

    try:
        payload = response.json()
        weather = payload["weather"][0]
        main = payload["main"]
        wind = payload["wind"]
        sys_info = payload["sys"]
        clouds = payload["clouds"]
        coord_info = payload.get("visibility")
        city_name = payload["name"]
        country = sys_info.get("country", "")
        return {
            "city": city_name,
            "country": country,
            "temperature": main["temp"],
            "description": weather["description"].capitalize(),
            "condition": weather["main"],
            "icon_code": weather.get("icon", ""),
            "feels_like": main["feels_like"],
            "minimum": main["temp_min"],
            "maximum": main["temp_max"],
            "humidity": main["humidity"],
            "wind_speed": wind["speed"],
            "pressure": main["pressure"],
            "clouds": clouds["all"],
            "visibility": coord_info / 1000 if coord_info is not None else None,
            "sunrise": sys_info["sunrise"],
            "sunset": sys_info["sunset"],
            "timezone": payload.get("timezone", 0),
        }
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise WeatherError("The weather service returned an unexpected response.") from exc
