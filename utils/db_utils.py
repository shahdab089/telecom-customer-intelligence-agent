"""
Database utility module.
Handles SQLite connections, schema introspection, and query execution.
"""

import sqlite3
import pandas as pd
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "telecom_intelligence.db")


def get_connection(db_path: str = None) -> sqlite3.Connection:
    """Get a SQLite connection."""
    path = db_path or DB_PATH
    if not os.path.exists(path):
        raise FileNotFoundError(f"Database not found at {path}. Run data/generate_data.py first.")
    return sqlite3.connect(path)


def get_schema_info(db_path: str = None) -> str:
    """
    Returns a formatted string describing all tables, columns, types,
    and sample values. This is injected into the SQL agent's prompt
    so it knows the database structure.
    """
    conn = get_connection(db_path)
    cursor = conn.cursor()

    # Get all tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = [row[0] for row in cursor.fetchall()]

    schema_parts = []
    for table in tables:
        # Get column info
        cursor.execute(f"PRAGMA table_info({table})")
        columns = cursor.fetchall()

        # Get row count
        cursor.execute(f"SELECT COUNT(*) FROM {table}")
        row_count = cursor.fetchone()[0]

        col_descriptions = []
        for col in columns:
            col_name = col[1]
            col_type = col[2]

            # Get sample distinct values (up to 5)
            try:
                cursor.execute(
                    f"SELECT DISTINCT [{col_name}] FROM {table} WHERE [{col_name}] IS NOT NULL LIMIT 5"
                )
                samples = [str(row[0]) for row in cursor.fetchall()]
                sample_str = ", ".join(samples)
            except Exception:
                sample_str = "N/A"

            col_descriptions.append(f"    - {col_name} ({col_type}): e.g. {sample_str}")

        schema_parts.append(
            f"TABLE: {table} ({row_count:,} rows)\n" + "\n".join(col_descriptions)
        )

    conn.close()
    return "\n\n".join(schema_parts)


def execute_query(query: str, db_path: str = None) -> pd.DataFrame:
    """
    Safely execute a SQL query and return results as a DataFrame.
    Only allows SELECT statements for safety.
    """
    # Basic safety check
    cleaned = query.strip().upper()
    if not cleaned.startswith("SELECT") and not cleaned.startswith("WITH"):
        raise ValueError("Only SELECT and WITH (CTE) queries are allowed for safety.")

    dangerous_keywords = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "CREATE", "TRUNCATE"]
    for kw in dangerous_keywords:
        if kw in cleaned and kw not in ("CREATE"):  # Allow references in column names
            # More precise check — only block if it's a standalone keyword
            import re
            if re.search(rf'\b{kw}\b', cleaned):
                raise ValueError(f"Query contains disallowed keyword: {kw}")

    conn = get_connection(db_path)
    try:
        df = pd.read_sql_query(query, conn)
        return df
    except Exception as e:
        raise RuntimeError(f"Query execution failed: {str(e)}")
    finally:
        conn.close()


def get_table_relationships() -> str:
    """Returns a description of how tables are related (for the SQL agent)."""
    return """
TABLE RELATIONSHIPS:
- customers.plan_id → plans.plan_id
- billing.customer_id → customers.customer_id
- payments.customer_id → customers.customer_id
- payments.bill_id → billing.bill_id
- collections.customer_id → customers.customer_id
- collections.bill_id → billing.bill_id
- interactions.customer_id → customers.customer_id
- churn_events.customer_id → customers.customer_id

KEY BUSINESS RULES:
- A customer can have multiple bills (one per month)
- A bill can have 0 or 1 payment (0 = unpaid)
- A bill can have multiple collection actions across stages
- Collections stages: precollect → early_collect → late_collect
- Strategies: 'Champion' (current best) vs 'Challenger' (test variant)
- data_limit_gb = -1 means unlimited data
- is_active = 0 means customer has churned
"""
