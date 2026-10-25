# Future Roadmap

This page describes possible future work; none of the items below are
implemented or scheduled. QuickLoan is currently a fictional training
demonstration, not a production lending service. Any real-bank use would
require bank approval, security and compliance review, and appropriately
governed data and workflows.

## Product direction: opt-in browser assistant

QuickLoan could be made available to customers on a participating bank's
website through either:

1. A browser extension with a toolbar popup, browser side panel, or
   customer-activated launcher on an explicitly approved bank domain.
2. A bank-embedded web widget, if the bank controls the site and prefers to
   integrate the assistant directly.

A toolbar popup opens when the customer clicks the extension. On a bank page,
an optional launcher or side panel could provide access after a customer
action. The extension should not unexpectedly open itself on page load.
Which delivery option to pursue should be decided with the participating bank.

The extension or widget should be a presentation layer only. It should call a
QuickLoan HTTPS API; provider credentials, agent logic, and access to approved
data should remain server-side. The extension must not read account pages,
credentials, balances, or other page content. Customers should enter only
information needed for the approved service.

```mermaid
flowchart LR
    Customer[Customer action] --> UI[Opt-in extension panel or bank widget]
    UI -->|Authenticated HTTPS| API[QuickLoan API]
    API --> Agent[Existing LangGraph assistant]
    Agent --> Tools[Approved policy, eligibility, rate, and EMI services]
    Agent --> Handoff[Bank-approved human support workflow]
    API --> UI
```

## Proposed implementation phases

### 1. Define bank and customer safeguards

- Agree on approved domains, customer experience, supported use cases, and
  which party operates each component.
- Define consent, data minimization, retention, deletion, access controls,
  incident handling, and provider data handling before using real applicant
  information.
- Use synthetic data during development and testing. Do not use this demo's
  fictional seed data as real product terms.
- Review the experience and claims with the bank's security, privacy, legal,
  and compliance teams.

### 2. Add a secure service API

- Expose narrowly scoped chat and session endpoints over HTTPS.
- Authenticate and authorize sessions; ensure customers cannot read or resume
  another customer's conversation.
- Validate inputs and outputs, apply origin controls and rate limits, and
  return explicit errors.
- Keep model-provider credentials and agent/tool execution on the server.
- Choose production-grade persistence, backups, retention, and operational
  monitoring rather than treating the demo's local SQLite checkpoint as a
  multi-user service.

### 3. Build the customer-facing experience

- Prototype a browser extension with a user-invoked popup or side panel and
  an optional launcher restricted to bank-approved domains.
- Compare it with a bank-embedded widget; prefer the bank's approved option.
- Provide clear consent, accessible responsive chat, an easy way to restart,
  and a visible path to human assistance.
- Do not inspect or scrape bank page contents. Use only information customers
  deliberately provide through the assistant.

### 4. Connect human support and validate

- Replace the current acknowledgement-only review action with an auditable
  handoff to an approved case-management or customer-support system.
- Show handoff status and set clear expectations; do not imply that an officer
  was notified unless the integration confirms it.
- Expand automated evaluation for rates, unsupported claims, fairness,
  prompt injection, multi-turn behavior, and escalation.
- Pilot with synthetic or approved test data before any limited customer
  rollout, and define monitoring and recovery procedures.

## Important boundary

The roadmap does not authorize access to a bank website or customer account.
An extension must only run on domains and in ways explicitly approved by the
bank and chosen by the customer. QuickLoan remains a pre-qualification
assistant, not a loan approval system. Real lending decisions and any use of
personal financial information require appropriate bank controls and review.

## Related documentation

- [Architecture](Architecture) — current request flow and a conceptual future
  integration.
- [Data Design](Data-Design) — current training data boundaries.
- [Implementation guide](https://github.com/samOct07/quickloan/blob/main/docs/implementation-guide.md) —
  detailed current implementation and operational limitations.
- [Render deployment checklist](https://github.com/samOct07/quickloan/blob/main/docs/render-deployment-checklist.md) —
  current demo deployment tasks.
