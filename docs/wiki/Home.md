# QuickLoan Wiki

QuickLoan is a learning project for an AI loan pre-qualification assistant at
FastFinance India. Use this Wiki for quick, topic-based project guidance.

> This is a course project, not a lender. Seeded rates and rules are fictional
> training data. The agent cannot approve or reject real applications.

## Wiki pages

- [Getting Started](Getting-Started) — install, configure, seed, run, and test.
- [Architecture](Architecture) — follow a message through the LangGraph.
- [Data Design](Data-Design) — understand SQLite, source documents, and seeded data.
- [Future Roadmap](Future-Roadmap) — proposed API, opt-in extension/widget, safeguards, and delivery phases.
- [Agent Learning Path](https://github.com/samOct07/quickloan/blob/main/docs/learning/README.md) — conversational, code-first lessons on agent concepts, architecture, and implementation.
- [Development Workflow](Development-Workflow) — work with project Git and Wiki Git.
- [Troubleshooting](Troubleshooting) — common setup and runtime issues.
- [Render checklist](https://github.com/samOct07/quickloan/blob/main/docs/render-deployment-checklist.md) — deployment tasks to complete after local testing.

Use the custom sidebar to move between these guides and open the source
repository or its full implementation documentation.

## Source of truth

The Wiki pages are a readable overview. The code and project documentation in
the [QuickLoan repository](https://github.com/samOct07/quickloan) are authoritative.
Start with the repository [README](https://github.com/samOct07/quickloan/blob/main/README.md),
the [implementation guide](https://github.com/samOct07/quickloan/blob/main/docs/implementation-guide.md),
and the [QuickLoan PRD](https://github.com/samOct07/quickloan/blob/main/docs/quickloan-prd.md).

## Current implementation boundary

The project includes RAG, SQLite eligibility/rate lookups, deterministic EMI,
MCP tools, compliance checks, Streamlit chat/HITL, offline evaluation, optional
redacted LangSmith traces, and Docker/Render configuration. It remains a
fictional training demonstration: no loans are approved and review actions do
not contact an officer. See the
[implementation guide](https://github.com/samOct07/quickloan/blob/main/docs/implementation-guide.md)
for architecture, privacy, and deployment boundaries.

## Future direction

An opt-in browser extension or bank-embedded widget is a possible future
customer interface, not a current feature. The proposed roadmap first calls
for a secure API, bank-approved privacy and security controls, and a real
human-support workflow. See [Future Roadmap](Future-Roadmap).
