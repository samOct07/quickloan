"""Offline tests for QuickLoan's route graph and conversation behavior."""

import json
import sqlite3
from types import SimpleNamespace

from langgraph.checkpoint.sqlite import SqliteSaver
import pytest

from quickloan import nodes
from quickloan.agent import build_graph
from quickloan.config import DECLINE_RESPONSE, ESCALATE_RESPONSE
from quickloan.state import initial_state


class FakeLLM:
    def __init__(self, response):
        self.response = response

    def invoke(self, messages):
        return SimpleNamespace(content=json.dumps(self.response))


class FakeTextLLM:
    def __init__(self, response):
        self.response = response

    def invoke(self, messages):
        return SimpleNamespace(content=self.response)


@pytest.mark.parametrize(
    ("route", "reason", "expected_node"),
    [
        ("SIMPLE-DOC", "", "respond"),
        ("SIMPLE-RATE", "", "respond"),
        ("SIMPLE-EMI", "", "respond"),
        ("COMPLEX", "Loan amount exceeds threshold", "escalate"),
        ("OUT_OF_SCOPE", "", "decline"),
    ],
)
def test_graph_routes_all_supported_categories(
    monkeypatch, route, reason, expected_node
):
    """Exercise each graph branch without making a provider API call."""
    monkeypatch.setattr(nodes, "get_llm", lambda classifier=False: FakeLLM(
        {"route": route, "reason": reason}
    ))
    result = build_graph().invoke(initial_state("Test customer query"))

    assert result["route"] == route
    assert result["response"]
    if expected_node == "escalate":
        assert ESCALATE_RESPONSE in result["response"]
        assert result["escalation_reason"] == reason
    elif expected_node == "decline":
        assert result["response"] == DECLINE_RESPONSE


def test_classifier_rejects_unsupported_route(monkeypatch):
    """Never accept a model-invented route that has no graph destination."""
    monkeypatch.setattr(
        nodes,
        "get_llm",
        lambda classifier=False: FakeLLM({"route": "APPROVE", "reason": ""}),
    )
    with pytest.raises(ValueError, match="unsupported route"):
        nodes.classify(initial_state("Can I get a loan?"))


def test_general_product_question_uses_conversational_model(monkeypatch):
    """General product questions can use the general assistant prompt."""
    monkeypatch.setattr(
        nodes,
        "get_llm",
        lambda classifier=False: FakeTextLLM("FastFinance offers four loan types."),
    )
    result = nodes.respond(
        {
            **initial_state("What types of loans do you offer?"),
            "route": "SIMPLE-DOC",
        }
    )

    assert result["response"] == "FastFinance offers four loan types."


def test_document_request_does_not_guess_without_retrieval(monkeypatch):
    """A document-specific answer must wait for the planned RAG capability."""
    def unexpected_model_call(classifier=False):
        raise AssertionError("Document query must not be answered without retrieval.")

    monkeypatch.setattr(nodes, "get_llm", unexpected_model_call)
    result = nodes.respond(
        {
            **initial_state("What documents do I need for a home loan?"),
            "route": "SIMPLE-DOC",
        }
    )

    assert "not connected yet" in result["response"]


def test_graph_preserves_history_for_same_thread(monkeypatch):
    """The same LangGraph thread ID restores and appends previous turns."""
    classifications = iter(
        [
            {"route": "SIMPLE-EMI", "reason": ""},
            {"route": "OUT_OF_SCOPE", "reason": ""},
        ]
    )
    monkeypatch.setattr(
        nodes,
        "get_llm",
        lambda classifier=False: FakeLLM(next(classifications)),
    )
    connection = sqlite3.connect(":memory:", check_same_thread=False)
    app = build_graph(checkpointer=SqliteSaver(connection))
    config = {"configurable": {"thread_id": "same-session"}}

    app.invoke({"customer_message": "Calculate an EMI"}, config=config)
    result = app.invoke({"customer_message": "Tell me about stocks"}, config=config)

    assert len(result["history"]) == 4
    connection.close()
