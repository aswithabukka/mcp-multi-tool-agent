"""
PostgreSQL Database MCP Server
Provides read-only SQL access via MCP protocol.
SAFETY: Only SELECT queries allowed — INSERT/UPDATE/DELETE/DROP are rejected.
Transport: Streamable HTTP (port 8004)
"""

import os
import re
from typing import Optional

from mcp.server.fastmcp import FastMCP

from servers.config import MOCK_MODE

mcp = FastMCP(
    "Database Server",
    instructions="Read-only access to PostgreSQL database for querying company analytics data",
    host="0.0.0.0",
    port=8004,
)

# ---------------------------------------------------------------------------
# Safety: SQL validation
# ---------------------------------------------------------------------------

_FORBIDDEN_PATTERNS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|TRUNCATE|GRANT|REVOKE|EXEC|EXECUTE)\b",
    re.IGNORECASE,
)


def _validate_sql(sql: str) -> str | None:
    """Validate that a SQL query is read-only. Returns error message if invalid."""
    stripped = sql.strip().rstrip(";")
    if _FORBIDDEN_PATTERNS.search(stripped):
        return (
            "Query rejected: only SELECT queries are allowed. "
            "INSERT, UPDATE, DELETE, DROP, and other write operations are not permitted."
        )
    if not stripped.upper().startswith("SELECT") and not stripped.upper().startswith("WITH"):
        return "Query rejected: only SELECT and WITH (CTE) queries are allowed."
    return None


# ---------------------------------------------------------------------------
# Mock database (in-memory for demo mode)
# ---------------------------------------------------------------------------

# Pre-loaded mock data for when PostgreSQL isn't available
_MOCK_SCHEMA = {
    "departments": {
        "columns": [
            {"name": "id", "type": "SERIAL", "constraint": "PRIMARY KEY"},
            {"name": "name", "type": "VARCHAR(100)", "constraint": "NOT NULL"},
            {"name": "head", "type": "VARCHAR(100)", "constraint": ""},
            {"name": "budget", "type": "DECIMAL(12,2)", "constraint": ""},
            {"name": "created_at", "type": "TIMESTAMP", "constraint": "DEFAULT NOW()"},
        ],
        "row_count": 5,
    },
    "employees": {
        "columns": [
            {"name": "id", "type": "SERIAL", "constraint": "PRIMARY KEY"},
            {"name": "name", "type": "VARCHAR(100)", "constraint": "NOT NULL"},
            {"name": "email", "type": "VARCHAR(150)", "constraint": "UNIQUE NOT NULL"},
            {"name": "department_id", "type": "INTEGER", "constraint": "REFERENCES departments(id)"},
            {"name": "role", "type": "VARCHAR(100)", "constraint": ""},
            {"name": "hire_date", "type": "DATE", "constraint": ""},
            {"name": "is_active", "type": "BOOLEAN", "constraint": "DEFAULT true"},
        ],
        "row_count": 10,
    },
    "projects": {
        "columns": [
            {"name": "id", "type": "SERIAL", "constraint": "PRIMARY KEY"},
            {"name": "name", "type": "VARCHAR(200)", "constraint": "NOT NULL"},
            {"name": "description", "type": "TEXT", "constraint": ""},
            {"name": "department_id", "type": "INTEGER", "constraint": "REFERENCES departments(id)"},
            {"name": "lead_id", "type": "INTEGER", "constraint": "REFERENCES employees(id)"},
            {"name": "status", "type": "VARCHAR(50)", "constraint": "DEFAULT 'active'"},
            {"name": "priority", "type": "VARCHAR(20)", "constraint": "DEFAULT 'medium'"},
            {"name": "start_date", "type": "DATE", "constraint": ""},
            {"name": "target_end_date", "type": "DATE", "constraint": ""},
        ],
        "row_count": 7,
    },
    "tasks": {
        "columns": [
            {"name": "id", "type": "SERIAL", "constraint": "PRIMARY KEY"},
            {"name": "title", "type": "VARCHAR(300)", "constraint": "NOT NULL"},
            {"name": "project_id", "type": "INTEGER", "constraint": "REFERENCES projects(id)"},
            {"name": "assignee_id", "type": "INTEGER", "constraint": "REFERENCES employees(id)"},
            {"name": "status", "type": "VARCHAR(50)", "constraint": "DEFAULT 'todo'"},
            {"name": "priority", "type": "VARCHAR(20)", "constraint": "DEFAULT 'medium'"},
            {"name": "story_points", "type": "INTEGER", "constraint": ""},
            {"name": "sprint", "type": "VARCHAR(50)", "constraint": ""},
            {"name": "completed_at", "type": "TIMESTAMP", "constraint": ""},
        ],
        "row_count": 23,
    },
    "meetings": {
        "columns": [
            {"name": "id", "type": "SERIAL", "constraint": "PRIMARY KEY"},
            {"name": "title", "type": "VARCHAR(200)", "constraint": "NOT NULL"},
            {"name": "meeting_date", "type": "DATE", "constraint": "NOT NULL"},
            {"name": "duration_minutes", "type": "INTEGER", "constraint": ""},
            {"name": "organizer_id", "type": "INTEGER", "constraint": "REFERENCES employees(id)"},
            {"name": "attendee_count", "type": "INTEGER", "constraint": ""},
            {"name": "meeting_type", "type": "VARCHAR(50)", "constraint": ""},
        ],
        "row_count": 35,
    },
}

