# QuickLoan implementation guide

This guide explains what was created, how one request moves through the
application, why the main design decisions were made, and how to continue the
project without confusing a training scaffold for a finished lending system.
Read it alongside the [README](../README.md) for runnable setup commands and
the [QuickLoan PRD](quickloan-prd.md) for the complete product requirements.

## 1. What this project is and is not

QuickLoan is a separate Python repository for applying the WealthDesk course
patterns to a lending scenario. It starts from the PRD's data-design work
(US-00) and the S03 query-routing milestone (US-07).

The current code is a **learning foundation**, not a production loan service:

- The SQLite database is seeded with fictional data for development and tests.
- The Markdown documents are source material; no embedding, vector database,
  or retrieval pipeline is connected yet.
- The classifier and general conversational path call Groq. Database lookups,
  EMI calculation, compliance filtering, and the other later PRD stories are
  not yet implemented.
- A pre-qualification is never a loan approval. Do not use this project to
  make real financial decisions.

When a required database or retrieval result is not available, the current
agent gives a bounded response rather than making up a rate, eligibility
decision, EMI, or document list. This is intentional: an incomplete answer is
safer and easier to identify than a plausible but unsupported financial claim.

## 2. Request flow: follow one message through the code

The terminal app and LangGraph Studio both use the same graph. A terminal
message follows these steps:

1. **Start the graph** — [`quickloan/agent.py`](../quickloan/agent.py)
   creates a graph state and passes it to LangGraph. The terminal app uses one
   UUID `thread_id` for the conversation so the SQLite checkpointer can restore
   state on each turn.
2. **Classify the current question** — `classify` in
   [`quickloan/nodes.py`](../quickloan/nodes.py) sends only the current message
   to a low-temperature classifier. It expects a JSON object with a route and
   an optional escalation reason. A missing or oversized message is sent to
   the out-of-scope response without calling the model.
3. **Validate model output** — `classify` rejects malformed JSON, an unexpected
   response shape, an unsupported route, or a non-string reason. It raises a
   clear error instead of silently converting a model failure into a
   potentially unsafe financial response.
4. **Choose a graph path** — `route_query` maps the three SIMPLE routes to
   `respond`, COMPLEX to `escalation`, and OUT_OF_SCOPE to `decline`.
   The explicit path map in `build_graph` makes the graph topology visible to
   LangGraph Studio.
5. **Respond within the current capability** — `respond` uses a bounded
   message for questions that require a database or document lookup not yet
   connected. Other supported general questions use the conversational model
   with the configured system prompt and prior history.
6. **Escalate or decline** — `escalate` returns a loan-officer referral with
   the classifier's reason, while `decline` returns a lending-scope boundary.
   Neither route asks a general model to decide a financial outcome.
7. **Update conversation history** — response nodes append the user and
   assistant messages to the `history` state. The checkpointer stores graph
   state between invocations that share the same thread ID.

The intended graph is:

```text
START -> classify -> respond   -> END
                   -> escalate -> END
                   -> decline  -> END
```

The three SIMPLE values remain distinct in state even though they currently
share the `respond` graph node. This preserves the route identity so the
response step can select a safe behavior now and can be split into specialist
nodes in a later milestone.

## 3. File-by-file guide

### Project and tool configuration

| File | What it does | Why it is here |
|---|---|---|
| [`README.md`](../README.md) | Setup, commands, status, and reading order. | Gives a new contributor one reliable starting point. |
| [`requirements.txt`](../requirements.txt) | Compatible version ranges for the current LangGraph stack and later course milestones. | Installing once avoids interrupting future sessions; upper bounds limit major-version incompatibilities. |
| [`pyproject.toml`](../pyproject.toml) | Pytest discovery/import settings and the shared Ruff style configuration. | Keeps basic test and style settings with the project rather than scattered in shell commands. |
| [`langgraph.json`](../langgraph.json) | Registers `quickloan.agent:graph` as the `quickloan` graph and loads `.env` locally. | Studio needs a discoverable module-level graph; JSON has no comments, so this guide explains its fields. |
| [`.env.example`](../.env.example) | Lists environment variable names with harmless placeholders. | Documents configuration needs without putting credentials in source control. |
| [`.gitignore`](../.gitignore) | Excludes secrets, virtual environments, caches, and generated databases/vector stores. | Those are local state or credentials and should not be shared as source files. |
| [`docs/wiki/`](wiki/Home.md) | Canonical topic-based Wiki Markdown pages, including `_Sidebar.md`. | Keeps human-reviewed Wiki content and navigation versioned with the main project before it is copied to GitHub's separate Wiki repository. |
| [`docs/wiki-git-workflow.md`](wiki-git-workflow.md) | Explains first-time GitHub Wiki initialization and how to publish pages using Git. | The GitHub Wiki uses its own repository/history; this prevents confusing Wiki pushes with normal project pushes. |

