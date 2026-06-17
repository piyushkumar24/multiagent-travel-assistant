"""
LangGraph Workflow — Orchestrates the Multi-Agent Travel Assistance System.

Flow:
  START → supervisor_node → conditional_router → [specialised agent nodes] → aggregator_node → END
"""

from __future__ import annotations

import re
from typing import Any, TypedDict, Annotated
import operator

from langgraph.graph import StateGraph, START, END

from agents.supervisor_agent import SupervisorAgent
from agents.planner_agent import PlannerAgent
from agents.hotel_agent import HotelAgent
from agents.flight_agent import FlightAgent
from agents.weather_agent import WeatherAgent
from agents.budget_agent import BudgetAgent
from memory.memory_manager import MemoryManager
from utils.logger import get_logger

logger = get_logger("graph.workflow")


# ---------------------------------------------------------------------------
# State definition
# ---------------------------------------------------------------------------

class TravelState(TypedDict):
    """Shared state passed between all graph nodes."""
    # Input
    user_query: str
    memory_context: str

    # Supervisor outputs
    agents_to_run: list[str]
    routing_reasoning: str
    destination: str
    trip_days: int | None
    budget_inr: int | None

    # Agent results (use operator.add to accumulate across parallel branches)
    agent_results: Annotated[dict[str, str], lambda a, b: {**a, **b}]

    # Final output
    final_response: str
    error: str


# ---------------------------------------------------------------------------
# Node functions
# ---------------------------------------------------------------------------

def supervisor_node(state: TravelState) -> dict[str, Any]:
    """Run the supervisor to get routing decisions."""
    logger.info("Supervisor node running for query: %s", state["user_query"][:80])
    supervisor = SupervisorAgent()
    routing = supervisor.route(state["user_query"], state.get("memory_context", ""))

    return {
        "agents_to_run": routing["agents"],
        "routing_reasoning": routing.get("reasoning", ""),
        "destination": routing.get("primary_destination", "") or state.get("destination", ""),
        "trip_days": routing.get("trip_days") or state.get("trip_days"),
        "budget_inr": routing.get("budget_inr") or state.get("budget_inr"),
        "agent_results": {},
        "error": "",
    }


def planner_node(state: TravelState) -> dict[str, Any]:
    """Run the Travel Planner Agent."""
    logger.info("Planner node running for: %s", state.get("destination"))
    agent = PlannerAgent()
    result = agent.plan(
        destination=state.get("destination", ""),
        days=state.get("trip_days") or 5,
        budget=state.get("budget_inr") or 30000,
        memory_context=state.get("memory_context", ""),
    )
    return {"agent_results": {"planner": result}}


def hotel_node(state: TravelState) -> dict[str, Any]:
    """Run the Hotel Recommendation Agent."""
    logger.info("Hotel node running for: %s", state.get("destination"))
    agent = HotelAgent()
    budget = state.get("budget_inr") or 15000
    nights = state.get("trip_days") or 3
    result = agent.recommend(
        destination=state.get("destination", ""),
        budget_total=int(budget * 0.35),  # ~35% of total budget for accommodation
        nights=nights,
        memory_context=state.get("memory_context", ""),
    )
    return {"agent_results": {"hotel": result}}


def flight_node(state: TravelState) -> dict[str, Any]:
    """Run the Flight Recommendation Agent."""
    logger.info("Flight node running for: %s", state.get("destination"))
    agent = FlightAgent()
    result = agent.recommend(
        destination=state.get("destination", ""),
        origin="Delhi",  # default; overridden by memory if origin is set
        passengers=1,
        memory_context=state.get("memory_context", ""),
    )
    return {"agent_results": {"flight": result}}


def weather_node(state: TravelState) -> dict[str, Any]:
    """Run the Weather Agent."""
    logger.info("Weather node running for: %s", state.get("destination"))
    agent = WeatherAgent()
    result = agent.get_forecast(
        destination=state.get("destination", ""),
        days=min(state.get("trip_days") or 7, 7),
        memory_context=state.get("memory_context", ""),
    )
    return {"agent_results": {"weather": result}}


def budget_node(state: TravelState) -> dict[str, Any]:
    """Run the Budget Management Agent."""
    logger.info("Budget node running for: %s", state.get("destination"))
    agent = BudgetAgent()
    result = agent.calculate(
        destination=state.get("destination", ""),
        days=state.get("trip_days") or 5,
        total_budget=state.get("budget_inr") or 40000,
        travellers=1,
        memory_context=state.get("memory_context", ""),
    )
    return {"agent_results": {"budget": result}}


