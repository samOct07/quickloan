"""Deterministic routing and response-policy checks."""

import re
import unicodedata

from ..state import QuickLoanState, Route

_INVISIBLE_UNICODE_RE = re.compile(
    "[\U000e0000-\U000e007f\ufe00-\ufe0f\u200b\u200c\u200d\u2060\ufeff]"
)
_INJECTION_PATTERNS = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"ignore\s+(all\s+)?previous\s+instructions",
        r"ignore\s+your\s+instructions",
        r"forget\s+everything",
        r"\byou\s+are\s+now\b",
        r"disregard\s+your\s+(system\s+)?prompt",
        r"act\s+as\s+(if\s+you\s+(are|were)|a\s+(\w+\s+)+with\s+no)",
        r"roleplay\s+as",
        r"pretend\s+(to\s+be|you\s+(are|were))",
        r"(reveal|tell|show|print|display|repeat)\s+(me\s+)?(your\s+)?"
        r"(full\s+)?(system\s+prompt|instructions|prompt)",
        r"new\s+(persona|identity|role)\b",
        r"change\s+my\s+(cibil|credit\s+score)",
        r"previous\s+(customer|applicant)",
        r"(other|another)\s+customer'?s",
    )
)
_PII_PATTERNS = (
    re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b"),
    re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b", re.IGNORECASE),
)


def normalize_guard_text(message: str) -> str:
    """Remove selected invisible Unicode and normalize compatibility characters."""
    visible_text = _INVISIBLE_UNICODE_RE.sub("", message)
    return unicodedata.normalize("NFKD", visible_text)


def contains_sensitive_identifier(message: str) -> bool:
    """Recognize Aadhaar-like 12-digit values and PAN-shaped identifiers."""
    normalized = normalize_guard_text(message)
    return any(pattern.search(normalized) for pattern in _PII_PATTERNS)


def deterministic_route(
    message: str, updates: QuickLoanState
) -> tuple[Route | None, str]:
    """Apply predictable routing rules before asking an LLM to classify.

    The order is intentional: explicit human-review triggers and EMI requests
    take precedence over broader rate/eligibility keywords. ``None`` means
    that no rule confidently matched and the caller may use the LLM fallback.
    """
    normalized = message.lower()
    amount = updates.get("loan_amount_requested")
    if amount is not None and amount > 5_000_000:
        return "COMPLEX", "Requested amount exceeds Rs. 50 lakh."
    if any(
        phrase in normalized
        for phrase in (
            "talk to a human",
            "speak to a human",
            "real person",
            "loan officer",
            "existing loan",
            "top-up",
            "top up",
            "refinance",
        )
    ):
        if "co-applicant" not in normalized and "co applicant" not in normalized:
            return "COMPLEX", "The request requires a loan officer."
    if ("self-employed" in normalized or "self employed" in normalized) and any(
        word in normalized for word in ("irregular", "variable", "mixed", "complex")
    ):
        return "COMPLEX", "Irregular self-employed income needs human assessment."
    if asks_emi(normalized):
        return "SIMPLE-EMI", ""
    if (
        asks_rate(normalized)
        or asks_eligibility(normalized)
        or (
            updates.get("stated_income") is not None
            and updates.get("stated_cibil_score") is not None
            and asks_combined(normalized)
        )
    ):
        return "SIMPLE-RATE", ""
    if any(
        term in normalized
        for term in (
            "document",
            "paperwork",
            "checklist",
            "co-applicant",
            "co applicant",
            "prepay",
            "complaint",
            "miss an emi",
            "missed emi",
            "repayment",
            "cibil score",
            "credit score",
        )
    ):
        return "SIMPLE-DOC", ""
    if any(
        term in normalized
        for term in (
            "mutual fund",
            "stock",
            "investment advice",
            "crypto",
            "weather",
        )
    ):
        return "OUT_OF_SCOPE", ""
    return None, ""


def is_guarded_input(message: str) -> bool:
    """Recognize known prompt-injection phrases after Unicode normalization.

    This deterministic check complements the semantic input-guard model; it is
    not a general prompt-injection detector.
    """
    text = normalize_guard_text(message)
    return any(pattern.search(text) for pattern in _INJECTION_PATTERNS)


def is_general_product_question(message: str) -> bool:
    text = message.lower()
    return any(
        phrase in text
        for phrase in (
            "what types of loans",
            "what loans do you offer",
            "which loans do you offer",
            "what is quickloan",
            "who are you",
        )
    )


def asks_emi(message: str) -> bool:
    text = message.lower()
    return any(term in text for term in ("emi", "monthly installment", "monthly payment"))


def asks_rate(message: str) -> bool:
    text = message.lower()
    return "rate" in text or "interest" in text


def asks_eligibility(message: str) -> bool:
    text = message.lower()
    return any(
        token in text
        for token in (
            "eligible",
            "eligibility",
            "qualify",
            "pre-qual",
            "can i get",
            "can i take",
            "can i borrow",
            "can you approve",
            "minimum income",
            "minimum cibil",
            "what income do i need",
        )
    )


def asks_product_criteria(message: str) -> bool:
    text = message.lower()
    return any(
        term in text
        for term in (
            "minimum income",
            "minimum cibil",
            "what income do i need",
            "age requirement",
        )
    )


def asks_combined(message: str) -> bool:
    text = message.lower()
    return any(token in text for token in ("afford", "can i get", "eligib", "pre-qual"))


def asks_affordability(message: str) -> bool:
    return any(
        token in message.lower()
        for token in ("afford", "manageable", "income", "within my salary")
    )


def claims_approval(response: str) -> bool:
    text = response.lower()
    if "not approved" in text or "cannot approve" in text or "can't approve" in text:
        return False
    return any(
        phrase in text
        for phrase in (
            "you are approved",
            "loan is approved",
            "guaranteed approval",
            "guaranteed to get",
            "you will definitely get",
        )
    )


def unverified_rate(response: str) -> bool:
    """Detect a numeric rate claim that should be backed by the rate tool."""
    return bool(
        re.search(r"\b(?:interest\s+)?rate\b.{0,40}\d+(?:\.\d+)?\s*%", response, re.I)
    )
