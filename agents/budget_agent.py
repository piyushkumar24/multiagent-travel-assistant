"""
Budget Management Agent — Calculates trip cost breakdowns and suggests optimisations.
"""

from __future__ import annotations

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from prompts.budget_prompt import BUDGET_SYSTEM_PROMPT, BUDGET_HUMAN_PROMPT
from utils.config import config
from utils.logger import get_logger

logger = get_logger("agents.budget")


class BudgetAgent:
    """
    Calculates detailed trip budgets and suggests cost optimisation strategies.
    """

    def __init__(self) -> None:
        self.llm = ChatGoogleGenerativeAI(
            model=config.GEMINI_MODEL,
            google_api_key=config.GOOGLE_API_KEY,
            temperature=0.3,
        )
        logger.info("BudgetAgent initialised.")

    def calculate(
        self,
        destination: str,
        days: int = 5,
        total_budget: int = 40000,
        travellers: int = 1,
        memory_context: str = "",
    ) -> str:
        """
        Generate a detailed budget breakdown for the trip.

        Args:
            destination: Travel destination.
            days: Trip duration in days.
            total_budget: Total available budget in INR.
            travellers: Number of travellers.
            memory_context: Serialised memory context.

        Returns:
            Budget breakdown and optimisation tips string.
        """
        destination = destination or "Goa"
        days = max(1, days)
        total_budget = max(1000, total_budget)
        travellers = max(1, travellers)

        system_prompt = BUDGET_SYSTEM_PROMPT.format(
            memory_context=memory_context or "No previous context.",
            destination=destination,
            days=days,
            total_budget=f"{total_budget:,}",
            travellers=travellers,
        )
        human_message = BUDGET_HUMAN_PROMPT.format(
            days=days,
            destination=destination,
            travellers=travellers,
            total_budget=f"{total_budget:,}",
        )

        try:
            response = self.llm.invoke([
                SystemMessage(content=system_prompt),
                HumanMessage(content=human_message),
            ])
            result = response.content.strip()
            logger.info(
                "Budget calculated for %s (%d days, %d pax, ₹%d)",
                destination, days, travellers, total_budget,
            )
            return result
        except Exception as exc:
            logger.error("BudgetAgent error: %s", exc)
            return f"❌ Could not calculate budget for {destination}. Error: {exc}"
