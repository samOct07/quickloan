# Part 02: State and Conversation Memory

## State is the data passed through the graph

Think of graph state as a typed request record that nodes can read and update.
QuickLoan defines it in
[quickloan/state.py](../../quickloan/state.py). It includes the latest
customer message, extracted facts, selected route, response, tool names,
retrieved source names, and usage metadata.

`QuickLoanState` extends LangGraph's `MessagesState`. The `messages` field has
a reducer that appends messages. Most other fields use ordinary
last-update-wins behavior. That difference matters: appending is right for
conversation turns, but if a customer corrects their stated income, the latest
extracted income should replace the prior value.

```mermaid
flowchart LR
    Input[Current message] --> Extract[Extract stated facts]
    Extract --> State[Thread state]
    State --> Route[Route and specialist]
    Route --> Update[Partial state updates]
    Update --> History[Append user and assistant messages]
    History --> State
```

## First turn versus later turns

`initial_state(message)` creates a fully initialized first state. On a later
turn, the UI sends a small partial update:

```python
{"customer_message": question}
```

The LangGraph checkpointer loads the existing state for that thread. The
identifier is supplied in runnable configuration:

```python
{"configurable": {"thread_id": "..."}}
```

In Streamlit, the thread ID is a UUID stored in the browser's session state.
It is not an authentication credential. A thread ID alone must never be
treated as authorization in a production multi-user API.

## What persistence does and does not mean

A checkpointer saves graph snapshots so a later call can continue the same
thread and resume an interrupt. `quickloan/web.py` uses SQLite through
`SqliteSaver`; the graph module can also use an in-memory saver for tests and
local convenience.

Persistence is not automatically secure storage, permanent business
retention, or multi-tenant access control. The saved state can include
customer statements. The project is a local training demo; do not enter real
financial data.

## Why store both fields and messages?

The fields make specific facts convenient to use in deterministic tools.
Messages provide natural-language context for conversational answers. The
profile helper re-reads human messages so a correction such as "Actually my
CIBIL score is 720" can replace an earlier stated score.

That extraction in
[quickloan/agents/profile.py](../../quickloan/agents/profile.py) is
pattern-based. It does not verify an applicant's identity, income, or credit
score. A robust financial application would need separate, authorized
verification.

## Try it

Read the multi-turn tests in
[tests/test_routing.py](../../tests/test_routing.py), especially the tests for
latest profile values and CIBIL disclosure. Run them:

```bash
python -m pytest tests/test_routing.py -q
```

**Check your understanding:** If two browser sessions use the same
`thread_id`, what could happen? They may share graph state. Session IDs must
be unique, and a production service must bind access to an authenticated
principal rather than trusting a client-supplied ID.

## Go deeper

- [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph memory concepts](https://docs.langchain.com/oss/python/langgraph/add-memory)

## Interactive memory simulator

Start with this state:

```text
stated_cibil_score = 680
messages = [Human("My CIBIL is 680")]
```

The next user message is: **"Actually my CIBIL score is 720."**

Predict what the latest score should be:

- A. `680`, because state never changes.
- B. `720`, because extracted profile fields are updated from the newest
  human message.
- C. `700`, because the system averages both statements.

<details>
<summary>Reveal the answer</summary>

**B.** The latest stated value wins; the score is not averaged. The message
history keeps both statements, while the `stated_cibil_score` field is useful
for the next deterministic lookup. See the latest-profile test in
`tests/test_routing.py`.

</details>

## Draw the state lifecycle

Use this diagram as a whiteboard prompt. Where would a value be lost if the
thread ID changed after the first turn?

```mermaid
sequenceDiagram
    participant UI
    participant Graph
    participant Checkpointer
    UI->>Graph: initial_state + thread_id
    Graph->>Checkpointer: save state snapshot
    Checkpointer-->>Graph: resume state on next turn
    UI->>Graph: partial message + same thread_id
    Graph->>Graph: update latest facts and messages
```

<details>
<summary>Discuss the design boundary</summary>

Using a different thread ID starts or selects a different conversation; prior
thread state will not be loaded. Thread IDs must be unique per session, but
must also be authorized server-side in a real service.

</details>
