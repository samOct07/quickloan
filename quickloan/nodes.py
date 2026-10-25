"""LangGraph nodes and routing logic for the first QuickLoan milestone."""

import json
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from .config import (
    CLASSIFY_SYSTEM,
    DECLINE_RESPONSE,
    ESCALATE_RESPONSE,
    SYSTEM_PROMPT,
)
from .state import QuickLoanState
from .tools import get_llm

VALID_ROUTES = {
    "SIMPLE-DOC",
    "SIMPLE-RATE",
    "SIMPLE-EMI",
    "COMPLEX",
    "OUT_OF_SCOPE",
}


def classify(state: QuickLoanState) -> dict[str, Any]:
    """Classify the current message and validate the model's route response."""
    message = state.get("customer_message", "").strip()
    if not message or len(message) > 2000:
        return {
            "query_type": "OUT_OF_SCOPE",
            "route": "OUT_OF_SCOPE",
            "escalation_reason": None,
        }

    result = get_llm(classifier=True).invoke(
        [
            SystemMessage(content=CLASSIFY_SYSTEM),
            HumanMessage(content=message),
        ]
    )
    try:
        classification = json.loads(str(result.content))
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError("QuickLoan classifier returned invalid JSON.") from exc

    if not isinstance(classification, dict):
        raise ValueError("QuickLoan classifier response must be a JSON object.")
    route = classification.get("route")
    reason = classification.get("reason", "")
    if route not in VALID_ROUTES or not isinstance(reason, str):
        raise ValueError("QuickLoan classifier returned an unsupported route.")

    return {
        "query_type": route,
        "route": route,
        "escalation_reason": reason.strip() or None if route == "COMPLEX" else None,
    }


def route_query(state: QuickLoanState) -> str:
    """Map a validated business route to a graph node name."""
    route = state.get("route", "OUT_OF_SCOPE")
    return {
        "SIMPLE-DOC": "respond",
        "SIMPLE-RATE": "respond",
        "SIMPLE-EMI": "respond",
        "COMPLEX": "escalate",
        "OUT_OF_SCOPE": "decline",
    }.get(route, "decline")


def respond(state: QuickLoanState) -> dict[str, Any]:
    """Answer a simple query without fabricating missing tool or RAG results."""
    route = state["route"]
    if route == "SIMPLE-RATE" and _requires_database_lookup(
        state["customer_message"]
    ):
        response_text = (
            "I can help check pre-qualification, but rate and eligibility lookups "
            "are not connected yet. No rate or approval is being quoted. Please "
            "check back after the SQLite tools milestone or contact FastFinance."
        )
    elif route == "SIMPLE-EMI":
        response_text = (
            "The EMI calculator is not connected yet, so I won't estimate a "
            "financial amount. Please check back after the calculator milestone."
        )
    elif route == "SIMPLE-DOC" and _requires_document_lookup(
        state["customer_message"]
    ):
        response_text = (
            "The verified loan-document library is not connected yet. I don't want "
            "to guess about required documents; please check back after document "
            "retrieval is added or contact FastFinance."
        )
    else:
        history = state.get("history", [])
        messages = [SystemMessage(content=SYSTEM_PROMPT)]
        for turn in history:
            message_type = HumanMessage if turn["role"] == "user" else AIMessage
            messages.append(message_type(content=turn["content"]))
        messages.append(HumanMessage(content=state["customer_message"]))
        response_text = str(get_llm().invoke(messages).content)

    return {"response": response_text, "history": _updated_history(state, response_text)}


def _requires_database_lookup(message: str) -> bool:
    """Identify common messages that need structured results not yet connected."""
    lookup_topics = (
        "interest rate",
        "rate slab",
        "cibil score",
        "my cibil",
        "eligib",
        "qualify",
        "pre-qual",
        "my income",
        "i earn",
        "can i get",
        "how much loan",
        "max loan",
        "maximum loan",
        "afford",
    )
    normalized = message.lower()
    return any(topic in normalized for topic in lookup_topics)


def _requires_document_lookup(message: str) -> bool:
    """Identify common messages that need retrieved source documents."""
    document_topics = (
        "document",
        "paperwork",
        "checklist",
        "prepay",
        "complaint",
        "co-applicant",
        "co applicant",
        "miss an emi",
        "missed emi",
        "repayment",
    )
    normalized = message.lower()
    return any(topic in normalized for topic in document_topics)


def escalate(state: QuickLoanState) -> dict[str, Any]:
    """Return a fixed loan-officer referral and preserve the conversation."""
    reason = state.get("escalation_reason")
    response_text = ESCALATE_RESPONSE
    if reason:
        response_text = f"{response_text}\n\nReason for referral: {reason}"
    return {"response": response_text, "history": _updated_history(state, response_text)}


def decline(state: QuickLoanState) -> dict[str, Any]:
    """Return the fixed lending-scope boundary and preserve the conversation."""
    return {
        "response": DECLINE_RESPONSE,
        "history": _updated_history(state, DECLINE_RESPONSE),
    }


def _updated_history(state: QuickLoanState, response: str) -> list[dict[str, str]]:
    """Append this turn as user/assistant records without mutating old history."""
    return state.get("history", []) + [
        {"role": "user", "content": state["customer_message"]},
        {"role": "assistant", "content": response},
    ]
