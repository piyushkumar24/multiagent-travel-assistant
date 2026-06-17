# -*- coding: utf-8 -*-
"""
Hotel Tool — RapidAPI Hotels.com API integration.
Searches real hotels by destination with budget filtering.
API: https://rapidapi.com/apidojo/api/hotels4 (Hotels by API-dojo)
"""

from __future__ import annotations

import requests
from langchain_core.tools import tool
from utils.config import config
from utils.logger import get_logger

logger = get_logger("tools.hotel")

RAPIDAPI_HOST = "hotels4.p.rapidapi.com"
BASE_URL = "https://hotels4.p.rapidapi.com"

HEADERS = {
    "X-RapidAPI-Key": None,   # set at call time from config
    "X-RapidAPI-Host": RAPIDAPI_HOST,
}


def _get_headers() -> dict[str, str]:
    return {
        "X-RapidAPI-Key": config.RAPIDAPI_KEY,
        "X-RapidAPI-Host": RAPIDAPI_HOST,
    }


def _search_destination_id(city: str) -> str | None:
    """Resolve a city name to a Hotels.com destination ID."""
    resp = requests.get(
        f"{BASE_URL}/locations/v3/search",
        headers=_get_headers(),
        params={"q": city, "locale": "en_IN", "langid": "1033", "siteid": "300000001"},
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json()
    suggestions = data.get("sr", [])
    for item in suggestions:
        if item.get("type") == "CITY":
            return item.get("gaiaId") or item.get("regionId")
    return None


def _search_hotels(dest_id: str, check_in: str, check_out: str, adults: int) -> list[dict]:
    """Fetch hotel list for a destination."""
    resp = requests.post(
        f"{BASE_URL}/properties/v2/list",
        headers=_get_headers(),
        json={
            "currency": "INR",
            "eapid": 1,
            "locale": "en_IN",
            "siteId": 300000001,
            "destination": {"regionId": dest_id},
            "checkInDate": {"day": int(check_in.split("-")[0]), "month": int(check_in.split("-")[1]), "year": int(check_in.split("-")[2])},
            "checkOutDate": {"day": int(check_out.split("-")[0]), "month": int(check_out.split("-")[1]), "year": int(check_out.split("-")[2])},
            "rooms": [{"adults": adults}],
            "resultsStartingIndex": 0,
            "resultsSize": 10,
            "sort": "PRICE_LOW_TO_HIGH",
        },
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()
    return data.get("data", {}).get("propertySearch", {}).get("properties", [])


def _format_hotels(properties: list[dict], destination: str, nights: int, budget_per_night: float) -> str:
    if not properties:
        return f"No hotels found in {destination} for the given dates."

    lines = [f"\nHOTEL RECOMMENDATIONS - {destination.upper()}", "=" * 55]

    shown = 0
    for prop in properties:
        try:
            name = prop.get("name", "Unknown Hotel")
            price_info = prop.get("price", {})
            lead = price_info.get("lead", {})
            price_per_night = lead.get("amount", 0)

            if budget_per_night and price_per_night > budget_per_night:
                continue

            score = prop.get("reviews", {}).get("score", 0)
            review_count = prop.get("reviews", {}).get("total", 0)
            neighbourhood = prop.get("neighbourhood", {}).get("name", "City Centre")
            total = price_per_night * nights

            lines.append(
                f"\n{shown + 1}. {name}\n"
                f"   Location  : {neighbourhood}\n"
                f"   Price     : INR {price_per_night:,.0f}/night  |  INR {total:,.0f} for {nights} nights\n"
                f"   Rating    : {score}/10 ({review_count} reviews)"
            )
            shown += 1
            if shown >= 6:
                break
        except Exception:
            continue

    if shown == 0:
        return f"No hotels found in {destination} within the budget of INR {budget_per_night:,.0f}/night."

    lines.append("\nTip: Book directly on Hotels.com or use coupon codes for extra discounts!")
    return "\n".join(lines)


@tool
def search_hotels(
    destination: str,
    check_in: str = "",
    check_out: str = "",
    budget_per_night: float = 5000,
    nights: int = 3,
    adults: int = 1,
) -> str:
    """
    Search real hotels using the Hotels.com API via RapidAPI.

    Args:
        destination: City name (e.g., 'Goa', 'Manali', 'Jaipur').
        check_in: Check-in date as DD-MM-YYYY (default: 7 days from today).
        check_out: Check-out date as DD-MM-YYYY (default: check_in + nights).
        budget_per_night: Max price per night in INR (default 5000).
        nights: Number of nights (default 3).
        adults: Number of adult guests (default 1).

    Returns:
        Real hotel recommendations with live prices and ratings.
    """
    from datetime import datetime, timedelta

    try:
        if not config.RAPIDAPI_KEY:
            return "RapidAPI key not configured. Set RAPIDAPI_KEY in .env"

        today = datetime.now()
        if not check_in:
            check_in = (today + timedelta(days=7)).strftime("%d-%m-%Y")
        if not check_out:
            ci = datetime.strptime(check_in, "%d-%m-%Y")
            check_out = (ci + timedelta(days=nights)).strftime("%d-%m-%Y")

        # Convert DD-MM-YYYY to DD-MM-YYYY parts for API
        ci_parts = check_in.split("-")
        co_parts = check_out.split("-")
        ci_api = f"{ci_parts[0]}-{ci_parts[1]}-{ci_parts[2]}"
        co_api = f"{co_parts[0]}-{co_parts[1]}-{co_parts[2]}"

        dest_id = _search_destination_id(destination)
        if not dest_id:
            return f"Could not find destination '{destination}'. Please try a nearby major city."

        properties = _search_hotels(dest_id, ci_api, co_api, adults)
        logger.info("Hotels.com returned %d properties for '%s'", len(properties), destination)
        return _format_hotels(properties, destination, nights, budget_per_night)

    except requests.exceptions.HTTPError as exc:
        if exc.response.status_code == 401:
            return "Invalid RapidAPI key. Please check RAPIDAPI_KEY in .env"
        if exc.response.status_code == 429:
            return "RapidAPI rate limit reached. Please wait a moment and try again."
        logger.error("Hotel API HTTP error for '%s': %s", destination, exc)
        return f"Hotel API error for {destination}: {exc}"
    except Exception as exc:
        logger.error("Hotel tool error for '%s': %s", destination, exc)
        return f"Unable to fetch hotels for {destination}: {exc}"
