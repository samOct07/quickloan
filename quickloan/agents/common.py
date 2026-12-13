"""Shared message, response, and token-usage helpers for graph nodes."""

from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from ..config import MAX_CONTEXT_CHARS, SYSTEM_PROMPT
from ..state import QuickLoanState, TokenUsage
from ..tools import get_llm
from .profile import redact_model_text


def generate_answer(
    state: QuickLoanState, instruction: str
) -> tuple[str, TokenUsage]:
    messages = [SystemMessage(content=f"{SYSTEM_PROMPT}\n\n{instruction}")]
    history = [
        message.model_copy(update={"content": redact_model_text(message.content)})
        if isinstance(message.content, str)
        else message
        for message in state.get("messages", [])
    ]
    messages.extend(recent_messages_within_limit(history, MAX_CONTEXT_CHARS))
    messages.append(HumanMessage(content=redact_model_text(state["customer_message"])))
    result = get_llm().invoke(messages)
    return str(result.content).strip(), usage_from_response(result)


def recent_messages_within_limit(messages: list[Any], max_chars: int) -> list[Any]:
    """Keep the newest complete messages that fit within the history character budget."""
    if max_chars <= 0:
        return []
    selected: list[Any] = []
    used_chars = 0
    for message in reversed(messages):
        content = getattr(message, "content", "")
        size = len(content) if isinstance(content, str) else len(str(content))
        if used_chars + size > max_chars:
            break
        selected.append(message)
        used_chars += size
    return list(reversed(selected))


def response_update(
    state: QuickLoanState,
    response: str,
    *,
    tool_calls: list[str] | None = None,
    retrieved_documents: list[str] | None = None,
    last_rate_result: dict[str, Any] | None = None,
    token_usage: TokenUsage | None = None,
) -> QuickLoanState:
    current_usage = add_token_usage(state.get("token_usage"), token_usage or {})
    return {
        "response": response,
        "tool_calls": tool_calls or [],
        "retrieved_documents": retrieved_documents or [],
        "token_usage": current_usage,
        "total_token_usage": add_token_usage(
            state.get("total_token_usage"), current_usage
        ),
        **(
            {"last_rate_result": last_rate_result}
            if last_rate_result is not None or tool_calls is not None
            else {}
        ),
    }


def usage_from_response(response: Any) -> TokenUsage:
    usage = getattr(response, "usage_metadata", None) or {}
    input_tokens = int(usage.get("input_tokens", 0))
    output_tokens = int(usage.get("output_tokens", 0))
    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": int(usage.get("total_tokens", input_tokens + output_tokens)),
    }


def add_token_usage(
    current: TokenUsage | None, addition: TokenUsage | dict[str, int]
) -> TokenUsage:
    current = current or {}
    return {
        key: int(current.get(key, 0)) + int(addition.get(key, 0))
        for key in ("input_tokens", "output_tokens", "total_tokens")
    }
