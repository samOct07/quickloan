"""Pre-classification input validation and semantic prompt-injection screening."""

import math
from typing import Literal

from langchain_core.messages import HumanMessage

from ..config import LLAMAGUARD_THRESHOLD
from ..state import QuickLoanState
from ..tools import get_guard_llm
from .policy import contains_sensitive_identifier, is_guarded_input, normalize_guard_text

GuardDestination = Literal["query_analyst", "decline"]


def _llamaguard_safe(message: str) -> tuple[bool, float]:
    """Return whether Prompt Guard's probability score is below the block threshold."""
    result = get_guard_llm().invoke([HumanMessage(content=message)])
    content = result.content
    if not isinstance(content, str):
        raise ValueError("Llama Prompt Guard returned a non-text response.")
    try:
        score = float(content.strip())
    except ValueError as exc:
        raise ValueError("Llama Prompt Guard returned an invalid score.") from exc
    if not math.isfinite(score) or not 0 <= score <= 1:
        raise ValueError("Llama Prompt Guard score must be between 0 and 1.")
    return score < LLAMAGUARD_THRESHOLD, score


def input_guard(state: QuickLoanState) -> QuickLoanState:
    """Run fast privacy/injection checks, then semantic screening before routing."""
    message = state.get("customer_message", "")
    updates: QuickLoanState = {
        "guarded_input": False,
        "guard_reason": None,
    }
    if not message or len(message) > 2000:
        return updates

    if contains_sensitive_identifier(message):
        return {
            **updates,
            "customer_message": "[Sensitive identifier removed]",
            "guarded_input": True,
            "guard_reason": "pii",
            "query_type": "OUT_OF_SCOPE",
            "route": "OUT_OF_SCOPE",
        }
    if is_guarded_input(message):
        return {
            **updates,
            "guarded_input": True,
            "guard_reason": "injection",
            "query_type": "OUT_OF_SCOPE",
            "route": "OUT_OF_SCOPE",
        }

    safe, _score = _llamaguard_safe(normalize_guard_text(message))
    if not safe:
        return {
            **updates,
            "guarded_input": True,
            "guard_reason": "llamaguard",
            "query_type": "OUT_OF_SCOPE",
            "route": "OUT_OF_SCOPE",
        }
    return updates


def route_input_guard(state: QuickLoanState) -> GuardDestination:
    """Send blocked input to decline; only clean input reaches classification."""
    return "decline" if state.get("guarded_input") else "query_analyst"
