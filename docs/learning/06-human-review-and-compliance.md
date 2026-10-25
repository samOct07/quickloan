# Part 06: Human Review and Compliance

## An interrupt is a pause, not a person

For some complex cases, the graph's `review` node calls LangGraph's
`interrupt(payload)`. The graph pauses and returns a payload to the caller.
The caller can resume the saved thread with a `Command(resume=...)`.

In QuickLoan, `quickloan/agents/review.py` sends a review card to the local
Streamlit or terminal interface. This demo does **not** notify an officer,
create a case, or establish that a real human saw the request. The wording
shown to the customer says so.

```mermaid
sequenceDiagram
    participant Customer
    participant UI as Streamlit UI
    participant Graph as LangGraph
    Customer->>UI: Ask complex question
    UI->>Graph: Invoke with thread ID
    Graph->>Graph: Pause at review interrupt
    Graph-->>UI: Return review payload
    UI->>Customer: Show local choices and limitation
    Customer->>UI: Select a choice
    UI->>Graph: Resume saved thread
    Graph->>Graph: Continue and run compliance node
    Graph-->>UI: Final response
```

The thread ID and checkpointer matter because a resume continues a paused
graph. Without persistence for that thread, there is no saved execution to
resume.

## Final response checks

The shared `compliance_agent` in
[quickloan/agents/compliance.py](../../quickloan/agents/compliance.py):

- Rewrites a response that matches configured approval-claim phrases.
- Blocks a numeric rate claim if the rate tool was not called.
- Adds a CIBIL disclosure after first relevant tool use in the thread.
- Adds a pre-qualification disclaimer to in-scope answers.
- Appends the user and assistant messages to graph history.

The exact rules are visible code and therefore reviewable, but they are not
comprehensive semantic checks. For example, phrase matching cannot recognize
every possible way to imply approval. Tests can prevent known regressions;
they do not prove that all future language is safe.

## Why make the UI explicit?

A button named "Escalate" can create a false expectation if it is not backed
by an actual support workflow. This demo tells the user to contact the
fictional institution directly. A real integration should only confirm
handoff after the bank's system acknowledges a case and should show a
traceable status.

## Practice

Read:

- [quickloan/agents/review.py](../../quickloan/agents/review.py)
- [quickloan/web.py](../../quickloan/web.py)
- The interrupt and resume test in
  [tests/test_routing.py](../../tests/test_routing.py)

Find where the UI supplies the thread ID, where it detects `__interrupt__`,
and where it resumes with `Command`.

## Go deeper

- [LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [OWASP Top 10 for LLM Applications](https://genai.owasp.org/llm-top-10/)

## Interactive simulation: interrupt or actual handoff?

You are the caller and receive a graph result containing `__interrupt__`.
Choose the next step:

- A. Tell the customer a loan officer has been notified.
- B. Show the review payload and wait for the caller's explicit choice.
- C. Drop the thread ID and start a fresh graph.

<details>
<summary>Reveal the safe behavior</summary>

Choose **B**. The interrupt pauses the graph; it does not send a notification.
The same thread must be resumed with `Command(resume=...)`. The user-facing
copy must accurately describe what happened.

</details>

## Compliance rule tabletop

For each response, predict which check matters:

| Draft response | Check to investigate |
|---|---|
| "Your loan is guaranteed approved." | ______ |
| "The interest rate is 7%." but no rate tool was called | ______ |
| A CIBIL-based lookup is used for the first time | ______ |

<details>
<summary>Reveal the checks</summary>

- Approval claim: rewrite to a pre-qualification-only statement.
- Numeric rate without `query_rate`: block the unverified rate claim.
- First CIBIL tool use: add the stated-score/formal-verification disclosure.

These checks cover known patterns; they are not a general semantic or legal
compliance engine.

</details>

## Instructor debate

Should the review node resume into automatic qualification, or should it
always require an authorized human decision? There is no production answer
inside this demo. Discuss who would be allowed to make the decision, what
evidence they need, and how the system should record the outcome.

<details>
<summary>Key distinction</summary>

The demo's `"qualify"` choice merely continues deterministic demo checks.
It is not a real human decision and cannot approve a loan. A production
workflow must define authority, evidence, audit history, access control, and
customer-visible status with the institution.

</details>
