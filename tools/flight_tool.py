# -*- coding: utf-8 -*-
"""
Flight Tool — Amadeus API integration (Test Environment).
Searches real flight offers between IATA city codes.
Free test environment: https://developers.amadeus.com
"""

from __future__ import annotations

import requests
from datetime import datetime, timedelta
from langchain_core.tools import tool
from utils.config import config
from utils.logger import get_logger

logger = get_logger("tools.flight")

TOKEN_URL = "https://test.api.amadeus.com/v1/security/oauth2/token"
FLIGHT_URL = "https://test.api.amadeus.com/v2/shopping/flight-offers"

# Common Indian city → IATA code mapping
CITY_TO_IATA: dict[str, str] = {
    "delhi": "DEL",
    "new delhi": "DEL",
    "mumbai": "BOM",
    "bombay": "BOM",
    "bangalore": "BLR",
    "bengaluru": "BLR",
    "chennai": "MAA",
    "kolkata": "CCU",
    "hyderabad": "HYD",
    "goa": "GOI",
    "ahmedabad": "AMD",
    "pune": "PNQ",
    "kochi": "COK",
    "kerala": "COK",
    "jaipur": "JAI",
    "manali": "KUU",
    "kullu": "KUU",
    "shimla": "SLV",
    "varanasi": "VNS",
    "amritsar": "ATQ",
    "udaipur": "UDR",
    "srinagar": "SXR",
    "nagpur": "NAG",
    "indore": "IDR",
    "bhopal": "BHO",
    "patna": "PAT",
    "ranchi": "IXR",
    "bhubaneswar": "BBI",
    "coimbatore": "CJB",
    "tiruchirappalli": "TRZ",
    "madurai": "IXM",
    "visakhapatnam": "VTZ",
    "vijayawada": "VGA",
    "aurangabad": "IXU",
    "guwahati": "GAU",
    "dibrugarh": "DIB",
    "leh": "IXL",
    "jammu": "IXJ",
    "dehradun": "DED",
    "raipur": "RPR",
    "chandigarh": "IXC",
    "lucknow": "LKO",
    "agra": "AGR",
}


def _get_iata(city: str) -> str:
    """Convert city name to IATA code. Returns the input uppercased if not found."""
    return CITY_TO_IATA.get(city.lower().strip(), city.upper()[:3])


_token_cache: dict[str, str | float] = {"token": "", "expires_at": 0.0}


def _get_access_token() -> str:
    """Fetch or return cached Amadeus OAuth2 token."""
    import time
    if _token_cache["token"] and time.time() < float(_token_cache["expires_at"]):
        return str(_token_cache["token"])

    resp = requests.post(
        TOKEN_URL,
        data={
            "grant_type": "client_credentials",
            "client_id": config.AMADEUS_CLIENT_ID,
            "client_secret": config.AMADEUS_CLIENT_SECRET,
        },
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json()
    _token_cache["token"] = data["access_token"]
    _token_cache["expires_at"] = time.time() + data["expires_in"] - 60
    logger.debug("Amadeus token refreshed.")
    return str(_token_cache["token"])


def _search_flights(origin_iata: str, dest_iata: str, date: str, adults: int) -> list[dict]:
    token = _get_access_token()
    resp = requests.get(
        FLIGHT_URL,
        headers={"Authorization": f"Bearer {token}"},
        params={
            "originLocationCode": origin_iata,
            "destinationLocationCode": dest_iata,
            "departureDate": date,
            "adults": adults,
            "currencyCode": "INR",
            "max": 8,
        },
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json().get("data", [])


def _format_flights(offers: list[dict], origin: str, destination: str, travel_date: str, passengers: int) -> str:
    if not offers:
        return f"No flights found from {origin} to {destination} on {travel_date}."

    lines = [
        f"\nFLIGHT OPTIONS - {origin.upper()} to {destination.upper()}",
        "=" * 55,
        f"Date: {travel_date}  |  Passengers: {passengers}",
        "",
        f"{'#':<3} {'Airline':<10} {'Departure':<12} {'Arrival':<12} {'Duration':<12} {'Stops':<8} {'Price (INR)'}",
        "-" * 75,
    ]

    for i, offer in enumerate(offers[:6], 1):
        try:
            itinerary = offer["itineraries"][0]
            segments = itinerary["segments"]
            first_seg = segments[0]
            last_seg = segments[-1]

            carrier = first_seg["carrierCode"]
            dep_time = first_seg["departure"]["at"][11:16]
            arr_time = last_seg["arrival"]["at"][11:16]
            duration = itinerary["duration"].replace("PT", "").replace("H", "h ").replace("M", "m").strip()
            stops = len(segments) - 1
            stops_str = "Direct" if stops == 0 else f"{stops} stop"
            price = float(offer["price"]["total"])

            lines.append(
                f"{i:<3} {carrier:<10} {dep_time:<12} {arr_time:<12} {duration:<12} {stops_str:<8} INR {price:,.0f}"
            )
        except (KeyError, IndexError):
            continue

    cheapest = min(offers[:6], key=lambda o: float(o["price"]["total"]))
    cheapest_price = float(cheapest["price"]["total"])
    lines += [
        "",
        f"Best Deal: INR {cheapest_price:,.0f} (total for {passengers} pax)",
        "Tip: Prices are from Amadeus test environment — indicative of real fares.",
    ]
    return "\n".join(lines)


@tool
def search_flights(
    origin: str,
    destination: str,
    travel_date: str = "",
    passengers: int = 1,
) -> str:
    """
    Search real flight offers using the Amadeus API (test environment).

    Args:
        origin: Departure city (e.g., 'Delhi', 'Mumbai', 'Bangalore').
        destination: Arrival city (e.g., 'Goa', 'Kochi', 'Jaipur').
        travel_date: Date as DD-MM-YYYY (default: 7 days from today).
        passengers: Number of adult passengers (default 1).

    Returns:
        Real flight options with airline, timings, duration, stops, and prices in INR.
    """
    try:
        if not config.AMADEUS_CLIENT_ID or not config.AMADEUS_CLIENT_SECRET:
            return "Amadeus API credentials not configured. Set AMADEUS_CLIENT_ID and AMADEUS_CLIENT_SECRET in .env"

        if not travel_date:
            travel_date = (datetime.now() + timedelta(days=7)).strftime("%d-%m-%Y")

        # Convert DD-MM-YYYY to YYYY-MM-DD for Amadeus API
        dt = datetime.strptime(travel_date, "%d-%m-%Y")
        amadeus_date = dt.strftime("%Y-%m-%d")

        passengers = max(1, passengers)
        origin_iata = _get_iata(origin)
        dest_iata = _get_iata(destination)

        logger.info("Searching flights: %s (%s) -> %s (%s) on %s", origin, origin_iata, destination, dest_iata, amadeus_date)
        offers = _search_flights(origin_iata, dest_iata, amadeus_date, passengers)
        return _format_flights(offers, origin, destination, travel_date, passengers)

    except requests.exceptions.HTTPError as exc:
        if exc.response.status_code == 401:
            return "Invalid Amadeus credentials. Please check AMADEUS_CLIENT_ID and AMADEUS_CLIENT_SECRET in .env"
        if exc.response.status_code == 400:
            return f"Invalid search parameters. Make sure the city names are valid Indian cities. Error: {exc.response.text[:200]}"
        logger.error("Amadeus API HTTP error: %s", exc)
        return f"Flight API error: {exc}"
    except Exception as exc:
        logger.error("Flight tool error (%s -> %s): %s", origin, destination, exc)
        return f"Unable to fetch flights from {origin} to {destination}: {exc}"
