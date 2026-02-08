"""
Multi-Agent Orchestrator (LangGraph)
=====================================
Connects SQL Analyst → Strategy Agent → Report Generator into an
intelligent pipeline with conditional routing.

This is the "conductor" that decides which agents to involve and in what order.
"""

from typing import TypedDict, Optional, Literal
from langgraph.graph import StateGraph, END

from agents.sql_analyst import run_sql_agent, fix_and_retry
from agents.strategy_agent import run_strategy_agent
from agents.report_agent import run_report_agent, generate_quick_insight


# ============================================================
# STATE DEFINITION
# ============================================================
class AgentState(TypedDict):
    """Shared state passed between all agents in the graph."""

    # Input
    user_question: str
    query_type: str  # "simple", "strategic", "full_report"

    # SQL Agent output
    sql_results: Optional[dict]
    sql_error: Optional[str]

    # Strategy Agent output
    strategy_analysis: Optional[dict]

    # Report Agent output
    report: Optional[dict]

    # Quick insight (for simple queries)
    quick_insight: Optional[str]

    # Metadata
    agents_used: list
    total_steps: int


# ============================================================
# CLASSIFIER NODE — decides the query complexity
# ============================================================
def classify_query(state: AgentState) -> AgentState:
    """
    Classify the user's question to determine which agents to involve.

    Simple queries → SQL Agent + Quick Insight (fast)
    Strategic queries → SQL Agent + Strategy Agent (medium)
    Full report queries → All 3 agents (comprehensive)
    """
    question = state["user_question"].lower()

    # Keywords that signal different complexity levels
    strategic_keywords = [
        "champion", "challenger", "strategy", "recommend", "optimize",
        "compare strategies", "which approach", "should we", "a/b test",
        "collection strategy", "treatment", "precollect"
    ]
    report_keywords = [
        "report", "executive summary", "deep dive", "comprehensive",
        "full analysis", "detailed", "present", "dashboard", "overview"
    ]
    simple_keywords = [
        "how many", "count", "total", "average", "what is", "list",
        "show me", "top", "bottom", "highest", "lowest"
    ]

    if any(kw in question for kw in report_keywords):
        query_type = "full_report"
    elif any(kw in question for kw in strategic_keywords):
        query_type = "strategic"
    else:
        query_type = "simple"

    return {
        **state,
        "query_type": query_type,
        "agents_used": ["classifier"],
        "total_steps": 1,
    }


# ============================================================
# SQL ANALYST NODE
# ============================================================
def sql_analyst_node(state: AgentState) -> AgentState:
    """Run the SQL Analyst agent to get data."""
    result = run_sql_agent(state["user_question"])

    # If there's an error, try self-correction
    if result.get("error"):
        result = fix_and_retry(result)

    agents_used = state.get("agents_used", []) + ["sql_analyst"]

    return {
        **state,
        "sql_results": result,
        "sql_error": result.get("error"),
        "agents_used": agents_used,
        "total_steps": state.get("total_steps", 0) + 1,
    }


# ============================================================
# STRATEGY AGENT NODE
# ============================================================
def strategy_agent_node(state: AgentState) -> AgentState:
    """Run the Strategy Agent for business analysis."""
    if state.get("sql_results") and state["sql_results"].get("results") is not None:
        analysis = run_strategy_agent(state["sql_results"], state["user_question"])
    else:
        analysis = {
            "analysis": {"executive_summary": "No data available for strategic analysis."},
            "error": "No SQL results to analyze",
        }

    agents_used = state.get("agents_used", []) + ["strategy_agent"]

    return {
        **state,
        "strategy_analysis": analysis,
        "agents_used": agents_used,
        "total_steps": state.get("total_steps", 0) + 1,
    }


# ============================================================
# REPORT AGENT NODE
# ============================================================
def report_agent_node(state: AgentState) -> AgentState:
    """Run the Report Generator for polished output."""
    report = run_report_agent(
        state.get("sql_results", {}),
        state.get("strategy_analysis", {}),
        state["user_question"],
    )

    agents_used = state.get("agents_used", []) + ["report_agent"]

    return {
        **state,
        "report": report,
        "agents_used": agents_used,
        "total_steps": state.get("total_steps", 0) + 1,
    }


# ============================================================
# QUICK INSIGHT NODE (for simple queries)
# ============================================================
def quick_insight_node(state: AgentState) -> AgentState:
    """Generate a quick insight for simple queries."""
    if state.get("sql_results"):
        insight = generate_quick_insight(state["sql_results"], state["user_question"])
    else:
        insight = "Unable to generate insight — no data available."

    agents_used = state.get("agents_used", []) + ["quick_insight"]

    return {
        **state,
        "quick_insight": insight,
        "agents_used": agents_used,
        "total_steps": state.get("total_steps", 0) + 1,
    }


# ============================================================
# ROUTING FUNCTION
# ============================================================
def route_after_sql(state: AgentState) -> Literal["strategy_agent", "quick_insight"]:
    """Route based on query type after SQL agent runs."""
    if state.get("sql_error") and state["sql_results"].get("results") is None:
        return "quick_insight"  # Graceful degradation

    query_type = state.get("query_type", "simple")
    if query_type in ("strategic", "full_report"):
        return "strategy_agent"
    return "quick_insight"


def route_after_strategy(state: AgentState) -> Literal["report_agent", "__end__"]:
    """Route based on whether a full report is needed."""
    if state.get("query_type") == "full_report":
        return "report_agent"
    return END


# ============================================================
# BUILD THE GRAPH
# ============================================================
def build_agent_graph() -> StateGraph:
    """Construct the LangGraph multi-agent pipeline."""
    workflow = StateGraph(AgentState)

    # Add nodes
    workflow.add_node("classifier", classify_query)
    workflow.add_node("sql_analyst", sql_analyst_node)
    workflow.add_node("strategy_agent", strategy_agent_node)
    workflow.add_node("report_agent", report_agent_node)
    workflow.add_node("quick_insight", quick_insight_node)

    # Set entry point
    workflow.set_entry_point("classifier")

    # Define edges
    workflow.add_edge("classifier", "sql_analyst")

    # Conditional routing after SQL
    workflow.add_conditional_edges(
        "sql_analyst",
        route_after_sql,
        {
            "strategy_agent": "strategy_agent",
            "quick_insight": "quick_insight",
        },
    )

    # Conditional routing after Strategy
    workflow.add_conditional_edges(
        "strategy_agent",
        route_after_strategy,
        {
            "report_agent": "report_agent",
            "__end__": END,
        },
    )

    # Terminal nodes
    workflow.add_edge("report_agent", END)
    workflow.add_edge("quick_insight", END)

    return workflow.compile()


# Singleton compiled graph
agent_graph = build_agent_graph()


def run_pipeline(question: str) -> AgentState:
    """
    Main entry point — run the full multi-agent pipeline.

    Args:
        question: User's natural language question

    Returns:
        Final AgentState with all results
    """
    initial_state: AgentState = {
        "user_question": question,
        "query_type": "simple",
        "sql_results": None,
        "sql_error": None,
        "strategy_analysis": None,
        "report": None,
        "quick_insight": None,
        "agents_used": [],
        "total_steps": 0,
    }

    final_state = agent_graph.invoke(initial_state)
    return final_state
