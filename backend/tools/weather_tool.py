import os
import requests
from typing import Dict, Any


def get_weather_forecast(destination: str, start_date: str, end_date: str) -> Dict[str, Any]:
    """Fetch weather data from OpenWeatherMap for the destination."""
    api_key = os.getenv("OPENWEATHERMAP_API_KEY", "")
    
    # Geocoding API to get lat/lon
    geo_url = f"http://api.openweathermap.org/geo/1.0/direct?q={destination}&limit=1&appid={api_key}"
    
    try:
        geo_resp = requests.get(geo_url, timeout=10)
        geo_data = geo_resp.json()
        
        if not geo_data:
            return _mock_weather(destination, start_date)
        
        lat = geo_data[0]["lat"]
        lon = geo_data[0]["lon"]
        
        # 5-day forecast
        forecast_url = f"http://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&appid={api_key}&units=metric"
        forecast_resp = requests.get(forecast_url, timeout=10)
        forecast_data = forecast_resp.json()
        
        if forecast_resp.status_code != 200:
            return _mock_weather(destination, start_date)
        
        # Process forecast
        daily_forecasts = {}
        for item in forecast_data.get("list", []):
            date = item["dt_txt"].split(" ")[0]
            if date not in daily_forecasts:
                daily_forecasts[date] = {
                    "date": date,
                    "temp_min": item["main"]["temp_min"],
                    "temp_max": item["main"]["temp_max"],
                    "description": item["weather"][0]["description"],
                    "humidity": item["main"]["humidity"],
                    "wind_speed": item["wind"]["speed"],
                    "icon": item["weather"][0]["icon"],
                }
        
        return {
            "destination": destination,
            "forecasts": list(daily_forecasts.values())[:7],
            "general_climate": _get_climate_summary(list(daily_forecasts.values())),
            "packing_suggestions": _get_packing_suggestions(list(daily_forecasts.values())),
            "source": "OpenWeatherMap",
        }
    except Exception as e:
        return _mock_weather(destination, start_date)


def _get_climate_summary(forecasts: list) -> str:
    if not forecasts:
        return "Pleasant weather expected"
    avg_temp = sum(f["temp_max"] for f in forecasts) / len(forecasts)
    if avg_temp > 35:
        return "Hot and sunny - carry sunscreen and stay hydrated"
    elif avg_temp > 25:
        return "Warm and pleasant - ideal travel weather"
    elif avg_temp > 15:
        return "Mild and comfortable - light jacket recommended"
    else:
        return "Cool weather - warm clothing required"


def _get_packing_suggestions(forecasts: list) -> list:
    suggestions = ["Comfortable walking shoes", "Camera", "Travel adapter", "Basic medicines"]
    if not forecasts:
        return suggestions
    avg_temp = sum(f["temp_max"] for f in forecasts) / len(forecasts)
    if avg_temp > 30:
        suggestions.extend(["Sunscreen SPF 50+", "Sunglasses", "Light cotton clothes", "Water bottle"])
    elif avg_temp < 15:
        suggestions.extend(["Warm jacket", "Sweater", "Scarf", "Gloves"])
    
    descriptions = " ".join(f.get("description", "") for f in forecasts)
    if "rain" in descriptions or "shower" in descriptions:
        suggestions.append("Umbrella / Raincoat")
    
    return suggestions


def _mock_weather(destination: str, start_date: str) -> Dict[str, Any]:
    """Fallback mock weather data when API is unavailable."""
    return {
        "destination": destination,
        "forecasts": [
            {"date": start_date, "temp_min": 22, "temp_max": 32, "description": "Partly cloudy",
             "humidity": 70, "wind_speed": 12, "icon": "02d"},
            {"date": "Day 2", "temp_min": 24, "temp_max": 33, "description": "Sunny",
             "humidity": 65, "wind_speed": 10, "icon": "01d"},
            {"date": "Day 3", "temp_min": 23, "temp_max": 31, "description": "Scattered showers",
             "humidity": 80, "wind_speed": 15, "icon": "10d"},
        ],
        "general_climate": "Warm and tropical - carry sunscreen and light clothes",
        "packing_suggestions": ["Sunscreen SPF 50+", "Light cotton clothes", "Umbrella",
                                 "Camera", "Comfortable shoes", "Water bottle"],
        "source": "Mock Data (API key not configured)",
    }
