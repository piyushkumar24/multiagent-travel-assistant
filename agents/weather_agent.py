"""
Weather Agent — Provides weather forecasts and travel advice using the weather tool.
"""

from __future__ import annotations

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from prompts.weather_prompt import WEATHER_SYSTEM_PROMPT, WEATHER_HUMAN_PROMPT
from tools.weather_tool import get_weather
from utils.config import config
from utils.logger import get_logger

logger = get_logger("agents.weather")


class WeatherAgent:
    """
    Retrieves weather data and generates actionable travel weather advice.
    """

    def __init__(self) -> None:
        self.llm = ChatGoogleGenerativeAI(
            model=config.GEMINI_MODEL,
            google_api_key=config.GOOGLE_API_KEY,
            temperature=0.4,
        )
        logger.info("WeatherAgent initialised.")

    def get_forecast(
        self,
        destination: str,
        days: int = 7,
        memory_context: str = "",
    ) -> str:
        """
        Get weather forecast and travel advice for a destination.

        Args:
            destination: Travel destination.
            days: Number of forecast days (max 7).
            memory_context: Serialised memory context.

        Returns:
            Weather briefing string.
        """
        destination = destination or "Goa"
        days = max(1, min(days, 7))

        # Step 1: Call weather tool
        tool_result = get_weather.invoke({
            "destination": destination,
            "days": days,
        })

        # Step 2: Enrich with LLM
        system_prompt = WEATHER_SYSTEM_PROMPT.format(
            memory_context=memory_context or "No previous context.",
            destination=destination,
            days=days,
        )
        human_message = (
            f"{WEATHER_HUMAN_PROMPT.format(destination=destination, days=days)}\n\n"
            f"Weather data:\n{tool_result}\n\n"
            "Please provide a comprehensive weather briefing with packing recommendations and activity suggestions."
        )

        try:
            response = self.llm.invoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=human_message),
            ])
            result = response.content.strip()
            logger.info("Weather briefing generated for %s (%d days)", destination, days)
            return result
        except Exception as exc:
            logger.error("WeatherAgent LLM error: %s — returning raw tool output", exc)
            return tool_result
