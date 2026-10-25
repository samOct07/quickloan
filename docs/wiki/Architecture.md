# Architecture

## Request path

```text
Customer message
      |
      v
  classify
   /  |  \
simple complex out-of-scope
   |      |       |
respond escalate decline
   \      |       /
          END
```

The graph is assembled in `quickloan/agent.py`; node logic lives in
`quickloan/nodes.py`. Each node returns a partial update to the shared
`QuickLoanState` defined in `quickloan/state.py`.

## Routes

| Route | Current behavior |
|---|---|
| `SIMPLE-DOC` | Handles general product questions conversationally. Document-specific questions receive a bounded message until retrieval is implemented. |
| `SIMPLE-RATE` | Rate and eligibility queries do not yet call SQLite; the agent says so instead of quoting an unsupported result. |
| `SIMPLE-EMI` | EMI calculation is not yet connected; the agent does not estimate a payment. |
| `COMPLEX` | Provides a fixed loan-officer referral with the classifier's reason. |
| `OUT_OF_SCOPE` | Provides a fixed lending-scope response. |

The classifier is an LLM, so its output is parsed and validated against the
allowed route list. The classifier is not a substitute for deterministic
eligibility checks or the future compliance node.

## State and memory

The state includes customer message, response, route, history, and fields
reserved for later applicant profile stories. The terminal app creates one
UUID thread ID for each process session and uses a SQLite LangGraph
checkpointer so turns in that session share graph state.

The current nodes append turns to history, but do not yet extract stated
income, CIBIL score, or requested loan amount into the reserved profile fields.

## Planned specialist capabilities

The PRD expands this graph with document retrieval (ChromaDB), parameterized
SQLite queries for eligibility and rates, a deterministic EMI calculator,
compliance review, specialist agents, and human review. Structured data,
retrieved policy documents, and deterministic calculations remain separate
sources because they have different validation and update needs.