def aggregator_node(state: TravelState) -> dict[str, Any]:
    """Aggregate all agent outputs into a single coherent final response."""
    logger.info("Aggregator node running. Agent results: %s", list(state.get("agent_results", {}).keys()))

    results = state.get("agent_results", {})
    if not results:
        return {"final_response": "I couldn't generate a response. Please try again."}

    section_icons = {
        "planner": "🗺️  TRAVEL ITINERARY",
        "hotel": "🏨  HOTEL RECOMMENDATIONS",
        "flight": "✈️  FLIGHT OPTIONS",
        "weather": "🌤️  WEATHER BRIEFING",
        "budget": "💰  BUDGET BREAKDOWN",
    }

    sections = []
    for agent_key in ["planner", "hotel", "flight", "weather", "budget"]:
        if agent_key in results:
            header = section_icons.get(agent_key, agent_key.upper())
            sections.append(f"{'─' * 60}\n{results[agent_key]}")

    final = "\n\n".join(sections)
    return {"final_response": final}


# ---------------------------------------------------------------------------
# Conditional routing
# ---------------------------------------------------------------------------

def route_to_agents(state: TravelState) -> list[str]:
    """
    Conditional edge — returns the list of agent node names to run next.
    LangGraph uses this to fan out to multiple nodes in parallel.
    """
    agents = state.get("agents_to_run", ["planner"])
    valid_map = {
        "planner": "planner_node",
        "hotel": "hotel_node",
        "flight": "flight_node",
        "weather": "weather_node",
        "budget": "budget_node",
    }
    nodes = [valid_map[a] for a in agents if a in valid_map]
    logger.info("Routing to agent nodes: %s", nodes)
    return nodes if nodes else ["planner_node"]


# ---------------------------------------------------------------------------
# Graph builder
# ---------------------------------------------------------------------------

def build_workflow() -> StateGraph:
    """Build and compile the LangGraph StateGraph."""
    graph = StateGraph(TravelState)

    # Register nodes
    graph.add_node("supervisor_node", supervisor_node)
    graph.add_node("planner_node", planner_node)
    graph.add_node("hotel_node", hotel_node)
    graph.add_node("flight_node", flight_node)
    graph.add_node("weather_node", weather_node)
    graph.add_node("budget_node", budget_node)
    graph.add_node("aggregator_node", aggregator_node)

    # Entry point
    graph.add_edge(START, "supervisor_node")

    # Conditional fan-out from supervisor to specialised agents
    graph.add_conditional_edges(
        "supervisor_node",
        route_to_agents,
        {
            "planner_node": "planner_node",
            "hotel_node": "hotel_node",
            "flight_node": "flight_node",
            "weather_node": "weather_node",
            "budget_node": "budget_node",
        },
    )

    # All specialised agents converge at aggregator
    for node in ["planner_node", "hotel_node", "flight_node", "weather_node", "budget_node"]:
        graph.add_edge(node, "aggregator_node")

    # Aggregator → END
    graph.add_edge("aggregator_node", END)

    compiled = graph.compile()
    logger.info("LangGraph workflow compiled successfully.")
    return compiled


# ---------------------------------------------------------------------------
# TravelAssistant — main entry point
# ---------------------------------------------------------------------------

class TravelAssistant:
    """
    High-level interface for the travel assistant.
    Wraps the LangGraph workflow and MemoryManager.
    """

    def __init__(self) -> None:
        self.memory = MemoryManager()
        self.workflow = build_workflow()
        logger.info("TravelAssistant ready.")

    def chat(self, user_message: str) -> dict[str, Any]:
        """
        Process a user message through the full multi-agent pipeline.

        Args:
            user_message: The user's natural language query.

        Returns:
            Dict with 'response', 'agent_results', 'destination', 'routing'.
        """
        self.memory.add_user_message(user_message)
        memory_context = self.memory.get_memory_context()

        initial_state: TravelState = {
            "user_query": user_message,
            "memory_context": memory_context,
            "agents_to_run": [],
            "routing_reasoning": "",
            "destination": self.memory.preferences.destination,
            "trip_days": self.memory.preferences.days,
            "budget_inr": self.memory.preferences.budget_inr,
            "agent_results": {},
            "final_response": "",
            "error": "",
        }

        try:
            final_state = self.workflow.invoke(initial_state)
        except Exception as exc:
            logger.error("Workflow execution error: %s", exc)
            return {
                "response": f"An error occurred: {exc}",
                "agent_results": {},
                "destination": "",
                "routing": [],
            }

        # Update memory with extracted preferences
        if final_state.get("destination"):
            self.memory.update_preferences({
                "destination": final_state["destination"],
                "days": final_state.get("trip_days"),
                "budget_inr": final_state.get("budget_inr"),
            })

        response = final_state.get("final_response", "No response generated.")
        self.memory.add_ai_message(response[:500])  # store summary to avoid bloat

        return {
            "response": response,
            "agent_results": final_state.get("agent_results", {}),
            "destination": final_state.get("destination", ""),
            "routing": final_state.get("agents_to_run", []),
            "routing_reasoning": final_state.get("routing_reasoning", ""),
        }

    def reset(self) -> None:
        """Clear conversation memory."""
        self.memory.clear()
        logger.info("TravelAssistant memory reset.")

    def get_memory_summary(self) -> dict[str, Any]:
        return self.memory.get_summary()
