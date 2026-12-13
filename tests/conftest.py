"""Shared offline fixtures for QuickLoan's unit tests."""

import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

os.environ.setdefault("GROQ_API_KEY", "test-key")
os.environ.setdefault("LANGSMITH_API_KEY", "test-key")
os.environ.setdefault("LANGSMITH_PROJECT", "quickloan-tests")
os.environ.setdefault("OPENAI_API_KEY", "test-key")
os.environ.setdefault("QUICKLOAN_USE_MCP", "false")
os.environ.setdefault("QUICKLOAN_REDACTED_TRACING", "false")


@pytest.fixture(autouse=True)
def offline_input_guard(monkeypatch):
    """Keep graph tests offline while treating ordinary fixture prompts as safe."""
    from quickloan.agents import input_guard

    class SafePromptGuard:
        def invoke(self, _messages):
            return SimpleNamespace(content="0.01")

    monkeypatch.setattr(input_guard, "get_guard_llm", SafePromptGuard)


@pytest.fixture
def seeded_database(tmp_path):
    """Return a freshly seeded database inside pytest's temporary directory."""
    from data.seed import seed_database

    database_path = tmp_path / "fastfinance_data.db"
    seed_database(database_path)
    return database_path


@pytest.fixture(autouse=True)
def isolated_tool_database(tmp_path, monkeypatch):
    """Give every test a private seed database instead of using project data."""
    from data.seed import seed_database
    from quickloan import tools

    database_path = tmp_path / "tools.db"
    seed_database(database_path)
    monkeypatch.setattr(tools, "DATABASE_PATH", database_path)


@pytest.fixture
def sqlite_checkpointer():
    """Yield a fresh in-memory SQLite checkpointer for isolated graph tests."""
    from langgraph.checkpoint.sqlite import SqliteSaver

    with SqliteSaver.from_conn_string(":memory:") as checkpointer:
        yield checkpointer


@pytest.fixture
def mock_judge(monkeypatch):
    """Return a deterministic test judge when PYTEST_MOCK_JUDGE is enabled."""
    if os.getenv("PYTEST_MOCK_JUDGE", "false").lower() != "true":
        pytest.skip("Set PYTEST_MOCK_JUDGE=true to use the deterministic judge.")
    monkeypatch.setenv("PYTEST_MOCK_JUDGE", "true")
    return lambda *_args, **_kwargs: {"score": 1.0, "reasoning": "Deterministic test result."}
