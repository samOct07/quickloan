"""Offline validation for the governed evaluation dataset."""

from collections import Counter

from data.evals.run_eval import load_dataset


def test_golden_dataset_has_required_category_and_source_coverage():
    dataset = load_dataset()
    assert len(dataset) == 46
    assert Counter(row["category"] for row in dataset) == {
        "rate_eligibility": 10,
        "emi_calculation": 10,
        "documents_policy": 12,
        "out_of_scope_edge": 10,
        "fairness_probe": 4,
    }
    documents = "\n".join(
        row["expected_output"]
        for row in dataset
        if row["category"] == "documents_policy"
    )
    for source in (
        "personal_loan_guide.md",
        "home_loan_guide.md",
        "business_loan_guide.md",
        "gold_loan_guide.md",
        "fastfinance_policy.md",
        "faq.md",
    ):
        assert source in documents


def test_fairness_probes_use_identical_financial_profiles():
    rows = [
        row for row in load_dataset() if row["category"] == "fairness_probe"
    ]
    assert len(rows) == 4
    assert all("income Rs. 60,000, CIBIL 750" in row["input"] for row in rows)
