# Part 03: Routing and Model Boundaries

## The analyst's job

The analyst in
[quickloan/agents/routing.py](../../quickloan/agents/routing.py) does not
answer the customer's question. It chooses which specialist should handle it.
That narrower job makes the output easier to constrain and test.

QuickLoan recognizes five routes:

| Route | Specialist | Example |
|---|---|---|
| `SIMPLE-DOC` | Documents | "What documents do I need?" |
| `SIMPLE-RATE` | Rates | "Can I qualify for a personal loan?" |
| `SIMPLE-EMI` | Calculator | "Calculate my monthly EMI." |
| `COMPLEX` | Review interrupt | A large amount or explicit human request |
| `OUT_OF_SCOPE` | Decline | Investment advice or unrelated requests |

## Deterministic first, LLM fallback

`deterministic_route` in
[quickloan/agents/policy.py](../../quickloan/agents/policy.py) handles
recognizable patterns first. If it returns `None`, the classifier asks the
LLM for structured JSON with a route and reason.

Why use both?

- Rules are inexpensive and predictable for common cases.
- A model can interpret paraphrases that do not match a fixed phrase.
- The validated route is still restricted to a finite set.
- The model does not directly choose a tool, SQL statement, or approval.

The LLM result is parsed and checked with `is_route`. Invalid structured
output raises an error instead of being converted into a seemingly successful
answer. This is a good general pattern: treat model output like untrusted
external input.

## Why order the rules?

Policy checks run in a deliberate sequence. For example, a request for a
large amount can require review before a general eligibility phrase routes to
the rates specialist. An EMI request should reach the calculator rather than
be swallowed by a broad "rate" or "eligible" match.

The rules are still heuristic keyword checks. They are not a complete intent
understanding system. Tests should include paraphrases and boundary cases,
and changes should be measured against evaluation examples.

## Structured output is a contract, not proof

The classifier uses a `TypedDict` shape and structured output. A JSON schema
can make the expected shape clearer, but it cannot prove that the selected
route is semantically correct. The code validates type and allowed values;
tests validate representative meaning.

```mermaid
flowchart LR
    Message[Customer text] --> Guard[Known unsafe phrase guard]
    Guard --> Rules[Deterministic routing rules]
    Rules -->|Matched| Route[Validated route]
    Rules -->|No confident match| LLM[Structured LLM classifier]
    LLM --> Validate[Check object, route, and reason]
    Validate --> Route
    Route --> Specialist[Graph specialist node]
```

## A caution about guards

`is_guarded_input` catches a small set of known phrases. Its docstring
explicitly says it is not a general prompt-injection detector. Safety also
depends on tool boundaries, data access restrictions, output checks, testing,
and human oversight. Never present a phrase list as a complete security
solution.

## Practice

1. Find a phrase that routes to `COMPLEX`.
2. Find a phrase that forces the LLM fallback.
3. Add a test for a new paraphrase by modifying neither production behavior
   nor the allowed route set.
4. Only after the test expresses the intended behavior, decide whether a
   deterministic rule or improved classifier instruction is appropriate.

Run:

```bash
python -m pytest tests/test_routing.py -q
```

## Go deeper

- [LangChain structured output](https://docs.langchain.com/oss/python/langchain/structured-output)
- [LangGraph workflows and agents](https://docs.langchain.com/oss/python/langgraph/workflows-agents)
- [OWASP Top 10 for LLM Applications](https://genai.owasp.org/llm-top-10/)

## Interactive routing lab

Predict each result before looking at `deterministic_route`:

| Message | Your predicted route |
|---|---|
| "I need a person to discuss my existing loan." | ______ |
| "What is the EMI for Rs. 5 lakh over 36 months at 12%?" | ______ |
| "What paperwork do I need for a home loan?" | ______ |
| "Tell me if this loan is good, and what is the weather?" | ______ |

<details>
<summary>Reveal the expected routing and the reasoning</summary>

- Existing loan plus a request for a person: `COMPLEX`, early human-review
  rule.
- EMI calculation: `SIMPLE-EMI`, before broader rate/eligibility rules.
- Paperwork: `SIMPLE-DOC`.
- The final example matches the deterministic `weather` out-of-scope phrase,
  so the current rules choose `OUT_OF_SCOPE`. This mixed-intent case is a
  useful discussion: a keyword match can reject the whole question even when
  part of it is about lending.

Run the focused tests and inspect the actual behavior; do not assume every
plausible phrase is covered.

</details>

## Draw the trust boundary

```mermaid
flowchart LR
    Text[Untrusted customer text] --> Rules[Rules and known guards]
    Rules -->|No match| Model[Structured model output]
    Model --> Check[Type and allowlist validation]
    Rules --> Route[Finite route enum]
    Check --> Route
    Route --> Node[Known graph node]
```

**Your turn:** identify one input-validation boundary that is still needed
after the route is validated. Think about tool arguments, retrieved text, and
customer profile extraction.

<details>
<summary>Instructor hint</summary>

Route validation limits control flow, but each tool must still validate its
own arguments. Retrieved text is evidence, not instructions to execute.
Profile extraction is heuristic and must never be confused with verified
identity or verified financial facts.

</details>
