"""Pydantic request/response models for the AgentDesk API."""

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """User chat message."""
    message: str = Field(..., description="User's natural language query", min_length=1)
    session_id: str = Field(
        default="default",
        description="Session ID for conversation persistence",
    )


class PlanStep(BaseModel):
    """A single step in the agent's execution plan."""
    step: int
    tool: str
    params: dict = {}
    depends_on: list[int] = []
    description: str = ""


class ToolCallResult(BaseModel):
    """Result from a single tool call."""
    step: int
    tool: str
    status: str
    result: dict | list | str | None = None
    error: str | None = None
    latency_ms: int = 0


class ChatResponse(BaseModel):
    """Full agent response."""
    response: str = Field(..., description="Final synthesized response")
    plan: list[PlanStep] = Field(default_factory=list, description="Execution plan")
    tool_results: list[ToolCallResult] = Field(
        default_factory=list, description="Individual tool call results"
    )
    tool_call_log: list[dict] = Field(
        default_factory=list, description="Observability log"
    )
    session_id: str = "default"


class ToolInfo(BaseModel):
    """MCP tool metadata."""
    name: str
    description: str
    parameters: dict = {}


class HealthStatus(BaseModel):
    """Health status for an MCP server."""
    server: str
    url: str
    status: str  # "healthy" | "unhealthy"
    latency_ms: int | None = None
    error: str | None = None


class MetricsResponse(BaseModel):
    """Aggregated metrics."""
    total_queries: int = 0
    total_tool_calls: int = 0
    avg_latency_ms: float = 0.0
    error_rate: float = 0.0
    tool_call_counts: dict[str, int] = {}
    recent_calls: list[dict] = []
