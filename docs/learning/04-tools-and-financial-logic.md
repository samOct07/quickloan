# Part 04: Tools and Deterministic Financial Logic

## A tool is an interface to a capability

QuickLoan's important financial operations are Python functions in
[quickloan/tools.py](../../quickloan/tools.py):

- `query_rate` reads a configured rate slab from SQLite.
- `query_eligibility` compares stated details with seeded criteria.
- `calculate_emi` computes a monthly payment using a deterministic formula.

The model can help determine which operation is relevant and explain a
result. It does not get to replace the calculation or invent the database
value.

## Contracts matter

Each function validates inputs and returns a defined result shape. Invalid
input raises an explicit error; a missing database match returns a structured
`{"error": "not_found"}` result. SQL values are passed as bound parameters
rather than spliced into SQL text.

The query_rate predicate checks inclusive lower and upper CIBIL bounds:

```sql
WHERE product_id = ? AND cibil_min <= ? AND cibil_max >= ?
```

The upper bound is required in the seed schema because comparisons with SQL
`NULL` do not match. See [data/seed.py](../../data/seed.py).

## The calculation path

For a combined question, `financial_answer` in
[quickloan/agents/financial.py](../../quickloan/agents/financial.py) can
perform:

1. Eligibility check.
2. Rate lookup if a stated score is available and relevant.
3. EMI calculation if amount, tenure, and a rate are available.
4. An affordability comparison against the demo's stated threshold, if asked.

The EMI function converts an annual percentage rate to a monthly decimal rate.
At a zero rate, it uses `principal / tenure_months` so the formula does not
divide by zero. The output is rounded to two decimal places.

The seeded affordability threshold and product data are teaching examples,
not actual lending policy. "Eligible" in this project means only that stated
values pass the fictional rules; it is not loan approval.

## Transport versus business logic

`invoke_data_tool` sends the request through MCP by default. Setting
`QUICKLOAN_USE_MCP=false` runs the local functions. Both routes use the same
Python implementations, so MCP is a **transport boundary**, not a duplicate
set of calculations.

This separation is useful when tools need to be exposed to another process.
The current MCP client starts a short-lived STDIO session for a call, which
is simple for a course demo but adds process startup overhead.

## Why not let the model calculate EMI?

Arithmetic can be exact, cheap, fast, and unit-testable in ordinary code.
Using an LLM for it would make the result probabilistic and harder to
reproduce. The tool result also gives tests a clear expected value.

## Practice

Open [tests/test_tools.py](../../tests/test_tools.py) and identify tests for:

- A matching rate slab.
- A score with no slab.
- Gold-loan valuation and product cap.
- A normal and zero-rate EMI calculation.

Run:

```bash
python -m pytest tests/test_tools.py -q
```

**Check your understanding:** Why return a structured `not_found` result
instead of asking the LLM to guess? Because a missing authoritative value is
not permission to invent one.

## Go deeper

- [LangChain tools](https://docs.langchain.com/oss/python/langchain/tools)
- [Python `sqlite3` documentation](https://docs.python.org/3/library/sqlite3.html)
- [SQLite parameter binding](https://docs.python.org/3/library/sqlite3.html#how-to-use-placeholders-to-bind-values-in-sql-queries)

## Interactive tool-choice challenge

Customer asks: **"My CIBIL is 710, income is Rs. 45,000, and I want to know
if I can afford Rs. 10 lakh for 3 years."**

Put these operations in the order you expect:

```text
calculate_emi → query_rate → query_eligibility
query_rate → calculate_emi → query_eligibility
query_eligibility → query_rate → calculate_emi
```

<details>
<summary>Reveal the path</summary>

The expected order is:

```text
query_eligibility → query_rate → calculate_emi
```

First determine whether the stated details meet the demo's product criteria.
Then find the matching configured rate slab. Finally calculate EMI using the
requested amount, tenure, and returned rate. The regression test checks this
exact tool sequence.

</details>

## EMI detective: find the zero-rate branch

Given principal `120000`, rate `0%`, and 12 months, predict the EMI. Then
inspect `calculate_emi`.

<details>
<summary>Reveal the answer and why there is a branch</summary>

The EMI is `120000 / 12 = 10000`. The general amortization formula divides
by an expression involving the monthly rate. At zero rate, that expression
would be zero, so the special branch returns principal divided by payment
count.

</details>

## Tool-contract role-play

One learner is the caller; another is the tool. The caller supplies an
unknown product or invalid score. The tool must respond with an explicit
validation error or structured missing-data result—not a guessed answer.

<details>
<summary>Debrief: why distinguish invalid from not found?</summary>

Invalid input violates the function contract and raises an error. A valid
query with no database row is a meaningful domain result and can return
`not_found`. Different cases deserve different behavior so callers and tests
can respond accurately.

</details>
