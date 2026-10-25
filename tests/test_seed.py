"""Regression tests for the QuickLoan SQLite schema and seed data."""

import sqlite3

from data.seed import seed_database


def test_seed_creates_all_products_and_required_tables(seeded_database):
    with sqlite3.connect(seeded_database) as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        assert {
            "loan_products",
            "eligibility_rules",
            "rate_slabs",
            "rate_history",
        } <= tables
        assert connection.execute("SELECT COUNT(*) FROM loan_products").fetchone()[0] == 4
        assert connection.execute("SELECT COUNT(*) FROM eligibility_rules").fetchone()[0] == 4


def test_top_rate_slab_has_non_null_upper_bound(seeded_database):
    """The best CIBIL band must match a normal parameterized range query."""
    with sqlite3.connect(seeded_database) as connection:
        row = connection.execute(
            """
            SELECT cibil_min, cibil_max, applicable_interest_rate
            FROM rate_slabs
            WHERE product_id = ? AND cibil_min <= ? AND cibil_max >= ?
            """,
            ("personal_loan", 755, 755),
        ).fetchone()

    assert row == (750, 900, 12.99)


def test_gold_loan_has_no_cibil_floor(seeded_database):
    """Gold-loan training rules intentionally set the CIBIL minimum to zero."""
    with sqlite3.connect(seeded_database) as connection:
        minimum = connection.execute(
            "SELECT min_cibil FROM eligibility_rules WHERE product_id = ?",
            ("gold_loan",),
        ).fetchone()[0]
    assert minimum == 0


def test_seed_is_repeatable(seeded_database):
    seed_database(seeded_database)
    with sqlite3.connect(seeded_database) as connection:
        assert connection.execute("SELECT COUNT(*) FROM rate_history").fetchone()[0] == 11
