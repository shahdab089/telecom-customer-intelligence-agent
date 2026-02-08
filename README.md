# 📡 Telecom Customer Intelligence Agent

A **multi-agent AI system** that provides instant customer analytics, collection strategy optimization, and executive reporting for telecom operations — powered by Google Gemini, LangGraph, and Streamlit.

![Python](https://img.shields.io/badge/Python-3.9+-blue) ![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-orange) ![Gemini](https://img.shields.io/badge/Google-Gemini_2.0-4285F4) ![Streamlit](https://img.shields.io/badge/Streamlit-UI-red)

---

## 🎯 What This Does

Ask questions about telecom customers in **plain English** — the system automatically routes your query through specialized AI agents that generate SQL, analyze strategies, and produce executive reports.

**Example queries:**
- *"How many active customers do we have by segment?"* → Quick data + chart
- *"Compare Champion vs Challenger resolve rates"* → Strategic analysis + recommendations
- *"Give me a full report on collection performance"* → Executive report + dashboard + visualizations

---

## 🧠 Architecture

```
                         ┌─────────────────┐
                         │   User Question  │
                         └────────┬────────┘
                                  │
                         ┌────────▼────────┐
                         │   🎯 Classifier  │  Determines query complexity
                         │   (simple /      │  (simple → 2 agents,
                         │    strategic /   │   strategic → 3 agents,
                         │    full_report)  │   report → all 4 agents)
                         └────────┬────────┘
                                  │
                         ┌────────▼────────┐
                         │  🔍 SQL Analyst  │  Generates SQL from natural
                         │     Agent        │  language, executes queries,
                         │                  │  self-corrects on errors
                         └────────┬────────┘
                                  │
                    ┌─────────────┴─────────────┐
                    │                           │
           ┌────────▼────────┐        ┌────────▼────────┐
           │  ⚡ Quick Insight │        │ 📊 Strategy      │
           │   (simple)       │        │    Agent          │
           └────────┬────────┘        └────────┬────────┘
                    │                           │
                    │                  ┌────────▼────────┐
                    │                  │ 📝 Report        │
                    │                  │    Generator      │
                    │                  └────────┬────────┘
                    │                           │
                    └───────────┬───────────────┘
                                │
                       ┌────────▼────────┐
                       │  📊 Streamlit UI │
                       └─────────────────┘
```

### Key Design Decisions

| Decision | Why |
|----------|-----|
| **Multi-agent over monolithic** | Each agent has focused expertise — SQL generation, business strategy, communication — producing better results than one general agent |
| **LangGraph orchestration** | Conditional routing means simple questions get fast answers (2 agents, <3s) while complex queries get comprehensive analysis (4 agents) |
| **Self-correcting SQL** | If a generated query fails, the error is fed back for automatic correction — handles edge cases gracefully |
| **Gemini 2.0 Flash** | Free tier with 15 RPM / 1M tokens per day — perfect for portfolio projects with zero cost |
| **Synthetic data with realistic distributions** | Credit tier correlates with payment behavior; segments drive plan choices; churn reasons vary by customer value |

---

## 📊 Database Schema

7 interconnected tables modeling a telecom business:

| Table | Rows | Description |
|-------|------|-------------|
| `plans` | 7 | T-Mobile-style plans (Essentials → Go5G Next) |
| `customers` | 5,000 | Demographics, segments, credit tiers, tenure |
| `billing` | ~92K | Monthly bills with base charges, overages, taxes, device payments |
| `payments` | ~80K | Payment history with methods, timing, partial payments |
| `collections` | ~4,700 | Champion/Challenger strategy actions across precollect → late collections |
| `interactions` | ~29K | Customer service touchpoints with CSAT scores |
| `churn_events` | ~590 | Churned customers with reasons and revenue impact |

---

## 🚀 Quick Start

### 1. Clone & Setup
```bash
git clone https://github.com/YOUR_USERNAME/telecom-customer-intelligence-agent.git
cd telecom-customer-intelligence-agent

python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

### 2. Get Free Gemini API Key (30 seconds)
1. Go to [aistudio.google.com/apikey](https://aistudio.google.com/apikey)
2. Click **Create API Key**
3. Configure:
```bash
cp .env.example .env
# Edit .env and paste your key
```

### 3. Generate Database
```bash
python data/generate_data.py
```

### 4. Launch App
```bash
streamlit run app.py
```

Open `http://localhost:8501` 🎉

---

## 🛠️ Tech Stack

- **LLM:** Google Gemini 2.0 Flash (free tier) — SQL generation, strategy analysis, report writing
- **Orchestration:** LangGraph — multi-agent state management with conditional routing
- **Frontend:** Streamlit — interactive chat UI with auto-generated Plotly charts
- **Database:** SQLite — lightweight, portable, zero-config
- **Data:** Pandas + NumPy — synthetic data generation with realistic statistical distributions

---

## 📁 Project Structure
```
├── app.py                      # Streamlit UI (main entry point)
├── orchestrator/
│   └── graph.py                # LangGraph multi-agent pipeline
├── agents/
│   ├── sql_analyst.py          # NL → SQL → Results (with self-correction)
│   ├── strategy_agent.py       # Champion/Challenger analysis
│   └── report_agent.py         # Executive report generation
├── utils/
│   └── db_utils.py             # Database connections & schema introspection
├── data/
│   └── generate_data.py        # Synthetic telecom data generator
├── .streamlit/
│   └── config.toml             # UI theme (T-Mobile magenta)
├── requirements.txt
├── .env.example
└── README.md
```

---

## 💡 Sample Questions to Try

| Question | Agents Triggered | Response Type |
|----------|-----------------|---------------|
| "How many active customers by segment?" | Classifier → SQL → Quick Insight | Data table + chart |
| "Compare Champion vs Challenger by credit tier" | Classifier → SQL → Strategy | Strategic analysis + recommendations |
| "Full report on collection performance" | All 4 agents | Executive report + metrics + charts |
| "Top 5 churn reasons by revenue impact" | Classifier → SQL → Quick Insight | Ranked data + visualization |
| "Recommend best strategy for Poor credit" | Classifier → SQL → Strategy | Targeted recommendations |

---

## 👤 Author

**Your Name** — Data Scientist | Telecom Domain Expert | AI/ML Engineer

*Built to demonstrate multi-agent AI architecture, LLM orchestration, and telecom domain expertise.*

---

## 📄 License

MIT License
