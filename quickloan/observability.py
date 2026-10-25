"""Privacy-preserving LangSmith trace upload for QuickLoan interactions."""

import os
import math
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from typing import Any

from .config import PROMPT_VERSION


def estimate_cost_usd(token_usage: dict[str, int] | None) -> float:
    """Estimate provider cost from configurable Groq rates per million tokens."""
    provider = os.getenv("QUICKLOAN_LLM_PROVIDER", "groq").lower()
    if provider == "ollama":
        return 0.0
    if provider != "groq":
        raise ValueError("QUICKLOAN_LLM_PROVIDER must be either 'groq' or 'ollama'.")

    input_rate = _configured_rate(
        "QUICKLOAN_GROQ_INPUT_USD_PER_MILLION_TOKENS", 0.11
    )
    output_rate = _configured_rate(
        "QUICKLOAN_GROQ_OUTPUT_USD_PER_MILLION_TOKENS", 0.34
    )
    usage = token_usage or {}
    input_tokens = int(usage.get("input_tokens", 0))
    output_tokens = int(usage.get("output_tokens", 0))
    if input_tokens < 0 or output_tokens < 0:
        raise ValueError("Model token usage must not be negative.")
    return round(
        (input_tokens * input_rate + output_tokens * output_rate) / 1_000_000,
        8,
    )


def _configured_rate(name: str, default: float) -> float:
    value = float(os.getenv(name, str(default)))
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be a finite, non-negative number.")
    return value


def trace_interaction(result: dict[str, Any], latency_ms: float) -> None:
    """Upload operational metadata while replacing message content with markers.

    The allowlist below is intentional: traces help compare routes and latency
    without exporting customer messages, responses, tool values, or applicant
    financial details.
    """
    enabled = os.getenv("QUICKLOAN_REDACTED_TRACING", "true").lower() in {
        "1",
        "true",
        "yes",
    }
    api_key = os.getenv("LANGSMITH_API_KEY")
    if not enabled or not api_key or api_key.startswith("your_"):
        return

    from langsmith import Client

    trace_id = uuid4()
    completed_at = datetime.now(timezone.utc)
    started_at = completed_at - timedelta(milliseconds=latency_ms)
    client = Client(api_key=api_key)
    client.create_run(
        name="QuickLoan interaction",
        run_type="chain",
        id=trace_id,
        start_time=started_at,
        inputs={"message": "[REDACTED]"},
        project_name=os.getenv("LANGSMITH_PROJECT", "batch1-quickloan"),
        extra={
            "metadata": {
                "route": result.get("route", "unknown"),
                "tool_names": result.get("tool_calls", []),
                "retrieved_documents": result.get("retrieved_documents", []),
                "compliance_status": result.get("compliance_status", "unknown"),
                "latency_ms": round(latency_ms, 2),
                "token_usage": result.get("token_usage", {}),
                "total_token_usage": result.get("total_token_usage", {}),
                "prompt_version": PROMPT_VERSION,
            }
        },
    )
    client.update_run(
        trace_id,
        end_time=datetime.now(timezone.utc),
        outputs={"response": "[REDACTED]"},
    )
