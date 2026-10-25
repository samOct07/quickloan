# Part 08: Extend the Agent Safely

## A small change is a design exercise

Suppose the course asks you to add a new kind of customer request. Before
editing, answer:

1. Is it really a new capability, or should an existing node handle it?
2. Does it need exact data or arithmetic? If yes, put that behavior in a
   deterministic tool.
3. Which state fields does it need, and who is allowed to update them?
4. What route and graph node will own it?
5. What happens if a lookup is missing or an external call fails?
6. How will a test prove both the answer and the path taken?

## Extension checklist

For a genuinely new specialist route:

Use this diagram as a design review. A capability does not always require a
new route; start by finding its natural owner.

```mermaid
flowchart TD
    Idea[New capability idea] --> Exact{Needs exact data or math?}
    Exact -->|Yes| Tool[Define validated deterministic tool]
    Exact -->|No| Owner{Can an existing specialist own it?}
    Tool --> Owner
    Owner -->|Yes| Reuse[Reuse existing route and node]
    Owner -->|No| Route[Add typed route and specialist node]
    Reuse --> Tests[Add behavior, boundary, and failure tests]
    Route --> Tests
    Tests --> Eval[Add evaluation example if answer quality changes]
    Eval --> Docs[Update architecture and learning docs]
```

1. Add or refine the route type in
   [quickloan/state.py](../../quickloan/state.py).
2. Add classification behavior in
   [quickloan/agents/policy.py](../../quickloan/agents/policy.py) or update
   the classifier contract in `quickloan/config.py`.
3. Add the route-to-node mapping in
   [quickloan/agents/routing.py](../../quickloan/agents/routing.py).
4. Implement the specialist function in `quickloan/agents/`.
5. Register the node and edge in
   [quickloan/graph.py](../../quickloan/graph.py).
6. Ensure it joins the shared compliance path.
7. Add focused tests for normal, boundary, missing-data, and failure cases.
8. Add a golden evaluation example if the change affects answer quality.
9. Update the implementation guide and relevant Wiki/learning pages.

Do not add a route if an existing specialist can handle the use case cleanly.
Every additional branch is additional behavior to test and maintain.

## Suggested classroom exercise

Add support for a fictional "branch hours" question using a new read-only
tool backed by a tiny seeded table. Keep the exercise on local fictional
data. Your acceptance criteria:

- The request reaches a specific graph path.
- The tool uses validated inputs and bound SQL parameters.
- A missing branch is reported plainly; the model does not invent hours.
- Tests assert both tool use and response content.
- The final compliance node still runs.

This exercise teaches capability design; it does not authorize connecting to
a real bank's branch directory or customer account.

## Review the boundary before production

This repo's current interface is Streamlit. It has no customer-facing API or
browser extension. The extension/widget is future work documented in the
[Future Roadmap](../wiki/Future-Roadmap.md).

Before real customer use, a bank would need to define and review authentication,
authorization, data minimization, consent, retention and deletion, monitoring,
provider handling, incident response, human support, and relevant legal and
compliance controls. A browser extension should be opt-in, restricted to
bank-approved domains, and must not scrape account pages or credentials.

## Final check

Explain these four choices to a classmate without using jargon:

- Why is the graph explicit instead of one free-form tool-using prompt?
- Why do exact financial decisions use deterministic code?
- Why do later turns need a thread ID and checkpointer?
- Why does "human in the loop" not mean that a human was notified?

If you can answer using a code path and a test as evidence, you are ready to
make a small change and review it responsibly.

## Go deeper

- [LangGraph concepts](https://docs.langchain.com/oss/python/langgraph/overview)
- [Python `unittest.mock`](https://docs.python.org/3/library/unittest.mock.html)
- [OWASP Top 10 for LLM Applications](https://genai.owasp.org/llm-top-10/)

## Interactive design review

Consider adding "branch hours" to the fictional training app. Walk through
these decisions with a partner:

1. Is branch-hours information prose for RAG, or a structured lookup?
2. What should happen for an unknown branch?
3. Does it need a new route, or can an existing document specialist own it?
4. What test proves the assistant did not invent hours?

<details>
<summary>One reasonable design</summary>

If hours are structured by branch, create a read-only validated lookup tool
and seed fictional rows. A missing branch returns an explicit not-found
result. First consider whether the existing document route can own the
interaction; create a new route only if its behavior is meaningfully
different. Test both a matching branch and a missing branch, including tool
use and user-facing fallback.

</details>
