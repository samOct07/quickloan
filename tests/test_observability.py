"""Offline tests for redacted traces and prompt-version metadata."""

import json
import sys
from types import SimpleNamespace

import pytest

from quickloan import agent, config, observability


def test_groq_cost_estimate_uses_configured_rates(monkeypatch):
    monkeypatch.setenv("QUICKLOAN_LLM_PROVIDER", "groq")
    monkeypatch.setenv("QUICKLOAN_GROQ_INPUT_USD_PER_MILLION_TOKENS", "1")
    monkeypatch.setenv("QUICKLOAN_GROQ_OUTPUT_USD_PER_MILLION_TOKENS", "2")

    estimate = observability.estimate_cost_usd(
        {"input_tokens": 100_000, "output_tokens": 50_000}
    )

    assert estimate == 0.2


def test_ollama_cost_estimate_excludes_local_compute(monkeypatch):
    monkeypatch.setenv("QUICKLOAN_LLM_PROVIDER", "ollama")
    assert observability.estimate_cost_usd(
        {"input_tokens": 100_000, "output_tokens": 50_000}
    ) == 0.0


def test_cost_estimate_rejects_invalid_configured_rate(monkeypatch):
    monkeypatch.setenv("QUICKLOAN_LLM_PROVIDER", "groq")
    monkeypatch.setenv("QUICKLOAN_GROQ_INPUT_USD_PER_MILLION_TOKENS", "-1")
    with pytest.raises(ValueError, match="finite, non-negative"):
        observability.estimate_cost_usd({"input_tokens": 1, "output_tokens": 1})


def test_graph_invocation_exposes_per_turn_and_session_estimates(monkeypatch):
    monkeypatch.setenv("QUICKLOAN_LLM_PROVIDER", "groq")
    monkeypatch.setenv("QUICKLOAN_GROQ_INPUT_USD_PER_MILLION_TOKENS", "1")
    monkeypatch.setenv("QUICKLOAN_GROQ_OUTPUT_USD_PER_MILLION_TOKENS", "2")
    def ignore_trace(result, latency):
        assert isinstance(result, dict)
        assert latency >= 0

    monkeypatch.setattr(agent, "trace_interaction", ignore_trace)

    class FakeGraph:
        def invoke(self, payload, config):
            assert payload == {}
            assert config == {}
            return {
                "token_usage": {"input_tokens": 100, "output_tokens": 50},
                "total_token_usage": {"input_tokens": 200, "output_tokens": 100},
            }

    result = agent.invoke_graph(FakeGraph(), {}, {})

    assert result["estimated_cost_usd"] == 0.0002
    assert result["total_estimated_cost_usd"] == 0.0004
    assert result["latency_ms"] >= 0


def test_prompt_versions_are_named_and_have_distinct_openings():
    assert set(config.SYSTEM_PROMPTS) == {"v1", "v2"}
    assert "pre-qualification status" not in config.SYSTEM_PROMPTS["v1"].splitlines()[0]
    assert "pre-qualification status" in config.SYSTEM_PROMPTS["v2"]


def test_trace_redacts_customer_and_financial_values(monkeypatch):
    captured = {}

    class FakeClient:
        def __init__(self, api_key):
            captured["api_key"] = api_key

        def create_run(self, **kwargs):
            captured["create"] = kwargs

        def update_run(self, trace_id, **kwargs):
            captured["trace_id"] = str(trace_id)
            captured["update"] = kwargs

    monkeypatch.setitem(sys.modules, "langsmith", SimpleNamespace(Client=FakeClient))
    monkeypatch.setenv("QUICKLOAN_REDACTED_TRACING", "true")
    monkeypatch.setenv("LANGSMITH_API_KEY", "test-only-key")
    result = {
        "route": "SIMPLE-RATE",
        "tool_calls": ["query_rate"],
        "retrieved_documents": [],
        "compliance_status": "passed",
        "response": "Applicant has CIBIL 755 and earns Rs. 60,000.",
        "customer_message": "My CIBIL is 755 and my income is Rs. 60,000.",
        "last_rate_result": {"applicable_rate": 12.99, "cibil_min": 750},
        "token_usage": {"input_tokens": 8, "output_tokens": 4, "total_tokens": 12},
    }

    observability.trace_interaction(result, latency_ms=25)

    trace_json = json.dumps(captured, default=str)
    assert captured["create"]["inputs"] == {"message": "[REDACTED]"}
    assert captured["update"]["outputs"] == {"response": "[REDACTED]"}
    assert "755" not in trace_json
    assert "60,000" not in trace_json
    assert "12.99" not in trace_json
    assert "query_rate" in trace_json
