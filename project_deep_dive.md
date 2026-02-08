# Telecom Customer Intelligence Agent — Complete Deep Dive

## Everything You Need to Know (Interview-Ready)

---

# PART 1: THE BIG PICTURE

## What Is This Project?

You built an **AI-powered analytics system** for a telecom company. Instead of writing SQL queries manually, opening dashboards, and creating reports separately — a user just types a question in plain English like:

> "Compare Champion vs Challenger resolve rates by credit tier"

And the system **automatically**:

1. Understands the question's complexity
2. Writes the correct SQL query
3. Runs it against the database
4. Analyzes the results with business context
5. Generates an executive report with charts

It does this using **multiple specialized AI agents** working together — not one big generic chatbot.

## Why Does This Impress Recruiters?

Most candidates build:
- A basic chatbot (boring, everyone has one)
- A simple RAG app (common, not differentiated)

You built:
- **Multi-agent orchestration** with conditional routing (advanced architecture)
- **Self-correcting SQL generation** (production-level error handling)
- **Domain-specific AI** tied to real business problems (telecom collections)
- **Deployable Streamlit app** with a live demo URL

---

# PART 2: THE DATA — What We Created & Why

## Why Synthetic Data?

You can't use real T-Mobile data (confidentiality). But you need data that **behaves realistically** so the AI agents produce meaningful insights. Our data generator creates statistical relationships that mirror real telecom patterns.

## The 7 Tables — What Each One Represents

### Table 1: `plans` (7 rows)
**What it is:** The wireless plans customers can subscribe to.

| plan_id | plan_name | monthly_cost | What It Represents |
|---------|-----------|-------------|-------------------|
| P001 | Essentials | $60 | Budget plan, basic features |
| P002 | Go5G | $75 | Mid-tier, good data |
| P003 | Go5G Plus | $90 | Premium, unlimited + streaming |
| P004 | Go5G Next | $100 | Top tier, everything included |
| P005 | Business Unlimited | $85 | Business accounts |
| P006 | Senior Essentials | $45 | Discounted senior plan |
| P007 | Prepaid Basic | $30 | No contract, prepaid |

**Why it matters:** Plan type correlates with customer value. High-value customers tend to be on Go5G Plus/Next. This lets the AI agent understand revenue impact when analyzing churn or collections.

### Table 2: `customers` (5,000 rows)
**What it is:** Every customer's profile.

**Key columns and what they mean:**

- **segment** (High Value / Mid Value / Low Value / New Customer): How valuable this customer is to the company. This drives which plan they're on, how many lines they have, and how they behave.

- **credit_tier** (Excellent / Good / Fair / Poor): Their creditworthiness. THIS IS CRITICAL — it directly controls payment behavior in our data:
  - Excellent credit → 98% pay on time, rarely partial payments
  - Poor credit → 65% pay, often late by 30-45 days, 20% partial payments

- **tenure_months**: How long they've been a customer. High-value customers have longer tenure (12-96 months). New customers have 1-12 months.

- **num_lines**: Number of phone lines on the account (1-5). High-value customers have more lines (family plans). This multiplies the monthly bill.

- **autopay_enrolled**: Whether they auto-pay. Autopay customers get a $5/line discount AND pay more reliably.

- **is_active**: False means they churned (left the company).

**Built-in realistic correlations:**
```
High Value → Premium plans, 3-5 lines, long tenure
Low Value  → Budget plans, 1-2 lines, shorter tenure
Poor Credit → More late payments, more collections actions
Autopay → More reliable payments, lower delinquency
```

### Table 3: `billing` (~92,000 rows)
**What it is:** Every monthly bill for every customer.

**Why so many rows?** 5,000 customers × ~18 months average = ~92,000 bills.

