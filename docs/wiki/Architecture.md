# Architecture

## Request path

```mermaid
flowchart TD
    Customer[Customer message] --> Analyst[Query Analyst]
    Analyst -->|SIMPLE-DOC| Docs[Documents / RAG]
    Analyst -->|SIMPLE-RATE| Rates[Eligibility and rate tools]
    Analyst -->|SIMPLE-EMI| EMI[Deterministic EMI calculator]
    Analyst -->|COMPLEX| Review[Review interrupt]
    Analyst -->|OUT_OF_SCOPE| Decline[Decline]
    Docs --> Compliance[Compliance]
    Rates --> Compliance
    EMI --> Compliance
    Review --> Compliance
    Decline --> Compliance
    Compliance --> End((End))
```

The graph is assembled in `quickloan/graph.py`; focused nodes live in
`quickloan/agents/` (routing, documents, financial tools, review, decline,
and compliance). `quickloan/state.py` extends LangGraph's `MessagesState`
TypedDict, so the built-in `add_messages` reducer appends typed conversation
messages while other state fields remain ordinary partial updates.

## Routes

| Route | Current behavior |
|---|---|
| `SIMPLE-DOC` | Retrieves relevant ChromaDB passages, answers from source excerpts, and cites filenames. |
| `SIMPLE-RATE` | Uses SQLite eligibility/rate tools; tool use can be routed through MCP STDIO. |
| `SIMPLE-EMI` | Calculates EMI with the deterministic formula tool. |
| `COMPLEX` | Pauses for a Streamlit review card; neither button notifies an actual officer. |
| `OUT_OF_SCOPE` | Refuses non-lending and guarded prompt-manipulation requests. |

The classifier is an LLM, so its output is parsed and validated against the
allowed route list. Thresholds, financial calculations, eligibility, and
compliance controls use deterministic code rather than model-generated
financial decisions.

## State and memory

The state includes customer message, response, route, typed messages, applicant
profile fields, token usage, and tool/source metadata. The apps use an isolated
UUID thread ID with a SQLite LangGraph checkpointer so turns in a session share
graph state. `quickloan/web.py` owns Streamlit session handling and UI actions;
`app.py` only configures and composes the page.

The latest user-stated income and CIBIL score replace earlier values. The
Streamlit sidebar masks CIBIL except for its final three digits and offers a
session-clearing action.

## Data and observability

SQLite owns structured eligibility and rates. ChromaDB owns product and policy
documents. The deterministic EMI function owns calculations. Optional
LangSmith traces omit user text, response text, tool arguments/results, and
financial values; they record only redacted route/tool/source/compliance,
prompt version, token, and latency metadata.

## Possible future customer integration

The current customer interface is Streamlit; there is no customer-facing API
or browser extension in this project. If a bank approves a browser experience,
the proposed design keeps the extension or widget as a thin, opt-in client and
serves the existing assistant through an authenticated HTTPS API:

```mermaid
flowchart LR
    Customer[Customer chooses to open assistant] --> Client[Extension popup / side panel or bank widget]
    Client -->|HTTPS, authenticated session| API[Future QuickLoan API]
    API --> Graph[Existing LangGraph assistant]
    Graph --> Services[Approved data and calculation services]
    Graph --> Human[Future bank-approved support handoff]
    API --> Client
```

This is a target concept, not implemented behavior. A toolbar popup would
require a customer click; an optional on-page launcher should be restricted
to domains explicitly approved by the bank. The extension must not scrape
account pages, credentials, balances, or other page content. Keep model
credentials server-side, and define consent, data retention, deletion,
authorization, monitoring, and compliance controls before handling real
customer information. A bank-embedded widget may be preferable when the bank
controls its website. See [Future Roadmap](Future-Roadmap) for proposed phases
and decision points.
