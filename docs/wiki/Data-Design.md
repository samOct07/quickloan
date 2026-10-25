# Data Design

QuickLoan separates changing structured values from explanatory source
documents. This distinction is central to answering financial questions
without letting a language model invent precise values.

## SQLite

Run `python data/seed.py` to create `data/fastfinance_data.db`. The seed script
defines four tables:

| Table | Purpose |
|---|---|
| `loan_products` | Product names, tenure bounds, maximum principal, and training processing-fee value. |
| `eligibility_rules` | Product-specific minimum CIBIL, income, age, and employment categories. |
| `rate_slabs` | Interest rate by product and inclusive CIBIL range. |
| `rate_history` | Effective-date records for the seeded rate slabs. |

The seed is repeatable and drops/recreates its tables. It is for local learning,
not production migration. SQL lookups added later should use bound parameters.
Every rate slab has an explicit upper CIBIL bound because a comparison against
SQL `NULL` does not match.

Gold loan eligibility sets `min_cibil=0` because it is asset-backed in the
course requirements. That does not mean every applicant qualifies or receives
an offer; identity, income, valuation, and product checks still matter.

## Documents

`data/documents/` contains product guides, FastFinance policy guidance, and an
FAQ. These Markdown files are intended as source text for the future ChromaDB
retrieval story. They must not become an alternate source for rates, fees, or
sample EMI calculations.

## Training data warning

All seeded numeric terms and the example company policy are fictional course
data. They are not actual FastFinance products or financial advice. Never
present them as real offers or use them to make a real lending decision.

See `data/seed.py` and the source documents in the main repository for the
current values.

## Future production boundary

The demo's SQLite database and LangGraph checkpoint are not a production
multi-customer data platform. A future bank integration would need approved
data sources, authenticated and authorized access, data minimization,
retention/deletion rules, backups, and operational controls before real
applicant data is used. The extension or widget should not collect data by
reading a bank page; customers should deliberately provide only information
needed for the approved interaction.

See [Future Roadmap](Future-Roadmap) for the proposed API and browser
integration phases.