The requirements list is intentionally broader than what the current code
imports. ChromaDB, evaluation, MCP, Streamlit, and API packages support
subsequent PRD milestones. The Groq integration configured by the current agent
is `langchain-groq`; the model name is centralized in `quickloan/config.py`.

### Agent package

| File | What it does | Why it is here |
|---|---|---|
| [`quickloan/__init__.py`](../quickloan/__init__.py) | Marks the source directory as a Python package. | Allows stable package imports and `python -m quickloan.agent`. |
| [`quickloan/config.py`](../quickloan/config.py) | Resolves project/data paths, loads `.env`, and holds model, prompt, and canned response configuration. | Centralizes values that should be easy to review and change; safety boundaries remain visible in one place. |
| [`quickloan/state.py`](../quickloan/state.py) | Defines `QuickLoanState` and the `initial_state` helper. | LangGraph nodes exchange partial state updates; typed fields make the shared contract readable and leave room for later applicant-profile stories. |
| [`quickloan/tools.py`](../quickloan/tools.py) | Creates the Groq chat model and raises a clear error if the API key is missing or still a placeholder. | Centralizes model construction, avoids hard-coded credentials, and lets tests substitute fake models. |
| [`quickloan/nodes.py`](../quickloan/nodes.py) | Implements classification, route selection, safe current responses, escalation, decline, and history updates. | Each graph step has a small, independently testable responsibility. |
| [`quickloan/agent.py`](../quickloan/agent.py) | Builds the LangGraph topology and provides the terminal loop. | Keeps graph wiring separate from per-node behavior and makes the same graph reusable in Studio and tests. |

### Data and source documents

| File or folder | What it does | Why it is here |
|---|---|---|
| [`data/seed.py`](../data/seed.py) | Defines product, eligibility, and fictional rate data; creates all four SQLite tables from scratch. | A deterministic seed makes onboarding and tests reproducible; parameterized inserts avoid hand-editing a binary database. |
| [`data/documents/`](../data/documents/) | Holds six Markdown sources: four product guides, a policy guide, and an FAQ. | Human-readable source content can later be chunked, embedded, retrieved, and cited by the RAG milestone. |
| [`data/__init__.py`](../data/__init__.py) | Marks data utilities as a package for tests and module imports. | Makes imports predictable across command and test execution. |

The source documents avoid rates, fees, and example EMI amounts because those
must come from the structured data or the deterministic calculator, not from
retrieval text. Rates in the SQLite seed are explicitly fictional training
values. Do not use them as real offers.

### Tests

| File | What it tests | Why it is here |
|---|---|---|
| [`tests/conftest.py`](../tests/conftest.py) | Adds the project root for test imports, supplies a dummy key, and defines a temporary seeded database fixture. | Tests remain offline and never need or alter the developer's actual credentials or database. |
| [`tests/test_seed.py`](../tests/test_seed.py) | Checks schema/data, a bounded top CIBIL slab, the gold-loan no-CIBIL-floor rule, and repeatable seeding. | These are high-risk assumptions for later financial lookups and are cheap to verify automatically. |
| [`tests/test_routing.py`](../tests/test_routing.py) | Tests all route outcomes, classifier validation, safe document behavior, and history persistence. | Replacing the external model with fakes makes graph behavior deterministic and fast. |

The generated database and interpreter caches may appear after setup or tests;
they are ignored and can be regenerated. The source-of-truth is the seed script
and the documents, not those generated artifacts.

### Course reference material

| File | Purpose |
|---|---|
| [`docs/quickloan-prd.md`](quickloan-prd.md) | The product requirements, user stories, acceptance criteria, and session map. |
| [`docs/wealthdesk-prd.md`](wealthdesk-prd.md) | Reference material for patterns shared with the instructor-led project. |
| [`docs/ai-glossary.md`](ai-glossary.md) | Definitions for the AI and agentic engineering terminology used by the course. |

The QuickLoan PRD is the authority for lending behavior. WealthDesk is a
reference for shared engineering patterns, not a source for QuickLoan product
data or policy.

## 4. Why the project is organized this way

### A separate project instead of edits inside WealthDesk

QuickLoan is a participant-built Launchpad project. A separate folder and Git
repository make its requirements, database, secrets, tests, and future releases
independent of the instructor-led WealthDesk exercises. Shared stack choices
are reused, while product rules and data stay specific to QuickLoan.

### Structured and unstructured information have different owners

- **SQLite** is the source of truth for structured products, eligibility, and
  rate slabs. Exact comparisons and later parameterized SQL lookups can be
  tested without asking an LLM to calculate or guess.
- **Markdown documents** are suitable for policy and explanatory text. The
  planned RAG system can retrieve relevant passages instead of embedding
  changing numeric rates in prose.
