"""Human review pause and resume node."""

from typing import Any

from langgraph.types import interrupt

from ..state import QuickLoanState
from .common import response_update
from .financial import financial_answer
from .profile import mask_cibil


def review_agent(state: QuickLoanState) -> QuickLoanState:
    """Pause a complex case until the caller resumes the checkpoint.

    ``interrupt`` is a graph pause, not a notification to a loan officer. The
    current demo offers a local choice; only ``qualify`` continues automated
    checks, and the other choice returns an explicit manual-contact message.
    """
    payload: dict[str, Any] = {
        "customer_message": state["customer_message"],
        "income": state.get("stated_income"),
        "cibil_score_masked": mask_cibil(state.get("stated_cibil_score")),
        "loan_amount_requested": state.get("loan_amount_requested"),
        "escalation_reason": state.get("escalation_reason") or "Needs human review.",
    }
    decision = interrupt(payload)
    if decision == "qualify":
        result = financial_answer(
            {**state, "hitl_resolved": True},
            include_emi=True,
            force_eligibility=True,
        )
        return {**result, "hitl_resolved": True, "interrupt_payload": payload}

    response = (
        "This case needs a loan officer. The chat has not sent a notification to an "
        "officer; please contact FastFinance or visit a branch. No loan approval "
        "has been made."
    )
    return {
        **response_update(state, response),
        "hitl_resolved": True,
        "interrupt_payload": payload,
    }
