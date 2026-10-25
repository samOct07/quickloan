# QuickLoan Wiki

QuickLoan is a learning project for an AI loan pre-qualification assistant at
FastFinance India. Use this Wiki for quick, topic-based project guidance.

> This is a course project, not a lender. Seeded rates and rules are fictional
> training data. The agent cannot approve or reject real applications.

## Wiki pages

- [Getting Started](Getting-Started) — install, configure, seed, run, and test.
- [Architecture](Architecture) — follow a message through the LangGraph.
- [Data Design](Data-Design) — understand SQLite, source documents, and seeded data.
- [Development Workflow](Development-Workflow) — work with project Git and Wiki Git.
- [Troubleshooting](Troubleshooting) — common setup and runtime issues.

Use the custom sidebar to move between these guides and open the source
repository or its full implementation documentation.

## Source of truth

The Wiki pages are a readable overview. The code and project documentation in
the [QuickLoan repository](https://github.com/samOct07/quickloan) are authoritative.
Start with the repository [README](https://github.com/samOct07/quickloan/blob/main/README.md),
the [implementation guide](https://github.com/samOct07/quickloan/blob/main/docs/implementation-guide.md),
and the [QuickLoan PRD](https://github.com/samOct07/quickloan/blob/main/docs/quickloan-prd.md).

## Current implementation boundary

The current project includes the SQLite seed data and an initial S03 query
routing graph. ChromaDB ingestion/retrieval, live SQLite rate and eligibility
tools, and EMI calculation are future milestones. The agent is designed to
state when those capabilities are unavailable rather than invent answers.
