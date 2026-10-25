# QuickLoan

QuickLoan is a course project for an AI loan pre-qualification assistant at
FastFinance India. It follows the WealthDesk project structure and the
requirements in [`quickloan-prd.md`](docs/quickloan-prd.md).

> QuickLoan can provide pre-qualification information only. It cannot approve
> or reject an application; final decisions require verification by FastFinance.
> The seeded rates are fictional training data, not real financial offers.

## Current progress

The initial implementation prepares the US-00 SQLite database and loan
documents, then implements the S03/US-07 LangGraph query-routing foundation:

- SIMPLE-DOC, SIMPLE-RATE, SIMPLE-EMI, COMPLEX, and OUT_OF_SCOPE classification
- Document, rate, and EMI route-specific response boundaries
- Escalation responses for high-value requests, complex self-employment,
  existing-loan requests, or explicit requests for a person
- A LangGraph graph and terminal chat loop with session IDs

RAG ingestion, SQLite rate and eligibility tool calls, and the remaining
capabilities are subsequent milestones in the PRD.

## Setup

Requires Python 3.11 or later.

```bash
python3 -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
cp .env.example .env                   # Windows: copy .env.example .env
```

Add a Groq API key to `.env` before running the chat agent. LangSmith and
OpenAI keys are only needed for their later PRD milestones.

## Initialize and run

```bash
python data/seed.py
python -m quickloan.agent
```

The current S03 graph can also be loaded by LangGraph Studio using
`langgraph.json`.

## Tests

Tests do not need API credentials:

```bash
python -m pytest
```
