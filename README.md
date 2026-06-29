# ✈️ Multi-Agent Travel Assistant

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![LangGraph](https://img.shields.io/badge/LangGraph-StateGraph-orange.svg)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--3.5-green.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-UI-red.svg)
![License](https://img.shields.io/badge/License-MIT-purple.svg)

> A production-ready **Stage 2 Multi-Agent Application** leveraging Python, LangGraph, LangChain, OpenAI GPT-3.5, and Streamlit to revolutionize travel planning.

---

## 🎥 Demo Video
Check out the system in action: [**Watch Demo Video**](https://drive.google.com/file/d/1Q5Uk8IlwlN0eyy8EV4g2Nf689N6AEmsF/view?usp=sharing)

---

## 🌟 Overview
The **Multi-Agent Travel Assistant** is an advanced AI-powered system designed to intelligently handle end-to-end travel queries. By utilizing a Supervisor-Agent architecture, it delegates complex travel tasks—ranging from finding flights and hotels to planning day-wise itineraries and calculating budgets—to specialized AI agents.

## ✨ Key Features
- **🧠 Intelligent Routing**: A Supervisor Agent that accurately detects intent and routes tasks to the appropriate sub-agents.
- **⚡ Parallel Processing**: Conditional fan-out execution allowing multiple agents (e.g., Flight, Hotel, Weather) to work simultaneously.
- **💾 Persistent Memory**: Remembers user preferences and context across conversational turns.
- **🛠️ Easy API Integration**: Built with extensibility in mind to easily swap mock APIs with real-world providers (OpenWeatherMap, Amadeus, etc.).
- **🎨 Interactive UI**: A sleek, user-friendly interface powered by Streamlit.
- **📊 Advanced Tracing**: Full observability into agent thoughts and tool calls via LangSmith.

---

## 🏗️ Architecture

```mermaid
graph TD
    User([User Query]) --> Supervisor[Supervisor Agent]
    Supervisor -- Intent Detection & Routing --> FanOut{Parallel Execution}
    FanOut --> Planner[Travel Planner]
    FanOut --> Hotel[Hotel Agent]
    FanOut --> Flight[Flight Agent]
    FanOut --> Weather[Weather Agent]
    FanOut --> Budget[Budget Agent]
    Planner --> Aggregator[Aggregator Node]
    Hotel --> Aggregator
    Flight --> Aggregator
    Weather --> Aggregator
    Budget --> Aggregator
    Aggregator --> Response([Final Response])
```

---

## 🤖 Meet the Agents

| Agent | Responsibility |
| :--- | :--- |
| 👑 **Supervisor** | The orchestrator. Analyzes intent and delegates tasks to specialists. |
| 🗺️ **Travel Planner** | Crafts detailed, day-wise itineraries, attractions, and activities. |
| 🏨 **Hotel** | Finds the best accommodations tailored to budget and location. |
| ✈️ **Flight** | Searches for optimal flight routes and compares prices. |
| 🌤️ **Weather** | Provides accurate forecasts and smart packing advice. |
| 💰 **Budget** | Computes cost breakdowns and suggests expense optimizations. |

---

## 🚀 Quick Start

### 1. Clone & Setup
```bash
git clone https://github.com/yourusername/Multi-Agent-Travel-Assistant.git
cd Multi-Agent-Travel-Assistant

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate
# Activate (macOS/Linux)
source venv/bin/activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Environment Configuration
Duplicate the example environment file and add your keys:
```bash
# Windows
copy .env.example .env
# macOS/Linux
cp .env.example .env
```
Update `.env` with your credentials:
- `OPENAI_API_KEY` — Get it from [OpenAI](https://platform.openai.com/api-keys)
- *Optional:* LangSmith keys for tracing.

### 4. Launch the Application
```bash
streamlit run ui/streamlit_app.py
```
*Alternatively, run in the terminal:*
```bash
python main.py --query "Plan a 5-day trip to Goa under 40000"
```

---

## 🛠️ Replacing Mock APIs with Real APIs

The system is designed for plug-and-play API integration:
- **Weather Tool**: Swap with `OpenWeatherMap` API.
- **Hotel Tool**: Integrate with `MakeMyTrip` or `Booking.com` RapidAPI.
- **Flight Tool**: Connect with the `Amadeus` API.

Check the `tools/` directory to inject your API logic seamlessly!

---

## 📁 Project Structure

```text
Multi-Agent-Travel-Assistant/
├── agents/             # Individual AI agents (Supervisor, Planner, etc.)
├── tools/              # Tools and API integrations used by agents
├── memory/             # Conversation memory and preference management
├── graph/              # LangGraph StateGraph workflow orchestration
├── prompts/            # Custom system prompts for each agent
├── ui/                 # Streamlit chat interface
├── utils/              # Configuration and logging utilities
├── main.py             # CLI Entry point
└── README.md           # You are here!
```

---
## 💡 Example Queries: Try These!
- *"Plan a 5-day trip to Goa under ₹40,000"*
- *"What is the weather in Jaipur next week?"*
- *"Find budget flights from Delhi to Manali"*
- *"I want to visit Shimla"* ➔ Then say: *"Extend trip to 7 days"* (Memory demo)

---

## 🤝 Contributing
Contributions are always welcome! Feel free to open an issue or submit a pull request.
1. Fork the project.
2. Create your feature branch (`git checkout -b feature/AmazingFeature`).
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`).
4. Push to the branch (`git push origin feature/AmazingFeature`).
5. Open a Pull Request.

## 📝 License
Distributed under the MIT License. See `LICENSE` for more information.

---
*If you find this project interesting, please consider giving it a ⭐️!*
