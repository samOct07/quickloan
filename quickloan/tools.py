"""Validated SQLite and deterministic calculation tools for QuickLoan."""

import os
import json
import sqlite3
from pathlib import Path
from typing import Any, TypedDict

from langchain_core.tools import StructuredTool
from langchain_groq import ChatGroq
from langchain_ollama import ChatOllama

from .config import (
    DATABASE_PATH,
    LLAMAGUARD_MAX_TOKENS,
    LLAMAGUARD_MODEL,
    MAX_TOKENS,
    MODEL_NAME,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    TEMPERATURE,
)


class RateResult(TypedDict, total=False):
    applicable_rate: float
    cibil_min: int
    cibil_max: int
    effective_date: str
    error: str


class EligibilityResult(TypedDict, total=False):
    eligible: bool
    reason: str
    max_amount: float | None
    product_name: str
    min_income: float
    min_cibil: int
    min_age: int
    max_age: int
    error: str


def get_llm(*, classifier: bool = False) -> Any:
    """Create the selected Groq or Ollama client."""
    provider = os.getenv("QUICKLOAN_LLM_PROVIDER", "groq").lower()
    if provider == "ollama":
        return ChatOllama(
            model=OLLAMA_MODEL,
            base_url=OLLAMA_BASE_URL,
            temperature=0.0 if classifier else TEMPERATURE,
            num_predict=512 if classifier else MAX_TOKENS,
        )
    if provider != "groq":
        raise ValueError("QUICKLOAN_LLM_PROVIDER must be either 'groq' or 'ollama'.")
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key or api_key == "your_groq_api_key_here":
        raise RuntimeError(
            "GROQ_API_KEY is not configured. Copy .env.example to .env and add "
            "your Groq API key before starting the agent."
        )
    return ChatGroq(
        api_key=api_key,
        model=MODEL_NAME,
        temperature=0.0 if classifier else TEMPERATURE,
        max_tokens=512 if classifier else MAX_TOKENS,
    )


