"""
Flight Recommendation Agent — Recommends flight options using the flight search tool.
"""

from __future__ import annotations

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from prompts.flight_prompt import FLIGHT_SYSTEM_PROMPT, FLIGHT_HUMAN_PROMPT
from tools.flight_tool import search_flights
from utils.config import config
from utils.logger import get_logger

logger = get_logger("agents.flight")


class FlightAgent:
    """
    Recommends flights by calling the flight search tool and enriching the output.
    """

    def __init__(self) -> None:
        self.llm = ChatGoogleGenerativeAI(
            model=config.GEMINI_MODEL,
            google_api_key=config.GOOGLE_API_KEY,
            temperature=config.TEMPERATURE,
        )
        logger.info("FlightAgent initialised.")

    def recommend(
        self,
        destination: str,
        origin: str = "Delhi",
        travel_date: str = "",
        passengers: int = 1,
        memory_context: str = "",
    ) -> str:
        """
        Recommend flights for the given route.

        Args:
            destination: Arrival city.
            origin: Departure city (default Delhi).
            travel_date: Date of travel (DD-MM-YYYY).
            passengers: Number of passengers.
            memory_context: Serialised memory context.

        Returns:
            Flight recommendations string.
        """
        destination = destination or "Goa"
        origin = origin or "Delhi"
        passengers = max(1, passengers)

        # Step 1: Call the flight search tool directly
        tool_result = search_flights.invoke({
            "origin": origin,
            "destination": destination,
            "travel_date": travel_date,
            "passengers": passengers,
        })

        # Step 2: Enrich with LLM advice
        system_prompt = FLIGHT_SYSTEM_PROMPT.format(
            memory_context=memory_context or "No previous context.",
            origin=origin,
            destination=destination,
            travel_date=travel_date or "Flexible",
            passengers=passengers,
        )
        human_message = (
            f"{FLIGHT_HUMAN_PROMPT.format(origin=origin, destination=destination, travel_date=travel_date or 'flexible', passengers=passengers)}\n\n"
            f"Here is the flight search data:\n{tool_result}\n\n"
            "Please present these flight options clearly and add money-saving tips."
        )

        try:
            response = self.llm.invoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=human_message),
            ])
            result = response.content.strip()
            logger.info("Flight recommendations generated for %s → %s", origin, destination)
            return result
        except Exception as exc:
            logger.error("FlightAgent LLM error: %s — returning raw tool output", exc)
            return tool_result
