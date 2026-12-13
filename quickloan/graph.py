"""LangGraph builder and node wiring."""

from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from .agents.compliance import compliance_agent
from .agents.decline import decline_agent
from .agents.documents import documents_agent
from .agents.financial import calculator_agent, rates_agent
from .agents.input_guard import input_guard, route_input_guard
from .agents.review import review_agent
from .agents.routing import classify, route_query
from .state import QuickLoanState

AgentGraph = CompiledStateGraph[QuickLoanState, Any, QuickLoanState, QuickLoanState]


def build_graph(
    checkpointer: BaseCheckpointSaver | None = None,
    *,
    use_memory_checkpointer: bool = True,
) -> AgentGraph:
    """Build the graph while letting the caller choose its persistence boundary.

    Local callers can use the in-memory default for a lightweight demo. A
    caller-supplied checkpointer enables resumable conversations and human
    review; the Studio-exported graph disables the default so its hosting
    runtime can provide persistence.
    """
    builder = StateGraph(QuickLoanState)
    builder.add_node("input_guard", input_guard)
    builder.add_node("query_analyst", classify)
    builder.add_node("documents_agent", documents_agent)
    builder.add_node("rates_agent", rates_agent)
    builder.add_node("calculator_agent", calculator_agent)
    builder.add_node("review", review_agent)
    builder.add_node("decline", decline_agent)
    builder.add_node("compliance_agent", compliance_agent)

    builder.add_edge(START, "input_guard")
    builder.add_conditional_edges(
        "input_guard",
        route_input_guard,
        {
            "query_analyst": "query_analyst",
            "decline": "decline",
        },
    )
    builder.add_conditional_edges(
        "query_analyst",
        route_query,
        {
            "documents": "documents_agent",
            "rates": "rates_agent",
            "calculator": "calculator_agent",
            "review": "review",
            "decline": "decline",
        },
    )
    for node in (
        "documents_agent",
        "rates_agent",
        "calculator_agent",
        "review",
        "decline",
    ):
        # A single final compliance pass keeps disclosure and safety behavior
        # consistent no matter which specialist answered the request.
        builder.add_edge(node, "compliance_agent")
    builder.add_edge("compliance_agent", END)
    if checkpointer is None and use_memory_checkpointer:
        checkpointer = InMemorySaver()
    return builder.compile(
        checkpointer=checkpointer
    )
