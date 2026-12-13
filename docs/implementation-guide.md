# QuickLoan implementation guide

This guide describes the implemented learning application, its data flow, and
the operational boundaries that matter when running it. Follow the
[README](../README.md) for setup and deployment commands and the
[QuickLoan PRD](quickloan-prd.md) for product requirements.

## What QuickLoan does

QuickLoan is a fictional FastFinance India loan pre-qualification assistant.
It routes lending questions to document retrieval, SQLite eligibility and rate
lookups, or deterministic EMI calculation. Complex requests pause for a human
decision in the UI. The sample rates and eligibility data are for training
only; the application is not a lender, does not approve loans, and must not be
used to make real financial decisions.

The graph in [`quickloan/graph.py`](../quickloan/graph.py) uses a Query
Analyst, Documents Agent, Rates Agent, Calculator Agent, Review step, and
Compliance step. Each node is implemented in its own module under
[`quickloan/agents/`](../quickloan/agents/), with deterministic routing/policy,
profile extraction, and shared response helpers separated for reuse.
[`quickloan/state.py`](../quickloan/state.py) extends LangGraph's
`MessagesState`, using its `add_messages` reducer for typed
`HumanMessage`/`AIMessage` conversation history instead of maintaining a
second, parallel history list.

## Request lifecycle

1. `initial_state` creates per-turn state. A thread ID isolates one conversation
   in LangGraph's SQLite checkpointer.
2. The input guard removes selected invisible Unicode for checking, blocks
   Aadhaar/PAN-shaped identifiers and known injection phrases, then screens
   other messages with Groq-hosted Llama Prompt Guard. Blocked requests go
   directly to the decline step; guard-service errors stop the request rather
   than sending unchecked text onward.
3. `classify` extracts the latest stated applicant facts and applies
   deterministic routing rules before asking the configured LLM to classify
   less obvious messages. The classifier uses constrained JSON-schema output
   and a larger token budget so reasoning models return a validated route.
4. The graph routes to one specialist:
   - **Documents:** query ChromaDB, answer from retrieved excerpts, and cite
     source filenames. If nothing relevant is found, the response says so.
   - **Rates:** use SQLite-backed eligibility and rate tools. Rates are never
     estimated by the model.
   - **Calculator:** calculate EMI with the deterministic amortization
     formula. Combined eligibility/rate/affordability requests chain the
     eligibility, rate, and EMI tools.
   - **Review:** pause with a LangGraph interrupt for complex requests.
     “Qualify Automatically” resumes the deterministic checks; “Escalate”
     acknowledges the request but does not contact or notify a loan officer.
   - **Decline:** refuse out-of-scope or guarded requests.
5. The Compliance step prevents approval claims, blocks unverified rate
   figures, adds the stated-CIBIL disclosure, and ensures a general
   pre-qualification disclaimer is present.
6. The graph stores conversation state for the active thread. The Streamlit
   **Clear this session** control deletes that thread from the checkpointer and
   clears the current browser session.

## Data and integrations

| Path | Responsibility |
|---|---|
| [`data/seed.py`](../data/seed.py) | Creates fictional loan products, eligibility rules, rate slabs, and rate history in SQLite. Re-seeding drops and recreates these tables; it is a development reset, not a production migration. |
| [`data/documents/`](../data/documents/) | Six source documents used for policy and product guidance. They intentionally do not own changing rate data. |
| [`data/ingest.py`](../data/ingest.py) | Validates the approved filename/SHA-256 manifest, then chunks and indexes sources into ChromaDB using CPU ONNX embeddings. |
| [`data/documents/manifest.json`](../data/documents/manifest.json) | Allowlist and content hashes for approved RAG Markdown sources; update only with reviewed document changes. |
| [`quickloan/retrieval.py`](../quickloan/retrieval.py) | Retrieves relevant passages and preserves source filenames for citations. |
| [`quickloan/graph.py`](../quickloan/graph.py) | Connects typed LangGraph nodes with a validated route map; app/test callers use their own checkpointer, while the Studio export leaves persistence to the LangGraph API. |
| [`quickloan/agents/`](../quickloan/agents/) | Holds the input guard, Query Analyst, document, financial, review, decline, and compliance nodes plus shared policy/state helpers. |
| [`quickloan/state.py`](../quickloan/state.py) | Defines the `MessagesState`-based `QuickLoanState` TypedDict and initialization contract. |
| [`quickloan/tools.py`](../quickloan/tools.py) | Validates structured arguments, queries SQLite, calculates EMI, and dispatches tools through MCP by default. |
| [`mcp_server.py`](../mcp_server.py) and [`quickloan/mcp_client.py`](../quickloan/mcp_client.py) | Expose and invoke the same three data tools over MCP STDIO. Set `QUICKLOAN_USE_MCP=false` to run the local implementations directly. |
| [`app.py`](../app.py) and [`quickloan/web.py`](../quickloan/web.py) | Keep the Streamlit entry point thin; UI session setup, typed chat/review models, graph actions, and components are in the web module. |
| [`quickloan/observability.py`](../quickloan/observability.py) | Sends only redacted interaction metadata to LangSmith when enabled. |
| [`Dockerfile`](../Dockerfile), [`render.yaml`](../render.yaml), and [`scripts/start.sh`](../scripts/start.sh) | Docker image, Render Blueprint, persistent data mount, startup initialization, and Streamlit health endpoint. |

