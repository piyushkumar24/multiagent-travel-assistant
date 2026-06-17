"""
Memory Manager — Maintains conversation history and extracted travel preferences
across multiple user turns so agents always have full context.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from utils.logger import get_logger
from utils.config import config

logger = get_logger("memory.manager")


@dataclass
class TravelPreferences:
    """Structured travel preferences extracted from conversation history."""
    destination: str = ""
    origin: str = ""
    days: int | None = None
    budget_inr: int | None = None
    travellers: int = 1
    travel_date: str = ""
    accommodation_type: str = ""
    interests: list[str] = field(default_factory=list)

    def update(self, updates: dict[str, Any]) -> None:
        """Merge new preference data, only overwriting non-empty values."""
        for key, value in updates.items():
            if hasattr(self, key) and value not in (None, "", 0, []):
                setattr(self, key, value)
                logger.debug("Preference updated: %s = %s", key, value)

    def to_context_string(self) -> str:
        """Return a human-readable summary for injection into prompts."""
        parts = []
        if self.destination:
            parts.append(f"Destination: {self.destination}")
        if self.origin:
            parts.append(f"Origin: {self.origin}")
        if self.days:
            parts.append(f"Trip Duration: {self.days} days")
        if self.budget_inr:
            parts.append(f"Budget: ₹{self.budget_inr:,}")
        if self.travellers > 1:
            parts.append(f"Travellers: {self.travellers}")
        if self.travel_date:
            parts.append(f"Travel Date: {self.travel_date}")
        if self.interests:
            parts.append(f"Interests: {', '.join(self.interests)}")
        return "\n".join(parts) if parts else "No previous preferences recorded."

    def is_empty(self) -> bool:
        return not any([self.destination, self.days, self.budget_inr])


class MemoryManager:
    """
    Manages conversation history and persistent travel preferences.

    - Stores the last N messages (configurable via MAX_MEMORY_MESSAGES).
    - Extracts and merges travel preferences from each turn.
    - Provides context strings ready for prompt injection.
    """

    def __init__(self, max_messages: int | None = None) -> None:
        self.max_messages = max_messages or config.MAX_MEMORY_MESSAGES
        self._messages: list[BaseMessage] = []
        self.preferences = TravelPreferences()

    # ------------------------------------------------------------------
    # Message management
    # ------------------------------------------------------------------

    def add_user_message(self, content: str) -> None:
        self._messages.append(HumanMessage(content=content))
        self._trim()
        logger.debug("User message added. History length: %d", len(self._messages))

    def add_ai_message(self, content: str) -> None:
        self._messages.append(AIMessage(content=content))
        self._trim()

    def _trim(self) -> None:
        if len(self._messages) > self.max_messages:
            self._messages = self._messages[-self.max_messages:]

    @property
    def messages(self) -> list[BaseMessage]:
        return list(self._messages)

    @property
    def message_count(self) -> int:
        return len(self._messages)

    # ------------------------------------------------------------------
    # Preference management
    # ------------------------------------------------------------------

    def update_preferences(self, updates: dict[str, Any]) -> None:
        self.preferences.update(updates)

    def get_memory_context(self) -> str:
        """
        Build a context string combining recent conversation and extracted preferences.
        Injected into every agent's system prompt.
        """
        prefs = self.preferences.to_context_string()
        recent = self._get_recent_conversation(turns=3)
        sections = [f"## User Preferences\n{prefs}"]
        if recent:
            sections.append(f"## Recent Conversation\n{recent}")
        return "\n\n".join(sections)

    def _get_recent_conversation(self, turns: int = 3) -> str:
        recent = self._messages[-(turns * 2):]
        lines = []
        for msg in recent:
            role = "User" if isinstance(msg, HumanMessage) else "Assistant"
            text = str(msg.content)[:300]
            lines.append(f"{role}: {text}")
        return "\n".join(lines)

    def clear(self) -> None:
        self._messages = []
        self.preferences = TravelPreferences()
        logger.info("Memory cleared.")

    def get_summary(self) -> dict[str, Any]:
        return {
            "message_count": self.message_count,
            "preferences": {
                "destination": self.preferences.destination,
                "days": self.preferences.days,
                "budget_inr": self.preferences.budget_inr,
                "travellers": self.preferences.travellers,
                "origin": self.preferences.origin,
                "travel_date": self.preferences.travel_date,
            },
        }
