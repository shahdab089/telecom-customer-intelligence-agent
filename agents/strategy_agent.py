"""
Strategy Agent — Analyzes Champion/Challenger performance, recommends actions.
Uses shared LLM utility for rate-limit-safe Gemini calls.
"""

from utils.llm_utils import call_gemini, parse_json_response
from utils.db_utils import execute_query

SYSTEM_PROMPT = """You are a Senior Collections Strategy Analyst at a major telecom company.
You specialize in Champion/Challenger testing for precollect and collections optimization.

## YOUR EXPERTISE
- Designing and evaluating A/B tests for collection strategies
- Analyzing contact rates, promise-to-pay rates, resolution rates, and roll rates
- Recommending strategy changes based on statistical evidence
- Understanding customer segmentation and risk-based treatment

## CONTEXT
You will receive data results from our SQL analyst showing collection performance metrics.
Your job is to:
1. Analyze the data critically (don't just describe — INTERPRET)
2. Compare Champion vs Challenger performance with statistical thinking
3. Identify which segments benefit most from which strategy
4. Make concrete, actionable recommendations
5. Flag any data quality issues or areas needing deeper analysis

## OUTPUT FORMAT
Return ONLY a JSON object (no markdown, no code blocks):
{{
    "executive_summary": "2-3 sentence high-level finding",
    "key_findings": [
        {{
            "finding": "Clear statement of the finding",
            "evidence": "The data that supports it",
            "impact": "Business impact (revenue, efficiency, etc.)"
        }}
    ],
    "recommendations": [
        {{
            "action": "Specific action to take",
            "priority": "HIGH/MEDIUM/LOW",
            "rationale": "Why this matters",
            "expected_impact": "Quantified if possible"
        }}
    ],
    "risks_and_caveats": ["List any risks or data limitations"],
    "next_steps": ["Concrete next steps for the team"]
}}
"""


def run_strategy_agent(sql_results: dict, original_question: str) -> dict:
    if sql_results.get("results") is not None and not sql_results["results"].empty:
        data_summary = sql_results["results"].to_string(index=False)
        row_count = sql_results["row_count"]
    else:
        data_summary = "No data available"
        row_count = 0

    try:
        additional_context = _get_standard_metrics()
    except Exception:
        additional_context = "Could not fetch additional metrics."

    prompt = f"""{SYSTEM_PROMPT}

## USER'S QUESTION
{original_question}

## SQL QUERY USED
{sql_results.get('sql_query', 'N/A')}

## DATA RESULTS ({row_count} rows)
{data_summary}

## ADDITIONAL CONTEXT
{additional_context}

Analyze this data and provide strategic recommendations."""

    try:
        response_text = call_gemini(prompt)
        parsed = parse_json_response(response_text)
        return {"analysis": parsed, "error": None}
    except Exception as e:
        return {
            "analysis": {"executive_summary": f"Analysis could not be completed: {str(e)}",
                         "key_findings": [], "recommendations": [],
                         "risks_and_caveats": ["Agent encountered an error"], "next_steps": []},
            "error": str(e),
        }


def _get_standard_metrics() -> str:
    queries = {
        "overall_performance": """
            SELECT strategy, COUNT(*) as total_actions,
                ROUND(AVG(CASE WHEN contacted THEN 1.0 ELSE 0.0 END)*100, 1) as contact_rate,
                ROUND(AVG(CASE WHEN resolved THEN 1.0 ELSE 0.0 END)*100, 1) as resolve_rate,
                ROUND(AVG(amount_outstanding), 2) as avg_outstanding
            FROM collections GROUP BY strategy""",
        "by_segment": """
            SELECT strategy, segment, COUNT(*) as cases,
                ROUND(AVG(CASE WHEN resolved THEN 1.0 ELSE 0.0 END)*100, 1) as resolve_rate
            FROM collections GROUP BY strategy, segment ORDER BY segment, strategy""",
        "by_credit_tier": """
            SELECT strategy, credit_tier, COUNT(*) as cases,
                ROUND(AVG(CASE WHEN resolved THEN 1.0 ELSE 0.0 END)*100, 1) as resolve_rate
            FROM collections GROUP BY strategy, credit_tier ORDER BY credit_tier, strategy""",
    }
    parts = []
    for name, query in queries.items():
        try:
            df = execute_query(query)
            parts.append(f"### {name.upper()}\n{df.to_string(index=False)}")
        except Exception as e:
            parts.append(f"### {name.upper()}\nError: {e}")
    return "\n\n".join(parts)
