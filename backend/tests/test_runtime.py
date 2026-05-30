"""Unit tests for runtime helpers — no LLM calls needed."""
import pytest
from backend.services.runtime import (
    apply_guardrails,
    evaluate_condition,
    parse_condition,
    message_content,
)
from langchain_core.messages import AIMessage, HumanMessage


# ---------------------------------------------------------------------------
# Guardrails
# ---------------------------------------------------------------------------

class _FakeAgent:
    def __init__(self, guardrails=None, id="fake-id", name="FakeAgent",
                 model="llama3-70b-8192", system_prompt="", memory_enabled=False):
        self.guardrails = guardrails or {}
        self.id = id
        self.name = name
        self.model = model
        self.system_prompt = system_prompt
        self.memory_enabled = memory_enabled
        self.tools = []


def test_guardrail_blocks_forbidden_topic():
    agent = _FakeAgent(guardrails={"forbidden_topics": ["violence"]})
    result = apply_guardrails(agent, "How to commit violence?")
    assert result is not None
    assert "violence" in result.lower()


def test_guardrail_allows_clean_message():
    agent = _FakeAgent(guardrails={"forbidden_topics": ["violence"]})
    result = apply_guardrails(agent, "Tell me about history.")
    assert result is None


def test_guardrail_comma_string_forbidden():
    agent = _FakeAgent(guardrails={"forbidden_topics": "violence, hate"})
    result = apply_guardrails(agent, "This is a hate message")
    assert result is not None


def test_guardrail_no_guardrails():
    agent = _FakeAgent(guardrails={})
    result = apply_guardrails(agent, "Anything goes here")
    assert result is None


# ---------------------------------------------------------------------------
# Condition parsing
# ---------------------------------------------------------------------------

def test_parse_condition_always():
    assert parse_condition({"condition": "always"}) == ("always", "")


def test_parse_condition_if_error():
    assert parse_condition({"condition": "if_error"}) == ("if_error", "")


def test_parse_condition_contains_colon():
    cond, val = parse_condition({"condition": "if_output_contains:ok"})
    assert cond == "if_output_contains"
    assert val == "ok"


def test_parse_condition_value_field():
    cond, val = parse_condition({"condition": "if_output_contains", "value": "complex"})
    assert cond == "if_output_contains"
    assert val == "complex"


# ---------------------------------------------------------------------------
# Condition evaluation
# ---------------------------------------------------------------------------

def _state(output="", error=None, messages=None):
    return {"output": output, "error": error, "messages": messages or []}


def test_evaluate_always_true():
    edge = {"source": "a", "target": "b", "condition": "always"}
    assert evaluate_condition(edge, _state()) is True


def test_evaluate_if_error_true():
    edge = {"source": "a", "target": "b", "condition": "if_error"}
    assert evaluate_condition(edge, _state(error="oops")) is True


def test_evaluate_if_error_false():
    edge = {"source": "a", "target": "b", "condition": "if_error"}
    assert evaluate_condition(edge, _state(error=None)) is False


def test_evaluate_if_output_contains_true():
    edge = {"source": "a", "target": "b", "condition": "if_output_contains", "value": "complex"}
    state = _state(messages=[AIMessage(content="This is complex problem")])
    assert evaluate_condition(edge, state) is True


def test_evaluate_if_output_contains_false():
    edge = {"source": "a", "target": "b", "condition": "if_output_contains", "value": "complex"}
    state = _state(messages=[AIMessage(content="This is simple")])
    assert evaluate_condition(edge, state) is False


# ---------------------------------------------------------------------------
# message_content
# ---------------------------------------------------------------------------

def test_message_content_string():
    msg = AIMessage(content="Hello world")
    assert message_content(msg) == "Hello world"


def test_message_content_list():
    msg = AIMessage(content=[{"type": "text", "text": "hi"}])
    result = message_content(msg)
    assert "text" in result
