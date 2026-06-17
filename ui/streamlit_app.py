"""
Streamlit UI — Professional chat interface for the Multi-Agent Travel Assistant.
"""

from __future__ import annotations

import sys
import os

# Ensure project root is on the path when running with `streamlit run`
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st
from utils.config import config, Config

# Setup LangSmith before any LangChain imports
config.setup_langsmith()
Config.validate()

from graph.workflow import TravelAssistant
from utils.logger import get_logger

logger = get_logger("ui.streamlit")

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="✈️ Multi-Agent Travel Assistant",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS
# ---------------------------------------------------------------------------

st.markdown("""
<style>
    /* Main background */
    .stApp { background: linear-gradient(135deg, #0f0c29, #302b63, #24243e); }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%);
        border-right: 1px solid #e94560;
    }
    [data-testid="stSidebar"] * { color: #e0e0e0 !important; }

    /* Chat messages */
    .user-bubble {
        background: linear-gradient(135deg, #e94560, #c0392b);
        color: white;
        padding: 12px 18px;
        border-radius: 18px 18px 4px 18px;
        margin: 6px 0 6px 20%;
        box-shadow: 0 4px 15px rgba(233,69,96,0.3);
        font-size: 0.95rem;
    }
    .assistant-bubble {
        background: linear-gradient(135deg, #1a1a2e, #16213e);
        color: #e0e0e0;
        padding: 12px 18px;
        border-radius: 18px 18px 18px 4px;
        margin: 6px 20% 6px 0;
        border: 1px solid #e94560;
        box-shadow: 0 4px 15px rgba(0,0,0,0.3);
        font-size: 0.9rem;
    }

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        background: #1a1a2e;
        border-radius: 10px;
        padding: 4px;
    }
    .stTabs [data-baseweb="tab"] {
        color: #a0a0c0 !important;
        border-radius: 8px;
        padding: 8px 16px;
        font-weight: 500;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #e94560, #c0392b) !important;
        color: white !important;
    }

    /* Cards */
    .info-card {
        background: rgba(255,255,255,0.05);
        border: 1px solid rgba(233,69,96,0.3);
        border-radius: 12px;
        padding: 16px;
        margin: 8px 0;
    }

    /* Routing badge */
    .agent-badge {
        display: inline-block;
        background: linear-gradient(135deg, #e94560, #c0392b);
        color: white;
        padding: 3px 10px;
        border-radius: 20px;
        font-size: 0.75rem;
        margin: 2px;
        font-weight: 600;
    }

    /* Headers */
    h1, h2, h3 { color: #e94560 !important; }

    /* Input */
    .stTextInput input, .stTextArea textarea {
        background: #1a1a2e !important;
        color: white !important;
        border: 1px solid #e94560 !important;
        border-radius: 10px !important;
    }

    /* Buttons */
    .stButton > button {
        background: linear-gradient(135deg, #e94560, #c0392b) !important;
        color: white !important;
        border: none !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        padding: 10px 24px !important;
        width: 100% !important;
    }
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(233,69,96,0.4) !important;
    }

    /* Number input / selectbox */
    .stNumberInput input, .stSelectbox select {
        background: #1a1a2e !important;
        color: white !important;
        border: 1px solid #e94560 !important;
    }

    /* Spinner */
    .stSpinner > div { border-top-color: #e94560 !important; }

    /* Scrollable chat area */
    .chat-container { max-height: 65vh; overflow-y: auto; padding-right: 8px; }

    /* Status indicators */
    .status-dot {
        width: 10px; height: 10px;
        border-radius: 50%;
        display: inline-block;
        margin-right: 6px;
    }
    .status-green { background: #2ecc71; }
    .status-red { background: #e74c3c; }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Session state initialisation
# ---------------------------------------------------------------------------

def init_session_state() -> None:
    if "assistant" not in st.session_state:
        st.session_state.assistant = TravelAssistant()
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    if "last_agent_results" not in st.session_state:
        st.session_state.last_agent_results = {}
    if "last_routing" not in st.session_state:
        st.session_state.last_routing = []
    if "last_destination" not in st.session_state:
        st.session_state.last_destination = ""


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

def render_sidebar() -> dict:
    """Render the sidebar with trip configuration options."""
    with st.sidebar:
        st.markdown("## ✈️ Trip Planner")
        st.markdown("---")

        st.markdown("### 🗺️ Trip Details")

        destination = st.text_input(
            "🏖️ Destination",
            placeholder="e.g., Goa, Manali, Jaipur...",
            value=st.session_state.assistant.memory.preferences.destination,
        )
        origin = st.text_input(
            "🛫 Departure City",
            placeholder="e.g., Delhi, Mumbai...",
            value=st.session_state.assistant.memory.preferences.origin or "Delhi",
        )
        days = st.number_input("📅 Number of Days", min_value=1, max_value=30, value=5)
        budget = st.number_input(
            "💰 Total Budget (₹)",
            min_value=5000,
            max_value=500000,
            value=40000,
            step=5000,
        )
        travellers = st.number_input("👥 Travellers", min_value=1, max_value=20, value=1)
        travel_date = st.text_input("📆 Travel Date (DD-MM-YYYY)", placeholder="15-12-2025")

        st.markdown("---")

        # Quick query buttons
        st.markdown("### ⚡ Quick Queries")
        quick_queries = {
            "📋 Full Trip Plan": f"Plan a complete {days}-day trip to {destination or 'Goa'} under ₹{budget:,}",
            "🏨 Hotels Only": f"Suggest hotels in {destination or 'Goa'} under ₹{int(budget * 0.35 / max(days,1)):,} per night",
            "✈️ Flights Only": f"Find flights from {origin or 'Delhi'} to {destination or 'Goa'}",
            "🌤️ Weather": f"What is the weather in {destination or 'Goa'} for the next {days} days?",
            "💰 Budget Plan": f"Calculate budget breakdown for {days} days in {destination or 'Goa'} for ₹{budget:,}",
        }
        selected_quick = None
        for label, query in quick_queries.items():
            if st.button(label):
                selected_quick = query

        st.markdown("---")

        # Memory summary
        st.markdown("### 🧠 Memory")
        summary = st.session_state.assistant.get_memory_summary()
        prefs = summary["preferences"]
        if prefs["destination"]:
            st.markdown(f"📍 **Destination:** {prefs['destination']}")
        if prefs["days"]:
            st.markdown(f"📅 **Days:** {prefs['days']}")
        if prefs["budget_inr"]:
            st.markdown(f"💰 **Budget:** ₹{prefs['budget_inr']:,}")
        st.markdown(f"💬 **Messages:** {summary['message_count']}")

        if st.button("🗑️ Clear Memory"):
            st.session_state.assistant.reset()
            st.session_state.chat_history = []
            st.session_state.last_agent_results = {}
            st.session_state.last_routing = []
            st.rerun()

        st.markdown("---")
        st.markdown("### ⚙️ System Status")
        api_ok = bool(config.GOOGLE_API_KEY)
        ls_ok = bool(config.LANGCHAIN_API_KEY)
        st.markdown(
            f'<span class="status-dot {"status-green" if api_ok else "status-red"}"></span>'
            f'Gemini API {"✅" if api_ok else "❌ Not configured"}',
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<span class="status-dot {"status-green" if ls_ok else "status-red"}"></span>'
            f'LangSmith {"✅" if ls_ok else "⚠️ Optional"}',
            unsafe_allow_html=True,
        )

        return {
            "destination": destination,
            "origin": origin,
            "days": days,
            "budget": budget,
            "travellers": travellers,
            "travel_date": travel_date,
            "quick_query": selected_quick,
        }


# ---------------------------------------------------------------------------
# Chat interface
# ---------------------------------------------------------------------------

def render_chat(sidebar_params: dict) -> None:
    """Render the main chat interface."""
    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown("# ✈️ Multi-Agent Travel Assistant")
        st.markdown("*Powered by Gemini 2.5 Flash · LangGraph · LangSmith*")

    with col2:
        if st.session_state.last_routing:
            st.markdown("**Active Agents:**")
            badges = "".join(
                f'<span class="agent-badge">{a.capitalize()}</span>'
                for a in st.session_state.last_routing
            )
            st.markdown(badges, unsafe_allow_html=True)

    # Tab layout
    tab_chat, tab_itinerary, tab_hotels, tab_flights, tab_weather, tab_budget = st.tabs([
        "💬 Chat", "🗺️ Itinerary", "🏨 Hotels", "✈️ Flights", "🌤️ Weather", "💰 Budget"
    ])

    with tab_chat:
        _render_chat_tab(sidebar_params)

    with tab_itinerary:
        _render_agent_tab("planner", "🗺️ Travel Itinerary", "No itinerary generated yet. Ask me to plan your trip!")

    with tab_hotels:
        _render_agent_tab("hotel", "🏨 Hotel Recommendations", "No hotel recommendations yet. Ask about hotels!")

    with tab_flights:
        _render_agent_tab("flight", "✈️ Flight Options", "No flight data yet. Ask about flights!")

    with tab_weather:
        _render_agent_tab("weather", "🌤️ Weather Briefing", "No weather data yet. Ask about the weather!")

    with tab_budget:
        _render_agent_tab("budget", "💰 Budget Breakdown", "No budget calculated yet. Ask for a budget plan!")


def _render_chat_tab(sidebar_params: dict) -> None:
    """Render the chat messages and input."""
    # Display chat history
    st.markdown('<div class="chat-container">', unsafe_allow_html=True)
    if not st.session_state.chat_history:
        st.markdown(
            '<div class="assistant-bubble">👋 Hello! I\'m your AI travel assistant. '
            'Tell me where you\'d like to go and I\'ll help plan your perfect trip! '
            'Try: <em>"Plan a 5-day trip to Goa under ₹40,000"</em></div>',
            unsafe_allow_html=True,
        )
    for msg in st.session_state.chat_history:
        if msg["role"] == "user":
            st.markdown(f'<div class="user-bubble">🧑 {msg["content"]}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="assistant-bubble">🤖 {msg["content"]}</div>', unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("---")

    # Input area
    with st.form("chat_form", clear_on_submit=True):
        user_input = st.text_area(
            "Your message",
            placeholder="e.g., Plan a 5-day trip to Goa under ₹40,000...",
            height=80,
            label_visibility="collapsed",
        )
        send = st.form_submit_button("🚀 Send")

    # Handle quick query from sidebar
    quick = sidebar_params.get("quick_query")
    if quick:
        _process_message(quick, sidebar_params)
        st.rerun()

    if send and user_input.strip():
        _process_message(user_input.strip(), sidebar_params)
        st.rerun()


def _process_message(user_input: str, sidebar_params: dict) -> None:
    """Send a message through the workflow and update state."""
    # Sync sidebar parameters to memory before processing
    assistant: TravelAssistant = st.session_state.assistant
    updates = {}
    if sidebar_params.get("destination"):
        updates["destination"] = sidebar_params["destination"]
    if sidebar_params.get("origin"):
        updates["origin"] = sidebar_params["origin"]
    if sidebar_params.get("days"):
        updates["days"] = sidebar_params["days"]
    if sidebar_params.get("budget"):
        updates["budget_inr"] = sidebar_params["budget"]
    if sidebar_params.get("travellers"):
        updates["travellers"] = sidebar_params["travellers"]
    if sidebar_params.get("travel_date"):
        updates["travel_date"] = sidebar_params["travel_date"]
    if updates:
        assistant.memory.update_preferences(updates)

    st.session_state.chat_history.append({"role": "user", "content": user_input})

    with st.spinner("🤖 Agents are working on your request..."):
        result = assistant.chat(user_input)

    response = result.get("response", "Sorry, I couldn't process that request.")

    st.session_state.chat_history.append({
        "role": "assistant",
        "content": response[:2000] + ("..." if len(response) > 2000 else ""),
    })
    st.session_state.last_agent_results = result.get("agent_results", {})
    st.session_state.last_routing = result.get("routing", [])
    st.session_state.last_destination = result.get("destination", "")

    logger.info("Message processed. Agents used: %s", result.get("routing"))


def _render_agent_tab(agent_key: str, title: str, empty_message: str) -> None:
    """Render a specialised agent result tab."""
    st.markdown(f"## {title}")
    results = st.session_state.last_agent_results
    if agent_key in results and results[agent_key]:
        st.markdown(
            f'<div class="info-card">{results[agent_key]}</div>',
            unsafe_allow_html=True,
        )
    else:
        st.info(empty_message)
        _show_example_queries(agent_key)


def _show_example_queries(agent_key: str) -> None:
    examples = {
        "planner": ["Plan a 5-day Goa trip", "Create a Jaipur itinerary", "7 days in Manali itinerary"],
        "hotel": ["Hotels in Goa under ₹3000/night", "Best luxury hotels in Jaipur", "Budget stays near Baga Beach"],
        "flight": ["Flights from Delhi to Goa", "Cheapest flights to Manali", "Mumbai to Kerala flights"],
        "weather": ["Weather in Goa next week", "Best time to visit Manali", "Monsoon in Kerala"],
        "budget": ["Budget for 5 days in Goa under ₹40,000", "Cost breakdown for Jaipur trip", "Budget Manali trip plan"],
    }
    if agent_key in examples:
        st.markdown("**💡 Try asking:**")
        for ex in examples[agent_key]:
            st.markdown(f"• *{ex}*")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    init_session_state()
    sidebar_params = render_sidebar()
    render_chat(sidebar_params)


if __name__ == "__main__":
    main()
