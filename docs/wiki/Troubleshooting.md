# Troubleshooting

## `GROQ_API_KEY is not configured`

Copy `.env.example` to `.env`, add a valid Groq API key, and launch the agent
from the project root. Do not commit the key. Tests use a placeholder and do
not contact Groq.

## `ModuleNotFoundError` when starting the agent

Activate the project's virtual environment and run the package as a module
from the repository root:

```bash
python -m quickloan.agent
```

Do not run `quickloan/agent.py` as a standalone file; its relative imports
expect the package context.

## Database file missing

Generate the local training database from the project root:

```bash
python data/seed.py
```

The generated database is ignored by Git and is not distributed with source.

## A rate, eligibility, EMI, or document answer says a capability is unavailable

This is expected in the current scaffold. SQLite query tools, EMI calculation,
and ChromaDB ingestion/retrieval are later PRD milestones. The agent is
deliberately prevented from inventing these results.

## VS Code cannot find the interpreter or pytest

Create and activate `.venv`, install `requirements.txt`, then run **Python:
Select Interpreter** and choose the environment in the repository. Reload the
window to refresh test discovery.

## Git push says non-fast-forward

Fetch and inspect the remote before integrating it:

```bash
git fetch origin
git status
git log --oneline --graph --decorate --all -12
```

Use a normal pull/rebase workflow to reconcile commits. Avoid force-pushing
shared project or Wiki history.
