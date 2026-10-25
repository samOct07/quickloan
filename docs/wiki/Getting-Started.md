# Getting Started

Run these commands from the QuickLoan project root.

## 1. Create a virtual environment

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Windows PowerShell:

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
```

## 2. Install Python dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## 3. Configure your local API key

macOS/Linux:

```bash
cp .env.example .env
```

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and set `GROQ_API_KEY`. Never commit `.env`; it contains local
credentials and is excluded by `.gitignore`.

## 4. Create the local SQLite training database

```bash
python data/seed.py
```

This recreates `data/fastfinance_data.db` using fictional training data.
Re-running the command replaces the generated database.

## 5. Run QuickLoan and tests

```bash
python -m quickloan.agent
python -m pytest
```

The live agent needs a configured Groq key. Tests use fake models and temporary
databases, so they do not need provider credentials.

## In VS Code

Open the repository root as the workspace, select `.venv` as the Python
interpreter, and use **Run and Debug** (`F5`). The repository provides launch
profiles for the agent, seed script, and pytest. Recommended extensions are
listed in `.vscode/extensions.json`.

For complete platform-specific setup, see the repository
[README](https://github.com/samOct07/quickloan/blob/main/README.md).