def get_guard_llm() -> ChatGroq:
    """Create the Groq-hosted Prompt Guard client independently of the chat provider."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key or api_key == "your_groq_api_key_here":
        raise RuntimeError(
            "GROQ_API_KEY is required for Llama Prompt Guard, including when "
            "QUICKLOAN_LLM_PROVIDER=ollama."
        )
    return ChatGroq(
        api_key=api_key,
        model=LLAMAGUARD_MODEL,
        temperature=0.0,
        max_tokens=LLAMAGUARD_MAX_TOKENS,
    )


def query_rate(
    product_name: str, cibil_score: int, *, database_path: Path = DATABASE_PATH
) -> RateResult:
    """Return the configured rate slab for a product and stated CIBIL score.

    Rates come from SQLite, never from model-generated arithmetic. Both slab
    bounds are inclusive; parameterized SQL keeps user values out of the query
    text.
    """
    product = _validate_product(product_name)
    _validate_cibil(cibil_score)
    with sqlite3.connect(database_path) as connection:
        row = connection.execute(
            """
            SELECT applicable_interest_rate, cibil_min, cibil_max, effective_date
            FROM rate_slabs
            WHERE product_id = ? AND cibil_min <= ? AND cibil_max >= ?
            """,
            (product, cibil_score, cibil_score),
        ).fetchone()
    if row is None:
        return {"error": "not_found"}
    return {
        "applicable_rate": float(row[0]),
        "cibil_min": int(row[1]),
        "cibil_max": int(row[2]),
        "effective_date": str(row[3]),
    }


def query_eligibility(
    product_name: str,
    monthly_income: float,
    cibil_score: int,
    age: int = 30,
    employment_type: str = "salaried",
    appraised_gold_value: float | None = None,
    *,
    database_path: Path = DATABASE_PATH,
) -> EligibilityResult:
    """Check stated details against seeded rules; this is not loan approval.

    Rule checks run in a stable order so the response gives one actionable
    reason at a time. Gold-loan maximum principal is capped by both the product
    limit and the configured 75% loan-to-value calculation.
    """
    product = _validate_product(product_name)
    _validate_cibil(cibil_score)
    if monthly_income < 0:
        raise ValueError("monthly_income must not be negative.")
    if age < 0 or age > 120:
        raise ValueError("age must be between 0 and 120.")
    if employment_type not in {"salaried", "self-employed", "salaried_with_business_income", "retired"}:
        raise ValueError("Unsupported employment_type.")
    if appraised_gold_value is not None and appraised_gold_value < 0:
        raise ValueError("appraised_gold_value must not be negative.")

    with sqlite3.connect(database_path) as connection:
        row = connection.execute(
            """
            SELECT p.product_name, p.max_loan_amount, e.min_cibil,
                   e.min_monthly_income, e.min_age, e.max_age, e.employment_types
            FROM loan_products AS p
            JOIN eligibility_rules AS e USING (product_id)
            WHERE p.product_id = ?
            """,
            (product,),
        ).fetchone()
    if row is None:
        return {"error": "not_found"}

    product_label, product_cap, min_cibil, min_income, min_age, max_age, types = row
    allowed_types = set(types.split(","))
    result: EligibilityResult = {
        "eligible": False,
        "product_name": str(product_label),
        "min_income": float(min_income),
        "min_cibil": int(min_cibil),
        "min_age": int(min_age),
        "max_age": int(max_age),
    }
    if cibil_score < min_cibil:
        result["reason"] = f"CIBIL score is below this product's minimum of {min_cibil}."
    elif monthly_income < min_income:
        result["reason"] = f"Monthly income is below the minimum of Rs. {min_income:,.0f}."
    elif not min_age <= age <= max_age:
        result["reason"] = f"Applicant age must be between {min_age} and {max_age}."
    elif employment_type not in allowed_types and "all" not in allowed_types:
        result["reason"] = "Employment type does not meet this product's stated criteria."
    else:
        result["eligible"] = True
        if product == "gold_loan":
            ltv_amount = (
                appraised_gold_value * 0.75
                if appraised_gold_value is not None
                else float(product_cap)
            )
            result["max_amount"] = min(float(product_cap), ltv_amount)
        else:
            result["max_amount"] = float(product_cap)
    return result


def calculate_emi(
    principal: float, annual_rate_pct: float, tenure_months: int
) -> dict[str, float]:
    """Calculate monthly EMI using the standard amortizing-loan formula.

    The annual percentage rate is converted to a monthly decimal rate. The
    zero-rate branch avoids division by zero and reduces to principal divided
    by the number of payments.
    """
    if principal <= 0:
        raise ValueError("principal must be greater than zero.")
    if annual_rate_pct < 0 or annual_rate_pct > 100:
        raise ValueError("annual_rate_pct must be between 0 and 100.")
    if tenure_months <= 0 or tenure_months > 600:
        raise ValueError("tenure_months must be between 1 and 600.")
    monthly_rate = annual_rate_pct / 12 / 100
    if monthly_rate == 0:
        emi = principal / tenure_months
    else:
        growth = (1 + monthly_rate) ** tenure_months
        emi = principal * monthly_rate * growth / (growth - 1)
    return {"monthly_emi": round(emi, 2)}


def invoke_data_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Execute a data tool over MCP by default, or directly for local debugging.

    Keeping tool logic in the local functions makes MCP a transport boundary,
    not a second implementation of lending calculations. The direct path is
    useful for development but does not change the tool's deterministic rules.
    """
    use_mcp = os.getenv("QUICKLOAN_USE_MCP", "true").lower() in {"1", "true", "yes"}
    if use_mcp:
        from .mcp_client import call_tool

        result = call_tool(name, arguments)
    elif name == "query_rate":
        result = query_rate(**arguments, database_path=DATABASE_PATH)
    elif name == "query_eligibility":
        result = query_eligibility(**arguments, database_path=DATABASE_PATH)
    elif name == "calculate_emi":
        result = calculate_emi(**arguments)
    else:
        raise ValueError(f"Unknown QuickLoan data tool: {name}")
    if (
        isinstance(result, list)
        and len(result) == 1
        and isinstance(result[0], dict)
        and result[0].get("type") == "text"
        and isinstance(result[0].get("text"), str)
    ):
        try:
            result = json.loads(result[0]["text"])
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"QuickLoan tool {name!r} returned invalid JSON.") from exc
    if not isinstance(result, dict):
        raise RuntimeError(f"QuickLoan tool {name!r} returned an invalid response.")
    return result


def build_langchain_tools(database_path: Path = DATABASE_PATH) -> list[StructuredTool]:
    """Return the validated tools with their database path bound for an agent."""
    def rate_tool(product_name: str, cibil_score: int) -> RateResult:
        return query_rate(product_name, cibil_score, database_path=database_path)

    def eligibility_tool(
        product_name: str,
        monthly_income: float,
        cibil_score: int,
        age: int = 30,
        employment_type: str = "salaried",
    ) -> EligibilityResult:
        return query_eligibility(
            product_name,
            monthly_income,
            cibil_score,
            age,
            employment_type,
            database_path=database_path,
        )

    return [
        StructuredTool.from_function(
            func=rate_tool,
            name="query_rate",
            description="Look up the SQLite rate slab for a product and CIBIL score.",
        ),
        StructuredTool.from_function(
            func=eligibility_tool,
            name="query_eligibility",
            description="Check stated applicant details against product eligibility rules.",
        ),
        StructuredTool.from_function(
            func=calculate_emi,
            name="calculate_emi",
            description="Calculate the monthly EMI for a principal, annual percentage rate, and tenure.",
        ),
    ]


def _validate_product(product_name: str) -> str:
    product = product_name.strip().lower().replace(" ", "_")
    return product


def _validate_cibil(cibil_score: int) -> None:
    if not 0 <= cibil_score <= 900:
        raise ValueError("cibil_score must be between 0 and 900.")
