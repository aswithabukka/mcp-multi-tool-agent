"""
MCP Client Configuration

Connects to all MCP servers using langchain-mcp-adapters.
Provides tool discovery and a unified interface for the orchestrator.
"""

import os

from langchain_mcp_adapters.client import MultiServerMCPClient

# Server URLs from environment (with defaults for local development)
MCP_SERVERS = {
    "calendar": {
        "transport": "streamable_http",
        "url": os.getenv("CALENDAR_SERVER_URL", "http://localhost:8001/mcp"),
    },
    "email": {
        "transport": "streamable_http",
        "url": os.getenv("EMAIL_SERVER_URL", "http://localhost:8002/mcp"),
    },
    "slack": {
        "transport": "streamable_http",
        "url": os.getenv("SLACK_SERVER_URL", "http://localhost:8003/mcp"),
    },
    "database": {
        "transport": "streamable_http",
        "url": os.getenv("DATABASE_SERVER_URL", "http://localhost:8004/mcp"),
    },
}


def _create_client() -> MultiServerMCPClient:
    """Create a new MCP client instance."""
    return MultiServerMCPClient(MCP_SERVERS)


async def get_mcp_tools() -> list:
    """Get all tools from all MCP servers."""
    client = _create_client()
    return await client.get_tools()


async def get_tool_descriptions_str() -> str:
    """Get formatted tool descriptions for use in agent prompts."""
    tools = await get_mcp_tools()
    lines = []
    for tool in tools:
        name = tool.name
        desc = tool.description or "No description"
        if len(desc) > 200:
            desc = desc[:200] + "..."
        lines.append(f"- {name}: {desc}")
    return "\n".join(lines)


async def get_tools_list() -> list[dict]:
    """Get tool metadata for API/frontend consumption."""
    tools = await get_mcp_tools()
    result = []
    for tool in tools:
        params = {}
        if hasattr(tool, "args_schema") and tool.args_schema is not None:
            try:
                params = tool.args_schema.model_json_schema()
            except Exception:
                pass
        result.append({
            "name": tool.name,
            "description": tool.description or "",
            "parameters": params,
        })
    return result
