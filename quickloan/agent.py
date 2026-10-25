"""LangGraph assembly and terminal runner for QuickLoan."""

import sqlite3
from uuid import uuid4

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph

from .config import CHECKPOINT_DB, DATA_DIR
from .nodes import classify, decline, escalate, respond, route_query
from .state import QuickLoanState


def build_graph(checkpointer=None):
    """Build the graph; callers may attach a checkpointer appropriate to runtime."""
    builder = StateGraph(QuickLoanState)
    builder.add_node("classify", classify)
    builder.add_node("respond", respond)
    builder.add_node("escalate", escalate)
    builder.add_node("decline", decline)

    builder.add_edge(START, "classify")
    builder.add_conditional_edges(
        "classify",
        route_query,
        {
            "respond": "respond",
            "escalate": "escalate",
            "decline": "decline",
        },
    )
    builder.add_edge("respond", END)
    builder.add_edge("escalate", END)
    builder.add_edge("decline", END)
    return builder.compile(checkpointer=checkpointer)


graph = build_graph()


def run() -> None:
    """Run the terminal chat loop with one persistent thread per process."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(CHECKPOINT_DB), check_same_thread=False) as connection:
        app = build_graph(checkpointer=SqliteSaver(connection))
        config = {"configurable": {"thread_id": str(uuid4())}}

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

                result = app.invoke(
                    {"customer_message": user_input},
                    config=config,
                )
                print(f"\n[Routed: {result.get('route', 'unknown')}]")
                print(f"\nQuickLoan: {result['response']}")
        finally:
            connection.close()


if __name__ == "__main__":
    run()
