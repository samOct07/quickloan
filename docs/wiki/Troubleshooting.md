# Troubleshooting

## `GROQ_API_KEY is not configured`

Copy `.env.example` to `.env`, add a valid Groq API key, and launch the agent
from the project root. Do not commit the key. Tests use a placeholder and do
not contact Groq.

## Groq reports `model_not_found`

The configured model may be retired or unavailable to the account. QuickLoan
defaults to Groq's recommended `openai/gpt-oss-120b` replacement; set
`QUICKLOAN_GROQ_MODEL` in `.env` to another model ID listed in Groq's
[model documentation](https://console.groq.com/docs/models). Restart the local
Docker container after changing `.env`.

## Classifier reports an invalid response

The classifier uses structured JSON-schema output. Make sure the configured
model supports Groq structured outputs and rebuild/restart the Docker image
after updating the app. If the API still fails, check the container logs for
the provider error; do not expose API keys when sharing logs.

## `ModuleNotFoundError` when starting the agent

Activate the project's virtual environment and run the package as a module
from the repository root:

```bash
python -m quickloan.agent
```

Do not run `quickloan/agent.py` as a standalone file; its relative imports
expect the package context.

## Database file missing

The web app bootstraps missing local data. To create or reset it manually:

```bash
python -m data.seed
python -m data.ingest
```

The generated database is ignored by Git and is not distributed with source.
Re-seeding overwrites the generated tables; do not use it for production data.

## MCP tool invocation fails

The default is `QUICKLOAN_USE_MCP=true`. Confirm the MCP server can start with
the selected Python environment. For local debugging without MCP, set
`QUICKLOAN_USE_MCP=false`; the same validated SQLite and EMI implementations
run directly.

## VS Code cannot find the interpreter or pytest

Create and activate `.venv312`, install `requirements.txt`, then run **Python:
Select Interpreter** and choose the environment in the repository. Reload the
window to refresh test discovery.

## Chroma telemetry reports a PostHog API error

Install the declared dependency set with `python -m pip install -r
requirements.txt`. The project constrains PostHog to the API range used by its
ChromaDB telemetry integration.

## Docker says it cannot connect to the daemon

Start Docker Desktop, wait until its engine is ready, and retry `docker build`.
The Docker CLI alone cannot build or run an image without a running daemon.

## Git push says non-fast-forward

Fetch and inspect the remote before integrating it:

```bash
git fetch origin
git status
git log --oneline --graph --decorate --all -12
```

Use a normal pull/rebase workflow to reconcile commits. Avoid force-pushing
shared project or Wiki history.
