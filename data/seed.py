"""Create the reproducible, fictional SQLite data set used by QuickLoan."""

import sqlite3
import os
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
configured_database = Path(os.getenv("QUICKLOAN_DATABASE_PATH", "data/fastfinance_data.db"))
DATABASE_PATH = (
    configured_database
    if configured_database.is_absolute()
    else PROJECT_DIR / configured_database
)

PRODUCTS = (
    ("personal_loan", "Personal Loan", 12, 60, 2_500_000, 2.0),
    ("home_loan", "Home Loan", 60, 360, 15_000_000, 0.5),
    ("business_loan", "Business Loan", 12, 84, 50_000_000, 2.5),
    ("gold_loan", "Gold Loan", 6, 36, 5_000_000, 1.0),
)

ELIGIBILITY_RULES = (
    ("personal_loan", 650, 25_000, 23, 58, "salaried,self-employed"),
    ("home_loan", 700, 40_000, 21, 65, "salaried,self-employed"),
    ("business_loan", 650, 30_000, 25, 65, "self-employed,salaried_with_business_income"),
    ("gold_loan", 0, 15_000, 21, 65, "all"),
)

# Fictional training data only; confirm actual product terms with FastFinance.
RATE_SLABS = (
    ("personal_loan", 650, 699, 18.99, "2026-06-01"),
    ("personal_loan", 700, 749, 15.49, "2026-06-01"),
    ("personal_loan", 750, 900, 12.99, "2026-06-01"),
    ("home_loan", 700, 749, 9.25, "2026-06-01"),
    ("home_loan", 750, 900, 8.50, "2026-06-01"),
    ("business_loan", 650, 699, 19.50, "2026-06-01"),
    ("business_loan", 700, 749, 16.50, "2026-06-01"),
    ("business_loan", 750, 900, 14.00, "2026-06-01"),
    ("gold_loan", 0, 699, 15.00, "2026-06-01"),
    ("gold_loan", 700, 749, 13.50, "2026-06-01"),
    ("gold_loan", 750, 900, 12.00, "2026-06-01"),
)


def seed_database(database_path: Path = DATABASE_PATH) -> None:
    """Rebuild all QuickLoan seed tables at ``database_path``.

    This is a development reset script, not a production schema migration.
    """
    database_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(database_path) as connection:
        connection.executescript(
            """
            DROP TABLE IF EXISTS rate_history;
            DROP TABLE IF EXISTS rate_slabs;
            DROP TABLE IF EXISTS eligibility_rules;
            DROP TABLE IF EXISTS loan_products;

            CREATE TABLE loan_products (
                product_id TEXT PRIMARY KEY,
                product_name TEXT NOT NULL,
                min_tenure_months INTEGER NOT NULL,
                max_tenure_months INTEGER NOT NULL,
                max_loan_amount REAL NOT NULL,
                processing_fee_pct REAL NOT NULL
            );
            CREATE TABLE eligibility_rules (
                product_id TEXT PRIMARY KEY REFERENCES loan_products(product_id),
                min_cibil INTEGER NOT NULL,
                min_monthly_income REAL NOT NULL,
                min_age INTEGER NOT NULL,
                max_age INTEGER NOT NULL,
                employment_types TEXT NOT NULL
            );
            CREATE TABLE rate_slabs (
                product_id TEXT NOT NULL REFERENCES loan_products(product_id),
                cibil_min INTEGER NOT NULL,
                cibil_max INTEGER NOT NULL,
                applicable_interest_rate REAL NOT NULL,
                effective_date TEXT NOT NULL,
                PRIMARY KEY (product_id, cibil_min, cibil_max),
                CHECK (cibil_min <= cibil_max)
            );
            CREATE TABLE rate_history (
                history_id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id TEXT NOT NULL REFERENCES loan_products(product_id),
                cibil_min INTEGER NOT NULL,
                cibil_max INTEGER NOT NULL,
                applicable_interest_rate REAL NOT NULL,
                effective_date TEXT NOT NULL
            );
            """
        )
        connection.executemany(
            "INSERT INTO loan_products VALUES (?, ?, ?, ?, ?, ?)", PRODUCTS
        )
        connection.executemany(
            "INSERT INTO eligibility_rules VALUES (?, ?, ?, ?, ?, ?)",
            ELIGIBILITY_RULES,
        )
        connection.executemany(
            "INSERT INTO rate_slabs VALUES (?, ?, ?, ?, ?)", RATE_SLABS
        )
        connection.executemany(
            """
            INSERT INTO rate_history
                (product_id, cibil_min, cibil_max, applicable_interest_rate, effective_date)
            VALUES (?, ?, ?, ?, ?)
            """,
            RATE_SLABS,
        )


if __name__ == "__main__":
    seed_database()
    print(f"Seeded QuickLoan database at {DATABASE_PATH}")