**Key columns:**
- **base_charges**: Plan cost × number of lines
- **overage_charges**: Extra data/usage fees ($0-$25)
- **taxes_fees**: 6-12% of base charges (varies randomly like real taxes)
- **device_payment**: Monthly phone installment ($15-$45 if they're paying off a phone)
- **autopay_discount**: -$5 per line if enrolled
- **promo_discount**: New customers (first 12 months) sometimes get $10-$30 off
- **total_amount**: Sum of all the above
- **due_date**: 21 days after billing date

**Example bill breakdown:**
```
Base charges (Go5G Plus × 3 lines):  $270.00
Overage charges:                      $10.00
Taxes & fees:                         $21.50
Device payment:                       $35.00
Autopay discount:                    -$15.00
Promo discount:                       -$0.00
─────────────────────────────────────────────
TOTAL:                               $321.50
Due date:                         21 days later
```

### Table 4: `payments` (~80,000 rows)
**What it is:** Payment records for each bill.

**Why fewer rows than billing?** Because some bills go UNPAID. That's the gap — ~92,000 bills but only ~80,000 payments means roughly 12,000 bills weren't paid (or were paid partially). These become collection cases.

**Key columns:**
- **payment_status**: "paid" (full amount) or "partial" (only paid some)
- **days_past_due**: 0 means on time. 30+ means seriously late.
- **payment_method**: credit_card, debit_card, bank_transfer, autopay, cash

**The credit tier → payment behavior link:**
```
Excellent: 98% pay, usually early (-10 to +2 days), 2% partial
Good:      93% pay, slight delays (-5 to +7 days), 5% partial
Fair:      82% pay, often late (-2 to +21 days), 12% partial
Poor:      65% pay, very late (0 to +45 days), 20% partial
```

### Table 5: `collections` (~4,700 rows)
**What it is:** Actions taken to recover unpaid bills. THIS IS THE HEART OF YOUR PROJECT.

**Three stages of collections:**

| Stage | When | Days Past Due | Actions |
|-------|------|---------------|---------|
| **precollect** | Early intervention | 1-15 days | SMS Reminder, Email, Push Notification, IVR Call |
| **early_collect** | Escalation | 15-45 days | Agent Call, SMS Warning, Payment Plan Offer, Digital Self-Service |
| **late_collect** | Final stage | 45-90 days | Collections Call, Final Notice, Settlement Offer, Skip Trace |

**Champion vs Challenger — What This Means:**

This is the core business concept. In telecom collections, companies run A/B tests on their strategies:

- **Champion** (60% of cases): The current "winning" strategy. In our data, it has BETTER contact rates (65% vs 55%) and BETTER resolve rates (28% vs 18% in precollect).

- **Challenger** (40% of cases): A test variant being evaluated. It might use different actions, different timing, or different messaging.

**Why this matters for interviews:** You can explain that your system analyzes which strategy works better for which customer segments, helping the business decide when to adopt the Challenger as the new Champion.

**Key metrics the agents analyze:**
- **Contact rate**: Did we actually reach the customer?
- **Resolve rate**: Did they pay after we contacted them?
- **Disposition**: What happened? (Promise to Pay, Payment Made, No Contact, Refused, etc.)

### Table 6: `interactions` (~28,700 rows)
**What it is:** Customer service touchpoints — calls, chats, store visits, app usage, emails.

**Key columns:**
- **reason**: Why they contacted us (billing inquiry, complaint, cancellation request, etc.)
- **satisfaction_score**: 1-5 CSAT rating
- **handle_time_minutes**: How long the interaction took
- **first_call_resolution**: Was the issue resolved in one contact?

**Built-in patterns:**
- Complaints and cancellation requests have LOW satisfaction (skewed toward 1-2)
- High-value customers have HIGHER satisfaction (better service)
- Calls: 3-35 min, Chats: 5-45 min, Store visits: 10-60 min

### Table 7: `churn_events` (~590 rows)
**What it is:** Customers who left the company.

**Key columns:**
- **churn_reason**: Why they left (competitor offer, price dissatisfaction, poor coverage, etc.)
- **monthly_revenue_lost**: Direct financial impact
- **was_in_collections**: Were they a collections case before churning?
- **win_back_eligible**: Can we try to get them back?

**Built-in patterns:**
- High-value customers churn due to: competitor offers (30%)
- Low-value customers churn due to: financial hardship (20%), price (25%)
- ~12% overall churn rate (realistic for telecom)

## How Tables Connect to Each Other

```
plans ─────────────┐
                    │ plan_id
                    ▼
customers ─────────┬──────────────────────────────────────┐
    │               │                                      │
    │ customer_id   │ customer_id         customer_id      │ customer_id
    ▼               ▼                         ▼            ▼
billing ──────► payments              interactions     churn_events
    │
    │ bill_id
    ▼
collections
```

Every table connects back to `customers` via `customer_id`. Billing connects to payments and collections via `bill_id`. This lets the SQL agent write JOIN queries to answer complex questions.

---

# PART 3: THE AGENTS — How Each One Works

## The Multi-Agent Architecture

Instead of one AI doing everything, we have **4 specialized agents**. Think of it like a real company:

```
SQL Analyst    = The data engineer who runs queries
Strategy Agent = The business analyst who interprets patterns
Report Agent   = The VP who presents findings to leadership
Classifier     = The manager who decides who needs to work on this
```

## Agent 1: Classifier (orchestrator/graph.py)

**What it does:** Reads the user's question and decides how complex it is.

**How it works:**
```
User asks: "How many active customers?"
Classifier: This is SIMPLE → Use SQL Agent + Quick Insight only (fast, 2 agents)

User asks: "Compare Champion vs Challenger strategies"
Classifier: This is STRATEGIC → Use SQL Agent + Strategy Agent (3 agents)

User asks: "Give me a full report on collection performance"
Classifier: This is FULL REPORT → Use ALL agents (4 agents, comprehensive)
```

**The keyword detection logic:**
- Words like "how many", "count", "top", "show me" → SIMPLE
- Words like "champion", "challenger", "recommend", "strategy" → STRATEGIC
- Words like "report", "executive summary", "comprehensive", "deep dive" → FULL REPORT

**Why this matters:** Simple questions get fast answers (2-3 seconds). Complex questions get thorough analysis (8-15 seconds). This is EXACTLY how production systems work — you don't want to wait 15 seconds for "how many customers do we have?"

## Agent 2: SQL Analyst (agents/sql_analyst.py)

**What it does:** Converts plain English into SQL, runs it, and returns results.

**How it works step by step:**

**Step 1 — Schema Injection:**
Before calling Gemini, the agent reads the ENTIRE database schema (all tables, columns, types, sample values) and injects it into the prompt. This way Gemini knows exactly what tables and columns exist.

```python
schema = get_schema_info()  # Reads all tables, columns, sample values
relationships = get_table_relationships()  # How tables connect
prompt = SYSTEM_PROMPT.format(schema=schema, relationships=relationships)
```

**Step 2 — LLM Call:**
Sends the question + schema to Gemini and asks for a JSON response with the SQL query.

**Step 3 — Execute & Return:**
Takes the generated SQL, runs it against SQLite, returns the DataFrame.

**Step 4 — Self-Correction (KEY DIFFERENTIATOR):**
If the SQL fails (wrong column name, syntax error), the agent sends the ERROR MESSAGE back to Gemini:

```
"Hey, this query failed with error: no such column 'churn_rate'.
Here's the original question and the failed query.
Please fix it."
```

Gemini generates a corrected query, and we try again. This is called a **retry loop with feedback** — it's a production pattern that shows you understand real-world AI systems.

**Interview talking point:** "The SQL agent has a self-correction mechanism. If the LLM generates invalid SQL, the error is fed back as context for a retry. This handles edge cases like ambiguous column references or SQLite-specific syntax without human intervention."

## Agent 3: Strategy Agent (agents/strategy_agent.py)

**What it does:** Takes the raw data from the SQL agent and produces business analysis.

**What makes it special:**
The SQL agent returns NUMBERS. The Strategy agent returns MEANING.

```
SQL Agent output:
  Champion precollect resolve rate: 28.0%
  Challenger precollect resolve rate: 18.1%

Strategy Agent output:
  "Champion strategy outperforms Challenger by 9.9 percentage points in
   precollect. At 2,806 Champion cases vs 1,880 Challenger cases, this
   difference is practically significant. Recommend expanding Champion
   allocation from 60% to 75% while continuing Challenger testing on
   low-risk segments."
```

**It also fetches additional context automatically.** Even if the user only asked about one metric, the Strategy Agent pulls:
- Overall Champion vs Challenger performance
- Performance broken down by customer segment
- Performance broken down by credit tier

This gives it enough context to make meaningful recommendations.

**Output structure:**
```json
{
  "executive_summary": "2-3 sentences for a VP",
  "key_findings": [{"finding": "...", "evidence": "...", "impact": "..."}],
  "recommendations": [{"action": "...", "priority": "HIGH/MEDIUM/LOW", "rationale": "..."}],
  "risks_and_caveats": ["..."],
  "next_steps": ["..."]
}
```

## Agent 4: Report Generator (agents/report_agent.py)

**What it does:** Takes EVERYTHING (raw data + strategic analysis) and produces a polished executive report.

**What makes it special:**
- Writes in narrative paragraphs (not bullet points)
- Recommends specific chart types based on the data
- Creates a KPI dashboard with trend indicators (UP/DOWN/STABLE)
- Suggests follow-up questions the user might want to ask next

**Output structure:**
```json
{
  "report_title": "Champion Strategy Delivers 55% Higher Resolution in Precollect",
  "executive_summary": "3-4 sentences",
  "detailed_narrative": "Full markdown report, 3-5 paragraphs",
  "chart_recommendations": [
    {"chart_type": "bar", "title": "...", "x_axis": "strategy", "y_axis": "resolve_rate"}
  ],
  "key_metrics_dashboard": [
    {"metric_name": "Resolve Rate", "value": "28%", "trend": "UP"}
  ],
  "recommended_next_questions": ["What about by age group?", "..."]
}
```

---

# PART 4: THE ORCHESTRATOR — How Agents Work Together

## LangGraph — What It Is

LangGraph is a framework for building **stateful, multi-step AI workflows**. Think of it as a flowchart where each box is an AI agent, and arrows are decisions.

## The State Object

All agents share a single "state" dictionary that gets passed from one agent to the next:

```python
class AgentState(TypedDict):
    user_question: str          # What the user asked
    query_type: str             # "simple" / "strategic" / "full_report"
    sql_results: dict           # Output from SQL Agent
    strategy_analysis: dict     # Output from Strategy Agent
    report: dict                # Output from Report Agent
    quick_insight: str          # Short insight for simple queries
    agents_used: list           # Which agents participated
    total_steps: int            # How many steps were taken
```

Each agent READS from this state, does its work, and WRITES back to it. The next agent reads the updated state.

## The Flow — Three Paths

### Path 1: Simple Query (2 agents, ~3 seconds)
```
"How many active customers by segment?"
    │
    ▼
Classifier → query_type = "simple"
    │
    ▼
SQL Analyst → generates: SELECT segment, COUNT(*) FROM customers WHERE is_active=1 GROUP BY segment
    │
    ▼
Quick Insight → "There are 4,409 active customers. Mid Value is the largest segment at 40%..."
    │
    ▼
DONE → Show data table + auto-generated bar chart
```

### Path 2: Strategic Query (3 agents, ~8 seconds)
```
"Compare Champion vs Challenger by credit tier"
    │
    ▼
Classifier → query_type = "strategic"
    │
    ▼
SQL Analyst → generates complex GROUP BY query with strategy and credit_tier
    │
    ▼
Strategy Agent → "Champion outperforms across all credit tiers, but the gap is largest
                   for Poor credit customers (28% vs 12%). Recommend focusing Challenger
                   testing on Excellent/Good tiers where the gap is smaller..."
    │
    ▼
DONE → Show strategic analysis + findings + recommendations
```

### Path 3: Full Report (4 agents, ~15 seconds)
```
"Give me a full report on collection performance"
    │
    ▼
Classifier → query_type = "full_report"
    │
    ▼
SQL Analyst → generates comprehensive query
    │
    ▼
Strategy Agent → deep analysis with recommendations
    │
    ▼
Report Agent → executive summary + narrative + charts + KPI dashboard + next questions
    │
    ▼
DONE → Full executive report with everything
```

## Conditional Routing — The Smart Part

The routing isn't hardcoded. After the SQL agent runs, a FUNCTION decides what happens next:

```python
def route_after_sql(state):
    if state["sql_error"] and no results:
        return "quick_insight"      # Graceful degradation
    if state["query_type"] in ("strategic", "full_report"):
        return "strategy_agent"     # Needs business analysis
    return "quick_insight"          # Simple answer is enough
```

**Interview talking point:** "The orchestrator uses conditional edges in LangGraph. This means the system degrades gracefully — if the SQL agent fails, it still provides a basic response instead of crashing. And simple queries skip expensive agents, keeping response time under 3 seconds."

---

# PART 5: THE STREAMLIT UI — What the User Sees

## Layout Structure

```
┌─────────────────────────────────────────────────────────┐
│  📡 Telecom Customer Intelligence Agent                  │
│  Multi-agent AI system powered by Gemini + LangGraph     │
├──────────┬──────────────────────────────────────────────┤
│          │  [Active Customers] [Resolve Rate] [Cases]    │
│ SIDEBAR  │                                               │
│          │  🗣️ You asked: Compare champion vs challenger  │
│ Agent    │                                               │
│ Diagram  │  ✅ Complete in 8.2s — 3 agents used          │
│          │  🎯 Classifier  🔍 SQL  📊 Strategy           │
│ Example  │                                               │
│ Questions│  ## 📊 Strategic Analysis                     │
│          │  Champion outperforms Challenger by...         │
│ Database │                                               │
│ Schema   │  ### 🔍 Key Findings                          │
│          │  [expandable sections]                         │
│          │                                               │
│          │  ### 🎯 Recommendations                       │
│          │  🔴 [HIGH] Expand Champion to 75%             │
│          │  🟡 [MEDIUM] Test new digital channels        │
│          │                                               │
│          │  🔍 SQL Query & Raw Data [expandable]         │
│          │  SELECT strategy, credit_tier, ...             │
│          │  [data table]                                  │
│          │  [auto-generated chart]                        │
└──────────┴──────────────────────────────────────────────┘
```

## Key UI Features

**1. Agent Badges:** Shows exactly which agents were used (colored pills)

**2. Processing Status:** Real-time updates as each agent runs

**3. Auto-Charts:** For simple queries, the UI automatically detects if the data can be charted and creates a Plotly bar chart

**4. Expandable Sections:** SQL query and raw data are hidden by default for report/strategic views, expanded for simple views

**5. Follow-up Questions:** The Report Agent suggests next questions as clickable buttons

**6. Quick Stats Bar:** Top of the page always shows 4 KPIs (active customers, resolve rate, precollect cases, total churned)

---

# PART 6: THE TECH STACK — What Each Technology Does

| Technology | Role | Why We Chose It |
|-----------|------|----------------|
| **Google Gemini 2.0 Flash** | The LLM brain powering all agents | Free tier (1M tokens/day), fast responses, good at structured JSON output |
| **LangGraph** | Orchestrates multi-agent pipeline | Supports conditional routing, shared state, visual graph representation |
| **Streamlit** | Web UI framework | Fast to build, looks professional, easy deployment, built-in charts |
| **SQLite** | Database | Zero config, single file, portable, perfect for demos |
| **Plotly** | Interactive charts | Professional-looking, interactive (hover, zoom), dark theme support |
| **Pandas** | Data manipulation | Industry standard for DataFrames, what the SQL results come back as |
| **python-dotenv** | Environment variables | Keeps API keys out of code (security best practice) |

---

# PART 7: FILE-BY-FILE BREAKDOWN

```
telecom-customer-intelligence-agent/
│
├── app.py                          # ENTRY POINT — run this to start
│   └── What it does: Sets up Streamlit page, handles user input,
│       calls the orchestrator, renders results with charts
│
├── orchestrator/
│   └── graph.py                    # THE BRAIN — connects all agents
│       └── What it does: Defines the state, builds the LangGraph,
│           implements conditional routing between agents
│
├── agents/
│   ├── sql_analyst.py              # AGENT 1 — natural language to SQL
│   │   └── What it does: Injects schema into prompt, calls Gemini,
│   │       parses JSON response, executes SQL, self-corrects on error
│   │
│   ├── strategy_agent.py           # AGENT 2 — business analysis
│   │   └── What it does: Takes SQL results, fetches additional metrics,
│   │       produces strategic analysis with recommendations
│   │
│   └── report_agent.py             # AGENT 3 — executive reporting
│       └── What it does: Combines data + analysis into polished report
│           with chart recommendations and KPI dashboard
│
├── utils/
│   └── db_utils.py                 # DATABASE HELPER
│       └── What it does: Manages SQLite connections, reads schema,
│           executes queries safely (blocks DROP/DELETE/UPDATE)
│
├── data/
│   └── generate_data.py            # DATA FACTORY
│       └── What it does: Creates all 7 tables with realistic
│           statistical distributions and correlations
│
├── .streamlit/
│   └── config.toml                 # UI THEME
│       └── What it does: Sets T-Mobile magenta color scheme,
│           dark background, sans-serif font
│
├── .env.example                    # API KEY TEMPLATE
├── .gitignore                      # Keeps secrets & junk out of GitHub
├── requirements.txt                # All Python packages needed
└── README.md                       # What recruiters read first
```

---

# PART 8: INTERVIEW Q&A — What They'll Ask

**Q: "Walk me through the architecture."**
A: "It's a multi-agent system with conditional routing. A classifier determines query complexity, then routes through 2-4 specialized agents — SQL generation, business strategy analysis, and report generation — orchestrated by LangGraph. Simple queries hit 2 agents in under 3 seconds; complex ones use all 4 for comprehensive executive reports."

**Q: "Why multi-agent instead of one prompt?"**
A: "Single prompts struggle with complex tasks — they try to do everything at once and quality drops. By splitting responsibilities, each agent has a focused prompt with domain-specific instructions. The SQL agent only thinks about SQL. The strategy agent only thinks about business recommendations. This produces much better results than a monolithic approach."

**Q: "How do you handle errors?"**
A: "Two levels. First, the SQL agent has a self-correction loop — if a query fails, the error message is fed back to the LLM for automatic retry. Second, the orchestrator has graceful degradation — if the strategy agent fails, it still returns the SQL results with a quick insight instead of crashing."

**Q: "How would you scale this for production?"**
A: "Three changes: (1) Replace SQLite with PostgreSQL or Snowflake for real data volumes, (2) Add a caching layer for repeated queries, (3) Switch to async API calls so agents can run in parallel where possible. The architecture itself scales because LangGraph supports distributed execution."

**Q: "Why Gemini instead of GPT-4 or Claude?"**
A: "For a portfolio project, Gemini's free tier made it practical to iterate rapidly without cost concerns. The architecture is LLM-agnostic — swapping to Claude or GPT-4 requires changing 3-4 lines per agent. What matters is the orchestration pattern, not the specific model."

**Q: "Tell me about the Champion/Challenger concept."**
A: "It's A/B testing for collection strategies. The Champion is the current best-performing approach — in our data, it achieves a 28% resolution rate in precollect. The Challenger is a test variant at 18%. The system analyzes which segments benefit from which strategy, helping the business decide when to promote a Challenger to Champion."

---

# PART 9: WHAT MAKES THIS PROJECT STAND OUT

1. **Multi-agent architecture** — Most candidates build single-agent chatbots
2. **Conditional routing** — Dynamic complexity-based routing (not a fixed pipeline)
3. **Self-correcting SQL** — Production-grade error handling with retry loops
4. **Domain expertise** — Telecom collections is a real, specific business domain
5. **Deployable** — Live Streamlit URL, not just a Jupyter notebook
6. **Professional README** — Architecture diagrams, setup instructions, tech decisions documented
7. **Realistic data** — Statistical correlations that produce meaningful insights, not random noise
