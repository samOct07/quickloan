# Part 00: The Mental Model

## Start with a question

If a customer asks, "What is my rate?", what should answer?

- A language model is good at interpreting the words and explaining the
  result.
- A database is the source for this demo's fictional rate slabs.
- A normal Python function can select the slab exactly.
- A graph decides which step runs next and keeps the request on a safe path.

QuickLoan is the combination of those pieces. The LLM is one component, not
the entire agent.

## Four terms to keep separate

### Model

A model predicts text or structured output from its input. In QuickLoan, the
selected Groq or Ollama chat model is created by `get_llm` in
[quickloan/tools.py](../../quickloan/tools.py).

### Tool

A tool is a named capability with defined inputs and outputs. `query_rate`,
`query_eligibility`, and `calculate_emi` are ordinary Python functions before
they are exposed through LangChain or MCP. The model does not get to invent
their results.

### Workflow

A workflow is the explicit sequence and branching logic around the work. In
this project, LangGraph describes that workflow: classify, route to a
specialist, then apply compliance checks.

### Agent

People use "agent" in different ways. Here, it means a model-backed system
that interprets a request and participates in a controlled workflow with
tools. QuickLoan is intentionally closer to a **supervised workflow** than an
open-ended autonomous agent: the application chooses the route and tools.

## The application at a glance

```mermaid
flowchart LR
    UI[Streamlit or terminal] --> Call[invoke_graph]
    Call --> Graph[LangGraph workflow]
    Graph --> Model[LLM: language understanding]
    Graph --> Tools[Python tools: exact data and math]
    Tools --> SQLite[(Fictional SQLite data)]
    Graph --> Docs[Chroma retrieval]
    Docs --> Sources[Markdown policy documents]
    Graph --> Checks[Compliance node]
    Checks --> UI
```

Read [quickloan/agent.py](../../quickloan/agent.py) for entry points and
[quickloan/graph.py](../../quickloan/graph.py) for the graph assembly.

## Why not one giant prompt?

A single prompt that classifies, calculates, looks up policy, and declares
eligibility is difficult to test and easy to mislead. For example, a model
may explain an EMI clearly but still perform arithmetic incorrectly. QuickLoan
keeps financial calculations deterministic, validates model routes, and runs
a final response check.

This is not a claim that the design is production-secure. The rule checks are
limited, the data is fictional, and the human-review path is a demo. A
production service would need bank-approved data, identity and access
controls, privacy/retention decisions, and a real human-support integration.

## Walkthrough prompt

Read the opening of `build_graph` in
[quickloan/graph.py](../../quickloan/graph.py). Point to:

1. The node that classifies the request.
2. The code that selects one of the specialist nodes.
3. The shared node every specialist reaches before `END`.

**Check your understanding:** If the LLM can classify a request, why does the
application still validate the returned route? Because model output is input
to the program. It must satisfy the program's contract before it can control
execution.

## Try it

Run the focused route tests:

```bash
python -m pytest tests/test_routing.py -q
```

Before reading the expected result, guess which route these messages take:

- "What paperwork is required for a home loan?"
- "Calculate EMI for Rs. 500,000 over 36 months at 12%."
- "I want a Rs. 2 crore home loan."

Then compare your prediction with `test_classifier_uses_specific_deterministic_routes`.

## Go deeper

- [LangGraph overview](https://docs.langchain.com/oss/python/langgraph/overview)
- [LangGraph graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [LangChain tools](https://docs.langchain.com/oss/python/langchain/tools)

## Interactive checkpoint: name the part

Read each responsibility, then reveal the answer. Try to name the code first.

<details>
<summary>Who interprets a paraphrased question when no rule matches?</summary>

The **LLM classifier fallback** in `quickloan/agents/routing.py`.

</details>

<details>
<summary>Who selects the exact fictional rate slab?</summary>

The deterministic **query_rate** function in `quickloan/tools.py`, backed by
SQLite.

</details>

<details>
<summary>Who decides which specialist node executes?</summary>

The graph's explicit route mapping, through `route_query` and the conditional
edge in `quickloan/graph.py`.

</details>

## Mini challenge: build a trustworthy answer

Imagine the database has no rate slab for the provided CIBIL score. Which
response design is safer?

- A. Ask the model for a reasonable rate based on typical market practice.
- B. Say no matching rate was found, do not estimate, and direct the customer
  to the fictional institution for current information.

<details>
<summary>Show the design rationale</summary>

**B.** A missing authoritative value is a missing value, not an invitation to
guess. Look for the same behavior in the rate specialist and the
`not_found` result in `quickloan/tools.py`.

</details>
