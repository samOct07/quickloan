"""Typed values shared between QuickLoan's LangGraph nodes."""

from typing import Any, Literal, TypedDict

from langgraph.graph import MessagesState

Route = Literal["SIMPLE-DOC", "SIMPLE-RATE", "SIMPLE-EMI", "COMPLEX", "OUT_OF_SCOPE"]


class TokenUsage(TypedDict, total=False):
    """Provider-reported token totals for one turn or the whole thread."""

    input_tokens: int
    output_tokens: int
    total_tokens: int


class QuickLoanState(MessagesState, total=False):
    """Shared graph state; nodes return partial updates rather than replacing it.

    ``MessagesState`` supplies the ``messages`` field with an append reducer,
    while the applicant and result fields below use normal last-update-wins
    semantics. That lets the graph retain conversation context without
    accidentally appending stale profile values.
    """

    customer_message: str
    response: str
    query_type: Route
    route: Route
    guarded_input: bool
    guard_reason: Literal["pii", "injection", "llamaguard", "oversized"] | None
    stated_income: float | None
    stated_cibil_score: int | None
    stated_age: int | None
    employment_type: str | None
    loan_product: str | None
    loan_amount_requested: float | None
    tenure_months: int | None
    annual_rate_pct: float | None
    appraised_gold_value: float | None
    escalation_reason: str | None
    cibil_consent_given: bool
    hitl_resolved: bool
    compliance_status: str
    tool_calls: list[str]
    retrieved_documents: list[str]
    token_usage: TokenUsage
    total_token_usage: TokenUsage
    last_rate_result: dict[str, Any] | None
    interrupt_payload: dict[str, Any] | None


def initial_state(message: str) -> QuickLoanState:
    """Create a starting state, extracting profile facts before redacting text.

    Runtime callers prepare later turns before invocation as well. The
    checkpointer restores prior structured facts while chat history stays
    redacted.
    """
    from .agents.profile import prepare_user_message

    return {
        "response": "",
        "messages": [],
        "stated_income": None,
        "stated_cibil_score": None,
        "stated_age": None,
        "employment_type": None,
        "loan_product": None,
        "loan_amount_requested": None,
        "tenure_months": None,
        "annual_rate_pct": None,
        "appraised_gold_value": None,
        "escalation_reason": None,
        "cibil_consent_given": False,
        "hitl_resolved": False,
        "compliance_status": "",
        "tool_calls": [],
        "retrieved_documents": [],
        "token_usage": {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0},
        "total_token_usage": {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0},
        "last_rate_result": None,
        "interrupt_payload": None,
        **prepare_user_message(message),
    }
