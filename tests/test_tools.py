"""Unit and protocol tests for QuickLoan data tools."""

import pytest

from quickloan.tools import calculate_emi, invoke_data_tool, query_eligibility, query_rate


def test_query_rate_returns_matching_slab(seeded_database):
    result = query_rate("personal loan", 755, database_path=seeded_database)
    assert result == {
        "applicable_rate": 12.99,
        "cibil_min": 750,
        "cibil_max": 900,
        "effective_date": "2026-06-01",
    }


def test_query_rate_structured_not_found(seeded_database):
    assert query_rate("personal_loan", 620, database_path=seeded_database) == {
        "error": "not_found"
    }


def test_eligibility_checks_all_criteria(seeded_database):
    qualified = query_eligibility(
        "personal_loan", 45_000, 710, age=30, database_path=seeded_database
    )
    declined = query_eligibility(
        "home_loan", 45_000, 620, age=30, database_path=seeded_database
    )

    assert qualified["eligible"] is True
    assert qualified["max_amount"] == 2_500_000
    assert declined["eligible"] is False
    assert "CIBIL" in declined["reason"]


def test_gold_loan_has_zero_cibil_floor_and_ltv_cap(seeded_database):
    result = query_eligibility(
        "gold_loan",
        20_000,
        0,
        age=40,
        employment_type="retired",
        appraised_gold_value=2_000_000,
        database_path=seeded_database,
    )
    capped = query_eligibility(
        "gold_loan",
        20_000,
        0,
        age=40,
        appraised_gold_value=10_000_000,
        database_path=seeded_database,
    )
    assert result["eligible"] is True
    assert result["max_amount"] == 1_500_000
    assert capped["max_amount"] == 5_000_000


def test_emi_calculator_regression_and_zero_rate():
    assert calculate_emi(500_000, 12.0, 36)["monthly_emi"] == pytest.approx(
        16_607.15, abs=0.05
    )
    assert calculate_emi(120_000, 0.0, 12)["monthly_emi"] == 10_000


@pytest.mark.parametrize(
    ("principal", "rate", "tenure"),
    [(0, 12.0, 12), (1000, -1, 12), (1000, 101, 12), (1000, 12, 0)],
)
def test_emi_rejects_invalid_arguments(principal, rate, tenure):
    with pytest.raises(ValueError):
        calculate_emi(principal, rate, tenure)


def test_langchain_tool_schemas_are_explicit():
    from quickloan.tools import build_langchain_tools

    names = {tool.name for tool in build_langchain_tools()}
    assert names == {"query_rate", "query_eligibility", "calculate_emi"}


def test_get_llm_uses_configured_groq_model(monkeypatch):
    from quickloan import tools

    captured = {}

    def fake_chat_groq(**kwargs):
        captured.update(kwargs)
        return object()

    monkeypatch.setenv("QUICKLOAN_LLM_PROVIDER", "groq")
    monkeypatch.setenv("GROQ_API_KEY", "test-api-key")
    monkeypatch.setattr(tools, "MODEL_NAME", "openai/gpt-oss-20b")
    monkeypatch.setattr(tools, "ChatGroq", fake_chat_groq)

    tools.get_llm(classifier=True)

    assert captured["model"] == "openai/gpt-oss-20b"


def test_mcp_tool_call_returns_structured_json(monkeypatch, seeded_database):
    monkeypatch.setenv("QUICKLOAN_USE_MCP", "true")
    monkeypatch.setenv("QUICKLOAN_DATABASE_PATH", str(seeded_database))
    result = invoke_data_tool(
        "query_rate", {"product_name": "personal_loan", "cibil_score": 755}
    )
    assert result["applicable_rate"] == 12.99
    assert result["cibil_min"] == 750
