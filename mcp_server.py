"""QuickLoan's SQLite and EMI tools exposed over MCP STDIO."""

# MCP exposes the same deterministic implementations as the local graph path.
# This keeps the protocol adapter thin and prevents financial rules from
# drifting between transports.
from mcp.server.fastmcp import FastMCP

from quickloan.config import DATABASE_PATH
from quickloan.tools import calculate_emi, query_eligibility, query_rate

server = FastMCP("QuickLoan")


@server.tool(name="query_rate")
def query_rate_tool(product_name: str, cibil_score: int) -> dict:
    """Look up the applicable product rate slab for a stated CIBIL score."""
    return query_rate(product_name, cibil_score, database_path=DATABASE_PATH)


@server.tool(name="calculate_emi")
def calculate_emi_tool(
    principal: float, annual_rate_pct: float, tenure_months: int
) -> dict[str, float]:
    """Calculate monthly EMI for principal, annual percentage rate, and tenure."""
    return calculate_emi(principal, annual_rate_pct, tenure_months)


@server.tool(name="query_eligibility")
def query_eligibility_tool(
    product_name: str,
    monthly_income: float,
    cibil_score: int,
    age: int = 30,
    employment_type: str = "salaried",
    appraised_gold_value: float | None = None,
) -> dict:
    """Check stated applicant details against the seeded eligibility criteria."""
    return query_eligibility(
        product_name,
        monthly_income,
        cibil_score,
        age,
        employment_type,
        appraised_gold_value,
        database_path=DATABASE_PATH,
    )


if __name__ == "__main__":
    server.run(transport="stdio")
