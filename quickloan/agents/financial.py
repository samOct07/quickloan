"""Deterministic rate, eligibility, and EMI specialist nodes."""

from typing import Any

from ..state import QuickLoanState, TokenUsage
from ..tools import invoke_data_tool
from .common import generate_answer, response_update
from .policy import (
    asks_affordability,
    asks_combined,
    asks_eligibility,
    asks_emi,
    asks_product_criteria,
    asks_rate,
)


def rates_agent(state: QuickLoanState) -> QuickLoanState:
    """Run SQLite eligibility/rate tools and format verified results."""
    return financial_answer(
        state,
        include_emi=True,
        force_eligibility=state.get("hitl_resolved", False),
    )


def calculator_agent(state: QuickLoanState) -> QuickLoanState:
    """Calculate EMI and look up a rate only when the applicant supplied a score."""
    return financial_answer(state, include_emi=True, force_emi=True)


def financial_answer(
    state: QuickLoanState,
    *,
    include_emi: bool,
    force_emi: bool = False,
    force_eligibility: bool = False,
) -> QuickLoanState:
    message = state["customer_message"]
    product = state.get("loan_product")
    cibil = state.get("stated_cibil_score")
    income = state.get("stated_income")
    calls: list[str] = []
    rate_result: dict[str, Any] | None = state.get("last_rate_result")
    pieces: list[str] = []
    token_usage: TokenUsage | None = None

    if asks_product_criteria(message):
        if not product:
            return response_update(
                state,
                "Which loan product's eligibility criteria do you want to know?",
                tool_calls=[],
                last_rate_result=None,
            )
        calls.append("query_eligibility")
        result = invoke_data_tool(
            "query_eligibility",
            {"product_name": product, "monthly_income": 0, "cibil_score": 0},
        )
        if "error" in result:
            response = "I could not find eligibility criteria for that product."
        else:
            response = (
                f"{result['product_name']} criteria include minimum monthly income "
                f"of Rs. {result['min_income']:,.0f}, CIBIL score of "
                f"{result['min_cibil']} or higher, and age from {result['min_age']} "
                f"to {result['max_age']}."
            )
        return response_update(
            state, response, tool_calls=calls, last_rate_result=None
        )

    is_eligibility = force_eligibility or asks_eligibility(message) or (
        income is not None and cibil is not None and asks_combined(message)
    )
    if not product and not (force_emi and state.get("annual_rate_pct") is not None):
        response = "Which loan product are you asking about: personal, home, business, or gold?"
        return response_update(state, response, tool_calls=[], last_rate_result=None)

    if is_eligibility:
        if income is None or cibil is None:
            missing = "monthly income" if income is None else "CIBIL score"
            response = (
                f"Please share your {missing} so I can check the stated eligibility "
                "criteria. This is pre-qualification only, not loan approval."
            )
            return response_update(
                state, response, tool_calls=[], last_rate_result=None
            )
        calls.append("query_eligibility")
        result = invoke_data_tool(
            "query_eligibility",
            {
                "product_name": product,
                "monthly_income": income,
                "cibil_score": cibil,
                "age": state.get("stated_age") or 30,
                "employment_type": state.get("employment_type") or "salaried",
                "appraised_gold_value": state.get("appraised_gold_value"),
            },
        )
        if "error" in result:
            response = "I could not find eligibility criteria for that product."
            return response_update(
                state, response, tool_calls=calls, last_rate_result=None
            )
        if not result["eligible"]:
            response = (
                f"Based on the details you provided, you do not meet the stated "
                f"{result['product_name']} pre-qualification criteria: "
                f"{result['reason']} This is not a final lending decision."
            )
            if cibil < result["min_cibil"] and product != "gold_loan":
                response += (
                    " A gold loan has no stated CIBIL minimum, but is subject to "
                    "gold valuation and other eligibility checks."
                )
            return response_update(
                state, response, tool_calls=calls, last_rate_result=None
            )
        max_amount = result.get("max_amount")
        if product == "gold_loan" and state.get("appraised_gold_value") is None:
            limit = (
                "The product cap is Rs. 50 lakh; the final amount is subject to "
                "gold valuation and the 75% loan-to-value limit."
            )
        else:
            limit = f"Maximum product limit: Rs. {max_amount:,.0f}."
            requested_amount = state.get("loan_amount_requested")
            if requested_amount is not None and requested_amount > max_amount:
                limit += (
                    f" The requested Rs. {requested_amount:,.0f} exceeds this "
                    "stated maximum."
                )
        pieces.append(
            f"You meet the stated {result['product_name']} pre-qualification "
            f"criteria. {limit} This is not loan approval."
        )

    should_lookup_rate = cibil is not None and (
        asks_rate(message) or is_eligibility or force_emi
    )
    if should_lookup_rate:
        calls.append("query_rate")
        rate_result = invoke_data_tool(
            "query_rate", {"product_name": product, "cibil_score": cibil}
        )
        if "error" in rate_result:
            pieces.append(
                "No rate slab was found for the CIBIL score you provided; I will "
                "not estimate a rate."
            )
        else:
            pieces.append(
                f"Rate-table result: {rate_result['applicable_rate']:.2f}% per year "
                f"for CIBIL {rate_result['cibil_min']}-{rate_result['cibil_max']} "
                f"(effective {rate_result['effective_date']})."
            )

    asks_calculation = force_emi or asks_emi(message) or (
        state.get("loan_amount_requested") is not None
        and state.get("tenure_months") is not None
        and asks_combined(message)
    )
    if include_emi and asks_calculation:
        principal = state.get("loan_amount_requested")
        tenure = state.get("tenure_months")
        annual_rate = state.get("annual_rate_pct")
        if annual_rate is None and rate_result and "applicable_rate" in rate_result:
            annual_rate = rate_result["applicable_rate"]
        if principal is None:
            pieces.append("Please share the loan amount to calculate an EMI.")
        elif tenure is None:
            pieces.append("Please share the repayment tenure in months or years.")
        elif annual_rate is None:
            pieces.append(
                "Please share the annual rate or your CIBIL score so I can look up "
                "the applicable rate before calculating EMI."
            )
        else:
            calls.append("calculate_emi")
            emi_result = invoke_data_tool(
                "calculate_emi",
                {
                    "principal": principal,
                    "annual_rate_pct": annual_rate,
                    "tenure_months": tenure,
                },
            )
            emi = emi_result["monthly_emi"]
            pieces.append(
                f"Estimated monthly EMI: Rs. {emi:,.2f} for {tenure} months at "
                f"{annual_rate:.2f}% per year."
            )
            if income is not None and asks_affordability(message):
                threshold = income * 0.5
                if emi <= threshold:
                    pieces.append(
                        f"This EMI is within 50% of your stated monthly income "
                        f"(Rs. {threshold:,.2f})."
                    )
                else:
                    pieces.append(
                        f"This EMI exceeds 50% of your stated monthly income "
                        f"(Rs. {threshold:,.2f}); affordability may be a concern."
                    )

    if not pieces:
        if asks_rate(message) and cibil is None:
            response = "Please share your CIBIL score so I can look up the current rate slab."
        elif asks_eligibility(message) and income is None:
            response = "Please share your monthly income to check eligibility."
        elif asks_emi(message):
            response = (
                "Please provide a loan amount, repayment tenure, and either the "
                "annual interest rate or your CIBIL score for a rate lookup."
            )
        else:
            response, token_usage = generate_answer(
                state, "Answer only general loan questions."
            )
        return response_update(
            state,
            response,
            tool_calls=calls,
            last_rate_result=rate_result,
            token_usage=token_usage,
        )
    return response_update(
        state,
        " ".join(pieces),
        tool_calls=calls,
        last_rate_result=rate_result,
    )
