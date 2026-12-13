"""LangGraph assembly and terminal runner for QuickLoan."""

import sqlite3
import time
from typing import Any
from uuid import uuid4

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from .config import CHECKPOINT_DB, DATA_DIR
from .graph import AgentGraph, build_graph
from .observability import estimate_cost_usd, trace_interaction
from .agents.profile import prepare_user_message
from .state import QuickLoanState, initial_state


# LangGraph API supplies persistence for this Studio-exported graph.
graph = build_graph(use_memory_checkpointer=False)


def invoke_graph(
    app: AgentGraph,
    payload: QuickLoanState | Command[Any],
    config: RunnableConfig,
) -> dict[str, Any]:
    """Invoke the graph and emit a redacted LangSmith trace when configured."""
    if (
        isinstance(payload, dict)
        and isinstance(payload.get("customer_message"), str)
        and not (payload.get("guarded_input") and payload.get("guard_reason"))
    ):
        payload = {
            **payload,
            **prepare_user_message(payload["customer_message"]),
        }
    started_at = time.perf_counter()
    result = app.invoke(payload, config=config)
    latency_ms = (time.perf_counter() - started_at) * 1000
    result["latency_ms"] = round(latency_ms, 2)
    result["estimated_cost_usd"] = estimate_cost_usd(result.get("token_usage"))
    result["total_estimated_cost_usd"] = estimate_cost_usd(
        result.get("total_token_usage")
    )
    trace_interaction(result, latency_ms)
    return result


def run() -> None:
    """Run the terminal chat loop with a persistent thread per process."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(CHECKPOINT_DB), check_same_thread=False) as connection:
        app = build_graph(checkpointer=SqliteSaver(connection))
        config = {"configurable": {"thread_id": str(uuid4())}}
        first_turn = True
        print("QuickLoan | FastFinance India")
        print("Pre-qualification only; this agent cannot approve loans.")
        print("Type 'quit' to exit.")
        try:
            while True:
                try:
                    user_input = input("\nYou: ").strip()
                except (KeyboardInterrupt, EOFError):
                    print("\nQuickLoan: Goodbye.")
                    break
                if user_input.lower() in {"quit", "exit", "bye"}:
                    print("QuickLoan: Goodbye.")
                    break
                if not user_input:
                    continue
                payload = initial_state(user_input) if first_turn else {
                    "customer_message": user_input
                }
                result = invoke_graph(app, payload, config)
                first_turn = False
                if result.get("__interrupt__"):
                    decision = input(
                        "\nComplex case. Type 'qualify' to continue automatically "
                        "or 'escalate' for officer referral: "
                    ).strip().lower()
                    result = invoke_graph(
                        app,
                        Command(resume="qualify" if decision == "qualify" else "escalate"),
                        config=config,
                    )
                print(f"\n[Routed: {result.get('route', 'unknown')}]")
                print(f"\nQuickLoan: {result['response']}")
        finally:
            app.checkpointer.delete_thread(config["configurable"]["thread_id"])
            connection.close()


if __name__ == "__main__":
    run()
