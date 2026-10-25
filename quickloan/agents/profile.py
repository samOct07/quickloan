"""Extract and mask the applicant details used by deterministic tools."""

import re
from typing import Any

from langchain_core.messages import HumanMessage

from ..state import QuickLoanState


def profile_updates(state: QuickLoanState, current_message: str) -> QuickLoanState:
    """Extract facts from user messages, with the latest stated value winning.

    Extraction is deliberately heuristic and supplies convenience inputs to
    the demo; it is not identity verification or validation of submitted
    financial documents.
    """
    updates: QuickLoanState = {}
    for message in (*state.get("messages", []), HumanMessage(content=current_message)):
        if not isinstance(message, HumanMessage) or not isinstance(message.content, str):
            continue
        found = extract_profile(message.content)
        updates.update({key: value for key, value in found.items() if value is not None})
    return updates


def extract_profile(message: str) -> dict[str, Any]:
    text = message.lower().replace(",", "")
    fields: dict[str, Any] = {}
    cibil_match = re.search(
        r"\b(?:cibil|credit\s+score)(?:\s+score)?\D{0,12}(\d{3})\b", text
    )
    if cibil_match:
        score = int(cibil_match.group(1))
        if 0 <= score <= 900:
            fields["stated_cibil_score"] = score

    income_match = re.search(
        r"\b(?:income|earn(?:ing)?|salary|make)\b[^0-9]{0,24}"
        r"(?:rs\.?|inr|₹)?\s*(\d+(?:\.\d+)?)\s*"
        r"(crores?|lakhs?|lakh|l|thousand|k)?",
        text,
    )
    if income_match:
        amount = to_rupees(income_match.group(1), income_match.group(2))
        if amount is not None and amount > 0:
            fields["stated_income"] = amount

    age_match = re.search(r"\b(?:age|aged)\s*(?:is\s*)?(\d{1,3})\b", text)
    if age_match:
        fields["stated_age"] = int(age_match.group(1))

    tenure_match = re.search(
        r"\b(?:over|for|in)\s+(\d{1,3})\s*(years?|months?)\b", text
    )
    if tenure_match:
        value = int(tenure_match.group(1))
        fields["tenure_months"] = (
            value * 12 if tenure_match.group(2).startswith("year") else value
        )

    rate_match = re.search(r"\b(?:at|rate(?:\s+of)?)\s*(\d+(?:\.\d+)?)\s*%", text)
    if rate_match:
        fields["annual_rate_pct"] = float(rate_match.group(1))

    amount_pattern = re.compile(
        r"(?:(?:rs\.?|inr|₹)\s*)?(\d+(?:\.\d+)?)\s*"
        r"(crores?|lakhs?|lakh|l|thousand|k|years?|months?|%)?"
    )
    loan_amounts: list[float] = []
    for match in amount_pattern.finditer(text):
        unit = (match.group(2) or "").lower()
        before = text[max(0, match.start() - 32) : match.start()]
        after = text[match.end() : match.end() + 32]
        context = before + after
        if unit in {"year", "years", "month", "months", "%"}:
            continue
        if any(
            term in before[-16:]
            for term in ("income", "earn", "salary", "cibil", "score", "age")
        ):
            continue
        if any(term in before[-24:] for term in ("gold value", "appraised gold")):
            continue
        has_currency = any(token in before[-8:] for token in ("rs", "inr", "₹"))
        if has_currency or unit or "loan" in context or "borrow" in context:
            amount = to_rupees(match.group(1), unit or None)
            if amount is not None:
                loan_amounts.append(amount)
    if loan_amounts:
        fields["loan_amount_requested"] = loan_amounts[-1]

    product_aliases = {
        "personal_loan": ("personal loan",),
        "home_loan": ("home loan", "housing loan", "mortgage"),
        "business_loan": ("business loan",),
        "gold_loan": ("gold loan",),
    }
    for product, aliases in product_aliases.items():
        if any(alias in text for alias in aliases):
            fields["loan_product"] = product
            break

    if "self-employed" in text or "self employed" in text:
        fields["employment_type"] = "self-employed"
    elif "retired" in text:
        fields["employment_type"] = "retired"
    elif "business income" in text and "salaried" in text:
        fields["employment_type"] = "salaried_with_business_income"
    elif "salaried" in text:
        fields["employment_type"] = "salaried"

    gold_match = re.search(
        r"(?:gold value|appraised gold|gold is worth)[^0-9]{0,12}"
        r"(?:rs\.?|inr|₹)?\s*(\d+(?:\.\d+)?)\s*(crores?|lakhs?|lakh|l|k)?",
        text,
    )
    if gold_match:
        fields["appraised_gold_value"] = to_rupees(
            gold_match.group(1), gold_match.group(2)
        )
    return fields


def to_rupees(value: str, unit: str | None) -> float | None:
    """Normalize common Indian amount units to rupees for deterministic tools."""
    amount = float(value)
    normalized = (unit or "").lower()
    if normalized in {"k", "thousand"}:
        amount *= 1_000
    elif normalized in {"l", "lakh", "lakhs"}:
        amount *= 100_000
    elif normalized in {"crore", "crores"}:
        amount *= 10_000_000
    return amount


def mask_cibil(score: int | None) -> str:
    return f"***{str(score)[-3:]}" if score is not None else "Not provided"
