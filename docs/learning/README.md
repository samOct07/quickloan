# Learn to Build QuickLoan's Agent

Welcome to a code-first, step-by-step tour of the QuickLoan agent. This course
is written for intermediate Python developers: you should be comfortable
reading modules, defining functions, using a virtual environment, and running
pytest. You do not need prior LangGraph or generative-AI experience.

> **Instructor's framing:** An agent is not "a prompt that does everything."
> It is a program that combines model judgment with explicit state, tools,
> control flow, and checks. We will follow one applicant question through
> those parts and ask why each one exists.

QuickLoan is a **fictional training demo**. Its rates and eligibility rules
are invented sample data, it does not approve loans, and its review button
does not notify an officer. Do not use it with real applicant information.
The future browser extension/widget in the project roadmap is a proposal, not
implemented behavior.

## Learning outcomes

By the end, you should be able to:

- Explain the difference between a model, a tool, an agent, and a workflow.
- Trace a request from the UI through graph state, routing, a specialist node,
  a deterministic tool, and the final compliance node.
- Explain why the project uses typed state, a graph, deterministic financial
  logic, document retrieval, MCP, and a checkpointer.
- Run targeted tests, add a small capability safely, and identify what would
  still be required before production use.

## Before you start

From the project root, set up the environment using the
[Getting Started guide](../wiki/Getting-Started.md), then run:

```bash
python -m pytest
```

For an end-to-end local chat, configure the demo environment and run
`streamlit run app.py`. The live chat requires a model provider; tests use
fakes and seeded temporary data. Review the
[README](../../README.md) before configuring API keys.

## Learning path

Each part includes a concept, a walkthrough of real code, the reason behind
important decisions, a short practice task, and a check-for-understanding
question. Follow them in order.

| Part | Topic | Main code |
|---|---|---|
| [00. The mental model](00-mental-model.md) | Agent versus workflow; what QuickLoan actually does | `quickloan/agent.py`, `quickloan/graph.py` |
| [01. The graph and request path](01-graph-and-request.md) | Nodes, edges, routing, and one request end to end | `quickloan/graph.py`, `quickloan/agents/routing.py` |
| [02. State and conversation memory](02-state-and-memory.md) | Typed state, reducers, thread IDs, and checkpoints | `quickloan/state.py`, `quickloan/web.py` |
| [03. Routing and model boundaries](03-routing-and-model-boundaries.md) | Deterministic rules, structured output, validation | `quickloan/agents/policy.py`, `quickloan/agents/routing.py` |
| [04. Tools and deterministic finance](04-tools-and-financial-logic.md) | SQLite, tool contracts, EMI math, tool invocation | `quickloan/tools.py`, `quickloan/agents/financial.py` |
| [05. RAG and MCP](05-rag-and-mcp.md) | Document ingestion, retrieval, citations, tool transport | `data/ingest.py`, `quickloan/retrieval.py`, `mcp_server.py` |
| [06. Human review and compliance](06-human-review-and-compliance.md) | Interrupt/resume and final response safeguards | `quickloan/agents/review.py`, `quickloan/agents/compliance.py` |
| [07. Tests, evaluation, and observability](07-testing-evaluation-observability.md) | Fakes, regression tests, evaluation, redacted traces | `tests/`, `data/evals/`, `quickloan/observability.py` |
| [08. Extend the agent](08-guided-extension.md) | A safe change workflow and production boundaries | `quickloan/agents/`, `tests/` |

### Pick your learning route

```mermaid
flowchart TD
    Start[Start here] --> Mental[00 · Mental model]
    Mental --> Graph[01 · Graph and request]
    Graph --> State[02 · State and memory]
    State --> Routing[03 · Routing boundaries]
    Routing --> Tools[04 · Tools and financial logic]
    Tools --> Choice{What kind of evidence?}
    Choice -->|Policy text| RAG[05 · RAG and MCP]
    Choice -->|Exact values| Tools
    RAG --> Human[06 · Human review and compliance]
    Human --> Quality[07 · Tests and evaluation]
    Quality --> Build[08 · Extend the agent]
```

**Your mission:** pick one customer question from the walkthrough below.
Carry it through each lesson. At each checkpoint, write down what you predict
before opening the referenced code. Then revise your prediction using evidence.

<details>
<summary>Choose your route through the course</summary>

- **New to agent architecture?** Follow parts 00–08 in order.
- **Comfortable with graphs, new to tools?** Start at part 04, then read
  parts 05–08.
- **Preparing to contribute code?** Read parts 01–04, then complete part 08.
- **Teaching a group?** Ask students to vote on the "Talk it through" choices
  before revealing each hint.

</details>

### Learning progress

- [ ] I can describe the request path without saying "the AI does everything."
- [ ] I can identify which values come from model interpretation and which
      come from deterministic code.
- [ ] I can explain how one thread resumes after a pause.
- [ ] I can find a test that verifies a tool or route, not just response text.
- [ ] I can propose a small extension and its failure cases before coding.

## A conversational walkthrough

Imagine a customer says:

> "I earn Rs. 45,000, my CIBIL score is 710, and I want a Rs. 10 lakh
> personal loan over 3 years. Can I afford it?"

The system does not hand that whole problem to one unconstrained prompt.
Instead:

1. The interface gives the graph a message and a conversation thread ID.
2. The analyst extracts stated facts, applies predictable route rules, and
   uses a structured LLM classification only if the rules cannot decide.
3. The rates specialist uses deterministic eligibility and rate tools.
4. The EMI tool calculates from the returned rate, requested amount, and
   tenure. It does not ask the language model to do arithmetic.
5. The compliance node checks the wording and adds the required disclosures.
6. Tests verify that the right route and tools were used, not just that the
   final paragraph sounds plausible.

That separation is the main design lesson: let the model interpret language;
let ordinary code own exact rules, calculations, and control flow.

### Pause the story: what should happen next?

Before reading on, choose the request's next step:

1. Ask the LLM to estimate a plausible rate and calculate the payment.
2. Route to the financial specialist, query eligibility and rate data, then
   calculate EMI with the deterministic tool.
3. Search policy documents for a rate.

<details>
<summary>Reveal the instructor's answer</summary>

Choose **2**. This is a combined financial question. The eligibility and rate
tools provide the configured training values, and the EMI tool performs the
arithmetic. The model can explain the results, but should not invent the
rate or do the calculation from memory. The tests assert the expected tool
sequence.

</details>

## Browser presentation

Open [QuickLoan Agent Learning](quickloan-agent-learning.html) in any modern
browser. The presentation is a standalone HTML file with its styles and
navigation built in: it runs locally, works offline, and does not require
Microsoft PowerPoint, a web server, or extra Python packages.

Controls:

- Use **Next** and **Previous**, or the keyboard: `→`, `←`, `Page Down`,
  `Page Up`, `Space`, `Home`, and `End`.
- Press `O` or choose **All slides** to jump to a slide.
- Choose **Fullscreen** for presenting. Browser print can also print or save
  the deck as a PDF.
- Use the **Written lessons** link to move between the slides and detailed
  code walkthroughs.

To regenerate the HTML after editing its content:

```bash
python -m docs.learning.build_slides
```

The generator uses only Python's standard library. To share the same file
from a static site, serve or publish `quickloan-agent-learning.html` as a
static asset; no application backend is needed.

## References and source of truth

The lesson pages are teaching material, not a second implementation. When
code behavior changes, check the referenced source file and update its lesson.
The main project [README](../../README.md) remains the source for setup and
commands. Follow the current
[architecture overview](../wiki/Architecture.md) for a shorter reference.
