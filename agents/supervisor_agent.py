"""
Supervisor Agent — Analyses user intent and decides which specialised agents to invoke.
Returns a structured routing decision as JSON.
"""

from __future__ import annotations

import json
import re
from typing import Any

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from prompts.supervisor_prompt import SUPERVISOR_SYSTEM_PROMPT
from utils.config import config
from utils.logger import get_logger

logger = get_logger("agents.supervisor")

VALID_AGENTS = {"planner", "hotel", "flight", "weather", "budget"}

DEFAULT_ROUTING: dict[str, Any] = {
    "agents": ["planner"],
    "reasoning": "Defaulting to travel planner for general query.",
    "primary_destination": "",
    "trip_days": None,
    "budget_inr": None,
}


class SupervisorAgent:
    """
    Analyses the user's query and returns a routing decision.

    The routing decision tells the LangGraph workflow which specialised
    agents to invoke and what key parameters were extracted.
    """

    def __init__(self) -> None:
        self.llm = ChatGoogleGenerativeAI(
            model=config.GEMINI_MODEL,
            google_api_key=config.GOOGLE_API_KEY,
            temperature=0.1,
        )
        logger.info("SupervisorAgent initialised with model: %s", config.GEMINI_MODEL)

    def route(self, user_query: str, memory_context: str = "") -> dict[str, Any]:
        """
        Analyse the query and return a routing decision dict.

        Args:
            user_query: The raw user message.
            memory_context: Serialised memory context from MemoryManager.

        Returns:
            Dict with keys: agents, reasoning, primary_destination, trip_days, budget_inr.
        """
        prompt = SUPERVISOR_SYSTEM_PROMPT.format(
            memory_context=memory_context or "No previous context.",
            user_query=user_query,
        )

        try:
            response = self.llm.invoke([
                SystemMessage(content=prompt),
                HumanMessage(content=user_query),
            ])
            raw = response.content.strip()
            routing = self._parse_json(raw)
            routing = self._validate_routing(routing)
            logger.info("Routing decision: %s | Agents: %s", routing["reasoning"], routing["agents"])
            return routing

        except Exception as exc:
            logger.error("SupervisorAgent routing error: %s", exc)
            return {**DEFAULT_ROUTING, "primary_destination": self._extract_destination(user_query)}

    def _parse_json(self, raw: str) -> dict[str, Any]:
        """Extract JSON from the LLM response, handling markdown code blocks."""
        # Strip markdown fences if present
        cleaned = re.sub(r"```(?:json)?\s*", "", raw).strip().rstrip("`").strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            # Try to extract the first JSON object
            match = re.search(r"\{.*\}", cleaned, re.DOTALL)
            if match:
                return json.loads(match.group())
            raise

    def _validate_routing(self, routing: dict[str, Any]) -> dict[str, Any]:
        """Ensure the routing dict has all required fields and valid agent names."""
        agents = [a for a in routing.get("agents", []) if a in VALID_AGENTS]
        if not agents:
            agents = ["planner"]
        return {
            "agents": agents,
            "reasoning": routing.get("reasoning", ""),
            "primary_destination": routing.get("primary_destination", ""),
            "trip_days": routing.get("trip_days"),
            "budget_inr": routing.get("budget_inr"),
        }

    def _extract_destination(self, text: str) -> str:
        """Simple keyword-based destination extraction as a fallback."""
        destinations = ["goa", "manali", "jaipur", "kerala", "shimla", "mumbai",
                        "delhi", "agra", "bangalore", "chennai", "kolkata", "hyderabad",
                        "udaipur", "varanasi", "rishikesh", "darjeeling", "ooty"]
        text_lower = text.lower()
        for dest in destinations:
            if dest in text_lower:
                return dest.capitalize()
        return ""
