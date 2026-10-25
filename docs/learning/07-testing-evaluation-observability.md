# Part 07: Testing, Evaluation, and Observability

## Three different questions

It helps to distinguish:

1. **Unit and integration tests:** Does this code path behave as specified?
2. **Evaluation:** Is the assistant's response acceptable across a governed
   set of examples?
3. **Observability:** What happened during a run, and how long or costly was
   it?

One cannot replace the others. A green unit test suite does not prove model
quality; a good evaluation score does not identify every runtime failure.

## Offline tests

QuickLoan's default pytest suite uses seeded temporary databases and fake
model responses. This makes tests repeatable and avoids paid external calls.
Examples in `tests/test_routing.py` assert route selection, state carried
across turns, the exact tool call sequence, and disclosures.
`tests/test_tools.py` checks exact database and EMI behavior.

Notice that a strong test asserts more than the final prose. For a combined
pre-qualification question, it asserts:

```text
query_eligibility -> query_rate -> calculate_emi
```

That verifies the process, not just a plausible-looking paragraph.

## Evaluations

`data/evals/golden_dataset.json` contains governed examples, and
`data/evals/run_eval.py` runs a model-based judge against them repeatedly.
The runner sends results to LangSmith and compares runs. Hosted evaluation
requires provider credentials and can incur cost, so it is not part of the
default test command.

Judges can be inconsistent too. QuickLoan has a process-based check requiring
`calculate_emi` for a specific adversarial item before it asks the judge to
score the answer. This is an example of combining deterministic acceptance
criteria with model-based assessment.

## Observability and privacy

`quickloan/agent.py` measures latency and computes an estimated provider
cost. `quickloan/observability.py` sends a limited allowlist of metadata when
redacted tracing is enabled. It replaces message and response contents with
redaction markers and omits tool arguments and financial values.

Tracing is still data transfer. Review the fields, destination, retention,
and enablement before using it in a real service. Cost is only an estimate
from configured token rates, not a provider billing statement.

## The improvement loop

```mermaid
flowchart LR
    Change[Code or prompt change] --> Tests[Offline tests]
    Tests -->|Pass| Eval[Governed evaluation]
    Eval --> Review[Review failures and variance]
    Review --> Change
    Tests -->|Fail| Change
    Eval -->|Acceptable| Release[Consider release with human review]
```

## Practice

Run the complete offline suite:

```bash
python -m pytest
```

Then inspect one evaluation example. Ask:

- What behavior is asserted?
- Is the criterion deterministic or judge-scored?
- Does it verify the tool/process as well as response quality?
- What sensitive data, if any, could the evaluator transmit?

Do not run the hosted evaluation without first understanding its API keys,
cost, and data flow.

## Go deeper

- [pytest documentation](https://docs.pytest.org/en/stable/)
- [LangSmith evaluation concepts](https://docs.smith.langchain.com/evaluation)
- [LangSmith observability](https://docs.smith.langchain.com/observability)

## Interactive test-design clinic

The feature request is: **"For a combined query, check eligibility, find the
rate, then calculate EMI."**

Which test gives the strongest protection?

- A. Assert that the response contains "EMI".
- B. Assert the exact tool order and check important response behavior.
- C. Mock the entire graph and assert that the test itself ran.

<details>
<summary>Reveal the strongest answer</summary>

Choose **B**. The exact sequence verifies the important process contract.
Response assertions add a user-facing check. A can pass even if the system
never ran the tool. C does not exercise the behavior under test.

</details>

## Observability privacy review

Act as a reviewer. Mark each field **useful and limited** or **too sensitive
for the intended redacted trace**:

- Route name
- Prompt version
- Raw customer message
- Raw tool arguments containing income and score
- Latency

<details>
<summary>Suggested review</summary>

Route, prompt version, and latency can be useful operational metadata.
Raw messages and financial tool arguments should not be included in this
project's redacted trace. Always inspect the actual trace fields and provider
settings rather than relying only on a label like "redacted".

</details>

## Live workshop: inspect one test

Open the combined-query regression in `tests/test_routing.py`. Before
running it, predict:

1. How many tools should be called?
2. In what order?
3. What behavior should be checked after the tool sequence?

Then run:

```bash
python -m pytest tests/test_routing.py -q
```
