# Getting Started

Run these commands from the QuickLoan project root.

## 1. Create a virtual environment

macOS/Linux:

```bash
python3.12 -m venv .venv312
source .venv312/bin/activate
```

Windows PowerShell:

```powershell
py -3.12 -m venv .venv312
.venv312\Scripts\Activate.ps1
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

Edit `.env` and set `GROQ_API_KEY`. The default Groq model is
`openai/gpt-oss-120b`; set `QUICKLOAN_GROQ_MODEL` to a different model ID if
needed. Never commit `.env`; it contains local credentials and is excluded by
`.gitignore`.

## 4. Start the web app and test

```bash
streamlit run app.py
python -m pytest
```

The app creates missing SQLite and ChromaDB data on first startup. To rebuild
either store manually, use `python -m data.seed` or `python -m data.ingest`.
Re-seeding drops and recreates the generated SQLite tables.

To use the terminal chat:

```bash
python -m quickloan.agent
```

The live model needs a configured Groq key. Hosted evaluation additionally
needs OpenAI and LangSmith keys. Offline tests use fake models and temporary
databases, so they do not need provider credentials.

## Run the local Docker app

With Docker Desktop running:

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

Open `http://localhost:8501`. The named volume preserves generated local data
between container runs. Never copy `.env` into an image or share it.

## In VS Code

Open the repository root as the workspace, select `.venv312` as the Python
interpreter, and use **Run and Debug** (`F5`). The repository provides launch
profiles for the agent, seed script, and pytest. If a new terminal does not
activate the environment, select `.venv312` in **Python: Select Interpreter**
and enable terminal environment activation in VS Code. Recommended extensions
are listed in `.vscode/extensions.json`.

For complete platform-specific setup, see the repository
[README](https://github.com/samOct07/quickloan/blob/main/README.md).