_MOCK_QUERY_RESULTS = {
    "task_summary": {
        "columns": ["status", "count", "total_story_points"],
        "rows": [
            ["completed", 12, 42],
            ["in_progress", 5, 20],
            ["todo", 6, 15],
        ],
    },
    "meeting_count_february": {
        "columns": ["total_meetings", "total_hours"],
        "rows": [[35, 22.5]],
    },
    "completed_tasks_february": {
        "columns": ["total_completed", "total_points"],
        "rows": [[12, 42]],
    },
    "department_summary": {
        "columns": ["department", "head", "employee_count", "budget"],
        "rows": [
            ["Engineering", "Priya Sharma", 5, 500000.00],
            ["Product", "Sarah Chen", 2, 200000.00],
            ["Design", "Mike Torres", 1, 150000.00],
            ["Data Science", "Rachel Kim", 2, 300000.00],
            ["Operations", "David Park", 1, 250000.00],
        ],
    },
    "active_projects": {
        "columns": ["project", "lead", "status", "priority", "start_date", "target_end_date"],
        "rows": [
            ["Feature X", "Aswitha Bukka", "active", "high", "2026-02-01", "2026-04-15"],
            ["API Gateway", "John Lee", "active", "high", "2026-02-15", "2026-05-01"],
            ["Dashboard v2", "Mike Torres", "active", "medium", "2026-01-15", "2026-03-30"],
            ["Data Pipeline v2", "Lisa Wang", "active", "medium", "2026-02-01", "2026-05-15"],
            ["Security Audit", "Rachel Kim", "active", "high", "2026-02-15", "2026-03-15"],
        ],
    },
}


def _mock_query(sql: str) -> dict:
    """Run a mock query — returns pre-computed results for common queries."""
    sql_lower = sql.lower()

    if "count" in sql_lower and "tasks" in sql_lower and "status" in sql_lower:
        return _MOCK_QUERY_RESULTS["task_summary"]
    if "count" in sql_lower and "meetings" in sql_lower:
        return _MOCK_QUERY_RESULTS["meeting_count_february"]
    if "count" in sql_lower and "tasks" in sql_lower and "completed" in sql_lower:
        return _MOCK_QUERY_RESULTS["completed_tasks_february"]
    if "departments" in sql_lower and ("employees" in sql_lower or "count" in sql_lower):
        return _MOCK_QUERY_RESULTS["department_summary"]
    if "projects" in sql_lower and ("active" in sql_lower or "status" in sql_lower):
        return _MOCK_QUERY_RESULTS["active_projects"]

    # Generic fallback — return schema info
    for table in _MOCK_SCHEMA:
        if table in sql_lower:
            schema = _MOCK_SCHEMA[table]
            return {
                "columns": [c["name"] for c in schema["columns"]],
                "rows": [],
                "note": f"Mock mode: returning empty result. Table '{table}' has {schema['row_count']} rows in the full database.",
            }

    return {
        "columns": [],
        "rows": [],
        "note": "Mock mode: query not matched to pre-computed results. Run with a real PostgreSQL database for full query support.",
    }


# ---------------------------------------------------------------------------
# Real database connection
# ---------------------------------------------------------------------------

_pool = None


async def _get_pool():
    global _pool
    if _pool is not None:
        return _pool

    import asyncpg

    _pool = await asyncpg.create_pool(
        os.getenv("DATABASE_URL", "postgresql://agent:agent_dev@localhost:5432/agentdesk"),
        min_size=2,
        max_size=10,
    )
    return _pool


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------

