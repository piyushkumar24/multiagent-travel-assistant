"""
Travel Planner Agent — Generates detailed day-wise itineraries for Indian destinations.
"""

from __future__ import annotations

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from prompts.planner_prompt import PLANNER_SYSTEM_PROMPT, PLANNER_HUMAN_PROMPT
from utils.config import config
from utils.logger import get_logger

logger = get_logger("agents.planner")


class PlannerAgent:
    """
    Generates day-wise travel itineraries tailored to destination, duration, and budget.
    """

    def __init__(self) -> None:
        self.llm = ChatGoogleGenerativeAI(
            model=config.GEMINI_MODEL,
            google_api_key=config.GOOGLE_API_KEY,
            temperature=config.TEMPERATURE,
        )
        logger.info("PlannerAgent initialised.")

    def plan(
        self,
        destination: str,
        days: int = 5,
        budget: int = 30000,
        memory_context: str = "",
    ) -> str:
        """
        Generate a day-wise itinerary.

        Args:
            destination: Travel destination.
            days: Number of trip days.
            budget: Total budget in INR.
            memory_context: Serialised memory context.

        Returns:
            Formatted itinerary string.
        """
        destination = destination or "India"
        days = max(1, days)
        budget = max(1000, budget)

        system_prompt = PLANNER_SYSTEM_PROMPT.format(
            memory_context=memory_context or "No previous context.",
            destination=destination,
            days=days,
            budget=f"{budget:,}",
        )
        human_message = PLANNER_HUMAN_PROMPT.format(
            days=days,
            destination=destination,
            budget=f"{budget:,}",
        )

        try:
            response = self.llm.invoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=human_message),
            ])
            result = response.content.strip()
            logger.info("Itinerary generated for %s (%d days, ₹%d)", destination, days, budget)
            return result
        except Exception as exc:
            logger.error("PlannerAgent error for %s: %s", destination, exc)
            return f"❌ Could not generate itinerary for {destination}. Error: {exc}"
