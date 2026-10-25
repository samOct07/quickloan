"""Deterministic compliance response checks and user-message history updates."""

from langchain_core.messages import AIMessage, HumanMessage

from ..state import QuickLoanState
from .policy import claims_approval, unverified_rate

CIBIL_DISCLOSURE = (
    "This assessment is based on the CIBIL score you provided. Actual loan offers "
    "are subject to a formal credit bureau verification."
)


def compliance_agent(state: QuickLoanState) -> QuickLoanState:
    """Apply final response safeguards and append the turn to message history.

    This deterministic pass is shared by every graph route. CIBIL disclosure
    is tracked per thread so it is added on first tool use, while the
    pre-qualification disclaimer remains on each in-scope answer.
    """
    response = state["response"]
    compliance_status = "passed"
    if claims_approval(response):
        response = (
            "QuickLoan provides pre-qualification information only. This is not a "
            "loan approval; final decisions require document verification and a "
            "formal credit bureau check."
        )
        compliance_status = "rewritten"

    if unverified_rate(response) and "query_rate" not in state.get("tool_calls", []):
        response = (
            "I cannot verify a rate for this query. Please check current rates with "
            "FastFinance; I will not estimate or quote an unverified rate."
        )
        compliance_status = "blocked"

    used_cibil = any(
        name in state.get("tool_calls", [])
        for name in ("query_rate", "query_eligibility")
    ) and state.get("stated_cibil_score") is not None
    consent_given = state.get("cibil_consent_given", False)
    if used_cibil and not consent_given:
        response = f"{response}\n\n{CIBIL_DISCLOSURE}"
        consent_given = True
    if state.get("route") != "OUT_OF_SCOPE" and "not a loan approval" not in response.lower():
        response = (
            f"{response}\n\nPre-qualification is not a loan approval; final "
            "decisions require document verification and a formal credit bureau check."
        )
    return {
        "response": response,
        "cibil_consent_given": consent_given,
        "compliance_status": compliance_status,
        "messages": [
            HumanMessage(content=state["customer_message"]),
            AIMessage(content=response),
        ],
    }
