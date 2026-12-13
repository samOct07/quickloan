"""Query analysis and graph route selection."""

import os
from typing import Literal, TypeGuard, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage

from ..config import CLASSIFY_SYSTEM
from ..state import QuickLoanState, Route
from ..tools import get_llm
from .common import add_token_usage, usage_from_response
from .policy import deterministic_route
from .profile import profile_updates, redact_model_text

NodeName = Literal["documents", "rates", "calculator", "review", "decline"]
VALID_ROUTES: frozenset[Route] = frozenset(
    {"SIMPLE-DOC", "SIMPLE-RATE", "SIMPLE-EMI", "COMPLEX", "OUT_OF_SCOPE"}
)
ROUTE_TO_NODE: dict[Route, NodeName] = {
    "SIMPLE-DOC": "documents",
    "SIMPLE-RATE": "rates",
    "SIMPLE-EMI": "calculator",
    "COMPLEX": "review",
    "OUT_OF_SCOPE": "decline",
}


class RouteClassification(TypedDict):
    route: Route
    reason: str


def classify(state: QuickLoanState) -> QuickLoanState:
    """Refresh stated profile facts, then choose one of the supported routes.

    Deterministic rules handle recognizable requests first so financial and
    safety-critical cases do not depend on model judgment. The LLM is a
    fallback for ambiguous language; its structured result is validated before
    it can select a graph node.
    """
    message = state.get("customer_message", "").strip()
    profile_fields = (
        "stated_income",
        "stated_cibil_score",
        "stated_age",
        "employment_type",
        "loan_product",
        "loan_amount_requested",
        "tenure_months",
        "annual_rate_pct",
        "appraised_gold_value",
    )
    updates: QuickLoanState = {
        **{key: state[key] for key in profile_fields if key in state},
        **profile_updates(state, message),
        "token_usage": {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0},
    }
    if not message or len(message) > 2000:
        return {**updates, "query_type": "OUT_OF_SCOPE", "route": "OUT_OF_SCOPE"}

    if state.get("hitl_resolved"):
        # Resuming a review should run the financial checks, not pause at the
        # same review node again.
        return {**updates, "query_type": "SIMPLE-RATE", "route": "SIMPLE-RATE"}

    route, reason = deterministic_route(message, updates)
    if route is None:
        structured_options = (
            {"strict": True}
            if os.getenv("QUICKLOAN_LLM_PROVIDER", "groq").lower() == "groq"
            else {}
        )
        result = get_llm(classifier=True).with_structured_output(
            RouteClassification,
            method="json_schema",
            include_raw=True,
            **structured_options,
        ).invoke(
            [
                SystemMessage(content=CLASSIFY_SYSTEM),
                HumanMessage(content=redact_model_text(message)),
            ]
        )
        raw_result = result["raw"]
        classification = result["parsed"]
        if result["parsing_error"] is not None or classification is None:
            raise ValueError(
                "QuickLoan classifier did not return a valid structured response."
            ) from result["parsing_error"]
        if not isinstance(classification, dict):
            raise ValueError("QuickLoan classifier response must be a JSON object.")
        route = classification.get("route")
        reason = classification.get("reason", "")
        if not is_route(route) or not isinstance(reason, str):
            raise ValueError("QuickLoan classifier returned an unsupported route.")
        updates["token_usage"] = add_token_usage(
            updates["token_usage"], usage_from_response(raw_result)
        )
    return {
        **updates,
        "query_type": route,
        "route": route,
        "escalation_reason": reason.strip() or None if route == "COMPLEX" else None,
    }


def is_route(value: object) -> TypeGuard[Route]:
    return isinstance(value, str) and value in VALID_ROUTES


def route_query(state: QuickLoanState) -> NodeName:
    """Map a validated route to its specialist graph node."""
    return ROUTE_TO_NODE.get(state.get("route", "OUT_OF_SCOPE"), "decline")
