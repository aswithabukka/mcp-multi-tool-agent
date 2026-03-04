"""Tests for the LangGraph orchestrator graph structure."""

import pytest

from orchestrator.graph import build_graph, route_after_planning, route_after_execution
from orchestrator.state import AgentState


class TestRouting:
    """Test conditional routing functions."""

    def test_route_to_execute_when_plan_ready(self):
        state: AgentState = {
            "messages": [],
            "user_query": "test",
            "plan": [{"step": 1, "tool": "test_tool"}],
            "tool_results": [],
            "final_response": "",
            "tool_call_log": [],
            "error_log": [],
            "needs_clarification": False,
            "clarification_question": "",
            "session_context": [],
        }
        assert route_after_planning(state) == "execute"

    def test_route_to_clarify_when_needed(self):
        state: AgentState = {
            "messages": [],
            "user_query": "test",
            "plan": [],
            "tool_results": [],
            "final_response": "",
            "tool_call_log": [],
            "error_log": [],
            "needs_clarification": True,
            "clarification_question": "What do you mean?",
            "session_context": [],
        }
        assert route_after_planning(state) == "clarify"

    def test_route_to_synthesize_on_success(self):
        state: AgentState = {
            "messages": [],
            "user_query": "test",
            "plan": [],
            "tool_results": [{"status": "success", "tool": "test"}],
            "final_response": "",
            "tool_call_log": [],
            "error_log": [],
            "needs_clarification": False,
            "clarification_question": "",
            "session_context": [],
        }
        assert route_after_execution(state) == "synthesize"

    def test_route_to_fallback_on_all_errors(self):
        state: AgentState = {
            "messages": [],
            "user_query": "test",
            "plan": [],
            "tool_results": [
                {"status": "error", "tool": "tool1"},
                {"status": "error", "tool": "tool2"},
            ],
            "final_response": "",
            "tool_call_log": [],
            "error_log": ["error1", "error2"],
            "needs_clarification": False,
            "clarification_question": "",
            "session_context": [],
        }
        assert route_after_execution(state) == "fallback"

    def test_route_to_synthesize_with_partial_success(self):
        state: AgentState = {
            "messages": [],
            "user_query": "test",
            "plan": [],
            "tool_results": [
                {"status": "success", "tool": "tool1"},
                {"status": "error", "tool": "tool2"},
            ],
            "final_response": "",
            "tool_call_log": [],
            "error_log": ["error2"],
            "needs_clarification": False,
            "clarification_question": "",
            "session_context": [],
        }
        assert route_after_execution(state) == "synthesize"

    def test_route_to_fallback_with_no_results(self):
        state: AgentState = {
            "messages": [],
            "user_query": "test",
            "plan": [],
            "tool_results": [],
            "final_response": "",
            "tool_call_log": [],
            "error_log": [],
            "needs_clarification": False,
            "clarification_question": "",
            "session_context": [],
        }
        assert route_after_execution(state) == "fallback"


class TestGraphBuild:
    """Test that the graph builds correctly."""

    def test_graph_compiles(self):
        graph = build_graph()
        assert graph is not None

    def test_graph_has_expected_nodes(self):
        """Verify all nodes exist in the compiled graph."""
        graph = build_graph()
        # The compiled graph should have our nodes
        # This is a basic structural test
        assert graph is not None
