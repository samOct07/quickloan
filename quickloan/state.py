"""Typed values shared between QuickLoan's LangGraph nodes."""

from typing import TypedDict


class QuickLoanState(TypedDict, total=False):
    """Conversation state; nodes return partial updates to these fields."""

    customer_message: str
    response: str
    history: list[dict[str, str]]
    query_type: str
    route: str
    stated_income: float | None
    stated_cibil_score: int | None
    loan_product: str | None
    loan_amount_requested: float | None
    escalation_reason: str | None


def initial_state(message: str) -> QuickLoanState:
    """Create a complete starting state for one customer message.

    LangGraph accepts partial updates, but initializing known fields makes
    defaults explicit and prepares the state for later PRD capabilities.
    """
    return {
        "customer_message": message,
        "response": "",
        "history": [],
        "query_type": "",
        "route": "",
        "stated_income": None,
        "stated_cibil_score": None,
        "loan_product": None,
        "loan_amount_requested": None,
        "escalation_reason": None,
    }
