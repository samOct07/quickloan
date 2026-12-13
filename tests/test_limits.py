"""Tests for bounded per-session request and model context handling."""

from types import SimpleNamespace

from langchain_core.messages import AIMessage, HumanMessage

from quickloan.agents import common
from quickloan.agents.common import recent_messages_within_limit
from quickloan.limits import consume_request


def test_request_limiter_enforces_rolling_window():
    allowed, timestamps = consume_request([], now=1, limit=2)
    assert allowed is True
    allowed, timestamps = consume_request(timestamps, now=2, limit=2)
    assert allowed is True

    allowed, timestamps = consume_request(timestamps, now=3, limit=2)
    assert allowed is False
    assert timestamps == [1, 2]

    allowed, timestamps = consume_request(timestamps, now=62, limit=2)
    assert allowed is True
    assert timestamps == [62]


def test_context_budget_keeps_newest_complete_messages():
    messages = [
        HumanMessage(content="old" * 4),
        AIMessage(content="middle" * 3),
        HumanMessage(content="new" * 2),
    ]

    selected = recent_messages_within_limit(messages, max_chars=12)

    assert selected == [messages[-1]]
    assert sum(len(message.content) for message in selected) <= 12


def test_context_budget_is_empty_for_non_positive_limit():
    assert recent_messages_within_limit([HumanMessage(content="hello")], 0) == []


def test_generate_answer_redacts_history_and_current_message(monkeypatch):
    captured = {}

    class CapturingLLM:
        def invoke(self, messages):
            captured["messages"] = messages
            return SimpleNamespace(content="Answer", usage_metadata={})

    monkeypatch.setattr(common, "get_llm", lambda: CapturingLLM())
    state = {
        "customer_message": "My income is Rs. 45,000 and CIBIL is 710.",
        "messages": [
            HumanMessage(content=f"Old question {index}: CIBIL 755.")
            for index in range(1000)
        ],
    }

    common.generate_answer(state, "Be concise.")

    model_messages = captured["messages"]
    history = model_messages[1:-1]
    assert sum(len(message.content) for message in history) <= common.MAX_CONTEXT_CHARS
    assert all("755" not in message.content for message in history)
    assert "45,000" not in model_messages[-1].content
    assert "710" not in model_messages[-1].content
