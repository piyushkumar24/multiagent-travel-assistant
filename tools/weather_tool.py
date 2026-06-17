# -*- coding: utf-8 -*-
"""
Weather Tool — OpenWeatherMap API integration.
Fetches real current weather + 5-day forecast for any destination.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import requests
from langchain_core.tools import tool
from utils.config import config
from utils.logger import get_logger

logger = get_logger("tools.weather")

BASE_URL = "https://api.openweathermap.org/data/2.5"


def _fetch_current(city: str) -> dict[str, Any]:
    resp = requests.get(
        f"{BASE_URL}/weather",
        params={"q": city, "appid": config.OPENWEATHER_API_KEY, "units": "metric"},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


def _fetch_forecast(city: str) -> dict[str, Any]:
    resp = requests.get(
        f"{BASE_URL}/forecast",
        params={"q": city, "appid": config.OPENWEATHER_API_KEY, "units": "metric", "cnt": 40},
        timeout=10,
    )
    resp.raise_for_status()
    return resp.json()


def _build_report(destination: str, days: int) -> str:
    current_data = _fetch_current(destination)
    forecast_data = _fetch_forecast(destination)

    # Current conditions
    main = current_data["main"]
    weather = current_data["weather"][0]
    wind = current_data["wind"]

    current_block = (
        f"  Temperature : {main['temp']:.1f}°C (feels like {main['feels_like']:.1f}°C)\n"
        f"  Condition   : {weather['description'].capitalize()}\n"
        f"  Humidity    : {main['humidity']}%\n"
        f"  Wind Speed  : {wind['speed']} m/s\n"
        f"  Min / Max   : {main['temp_min']:.1f}°C / {main['temp_max']:.1f}°C"
    )

    # Group forecast by day (API returns every 3 hours, 5 days = 40 items)
    day_forecasts: dict[str, list] = {}
    for item in forecast_data["list"]:
        date_str = item["dt_txt"][:10]
        day_forecasts.setdefault(date_str, []).append(item)

    forecast_lines = []
    for date_str, items in list(day_forecasts.items())[:days]:
        avg_temp = sum(i["main"]["temp"] for i in items) / len(items)
        conditions = [i["weather"][0]["description"] for i in items]
        dominant = max(set(conditions), key=conditions.count).capitalize()
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        forecast_lines.append(
            f"  {dt.strftime('%a %d %b')}: {dominant}, ~{avg_temp:.1f}°C"
        )

    report = (
        f"\nWEATHER REPORT - {destination.upper()}\n"
        f"{'=' * 50}\n\n"
        f"Current Conditions:\n{current_block}\n\n"
        f"{days}-Day Forecast:\n" + "\n".join(forecast_lines)
    )

    logger.info("Weather fetched from OpenWeatherMap for '%s'", destination)
    return report


@tool
def get_weather(destination: str, days: int = 5) -> str:
    """
    Get real weather information and forecast for any destination using OpenWeatherMap.

    Args:
        destination: City name (e.g., 'Goa', 'Manali', 'London').
        days: Forecast days (1-5, default 5).

    Returns:
        Current weather and multi-day forecast.
    """
    try:
        if not config.OPENWEATHER_API_KEY:
            return "OpenWeatherMap API key not configured. Set OPENWEATHER_API_KEY in .env"
        days = max(1, min(days, 5))
        return _build_report(destination, days)
    except requests.exceptions.HTTPError as exc:
        if exc.response.status_code == 404:
            return f"City '{destination}' not found. Please check the spelling."
        if exc.response.status_code == 401:
            return "Invalid OpenWeatherMap API key. Please check OPENWEATHER_API_KEY in .env"
        logger.error("Weather API HTTP error for '%s': %s", destination, exc)
        return f"Weather API error for {destination}: {exc}"
    except Exception as exc:
        logger.error("Weather tool error for '%s': %s", destination, exc)
        return f"Unable to fetch weather for {destination}: {exc}"
