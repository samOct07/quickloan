# Part 01: The Graph and a Request's Journey

## A graph is an executable map

In LangGraph, a **node** is a function that reads state and returns updates.
An **edge** says which node runs next. A conditional edge chooses among
possible next nodes. It is a useful pattern when a request has clear branches
and a shared ending.

QuickLoan assembles its graph in
[quickloan/graph.py](../../quickloan/graph.py):

```mermaid
flowchart TD
    Start((START)) --> Analyst[query_analyst]
    Analyst -->|SIMPLE-DOC| Docs[documents_agent]
    Analyst -->|SIMPLE-RATE| Rates[rates_agent]
    Analyst -->|SIMPLE-EMI| Calc[calculator_agent]
    Analyst -->|COMPLEX| Review[review]
    Analyst -->|OUT_OF_SCOPE| Decline[decline]
    Docs --> Compliance[compliance_agent]
    Rates --> Compliance
    Calc --> Compliance
    Review --> Compliance
    Decline --> Compliance
    Compliance --> Finish((END))
```

The graph builder uses `StateGraph(QuickLoanState)`, registers named
functions with `add_node`, and connects the analyst using
`add_conditional_edges`. The mapping makes an important boundary explicit:
the classifier returns a route value; the graph maps that value to a node
name.

## Trace one request

For "What documents do I need for a home loan?":

1. `app.py` renders the Streamlit interface. When the customer submits text,
   `quickloan/web.py` calls `submit_question`.
2. The first turn uses `initial_state`. Later turns submit only the new
   `customer_message`; the checkpointer restores the thread.
3. `query_analyst` invokes `classify`. Deterministic policy recognizes the
   document request and selects `SIMPLE-DOC`.
4. `route_query` maps the route to `documents_agent`.
5. The specialist retrieves matching source excerpts and builds an answer
   prompt that restricts claims to those excerpts.
6. `compliance_agent` checks the answer and appends it to message history.
7. The graph returns state to the caller, which renders the response.

The path is intentionally a **workflow**. There is no model-selected
arbitrary Python function or tool loop.

## Why one compliance node?

If every specialist wrote its own disclaimer logic, one route could forget a
required disclosure or implement it differently. The shared final node
provides one predictable place to check all in-scope responses.

This is defense-in-depth, not a formal compliance guarantee. The checks in
[quickloan/agents/compliance.py](../../quickloan/agents/compliance.py) are
specific deterministic checks; they do not establish regulatory compliance.

## Why separate the UI from the graph?

`app.py` composes the page and
[quickloan/web.py](../../quickloan/web.py) handles session/UI actions.
`quickloan/agent.py` offers graph invocation and a terminal runner. This
separation makes it possible to exercise the graph in tests without rendering
Streamlit and to reuse the graph in another interface.

The graph currently has no customer-facing HTTP API. The project's proposed
extension or widget is future work; see the
[Future Roadmap](../wiki/Future-Roadmap.md).

## Practice

Open `build_graph` and write down every edge in plain English. Then inspect
`route_query` in
[quickloan/agents/routing.py](../../quickloan/agents/routing.py).

**Question:** What happens if a route is missing or unsupported?

**Answer:** `route_query` defaults to the decline node, and the classifier
validates model routes before saving them. A fallback is appropriate only
when it is explicit and safe; broad exception handling or pretending a
failed operation succeeded would hide errors.

## Go deeper

- [LangGraph graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [LangGraph workflows and agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)

## Interactive trace: follow the evidence

Customer: **"What documents do I need for a home loan?"**

Fill this route in before opening the files:

```text
UI → __________ → __________ → __________ → UI
       node 1       node 2       node 3
```

<details>
<summary>Reveal the route and code trail</summary>

```text
app.py / quickloan.web
  → query_analyst (classify)
  → documents_agent (retrieve passages and answer)
  → compliance_agent (final checks and message history)
  → UI renders the result
```

The graph connects node names; the UI does not directly call each specialist.
Open `quickloan/graph.py` and trace the edges in order.

</details>

## Branching challenge: change one detail

Now the customer asks: **"Can you calculate the EMI for Rs. 5 lakh over 36
months at 12%?"**

<details>
<summary>Which branch should run, and why?</summary>

The calculator branch (`SIMPLE-EMI` → `calculator_agent`) should run. The
request asks for a calculation, not policy retrieval. The model can help
interpret words, but deterministic code owns the arithmetic.

</details>

## Diagram challenge

Copy the graph diagram above and mark:

- Which edge is conditional?
- Which node is shared?
- Where would you add logging without duplicating it in every specialist?

<details>
<summary>Instructor hint</summary>

The route from `query_analyst` is conditional. `compliance_agent` is shared.
For application-level latency and trace metadata, inspect `invoke_graph` in
`quickloan/agent.py`; for a graph state transformation, a node would be the
right place.

</details>
