"""
Telecom Customer Intelligence Agent — Streamlit UI
====================================================
A multi-agent AI system for telecom customer analytics,
collection strategy optimization, and executive reporting.
Powered by Google Gemini (free), LangGraph, and Streamlit.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import json
import time
import os
from dotenv import load_dotenv

# Load environment variables BEFORE importing agents
load_dotenv()

from orchestrator.graph import run_pipeline
from utils.db_utils import get_schema_info, execute_query

# ============================================================
# PAGE CONFIG
# ============================================================
st.set_page_config(
    page_title="Telecom Customer Intelligence Agent",
    page_icon="📡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# CUSTOM CSS
# ============================================================
st.markdown(
    """
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        background: linear-gradient(90deg, #E20074, #FF6B9D);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0;
    }
    .sub-header {
        font-size: 1rem;
        color: #888;
        margin-top: -10px;
        margin-bottom: 20px;
    }
    .agent-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
        margin: 2px;
    }
    .badge-sql { background: #1E3A5F; color: #4FC3F7; }
    .badge-strategy { background: #3E2723; color: #FFB74D; }
    .badge-report { background: #1B5E20; color: #81C784; }
    .badge-classifier { background: #4A148C; color: #CE93D8; }
</style>
""",
    unsafe_allow_html=True,
)


# ============================================================
# SIDEBAR
# ============================================================
def render_sidebar():
    with st.sidebar:
        st.markdown("## 🧠 Agent Architecture")
        st.markdown(
            """
        ```
        User Question
             │
             ▼
        ┌──────────┐
        │Classifier│
        └────┬─────┘
             ▼
        ┌──────────┐
        │SQL Analyst│
        └────┬─────┘
             │
        ┌────┴────┐
        │         │
        ▼         ▼
    [Simple]  [Strategic]
        │         │
        ▼         ▼
    Quick      Strategy
    Insight    Agent
                  │
             ┌────┴────┐
             ▼         ▼
          [Done]   Report
                   Agent
        ```
        """
        )

        st.markdown("---")
        st.markdown("## 💡 Try These Questions")

        example_questions = [
            "How many active customers do we have by segment?",
            "Compare Champion vs Challenger resolve rates by credit tier",
            "Which collection actions have the highest contact rate in precollect?",
            "Give me a full report on our collection strategy performance",
            "What are the top 5 churn reasons and their revenue impact?",
            "Show me monthly billing trends for the past 12 months",
            "Which customer segments have the highest delinquency rates?",
            "Recommend the best collection strategy for Poor credit customers",
        ]

        for q in example_questions:
            if st.button(q, key=f"ex_{hash(q)}", use_container_width=True):
                st.session_state["selected_question"] = q

        st.markdown("---")
        st.markdown("## 📊 Database Schema")
        with st.expander("View Tables & Columns"):
            try:
                schema = get_schema_info()
                st.code(schema, language="text")
            except Exception as e:
                st.error(f"DB Error: {e}")


# ============================================================
# VISUALIZATION HELPERS
# ============================================================
def create_chart(df: pd.DataFrame, chart_rec: dict) -> go.Figure:
    """Create a Plotly chart based on the report agent's recommendation."""
    chart_type = chart_rec.get("chart_type", "bar")
    title = chart_rec.get("title", "Chart")
    x = chart_rec.get("x_axis", df.columns[0] if len(df.columns) > 0 else None)
    y = chart_rec.get("y_axis", df.columns[1] if len(df.columns) > 1 else None)
    group = chart_rec.get("group_by")

    available_cols = list(df.columns)
    if x and x not in available_cols:
        x = available_cols[0] if available_cols else None
    if y and y not in available_cols:
        y = available_cols[1] if len(available_cols) > 1 else available_cols[0]

    try:
        if chart_type == "bar":
            fig = px.bar(df, x=x, y=y, color=group, title=title, barmode="group")
        elif chart_type == "line":
            fig = px.line(df, x=x, y=y, color=group, title=title, markers=True)
        elif chart_type == "pie":
            fig = px.pie(df, names=x, values=y, title=title)
        elif chart_type == "heatmap":
            fig = px.density_heatmap(df, x=x, y=y, title=title)
        elif chart_type == "scatter":
            fig = px.scatter(df, x=x, y=y, color=group, title=title)
        elif chart_type == "funnel":
            fig = px.funnel(df, x=y, y=x, title=title)
        else:
            fig = px.bar(df, x=x, y=y, title=title)

        fig.update_layout(
            template="plotly_dark",
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#FFFFFF"),
            title_font_size=16,
        )
        return fig
    except Exception as e:
        st.warning(f"Could not create {chart_type} chart: {e}")
        return None


def render_metrics_dashboard(metrics: list):
    """Render key metrics as cards."""
    cols = st.columns(min(len(metrics), 4))
    for i, metric in enumerate(metrics):
        with cols[i % len(cols)]:
            trend = metric.get("trend", "STABLE")
            delta_color = "normal" if trend == "UP" else "inverse" if trend == "DOWN" else "off"
            st.metric(
                label=metric.get("metric_name", "Metric"),
                value=metric.get("value", "N/A"),
                delta=trend,
                delta_color=delta_color,
                help=metric.get("context", ""),
            )


def render_agent_badges(agents_used: list):
    """Show which agents were involved in the response."""
    badge_map = {
        "classifier": ("🎯 Classifier", "badge-classifier"),
        "sql_analyst": ("🔍 SQL Analyst", "badge-sql"),
        "strategy_agent": ("📊 Strategy Agent", "badge-strategy"),
        "report_agent": ("📝 Report Generator", "badge-report"),
        "quick_insight": ("⚡ Quick Insight", "badge-sql"),
    }
    badges_html = ""
    for agent in agents_used:
        if agent in badge_map:
            label, css_class = badge_map[agent]
            badges_html += f'<span class="agent-badge {css_class}">{label}</span> '
    st.markdown(f"**Agents Used:** {badges_html}", unsafe_allow_html=True)


# ============================================================
# MAIN DISPLAY
# ============================================================
def display_results(result: dict):
    """Render the pipeline results in a structured layout."""

    render_agent_badges(result.get("agents_used", []))
    st.markdown(f"*Pipeline completed in {result.get('total_steps', 0)} steps*")
    st.markdown("---")

    query_type = result.get("query_type", "simple")

    # ---- FULL REPORT MODE ----
    if query_type == "full_report" and result.get("report"):
        report = result["report"].get("report", {})

        st.markdown(f"## 📋 {report.get('report_title', 'Analysis Report')}")
        st.info(report.get("executive_summary", ""))

        metrics = report.get("key_metrics_dashboard", [])
        if metrics:
            st.markdown("### 📊 Key Metrics")
            render_metrics_dashboard(metrics)

        narrative = report.get("detailed_narrative", "")
        if narrative:
            st.markdown("### 📖 Detailed Analysis")
            st.markdown(narrative)

        chart_recs = report.get("chart_recommendations", [])
        if chart_recs and result.get("sql_results", {}).get("results") is not None:
            st.markdown("### 📈 Visualizations")
            df = result["sql_results"]["results"]
            for rec in chart_recs:
                fig = create_chart(df, rec)
                if fig:
                    st.plotly_chart(fig, use_container_width=True)

        if result.get("strategy_analysis"):
            analysis = result["strategy_analysis"].get("analysis", {})
            recs = analysis.get("recommendations", [])
            if recs:
                st.markdown("### 🎯 Recommendations")
                for rec in recs:
                    priority = rec.get("priority", "MEDIUM")
                    icon = "🔴" if priority == "HIGH" else "🟡" if priority == "MEDIUM" else "🟢"
                    with st.expander(f"{icon} [{priority}] {rec.get('action', '')}", expanded=priority == "HIGH"):
                        st.write(f"**Rationale:** {rec.get('rationale', '')}")
                        st.write(f"**Expected Impact:** {rec.get('expected_impact', '')}")

        next_qs = report.get("recommended_next_questions", [])
        if next_qs:
            st.markdown("### 💡 Suggested Follow-up Questions")
            for q in next_qs:
                if st.button(f"→ {q}", key=f"next_{hash(q)}"):
                    st.session_state["selected_question"] = q
                    st.rerun()

    # ---- STRATEGIC MODE ----
    elif query_type == "strategic" and result.get("strategy_analysis"):
        analysis = result["strategy_analysis"].get("analysis", {})

        st.markdown("## 📊 Strategic Analysis")
        st.info(analysis.get("executive_summary", ""))

        findings = analysis.get("key_findings", [])
        if findings:
            st.markdown("### 🔍 Key Findings")
            for f in findings:
                with st.expander(f.get("finding", "Finding"), expanded=True):
                    st.write(f"**Evidence:** {f.get('evidence', '')}")
                    st.write(f"**Impact:** {f.get('impact', '')}")

        recs = analysis.get("recommendations", [])
        if recs:
            st.markdown("### 🎯 Recommendations")
            for rec in recs:
                priority = rec.get("priority", "MEDIUM")
                icon = "🔴" if priority == "HIGH" else "🟡" if priority == "MEDIUM" else "🟢"
                st.markdown(f"{icon} **[{priority}]** {rec.get('action', '')}")
                st.caption(rec.get("rationale", ""))

    # ---- SIMPLE MODE ----
    else:
        if result.get("quick_insight"):
            st.markdown("### 💡 Insight")
            st.markdown(result["quick_insight"])

    # ---- ALWAYS SHOW: SQL & Data ----
    if result.get("sql_results"):
        sql_res = result["sql_results"]

        with st.expander("🔍 SQL Query & Raw Data", expanded=query_type == "simple"):
            if sql_res.get("thinking"):
                st.caption(f"**Thinking:** {sql_res['thinking']}")

            if sql_res.get("sql_query"):
                st.code(sql_res["sql_query"], language="sql")

            if sql_res.get("assumptions"):
                st.caption(f"**Assumptions:** {', '.join(sql_res['assumptions'])}")

            if sql_res.get("results") is not None and not sql_res["results"].empty:
                st.dataframe(sql_res["results"], use_container_width=True)
                st.caption(f"{sql_res['row_count']} rows returned")

                # Auto-chart for simple queries
                if query_type == "simple":
                    df = sql_res["results"]
                    if len(df.columns) >= 2 and len(df) <= 30:
                        numeric_cols = df.select_dtypes(include="number").columns.tolist()
                        non_numeric = [c for c in df.columns if c not in numeric_cols]
                        if numeric_cols and non_numeric:
                            fig = px.bar(
                                df, x=non_numeric[0], y=numeric_cols[0],
                                title=f"{numeric_cols[0]} by {non_numeric[0]}",
                            )
                            fig.update_layout(
                                template="plotly_dark",
                                plot_bgcolor="rgba(0,0,0,0)",
                                paper_bgcolor="rgba(0,0,0,0)",
                            )
                            st.plotly_chart(fig, use_container_width=True)

            elif sql_res.get("error"):
                st.error(f"Query Error: {sql_res['error']}")


# ============================================================
# MAIN APP
# ============================================================
def main():
    render_sidebar()

    st.markdown('<p class="main-header">📡 Telecom Customer Intelligence Agent</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="sub-header">Multi-agent AI system powered by Gemini + LangGraph — Customer analytics, collection strategy optimization & executive reporting</p>',
        unsafe_allow_html=True,
    )

    # Check for API key
    if not os.getenv("GOOGLE_API_KEY"):
        st.error("⚠️ GOOGLE_API_KEY not found!")
        st.markdown(
            """
            **Setup in 30 seconds:**
            1. Go to [aistudio.google.com/apikey](https://aistudio.google.com/apikey)
            2. Click **Create API Key**
            3. Create a `.env` file in the project root:
            ```
            GOOGLE_API_KEY=AIza...your-key-here
            ```
            4. Restart the app
            """
        )
        st.stop()

    # Check for database
    db_path = os.path.join(os.path.dirname(__file__), "telecom_intelligence.db")
    if not os.path.exists(db_path):
        st.warning("⏳ Database not found. Generating synthetic data...")
        os.system("python data/generate_data.py")
        st.rerun()

    # Quick stats bar
    try:
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            r = execute_query("SELECT COUNT(*) as n FROM customers WHERE is_active = 1")
            st.metric("Active Customers", f"{r.iloc[0]['n']:,}")
        with col2:
            r = execute_query("SELECT ROUND(AVG(CASE WHEN resolved THEN 1.0 ELSE 0.0 END)*100,1) as r FROM collections")
            st.metric("Overall Resolve Rate", f"{r.iloc[0]['r']}%")
        with col3:
            r = execute_query("SELECT COUNT(*) as n FROM collections WHERE stage='precollect'")
            st.metric("Precollect Cases", f"{r.iloc[0]['n']:,}")
        with col4:
            r = execute_query("SELECT COUNT(*) as n FROM churn_events")
            st.metric("Total Churned", f"{r.iloc[0]['n']:,}")
    except Exception:
        pass

    st.markdown("---")

    # Input
    selected = st.session_state.pop("selected_question", None)
    question = st.chat_input("Ask anything about your telecom customers...") or selected

    if question:
        st.markdown(f"**🗣️ You asked:** {question}")

        with st.spinner("🧠 Agents are working..."):
            status = st.status("Processing your question...", expanded=True)

            status.write("🎯 Classifying question complexity...")
            time.sleep(0.2)
            status.write("🔍 SQL Analyst generating query...")

            start = time.time()
            try:
                result = run_pipeline(question)
                elapsed = time.time() - start

                agents = result.get("agents_used", [])
                if "strategy_agent" in agents:
                    status.write("📊 Strategy Agent analyzing patterns...")
                if "report_agent" in agents:
                    status.write("📝 Report Generator creating narrative...")

                status.update(label=f"✅ Complete in {elapsed:.1f}s — {len(agents)} agents used", state="complete")
            except Exception as e:
                status.update(label="❌ Error", state="error")
                st.error(f"Pipeline error: {str(e)}")
                st.exception(e)
                return

        display_results(result)


if __name__ == "__main__":
    main()
