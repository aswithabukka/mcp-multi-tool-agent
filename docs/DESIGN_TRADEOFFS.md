# Design Tradeoffs & Decisions

This document explains the key architectural decisions in AgentDesk and the alternatives considered.

## 1. MCP vs Direct API Integration

**Decision:** Use Model Context Protocol for all tool integrations.

**Alternatives considered:**
- Direct API calls from the agent
- LangChain tool wrappers
- Custom tool protocol

**Why MCP:**
- **Industry standard** — Adopted by Anthropic, OpenAI, Google, and Microsoft
- **Dynamic tool discovery** — Agent discovers available tools at runtime instead of hardcoding
- **Decoupled architecture** — Tool servers evolve independently of agent logic
- **Interoperability** — Any MCP-compatible client can use our servers
- **Future-proof** — As MCP ecosystem grows, we can plug in community servers

**Tradeoff:** Slight latency overhead from HTTP transport vs in-process function calls. Measured at ~5-10ms per tool call — negligible compared to LLM inference time.

## 2. LangGraph vs CrewAI vs AutoGen

**Decision:** LangGraph for multi-agent orchestration.

**Alternatives considered:**
- **CrewAI** — Higher-level abstraction, but less control over routing and state
- **AutoGen** — Microsoft's framework, but heavier and more opinionated
- **Custom orchestration** — Full control, but reinvents graph execution

**Why LangGraph:**
- Native `langchain-mcp-adapters` integration
- Fine-grained control over conditional routing (clarification, fallback)
- Built-in checkpointing for conversation persistence
- Explicit state management via `StateGraph`
- Good observability with LangSmith (optional)

**Tradeoff:** More boilerplate than CrewAI, but significantly more control over agent behavior.

## 3. Three-Agent Pipeline vs Single ReAct Loop

**Decision:** Separate Planner → Executor → Synthesizer agents.

**Alternative:** Single agent with ReAct (Reasoning + Acting) loop that interleaves thinking and tool calls.

**Why three agents:**
- **Specialization** — Each agent has a focused system prompt and can use different models
- **Parallelism** — Planner outputs independent steps that Executor runs concurrently
- **Observability** — Clear phases make debugging and metrics collection easier
- **Model routing** — Can use reasoning-heavy model for planning, fast model for execution

**Tradeoff:** Slightly higher total LLM cost (3 calls vs potentially fewer in ReAct). But ReAct often makes sequential tool calls that take longer end-to-end.

## 4. Streamable HTTP vs stdio Transport

**Decision:** Streamable HTTP for all MCP servers.

**Alternative:** stdio transport (default in MCP spec).

**Why Streamable HTTP:**
- **Docker-compatible** — Each server is an independent container with a health endpoint
- **Multi-client** — Multiple orchestrator instances can connect simultaneously
- **Monitoring** — HTTP enables health checks, load balancing, and metrics
- **Development** — Servers can be tested independently with curl or MCP Inspector

**Tradeoff:** More infrastructure complexity than stdio. Stdio is simpler for single-user local tools.

## 5. Mock Mode Architecture

**Decision:** Every server supports `MOCK_MODE=true` with realistic synthetic data.

**Why:**
- **Zero-config demos** — Reviewers and interviewers run `docker compose up` without credentials
- **Testing** — Unit tests run without external API dependencies
- **Development** — Iterate on agent logic without burning API quota
- **Data storytelling** — Mock data tells a coherent story about a fictional team

**Implementation:** Environment variable check at the top of each tool function. Mock data loaded from JSON files.

## 6. Draft-Only Email & Read-Only Database

**Decision:** Email server creates drafts only. Database server rejects all write queries.

**Why:**
- **Safety** — AI agents should not perform irreversible actions without human review
- **Trust** — Users trust an agent that shows restraint over one that acts autonomously
- **Industry best practice** — Human-in-the-loop for high-stakes operations
- **Interview signal** — Demonstrates awareness of responsible AI design

## 7. Evaluation Framework Design

**Decision:** F1-score based plan accuracy evaluation with 30 benchmark queries.

**Alternatives:**
- LLM-as-judge evaluation
- Human annotation
- End-to-end response quality scoring

**Why F1 plan accuracy:**
- **Deterministic** — No LLM variance in evaluation (only in the planner being evaluated)
- **Fast** — Runs in minutes, not hours
- **Interpretable** — Clear precision/recall breakdown per query
- **Actionable** — Failed queries directly inform prompt improvements

**Limitation:** Doesn't measure response quality, only tool selection. Future: add LLM-as-judge for synthesis quality.