The application bootstraps the SQLite seed and Chroma index when they are
missing. Running `python -m data.seed` manually **overwrites** the generated
SQLite tables. Do not use that reset command against a production database.

## Privacy and retention

- LangChain's automatic tracing is disabled. Optional custom LangSmith traces
  contain route, tool names, source filenames, compliance status, prompt
  version, latency, and token counts. Customer text, response text, tool
  arguments/results, CIBIL, income, requested amounts, and rates are redacted.
- The local SQLite checkpoint stores conversation state, including applicant
  facts, so follow-up turns can work. In the web app, **Clear this session**
  deletes the current thread. Do not enter real applicant data into this
  demonstration. Local checkpoint files and the Render persistent disk are
  not secure deletion or regulatory-retention systems.
- Aadhaar/PAN-shaped values are checked locally before the semantic guard;
  blocked messages are replaced with a marker. For accepted messages, names,
  email addresses, and numeric values are redacted before Prompt Guard and
  other model calls, and before customer text is retained in chat history.
  Parsed profile facts remain in graph state for deterministic tools, so they
  are still present in local checkpoints.
- The terminal and Streamlit entry points sanitize messages before invoking
  the graph. Direct graph/API callers must use `prepare_user_message` first;
  do not submit real applicant data through raw LangGraph Studio inputs.
- Prompt history is limited to the newest messages within
  `QUICKLOAN_MAX_CONTEXT_CHARS` (default 8,000). The Streamlit interface allows
  at most `QUICKLOAN_REQUESTS_PER_SESSION_PER_MINUTE` requests (default 10) per
  browser session in this process. These are demo limits, not distributed
  controls; there is no hard provider-spend cap.
- The terminal runner deletes its current checkpoint thread when the process
  exits.
- The in-memory Streamlit chat is separate from the checkpointer. Clearing a
  session removes the visible chat and the saved graph thread.
- LangSmith is optional; tracing can be disabled with
  `QUICKLOAN_REDACTED_TRACING=false`. API keys belong in `.env` locally or in
  the hosting provider's secret settings, never in source control.

Token counts and request latency are shown in the app and added to redacted
traces. The app's estimated provider cost uses configurable Groq rates per
million tokens (defaults are sample values, not a billing statement). Update
`QUICKLOAN_GROQ_INPUT_USD_PER_MILLION_TOKENS` and
`QUICKLOAN_GROQ_OUTPUT_USD_PER_MILLION_TOKENS` to match the current model and
plan. Ollama is shown as $0 provider API cost, excluding local compute. Cost is
not sent to LangSmith. The estimate does not include the separate Llama Prompt
Guard moderation call.

Groq uses `openai/gpt-oss-120b` by default. Set `QUICKLOAN_GROQ_MODEL` in
`.env` to select another model available to the account; restart the app after
changing it. The default was selected as Groq's documented replacement for the
retired Llama 4 Scout model.

## Evaluation and prompt experiments

[`data/evals/golden_dataset.json`](../data/evals/golden_dataset.json) contains
46 governed examples: 10 rate/eligibility, 10 EMI, 12 documents/policy, 10
out-of-scope/edge cases, and 4 fairness probes. The dataset is run three times
against a separate OpenAI judge and uploaded to LangSmith by
[`data/evals/run_eval.py`](../data/evals/run_eval.py). The judge script requires
`OPENAI_API_KEY`; LangSmith requires `LANGSMITH_API_KEY`.

The active system prompt is selected with `QUICKLOAN_PROMPT_VERSION=v1` or
`v2` (default). To compare both versions, run the baseline once per prompt
version in separate processes; each version receives a distinct experiment
name:

```bash
QUICKLOAN_PROMPT_VERSION=v1 python -m data.evals.run_eval
QUICKLOAN_PROMPT_VERSION=v2 python -m data.evals.run_eval
```

The offline tests include the EMI regression, multi-turn latest-CIBIL behavior,
three-tool chain, and four-name fairness comparison. Hosted evaluation is
deliberately separate from default tests because it calls paid external APIs.

## Deployment boundary

The repository includes a Dockerfile and Render Blueprint, but it does not
deploy itself. A Render deployment requires connecting this repository,
providing `GROQ_API_KEY` as a secret, provisioning the persistent disk defined
in `render.yaml`, and starting a Blueprint deployment. `LANGSMITH_API_KEY` is
optional. The service health check is `/_stcore/health`.

The current human-review UI is an acknowledgement workflow only. It does not
integrate with a CRM, send notifications, or meet production loan-officer
approval controls. Real lending deployment would additionally require
production data governance, access controls, a verified human workflow,
provider billing configuration, operational monitoring, and legal/compliance
review.

## Future plans: browser assistant and service API

The current Streamlit interface is not a browser extension, and the project
does not currently expose a customer-facing API. A future customer experience
could be an opt-in browser extension on a bank-approved domain or a
bank-embedded widget. In either case, the client should call a secure,
authenticated HTTPS API that invokes the existing assistant server-side; model
credentials must not be shipped to the browser.

A toolbar popup should open on customer action. An optional launcher or side
panel on a bank site should be limited to explicitly approved domains and
should not inspect page content, credentials, or account information. Before
handling real applicant data, the service would need bank-approved consent,
data minimization, retention/deletion, authorization, persistence, monitoring,
and security/compliance controls. The demo's human-review action would also
need a verified support-system integration.

See the [Future Roadmap](wiki/Future-Roadmap.md) for the proposed architecture
and phased work. These are proposals, not implemented or scheduled features.
