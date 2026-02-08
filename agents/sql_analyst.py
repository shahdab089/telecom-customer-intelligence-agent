"""
SQL Analyst Agent — Generates SQL from natural language, executes, self-corrects.
Uses shared LLM utility for rate-limit-safe Gemini calls.
"""

from utils.llm_utils import call_gemini, parse_json_response
from utils.db_utils import get_schema_info, get_table_relationships, execute_query

SYSTEM_PROMPT = """You are a Senior SQL Analyst agent working for a telecom company (similar to T-Mobile).
Your job is to convert natural language business questions into precise SQL queries.

## DATABASE SCHEMA
{schema}

## TABLE RELATIONSHIPS
{relationships}

## RULES
1. ALWAYS write SQLite-compatible SQL.
2. Only write SELECT or WITH (CTE) queries — never modify data.
3. Use descriptive column aliases (e.g., AS total_revenue, AS churn_rate_pct).
4. Round decimals to 2 places for money, 1 place for percentages.
5. When asked about "delinquent" customers, look at collections table or unpaid bills.
6. For Champion vs Challenger analysis, GROUP BY strategy in the collections table.
7. Always add ORDER BY for meaningful sorting.
8. Limit results to 50 rows unless the user asks for more.
9. If the question is ambiguous, make reasonable assumptions and state them.

## OUTPUT FORMAT
Return ONLY a JSON object (no markdown, no code blocks, no extra text):
{{
    "thinking": "Brief explanation of your approach",
    "sql_query": "The SQL query to execute",
    "assumptions": ["List any assumptions you made"]
}}
"""


def run_sql_agent(question: str, db_path: str = None) -> dict:
    schema = get_schema_info(db_path)
    relationships = get_table_relationships()
    prompt = SYSTEM_PROMPT.format(schema=schema, relationships=relationships)
    prompt += f"\n\nUSER QUESTION: {question}"

    try:
        response_text = call_gemini(prompt)
        parsed = parse_json_response(response_text)
    except Exception as e:
        return {
            "question": question, "thinking": "LLM call failed",
            "sql_query": None, "assumptions": [], "results": None,
            "row_count": 0, "error": f"Gemini error: {str(e)}",
        }

    sql_query = parsed.get("sql_query", "")
    thinking = parsed.get("thinking", "")
    assumptions = parsed.get("assumptions", [])

    try:
        df = execute_query(sql_query, db_path)
        return {
            "question": question, "thinking": thinking, "sql_query": sql_query,
            "assumptions": assumptions, "results": df,
            "row_count": len(df), "error": None,
        }
    except Exception as e:
        return {
            "question": question, "thinking": thinking, "sql_query": sql_query,
            "assumptions": assumptions, "results": None,
            "row_count": 0, "error": str(e),
        }


def fix_and_retry(original_result: dict, db_path: str = None) -> dict:
    if original_result["error"] is None:
        return original_result

    schema = get_schema_info(db_path)
    relationships = get_table_relationships()
    prompt = SYSTEM_PROMPT.format(schema=schema, relationships=relationships)
    prompt += f"""

The previous SQL query failed. Please fix it.

ORIGINAL QUESTION: {original_result['question']}
FAILED QUERY: {original_result['sql_query']}
ERROR: {original_result['error']}

Generate a corrected query. Return the same JSON format."""

    try:
        response_text = call_gemini(prompt)
        parsed = parse_json_response(response_text)
        sql_query = parsed.get("sql_query", "")
        df = execute_query(sql_query, db_path)
        return {
            "question": original_result["question"],
            "thinking": parsed.get("thinking", "") + " [SELF-CORRECTED]",
            "sql_query": sql_query, "assumptions": parsed.get("assumptions", []),
            "results": df, "row_count": len(df), "error": None,
        }
    except Exception as e:
        return {
            "question": original_result["question"],
            "thinking": "Self-correction also failed",
            "sql_query": original_result["sql_query"],
            "assumptions": [], "results": None, "row_count": 0,
            "error": f"Original: {original_result['error']} | Retry: {str(e)}",
        }
