"""
Report Generator Agent — Produces executive reports with charts and KPIs.
Uses shared LLM utility for rate-limit-safe Gemini calls.
"""

import json
from utils.llm_utils import call_gemini, parse_json_response

SYSTEM_PROMPT = """You are an expert business report writer for a telecom company's executive leadership.
You transform raw data and analysis into clear, compelling narratives.

## YOUR STYLE
- Lead with the most impactful insight (inverted pyramid)
- Use specific numbers — never vague ("increased 23%", not "increased significantly")
- Compare metrics to make them meaningful ("28% vs 18% for Challenger")
- Keep language professional but not stuffy
- Highlight actions, not just observations

## OUTPUT FORMAT
Return ONLY a JSON object (no markdown, no code blocks):
{{
    "report_title": "A compelling, specific title",
    "executive_summary": "3-4 sentence summary for a VP who has 30 seconds",
    "detailed_narrative": "Full report in markdown format (3-5 paragraphs). Use **bold** for key numbers.",
    "chart_recommendations": [
        {{
            "chart_type": "bar|line|pie|heatmap|scatter|funnel",
            "title": "Chart title",
            "description": "What this chart shows",
            "x_axis": "column or field name",
            "y_axis": "column or field name",
            "group_by": "optional grouping field"
        }}
    ],
    "key_metrics_dashboard": [
        {{
            "metric_name": "Short name",
            "value": "The number/percentage",
            "trend": "UP|DOWN|STABLE",
            "context": "Brief context"
        }}
    ],
    "recommended_next_questions": [
        "Question the user might want to ask next"
    ]
}}
"""


def run_report_agent(sql_results: dict, strategy_analysis: dict, original_question: str) -> dict:
    if sql_results.get("results") is not None and not sql_results["results"].empty:
        data_str = sql_results["results"].to_string(index=False)
    else:
        data_str = "No data results available"

    analysis_str = json.dumps(strategy_analysis.get("analysis", {}), indent=2, default=str)

    prompt = f"""{SYSTEM_PROMPT}

## ORIGINAL QUESTION
{original_question}

## RAW DATA
{data_str}

## STRATEGIC ANALYSIS
{analysis_str}

Generate a polished executive report based on this information."""

    try:
        response_text = call_gemini(prompt)
        parsed = parse_json_response(response_text)
        return {"report": parsed, "error": None}
    except Exception as e:
        return {
            "report": {"report_title": "Report Generation Error",
                       "executive_summary": f"Could not generate report: {str(e)}",
                       "detailed_narrative": "", "chart_recommendations": [],
                       "key_metrics_dashboard": [], "recommended_next_questions": []},
            "error": str(e),
        }


def generate_quick_insight(sql_results: dict, question: str) -> str:
    if sql_results.get("results") is not None and not sql_results["results"].empty:
        data_str = sql_results["results"].head(20).to_string(index=False)
    else:
        return "No data available to generate insights."

    prompt = f"""You are a telecom data analyst. Give a brief, specific 2-3 sentence insight based on the data. Use exact numbers. Be direct.

Question: {question}

Data:
{data_str}

Provide a brief insight."""

    try:
        return call_gemini(prompt)
    except Exception as e:
        return f"Could not generate insight: {str(e)}"
