"""Tests for the Database MCP server."""

import os
import pytest

os.environ["MOCK_MODE"] = "true"

from servers.database_server import (
    query,
    get_table_schema,
    list_tables,
    get_sample_data,
    describe_database,
    _validate_sql,
    get_schema_resource,
)


class TestSqlValidation:
    """Test the SQL safety validation."""

    def test_select_allowed(self):
        assert _validate_sql("SELECT * FROM tasks") is None

    def test_with_cte_allowed(self):
        assert _validate_sql("WITH t AS (SELECT 1) SELECT * FROM t") is None

    def test_insert_rejected(self):
        result = _validate_sql("INSERT INTO tasks (title) VALUES ('hack')")
        assert result is not None
        assert "rejected" in result

    def test_update_rejected(self):
        result = _validate_sql("UPDATE tasks SET title='hack'")
        assert result is not None

    def test_delete_rejected(self):
        result = _validate_sql("DELETE FROM tasks")
        assert result is not None

    def test_drop_rejected(self):
        result = _validate_sql("DROP TABLE tasks")
        assert result is not None

    def test_alter_rejected(self):
        result = _validate_sql("ALTER TABLE tasks ADD COLUMN x TEXT")
        assert result is not None

    def test_truncate_rejected(self):
        result = _validate_sql("TRUNCATE tasks")
        assert result is not None

    def test_non_select_rejected(self):
        result = _validate_sql("SHOW TABLES")
        assert result is not None


@pytest.mark.asyncio
async def test_query_valid():
    """Should execute a valid SELECT query in mock mode."""
    result = await query("SELECT COUNT(*) FROM tasks WHERE status = 'completed'")
    assert isinstance(result, dict)
    assert "columns" in result


@pytest.mark.asyncio
async def test_query_rejected():
    """Should reject write operations."""
    result = await query("INSERT INTO tasks (title) VALUES ('test')")
    assert "error" in result


@pytest.mark.asyncio
async def test_query_department_summary():
    """Should return department summary for matching query."""
    result = await query(
        "SELECT d.name, COUNT(e.id) FROM departments d JOIN employees e ON d.id = e.department_id GROUP BY d.name"
    )
    assert isinstance(result, dict)
    assert "columns" in result


@pytest.mark.asyncio
async def test_query_active_projects():
    """Should return active projects for matching query."""
    result = await query("SELECT * FROM projects WHERE status = 'active'")
    assert isinstance(result, dict)


@pytest.mark.asyncio
async def test_get_table_schema():
    """Should return schema for existing table."""
    schema = await get_table_schema("tasks")
    assert schema["table"] == "tasks"
    assert len(schema["columns"]) > 0
    col_names = [c["name"] for c in schema["columns"]]
    assert "title" in col_names
    assert "status" in col_names


@pytest.mark.asyncio
async def test_get_table_schema_not_found():
    """Should return error for non-existent table."""
    result = await get_table_schema("nonexistent_table")
    assert "error" in result


@pytest.mark.asyncio
async def test_list_tables():
    """Should return all tables."""
    tables = await list_tables()
    assert isinstance(tables, list)
    assert len(tables) == 5
    table_names = [t["name"] for t in tables]
    assert "departments" in table_names
    assert "employees" in table_names
    assert "tasks" in table_names
    assert "projects" in table_names
    assert "meetings" in table_names


@pytest.mark.asyncio
async def test_get_sample_data():
    """Should return sample data for a table."""
    result = await get_sample_data("employees", limit=3)
    assert result["table"] == "employees"
    assert "columns" in result


@pytest.mark.asyncio
async def test_get_sample_data_not_found():
    """Should return error for non-existent table."""
    result = await get_sample_data("nonexistent")
    assert "error" in result


@pytest.mark.asyncio
async def test_describe_database():
    """Should return full database schema."""
    db = await describe_database()
    assert db["database"] == "agentdesk"
    assert "tasks" in db["tables"]
    assert "employees" in db["tables"]


@pytest.mark.asyncio
async def test_schema_resource():
    """Should return formatted schema text."""
    schema = await get_schema_resource()
    assert isinstance(schema, str)
    assert "tasks" in schema
    assert "employees" in schema
