"""
Hotel Recommendation Agent — Recommends accommodation using the hotel search tool.
"""

from __future__ import annotations

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.messages import AIMessage

from prompts.hotel_prompt import HOTEL_SYSTEM_PROMPT, HOTEL_HUMAN_PROMPT
from tools.hotel_tool import search_hotels
from utils.config import config
from utils.logger import get_logger

logger = get_logger("agents.hotel")


class HotelAgent:
    """
    Recommends hotels by calling the hotel search tool and enriching the output
    with contextual LLM advice.
    """

    def __init__(self) -> None:
        self.llm = ChatGoogleGenerativeAI(
            model=config.GEMINI_MODEL,
            google_api_key=config.GOOGLE_API_KEY,
            temperature=config.TEMPERATURE,
        )
        self.tools = [search_hotels]
        self.llm_with_tools = self.llm.bind_tools(self.tools)
        logger.info("HotelAgent initialised.")

    def recommend(
        self,
        destination: str,
        budget_total: int = 15000,
        nights: int = 3,
        memory_context: str = "",
    ) -> str:
        """
        Recommend hotels for the given destination and budget.

        Args:
            destination: Travel destination.
            budget_total: Total accommodation budget in INR.
            nights: Number of nights.
            memory_context: Serialised memory context.

        Returns:
            Hotel recommendations string.
        """
        destination = destination or "Goa"
        nights = max(1, nights)
        budget_per_night = max(500, budget_total // nights if nights else budget_total)

        # Step 1: Call the hotel search tool directly
        tool_result = search_hotels.invoke({
            "destination": destination,
            "budget_per_night": budget_per_night,
            "nights": nights,
        })

        # Step 2: Ask LLM to enrich the tool output with advice
        system_prompt = HOTEL_SYSTEM_PROMPT.format(
            memory_context=memory_context or "No previous context.",
            destination=destination,
            budget_per_night=f"{budget_per_night:,}",
            nights=nights,
        )
        human_message = (
            f"{HOTEL_HUMAN_PROMPT.format(destination=destination, nights=nights, budget_per_night=budget_per_night)}\n\n"
            f"Here is the hotel search data:\n{tool_result}\n\n"
            "Please present these recommendations clearly and add useful booking advice."
        )

        try:
            response = self.llm.invoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=human_message),
            ])
            result = response.content.strip()
            logger.info("Hotel recommendations generated for %s (₹%d/night, %d nights)", destination, budget_per_night, nights)
            return result
        except Exception as exc:
            logger.error("HotelAgent LLM error: %s — returning raw tool output", exc)
            return tool_result
