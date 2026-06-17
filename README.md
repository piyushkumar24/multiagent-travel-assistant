# ✈️ Multi-Agent Travel Assistant

A production-ready **Stage 2 Multi-Agent Application** built with Python, LangGraph, LangChain, Gemini 2.5 Flash, Streamlit, and LangSmith.

---

## 🏗️ Architecture

```
User Query
    │
    ▼
Supervisor Agent  ──── intent detection + routing
    │
    ▼ (conditional fan-out)
┌───────┬─────────┬─────────┬──────────┬─────────┐
│Planner│  Hotel  │ Flight  │ Weather  │ Budget  │
└───────┴─────────┴─────────┴──────────┴─────────┘
    │         │         │         │          │
    └─────────┴─────────┴──────────┴──────────┘
                         │
                    Aggregator
                         │
                    Final Response
```

## 🤖 Agents

| Agent | Responsibility |
|-------|----------------|
| **Supervisor** | Intent detection, routing decisions |
| **Travel Planner** | Day-wise itineraries, attractions, activities |
| **Hotel** | Hotel recommendations, budget filtering |
| **Flight** | Flight options, price comparison |
| **Weather** | Forecasts, clothing advice, travel tips |
| **Budget** | Cost breakdown, expense optimisation |

---

## 🚀 Quick Start

### 1. Clone / Setup

```bash
cd Multi-Agent-System
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment

```bash
copy .env.example .env   # Windows
cp .env.example .env     # macOS/Linux
```

Edit `.env` and fill in:
- `GOOGLE_API_KEY` — from [Google AI Studio](https://aistudio.google.com/apikey)
- `LANGCHAIN_API_KEY` — from [LangSmith](https://smith.langchain.com) *(optional)*

### 4. Run the Streamlit App

```bash
streamlit run ui/streamlit_app.py
```

### 5. Run CLI (optional)

```bash
# Interactive mode
python main.py

# Single query
python main.py --query "Plan a 5-day trip to Goa under 40000"
```

---

## 🔍 LangSmith Setup

1. Create a free account at [smith.langchain.com](https://smith.langchain.com)
2. Go to **Settings → API Keys → Create API Key**
3. Add to `.env`:
   ```
   LANGCHAIN_TRACING_V2=true
   LANGCHAIN_API_KEY=ls__your_key_here
   LANGCHAIN_PROJECT=multi-agent-travel-assistant
   ```
4. All agent runs, tool calls, and LLM traces will appear in your LangSmith dashboard.

---

## 💬 Example Queries

- `Plan a 5-day trip to Goa under ₹40,000`
- `Suggest hotels near Baga Beach`
- `Find budget flights from Delhi to Manali`
- `What is the weather in Jaipur next week?`
- `Create a complete itinerary for Kerala`
- `Compare travel expenses for Goa vs Manali`
- `I want to visit Shimla` → `Extend trip to 7 days` *(memory demo)*

---

## 📁 Project Structure

```
Multi-Agent-System/
├── agents/
│   ├── supervisor_agent.py   # Intent detection & routing
│   ├── planner_agent.py      # Day-wise itineraries
│   ├── hotel_agent.py        # Hotel recommendations
│   ├── flight_agent.py       # Flight options
│   ├── weather_agent.py      # Weather forecasts
│   └── budget_agent.py       # Budget calculations
├── tools/
│   ├── weather_tool.py       # Mock weather API
│   ├── hotel_tool.py         # Mock hotel search API
│   └── flight_tool.py        # Mock flight search API
├── memory/
│   └── memory_manager.py     # Conversation memory & preferences
├── graph/
│   └── workflow.py           # LangGraph StateGraph orchestration
├── prompts/
│   ├── supervisor_prompt.py
│   ├── planner_prompt.py
│   ├── hotel_prompt.py
│   ├── flight_prompt.py
│   ├── weather_prompt.py
│   └── budget_prompt.py
├── ui/
│   └── streamlit_app.py      # Streamlit chat interface
├── utils/
│   ├── config.py             # Environment config
│   └── logger.py             # Structured logging
├── .env.example
├── requirements.txt
├── README.md
└── main.py                   # CLI entry point
```

---

## 🔧 Replacing Mock APIs with Real APIs

Each tool is designed for easy API swapping:

### Weather → OpenWeatherMap
```python
# In tools/weather_tool.py, replace _build_weather_report:
import requests
response = requests.get(
    "https://api.openweathermap.org/data/2.5/forecast",
    params={"q": destination, "appid": os.getenv("OPENWEATHER_API_KEY"), "units": "metric"}
)
```

### Hotels → MakeMyTrip / Booking.com API
```python
# In tools/hotel_tool.py, replace HOTEL_DB lookup with API call
```

### Flights → Amadeus API
```python
# pip install amadeus
from amadeus import Client
amadeus = Client(client_id=..., client_secret=...)
```

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| LLM | Gemini 2.5 Flash |
| Orchestration | LangGraph (StateGraph) |
| LLM Framework | LangChain |
| UI | Streamlit |
| Tracing | LangSmith |
| Language | Python 3.11+ |

---

## 📊 LangGraph Workflow

The system uses `StateGraph` with:
- **Conditional fan-out** — supervisor routes to 1–5 agents in parallel
- **State accumulation** — agent results merge via `operator.add`
- **Aggregator node** — consolidates all outputs into one response
- **Persistent memory** — `MemoryManager` retains preferences across turns
