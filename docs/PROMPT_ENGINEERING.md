# Prompt Engineering Documentation

This document explains the design decisions behind each agent's system prompt.

## Planner Agent Prompt

**File:** `orchestrator/prompts/planner_prompt.py`

### Design Principles

1. **Structured output** — The planner outputs a JSON array of steps, not free text. This ensures the Executor can parse plans reliably without fragile string parsing.

2. **Few-shot examples** — Three examples teach the model the decomposition pattern:
   - Cross-tool query (meeting prep) — shows parallel tool selection
   - Database query — shows SQL generation within plans
   - Simple query — shows minimal planning for direct questions

3. **Dynamic tool injection** — Tool descriptions are injected via `{tool_descriptions}` at runtime. This means the planner automatically adapts when MCP servers add/remove tools.

4. **Parallelism instruction** — Explicit rule: "steps with no dependencies should have empty `depends_on`." This encourages the model to maximize parallel execution.

5. **Clarification escape hatch** — If the query is ambiguous, the planner can respond with `clarification_needed: true` instead of guessing. Better to ask than to waste tool calls.

### Prompt Structure

```
System context → Available tools → Task description → Output format → Rules → Examples → User query
```

This follows the "context → task → format" pattern that produces the most reliable structured output from Claude.

### Key Decisions

- **JSON-only output** — No markdown, no explanation. Forces clean parsing.
- **Tool name format** — Uses `server_toolname` (e.g., `calendar_search_events`) matching the actual MCP tool names.
- **Synthesis step required** — Every plan ends with a `synthesize` step. This ensures the Synthesizer always runs.

## Executor Agent Prompt

**File:** `orchestrator/prompts/executor_prompt.py`

### Design Principles

The Executor prompt is intentionally minimal. The Executor's job is mechanical — call tools as specified in the plan.

1. **No creativity** — "Do not modify the plan. Do not skip steps."
2. **Error recording** — "If a tool call fails, record the error and continue."
3. **Tool awareness** — Available tools are injected for reference.

### Why Minimal?

The Executor doesn't need LLM reasoning. In practice, it uses code (not an LLM) to call tools. The prompt exists as documentation and as a fallback if we switch to LLM-based execution.

## Synthesizer Agent Prompt

**File:** `orchestrator/prompts/synthesizer_prompt.py`

### Design Principles

1. **Source attribution** — Every piece of information must cite which tool provided it (Calendar, Email, Slack, Database). This builds trust and auditability.

2. **Action-oriented** — "Highlight action items." Productivity agents must drive outcomes, not just report data.

3. **Adaptive formatting** — Different query types get different output styles:
   - Meeting prep → structured brief with talking points
   - Data queries → metrics summary with insights
   - Email follow-ups → list of drafts with descriptions

4. **Honesty about gaps** — "If a tool returned no results or an error, say so." Don't hallucinate missing data.

5. **Icon-based source markers** — Uses emoji markers for quick scanning:
   - 📅 Calendar, 📧 Email, 💬 Slack, 🗄️ Database

### Temperature Setting

The Synthesizer uses `temperature=0.3` (vs `0` for the Planner). This allows slightly more creative formatting and natural language while keeping responses focused.

## Prompt Iteration Process

1. **Start with explicit instructions** — Tell the model exactly what to do
2. **Add few-shot examples** — Show, don't just tell
3. **Test against benchmark** — Run `scripts/eval.py` to measure accuracy
4. **Refine based on failures** — Analyze which queries produce wrong plans
5. **A/B test temperature** — Find the sweet spot for each agent's task

## Common Patterns Used

| Pattern | Where Used | Purpose |
|---------|-----------|---------|
| JSON-only output | Planner | Reliable parsing |
| Few-shot examples | Planner | Teach decomposition pattern |
| Dynamic injection | All agents | Adapt to available tools |
| Role assignment | All agents | "You are a planning agent" |
| Explicit constraints | All agents | "Do not invent tools" |
| Output templates | Synthesizer | Consistent response formatting |
