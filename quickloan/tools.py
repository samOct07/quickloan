"""Factory for the configured QuickLoan Groq chat models."""

import os

from langchain_groq import ChatGroq

from .config import MAX_TOKENS, MODEL_NAME, TEMPERATURE


def get_llm(*, classifier: bool = False) -> ChatGroq:
    """Create a model client, using deterministic settings for classification.

    The key is read at call time rather than module import time. This keeps
    imports possible in offline tests and allows tests to substitute a fake.
    """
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
        max_tokens=150 if classifier else MAX_TOKENS,
    )