@mcp.tool()
async def query(sql: str) -> dict:
    """
    Execute a read-only SQL query and return results.
    Only SELECT and WITH (CTE) queries are allowed.

    Args:
        sql: SQL query (SELECT only — INSERT/UPDATE/DELETE/DROP are rejected)

    Returns:
        Query results with column names and rows
    """
    error = _validate_sql(sql)
    if error:
        return {"error": error}

    if MOCK_MODE:
        return _mock_query(sql)

    pool = await _get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(sql)
        if not rows:
            return {"columns": [], "rows": []}
        columns = list(rows[0].keys())
        return {
            "columns": columns,
            "rows": [[_serialize_value(row[col]) for col in columns] for row in rows],
        }


def _serialize_value(val):
    """Convert database values to JSON-serializable types."""
    if val is None:
        return None
    if isinstance(val, (int, float, str, bool)):
        return val
    return str(val)


@mcp.tool()
async def get_table_schema(table_name: str) -> dict:
    """
    Get column names, types, and constraints for a table.

    Args:
        table_name: Name of the database table

    Returns:
        Table schema with column details
    """
    if MOCK_MODE:
        schema = _MOCK_SCHEMA.get(table_name)
        if schema:
            return {"table": table_name, "columns": schema["columns"], "row_count": schema["row_count"]}
        return {"error": f"Table '{table_name}' not found"}

    pool = await _get_pool()
    async with pool.acquire() as conn:
        cols = await conn.fetch(
            """
            SELECT column_name, data_type, is_nullable, column_default
            FROM information_schema.columns
            WHERE table_name = $1 AND table_schema = 'public'
            ORDER BY ordinal_position
            """,
            table_name,
        )
        if not cols:
            return {"error": f"Table '{table_name}' not found"}
        count = await conn.fetchval(f'SELECT COUNT(*) FROM "{table_name}"')
        return {
            "table": table_name,
            "columns": [
                {
                    "name": c["column_name"],
                    "type": c["data_type"],
                    "nullable": c["is_nullable"] == "YES",
                    "default": c["column_default"],
                }
                for c in cols
            ],
            "row_count": count,
        }


@mcp.tool()
async def list_tables() -> list[dict]:
    """
    List all tables in the database.

    Returns:
        List of tables with name and row count
    """
    if MOCK_MODE:
        return [
            {"name": name, "row_count": info["row_count"]}
            for name, info in _MOCK_SCHEMA.items()
        ]

    pool = await _get_pool()
    async with pool.acquire() as conn:
        tables = await conn.fetch(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
            ORDER BY table_name
            """
        )
        results = []
        for t in tables:
            name = t["table_name"]
            count = await conn.fetchval(f'SELECT COUNT(*) FROM "{name}"')
            results.append({"name": name, "row_count": count})
        return results


@mcp.tool()
async def get_sample_data(table_name: str, limit: int = 5) -> dict:
    """
    Preview rows from a database table.

    Args:
        table_name: Name of the table to preview
        limit: Number of rows to return (default: 5, max: 20)

    Returns:
        Sample rows with column names
    """
    limit = min(limit, 20)

    if MOCK_MODE:
        schema = _MOCK_SCHEMA.get(table_name)
        if not schema:
            return {"error": f"Table '{table_name}' not found"}
        return {
            "table": table_name,
            "columns": [c["name"] for c in schema["columns"]],
            "rows": [],
            "note": f"Mock mode: use a real database for sample data. Table has {schema['row_count']} rows.",
        }

    # Validate table name to prevent injection
    if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", table_name):
        return {"error": "Invalid table name"}

    pool = await _get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(f'SELECT * FROM "{table_name}" LIMIT {limit}')
        if not rows:
            return {"table": table_name, "columns": [], "rows": []}
        columns = list(rows[0].keys())
        return {
            "table": table_name,
            "columns": columns,
            "rows": [[_serialize_value(row[col]) for col in columns] for row in rows],
        }


@mcp.tool()
async def describe_database() -> dict:
    """
    Get a full overview of the database schema — all tables with their columns and row counts.

    Returns:
        Complete database schema
    """
    tables = await list_tables()
    schema = {}
    for table in tables:
        details = await get_table_schema(table["name"])
        schema[table["name"]] = details
    return {"database": "agentdesk", "tables": schema}


# ---------------------------------------------------------------------------
# Resources
# ---------------------------------------------------------------------------

@mcp.resource("database://schema")
async def get_schema_resource() -> str:
    """Complete database schema as structured text."""
    db = await describe_database()
    lines = ["AgentDesk Database Schema", "=" * 40, ""]
    for table_name, info in db["tables"].items():
        lines.append(f"Table: {table_name} ({info.get('row_count', '?')} rows)")
        for col in info.get("columns", []):
            constraint = col.get("constraint", col.get("default", ""))
            lines.append(f"  - {col['name']}: {col['type']} {constraint}".strip())
        lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    mcp.run(transport="streamable-http")
