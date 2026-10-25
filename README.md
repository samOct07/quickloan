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
4. [`AI glossary`](docs/ai-glossary.md) for terms used in the course.
5. [`Wiki source pages`](docs/wiki/Home.md) for concise topic-based guides, or
   the [GitHub Wiki](https://github.com/samOct07/quickloan/wiki) after its first
   page is initialized.

## What is implemented now

This project has the US-00 data foundation and a first S03/US-07 routing
foundation:

- A repeatable SQLite seed script for four loan products, eligibility rules,
  CIBIL-based rate slabs, and rate history.
- Six text documents ready to become sources for a later retrieval (RAG) step.
- A LangGraph with five outcomes: SIMPLE-DOC, SIMPLE-RATE, SIMPLE-EMI,
  COMPLEX, and OUT_OF_SCOPE.
- A terminal chat loop with a persistent per-process conversation thread.
- Tests for graph routing, history persistence, database contents, and seed
  repeatability.

This is a **foundation, not a finished lending agent**. In particular, the
current app does not yet ingest documents into ChromaDB, query SQLite for a
personalized eligibility or rate result, or calculate EMIs. It clearly declines
to guess at these answers. See the implementation guide for the remaining work
and the PRD for the complete target behavior.

## Requirements

- Python 3.12 for the dependency set (the source code itself uses Python 3.11+
  features)
- A Groq API key to run the live classifier and conversational model
- Git (optional, if you are not already working from a clone)

The code uses Python 3.11+ features such as `TypedDict` and union type syntax.
The installed packages are listed in [`requirements.txt`](requirements.txt).

## Setup, step by step

Run commands from the project root (the folder containing this README).

### 1. Create an isolated Python environment

Keeping dependencies in a virtual environment avoids changing other Python
projects on your computer.

**macOS/Linux**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
```

### 2. Install the project dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

The requirements file includes packages for planned course milestones as well as
the current agent. The packages are pinned to compatible major-version ranges to
reduce surprise breakage as the LangChain ecosystem evolves.
On Intel Macs running Python 3.12 or later, `sentence-transformers` is skipped
because PyTorch has no compatible wheel; local Hugging Face embeddings need a
supported platform or Python 3.11.

### 3. Create your local environment file

**macOS/Linux**

```bash
cp .env.example .env
```

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

Edit `.env` and replace `GROQ_API_KEY` with your key. The other keys are
placeholders for later milestones. `.env` is ignored by Git: do not commit or
share it.

### 4. Create the local SQLite database

```bash
python data/seed.py
```

This writes `data/fastfinance_data.db` from the constants and schema in
[`data/seed.py`](data/seed.py). Running the command again recreates the database
from scratch, which makes the sample data reproducible. The generated database
is ignored by Git.

### 5. Start QuickLoan

```bash
python -m quickloan.agent
```

Ask a question in the terminal. Type `quit`, `exit`, or `bye` to finish. The
classifier and conversational answers use the configured Groq model. For rate,
eligibility, EMI, and document queries, this early version reports when the
required tool or retrieval component has not been implemented rather than
inventing an answer.

## Run the tests

From the project root, with dependencies installed:

```bash
python -m pytest
```

Tests replace model calls with small fakes and use temporary in-memory or
temporary-directory databases. They do not require a real API key or modify the
checked-in project data.

## Open the graph in LangGraph Studio

[`langgraph.json`](langgraph.json) declares the graph name, Python entry point,
and local environment file. With the project dependencies installed and `.env`
configured, run:

```bash
langgraph dev
```

The graph registered in Studio is `quickloan`, at
`quickloan.agent:graph`. The module-level graph intentionally has no SQLite
checkpointer; the terminal app attaches its own checkpointer at runtime.

## Use VS Code to run and debug

Open the QuickLoan folder itself as the VS Code workspace. The checked-in
`.vscode` files provide these Run and Debug configurations:

- **Debug QuickLoan agent** — starts `quickloan.agent` from the project root
  and loads `.env`, so breakpoints in the graph and nodes work.
- **Debug QuickLoan database seed** — steps through the repeatable database
  creation script. Running it replaces the generated seed database.
- **Debug QuickLoan tests** — runs the offline pytest suite in the debugger.

Create the `.venv` and `.env` files using the setup steps above, then choose
`.venv` as the selected Python interpreter if VS Code has not selected it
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
  quickloan/                 Agent package: graph, state, prompts, and model setup
  data/
    seed.py                  Rebuilds the local SQLite training database
    documents/               Six source documents for the planned RAG milestone
  tests/                     Offline unit tests for seeding and graph routing
  docs/
    implementation-guide.md  File map, design reasoning, and next steps
    wiki/                     Canonical Wiki pages and _Sidebar.md navigation
    wiki-git-workflow.md      GitHub Wiki initialization and Git workflow
    quickloan-prd.md          Product requirements and acceptance criteria
    wealthdesk-prd.md         Reference PRD for shared course patterns
    ai-glossary.md            Course terminology
  .env.example               Safe template for local configuration
  requirements.txt            Runtime and planned milestone dependencies
  langgraph.json              LangGraph Studio graph configuration
```

For why each of these files exists, see the
[`implementation guide`](docs/implementation-guide.md).
