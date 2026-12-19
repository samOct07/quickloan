# QuickLoan

QuickLoan is a learning project for an AI loan pre-qualification assistant at
FastFinance India. It is a separate Python project modeled on the WealthDesk
course setup and follows the detailed [`QuickLoan PRD`](docs/quickloan-prd.md).

> **Important:** QuickLoan is not a lender and does not approve or reject loans.
> The database contains fictional training values. They are not real FastFinance
> offers, financial advice, or a basis for an actual lending decision.

## Start here

If you are new to the code, read these in order:

1. This README for setup, commands, and the current implementation boundary.
2. [`Implementation guide`](docs/implementation-guide.md) for the file-by-file
   walkthrough, request flow, design reasoning, and next development steps.
3. [`QuickLoan PRD`](docs/quickloan-prd.md) for product requirements and
   acceptance criteria.
4. [`Render deployment checklist`](docs/render-deployment-checklist.md) for
   hosting setup to complete later.
5. [`AI glossary`](docs/ai-glossary.md) for terms used in the course.
6. [`Wiki source pages`](docs/wiki/Home.md) for concise topic-based guides, or
   the [GitHub Wiki](https://github.com/samOct07/quickloan/wiki) after its first
   page is initialized.
7. [`Agent learning path`](docs/learning/README.md) for a step-by-step,
   code-first course with a locally generated presentation.

## Implemented capabilities

- LangGraph routes document, rate/eligibility, EMI, complex-review, and
  out-of-scope requests to specialist steps.
- ChromaDB RAG indexes six source documents and cites retrieved filenames.
- SQLite tools return seeded eligibility/rate results; the EMI formula is
  deterministic. MCP STDIO exposes the same three data tools.
- Multi-turn state remembers the most recently stated profile values.
- Unicode-normalized input checks, Aadhaar/PAN detection, semantic Llama Prompt
  Guard screening, compliance checks, CIBIL disclosure, and a
  human-in-the-loop pause/resume flow are included.
- Model-bound and saved customer chat text redacts names, emails, and numeric
  values; the original numeric facts remain in local graph state for
  deterministic checks. Model history and Streamlit requests are bounded.
- RAG ingestion requires the approved source hashes in
  [`data/documents/manifest.json`](data/documents/manifest.json) before it
  replaces the Chroma collection.
- Streamlit provides chat with complete sample prompts, a date-filtered history
  tab for the current browser session, masked CIBIL status, last rate result,
  token and latency metrics, estimated provider cost, session question/message
  counts, safety and out-of-scope counts, human-review cases, and session
  clearing.
- LangSmith tracing is optional and redacts applicant text and financial
  values. Baseline evaluation, prompt versions, Docker, and Render Blueprint
  configuration are included.

This remains a **training demonstration, not a production lending service**.
The data is fictional; the “Escalate to Loan Officer” action does not actually
notify an officer. See the [implementation guide](docs/implementation-guide.md)
for the architecture, privacy boundary, and limitations.

## Future plans

An opt-in browser extension or bank-embedded widget is a possible future
customer interface, not an existing feature. It would require a secure,
authenticated HTTPS API, bank-approved domain access, privacy and security
controls, production-ready persistence, and a real human-support workflow.
The extension should open only through a customer action and must not inspect
bank account pages or credentials. See the Wiki's
[Future Roadmap](docs/wiki/Future-Roadmap.md) for the proposed architecture,
safeguards, and delivery phases.

## Requirements

- Python 3.12 for the complete dependency set
- A Groq API key for Llama Prompt Guard; also used by the classifier and
  conversational model when Groq is the configured provider
- An OpenAI API key only for hosted LLM-as-judge evaluation
- A LangSmith API key only for hosted tracing/evaluation
- Git (optional, if you are not already working from a clone)

The code uses Python 3.11+ features such as `TypedDict` and union type syntax.
The app's runtime packages are listed in [`requirements.txt`](requirements.txt).
Install [`requirements-dev.txt`](requirements-dev.txt) for the full course,
evaluation, and test dependencies.
The defaults cap recent model history at 8,000 characters and Streamlit requests
at 10 per session per minute. These in-process limits are for the demo only;
there is no hard provider-spend cap.

To change an indexed policy document, review the Markdown edit and update its
SHA-256 entry in `data/documents/manifest.json`, then run `python -m data.ingest`.
Ingestion rejects unlisted, modified, oversized, or invalidly encoded sources
before replacing the existing Chroma collection.

## Setup, step by step

Run commands from the project root (the folder containing this README).

### 1. Create an isolated Python environment

Keeping dependencies in a virtual environment avoids changing other Python
projects on your computer.

**macOS/Linux**

```bash
python3.12 -m venv .venv312
source .venv312/bin/activate
```

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv312
.venv312\Scripts\Activate.ps1
```

### 2. Install the project dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
```

The development requirements include the complete course stack. On Intel Macs,
the document index uses CPU ONNX embeddings; PyTorch-based
`sentence-transformers` is skipped because compatible wheels are unavailable
for this setup.

### 3. Create your local environment file

**macOS/Linux**

```bash
cp .env.example .env
```

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

Edit `.env` and replace `GROQ_API_KEY` with your key. Llama Prompt Guard uses
Groq even when the conversational provider is Ollama. `LANGSMITH_API_KEY` and
`OPENAI_API_KEY` are optional unless using hosted tracing or evaluation. `.env`
is ignored by Git: do not commit or share it.

### 4. Create the local SQLite database

The app initializes the SQLite sample data and the ChromaDB document index
automatically on its first startup. To seed or rebuild them manually:

```bash
python -m data.seed
python -m data.ingest
```

`data.seed` drops and recreates its generated tables. Do not run it against
production data.

### 5. Start QuickLoan

```bash
streamlit run app.py
```

To use the terminal chat instead, run `python -m quickloan.agent`. Type `quit`,
`exit`, or `bye` to finish. The default provider is Groq; Ollama can be selected
with `QUICKLOAN_LLM_PROVIDER=ollama` and configured model/base URL settings.
Groq defaults to `openai/gpt-oss-120b`; choose another available model with
`QUICKLOAN_GROQ_MODEL` in `.env`.

### Run the local Docker app

With Docker Desktop running, build and start the local Streamlit container:

```bash
docker build -t quickloan:local .
docker run --rm --name quickloan-local \
  --env-file .env \
  -p 127.0.0.1:8501:8501 \
  -v quickloan-local-data:/var/data \
  -e QUICKLOAN_DATABASE_PATH=/var/data/fastfinance_data.db \
  -e QUICKLOAN_CHECKPOINT_PATH=/var/data/checkpoints.db \
  -e QUICKLOAN_VECTORSTORE_PATH=/var/data/vectorstore \
  quickloan:local
```

Open `http://localhost:8501`. The named Docker volume keeps the generated
SQLite, checkpoint, and Chroma files between container runs. Stop with
`Ctrl+C`; `--rm` removes the stopped container but not its named volume. Do not
share your `.env` file or put secrets in the image.

## Deploy to Streamlit Community Cloud

The repository root contains the Streamlit entry point (`app.py`) and a
runtime-only [`requirements.txt`](requirements.txt). On first startup, the app
creates its fictional SQLite seed data and document index automatically.

1. Push the repository to GitHub and choose **Deploy an app** in
   [Streamlit Community Cloud](https://share.streamlit.io/).
2. Select this repository, the branch to deploy, and `app.py` as the main file.
3. In the app's **Advanced settings**, choose Python 3.12.
4. Add these values in the app's **Secrets** settings:

   ```toml
   GROQ_API_KEY = "your_groq_api_key"
   QUICKLOAN_USE_MCP = "false"
   QUICKLOAN_REDACTED_TRACING = "false"
   ```

   `GROQ_API_KEY` is required. The MCP setting uses the app's direct local data
   tools, avoiding a separate MCP process on Community Cloud. Add
   `LANGSMITH_API_KEY` only if you intend to use redacted tracing.

Community Cloud's local filesystem is ephemeral; generated data and graph
checkpoints can be lost when the app restarts. Chat history is held in the
current browser session. Use persistent external storage and authentication
before using this demo for real customer data. Deployment still requires your
GitHub, Streamlit, and Groq accounts; this repository cannot publish it for you.

## Run the tests

From the project root, with dependencies installed:

```bash
python -m pytest
```

Tests replace model calls with small fakes and use temporary in-memory or
temporary-directory databases. They do not require a real API key or modify the
checked-in project data. Install `requirements-dev.txt` first.

## Open the graph in LangGraph Studio

[`langgraph.json`](langgraph.json) declares the graph name, Python entry point,
and local environment file. With the project dependencies installed and `.env`
configured, run:

```bash
langgraph dev
```

The graph registered in Studio is `quickloan`, at
`quickloan.agent:graph`. LangGraph Studio supplies persistence for this exported
graph; the terminal and Streamlit apps attach SQLite checkpointers at runtime.

## Use VS Code to run and debug

Open the QuickLoan folder itself as the VS Code workspace. The checked-in
`.vscode` files provide these Run and Debug configurations:

- **Debug QuickLoan agent** — starts `quickloan.agent` from the project root
  and loads `.env`, so breakpoints in the graph and nodes work.
- **Debug QuickLoan database seed** — steps through the repeatable database
  creation script. Running it replaces the generated seed database.
- **Debug QuickLoan tests** — runs the offline pytest suite in the debugger.

Create the `.venv312` and `.env` files using the setup steps above, then choose
`.venv312` as the selected Python interpreter if VS Code has not selected it
automatically. Set a breakpoint in a Python file, open **Run and Debug**
(`F5`), and select the configuration you want.

The project recommends extensions in [`.vscode/extensions.json`](.vscode/extensions.json).
VS Code will offer to install these when you open the repository:

| Extension | What it adds |
|---|---|
| Python (`ms-python.python`) | Interpreter selection, Python environment management, test discovery, and editor integration. |
| Python Debugger (`ms-python.debugpy`) | Breakpoint debugging for the launch configurations above. |
| Pylance (`ms-python.vscode-pylance`) | Python language intelligence, navigation, and type diagnostics. |
| Ruff (`charliermarsh.ruff`) | Python linting and formatting using the project Ruff settings. |
| Code Spell Checker (`streetsidesoftware.code-spell-checker`) | Spelling checks for docs and source; project-specific terms are whitelisted in settings. |
| LangGraph (`langchain.langgraph`) | LangGraph development and Studio integration, if available in your VS Code setup. |

The Python, Python Debugger, and Pylance extensions are the core
recommendations. Ruff, spell-checking, and LangGraph tooling are helpful
development add-ons.

## Deploy to Render

The repository includes [`render.yaml`](render.yaml) as a Render Blueprint.
Deployment is deferred while local development is the focus. When ready, follow
the [Render deployment checklist](docs/render-deployment-checklist.md).
To deploy:

1. Push this repository to GitHub and connect it to Render.
2. Create a new **Blueprint** and select the repository.
3. Supply `GROQ_API_KEY` as a secret when prompted. `LANGSMITH_API_KEY` is
   optional; leave tracing disabled or omit a key if you do not use LangSmith.
4. Review the `quickloan` web service and its persistent disk mounted at
   `/var/data`, then apply the Blueprint.
5. Wait for the Docker build and health check at `/_stcore/health` to pass.
   Render then provides the public service URL.

The local `Dockerfile` uses the production dependencies in
[`requirements.txt`](requirements.txt) through
[`requirements-render.txt`](requirements-render.txt); it can be checked with
`docker build -t quickloan .` and run with
`docker run --env-file .env -p 127.0.0.1:8501:8501 quickloan`. The full course and
evaluation dependency set is in [`requirements-dev.txt`](requirements-dev.txt).
Do not put real keys in a Docker image or source file. Deployment requires
your Render account and provider credentials; the repository configuration
alone cannot publish the service.

## Wiki and documentation Git workflow

The GitHub Wiki is enabled. Its pages have a separate Git repository and
history from this project. The maintained source pages are in
[`docs/wiki/`](docs/wiki/Home.md), so edits can be reviewed and versioned in
the main project before publishing.

See [`Wiki Git workflow`](docs/wiki-git-workflow.md) for one-time initialization
and the exact clone, copy, commit, and push commands. GitHub requires the first
Wiki page to be created in the web UI before the `quickloan.wiki.git` remote
becomes available.

## Project layout

```text
quickloan/
  .vscode/
    extensions.json        Recommended VS Code extensions
    launch.json             Run/debug configs for agent, seed script, and tests
    settings.json           Workspace Python, pytest, and spelling settings
  quickloan/
    agents/                  Typed LangGraph nodes split by responsibility
    graph.py                 StateGraph wiring and compiled local graph
    state.py                 MessagesState-based TypedDict state contract
    web.py                   Streamlit session/components and UI actions
    tools.py                 Validated data functions and LLM construction
  data/
    seed.py                  Rebuilds the fictional SQLite training database
    ingest.py                Builds the ChromaDB source index
    evals/                   Governed dataset and hosted evaluation runner
    documents/               Six RAG source documents
  tests/                     Offline tools, routing, safety, and eval tests
  app.py                     Streamlit web interface
  mcp_server.py              MCP STDIO tool server
  Dockerfile                 Container build
  requirements-render.txt    Runtime-only container dependencies
  render.yaml                Render Blueprint
  docs/
    implementation-guide.md  File map, design reasoning, and next steps
    wiki/                     Canonical Wiki pages and _Sidebar.md navigation
    wiki-git-workflow.md      GitHub Wiki initialization and Git workflow
    quickloan-prd.md          Product requirements and acceptance criteria
    wealthdesk-prd.md         Reference PRD for shared course patterns
    ai-glossary.md            Course terminology
  .env.example               Safe template for local configuration
  requirements.txt            Runtime dependencies for deployment
  requirements-dev.txt        Full course, evaluation, and test dependencies
  langgraph.json              LangGraph Studio graph configuration
```

For why each of these files exists, see the
[`implementation guide`](docs/implementation-guide.md).
