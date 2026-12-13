"""Pre-classification input validation and semantic prompt-injection screening."""

import math
from typing import Literal

from langchain_core.messages import BaseMessage, HumanMessage

from ..config import LLAMAGUARD_THRESHOLD
from ..state import QuickLoanState
from ..tools import get_guard_llm
from .profile import prepare_user_message, redact_model_text
from .policy import normalize_guard_text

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
    if state.get("guarded_input") and state.get("guard_reason"):
        return {
            "customer_message": message,
            "guarded_input": True,
            "guard_reason": state["guard_reason"],
            "query_type": "OUT_OF_SCOPE",
            "route": "OUT_OF_SCOPE",
            "messages": _redacted_history(state),
        }

    prepared = prepare_user_message(message)
    if prepared.get("guarded_input"):
        return {**prepared, "messages": _redacted_history(state)}

    clean_update: QuickLoanState = {"guarded_input": False, "guard_reason": None}
    redacted_message = str(prepared["customer_message"])
    if not redacted_message:
        return {**clean_update, **prepared, "messages": _redacted_history(state)}
    safe, _score = _llamaguard_safe(normalize_guard_text(redacted_message))
    if not safe:
        return _blocked_update("llamaguard", "[Blocked message removed]", state)
    return {
        **clean_update,
        **prepared,
        "customer_message": redacted_message,
        "messages": _redacted_history(state),
    }


def _blocked_update(
    reason: Literal["pii", "injection", "llamaguard", "oversized"],
    replacement: str,
    state: QuickLoanState,
) -> QuickLoanState:
    return {
        "customer_message": replacement,
        "guarded_input": True,
        "guard_reason": reason,
        "query_type": "OUT_OF_SCOPE",
        "route": "OUT_OF_SCOPE",
        "messages": _redacted_history(state),
    }


def _redacted_history(state: QuickLoanState) -> list[BaseMessage]:
    return [
        message.model_copy(update={"content": redact_model_text(message.content)})
        if isinstance(message.content, str)
        else message
        for message in state.get("messages", [])
    ]


def route_input_guard(state: QuickLoanState) -> GuardDestination:
    """Send blocked input to decline; only clean input reaches classification."""
    return "decline" if state.get("guarded_input") else "query_analyst"
