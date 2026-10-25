"""Shared offline fixtures for QuickLoan's unit tests."""

import os
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("GROQ_API_KEY", "test-key")


@pytest.fixture
def seeded_database(tmp_path):
    """Return a freshly seeded database inside pytest's temporary directory."""
    from data.seed import seed_database

    database_path = tmp_path / "fastfinance_data.db"
    seed_database(database_path)
    return database_path