- **EMI** is a formula calculation and belongs in deterministic Python code,
  not in a model-generated estimate or a retrieved document example.

### A small classifier controls the response path

Different questions have different safe answers. A document question, a rate
query, an EMI request, a case for a human, and an unrelated request should not
all be handled by one unconstrained prompt. The route field creates an
observable choice point now and enables specialist nodes later.

The classifier is still a model, not a compliance control. The current code
validates its output shape and allowed labels, but does not yet replace the
compliance node or all PRD guardrails. Add deterministic checks and evaluation
before treating any routing result as trustworthy.

### Partial state and a thread ID support multi-turn work

LangGraph nodes return only the fields they update, so the state type is marked
`total=False`. The terminal app reuses one `thread_id` for a conversation and
attaches `SqliteSaver`; those two choices let the checkpointer associate turns
and preserve history. A new UUID is generated for each process session so two
applicants do not intentionally share the same conversation thread.

The state already names future PRD fields such as stated income and CIBIL, but
the current nodes do not yet extract or update those values. Field presence is
preparation, not completion of the memory user story.

### Fail visibly rather than fabricate financial answers

If the API key is missing, model construction raises an actionable error. If
the classifier returns malformed data or an invalid category, classification
raises a clear validation error. If a requested tool or retrieval component is
not available, the agent says that it cannot safely answer yet. These choices
make incomplete implementation visible during development and avoid success-
shaped financial guesses.

## 5. Local data lifecycle

The database is derived from `data/seed.py`:

1. `seed_database` creates the `data/` directory if needed.
2. It drops the existing seed tables in dependency-safe order.
3. It recreates `loan_products`, `eligibility_rules`, `rate_slabs`, and
   `rate_history`.
4. It inserts the product and eligibility records, then the rate slabs and
   corresponding history entries.
5. The script closes the SQLite connection and reports the resulting path.

Re-seeding deliberately **overwrites** the local generated database. This is
convenient for a course dataset that should always be reset to a known state; it
is not a production migration strategy. SQLite parameters (`?`) are used for
data insertion rather than interpolating values into SQL.

The upper CIBIL bound is populated even for the best slab because comparisons
such as `cibil_max >= ?` do not match a SQL `NULL`. Gold loan eligibility uses
`min_cibil=0` because the PRD says it has no CIBIL floor. Neither rule means an
applicant is approved.

## 6. How to continue, step by step

Use the QuickLoan PRD's acceptance criteria as the definition of done for each
milestone. A recommended implementation sequence is:

1. **Confirm US-00** — run the seed script; test the four tables and all six
   document files; keep actual rates and fees out of Markdown source documents.
2. **Complete US-01** — verify the single-turn assistant behavior and its
   pre-qualification disclaimer using mocked LLM tests.
3. **Complete US-02** — extract the latest stated financial values into the
   existing state fields and prove that restated values replace earlier ones.
4. **Finish US-07 / S03** — test the PRD examples for all routes, including
   thresholds, explicit human requests, existing-loan requests, co-applicant
   questions, and low-CIBIL non-escalation. Tighten the classifier and
   deterministic checks as those examples expose gaps.
5. **Implement US-03** — ingest the six Markdown files into ChromaDB, retrieve
   relevant passages, and verify that answers are grounded in retrieved
   content.
6. **Implement US-04** — add parameterized eligibility/rate lookups and a
   deterministic EMI formula. Test boundary scores and the PRD's EMI
   regression case; do not have the LLM perform financial arithmetic.
7. **Continue through US-05 and US-06** — add the golden evaluation set and MCP
   tools; use the PRD acceptance criteria and tests to guard each change.
8. **Add compliance, specialist agents, UI, security, deployment, HITL, and
   prompt versioning** in the order in the PRD's story-to-session table.

For every milestone, first add or update a focused test, then implement the
smallest behavior that satisfies it, run the focused tests, and finally run the
full test suite. Keep API-dependent evaluation tests separate from the default
offline suite.

## 7. Known gaps to track honestly

Before describing QuickLoan as complete, address these current gaps:

- The classifier parses JSON but has no retry or structured-output schema; a
  provider response wrapped in Markdown fences will fail validation.
- The S03 route is primarily model-selected. Important rules such as loan
  amount thresholds should gain deterministic checks and regression tests.
- The financial state fields are initialized but user facts are not extracted
  into them yet.
- Rate/eligibility SQL query functions, the EMI function, document ingestion,
  retrieval, source attribution, compliance filtering, and the future PRD
  milestones are not connected.
- The seed includes fictional loan limits, fees, and rates for training. They
  must be clearly labelled as non-production if displayed in future screens.

These gaps are listed so contributors can distinguish a scaffold from delivered
behavior and choose the next task from the PRD rather than assume an unfinished
path already works.
