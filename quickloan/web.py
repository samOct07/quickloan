"""Streamlit session, graph interaction, and component rendering."""

import sqlite3
import time
from datetime import date, datetime, timedelta, timezone
from typing import Literal, TypedDict
from uuid import uuid4

import streamlit as st
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from .agent import invoke_graph
from .config import CHECKPOINT_DB, REQUESTS_PER_SESSION_PER_MINUTE
from .graph import AgentGraph, build_graph
from .limits import consume_request
from .agents.profile import redact_chat_text
from .state import initial_state


class ChatMessage(TypedDict):
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime


class ReviewPayload(TypedDict):
    customer_message: str
    income: float | None
    cibil_score_masked: str
    loan_amount_requested: float | None
    escalation_reason: str


class SessionEvent(TypedDict):
    guarded_input: bool
    compliance_status: str
    route: str
    review_requested: bool


SUGGESTED_QUESTIONS = (
    (
        "Can I afford this loan?",
        "I earn Rs. 45,000 and my CIBIL is 710. I want a Rs. 10 lakh "
        "personal loan over 3 years. Can I afford it?",
    ),
    (
        "What documents do I need?",
        "What documents do I need for a personal loan?",
    ),
    (
        "What rate at CIBIL 755?",
        "My CIBIL is 755. What personal loan rate would I get?",
    ),
    (
        "What is EMI for Rs. 1 lakh?",
        "Calculate the EMI for Rs. 100,000 at 12% annual interest over 12 months.",
    ),
)


@st.cache_resource
def get_app() -> AgentGraph:
    """Create one graph/checkpointer shared by this Streamlit server process.

    Streamlit reruns the script after UI actions, so caching avoids opening a
    new SQLite connection and graph on every rerun. The thread ID remains
    session-scoped; this demo setup is not a substitute for production
    multi-instance persistence.
    """
    CHECKPOINT_DB.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(CHECKPOINT_DB), check_same_thread=False)
    return build_graph(checkpointer=SqliteSaver(connection))


def initialize_session() -> None:
    """Initialize browser-scoped state with a fresh graph thread identifier."""
    st.session_state.setdefault("thread_id", str(uuid4()))
    st.session_state.setdefault("graph_started", False)
    st.session_state.setdefault("chat_messages", [])
    st.session_state.setdefault("pending_approval", None)
    st.session_state.setdefault("cibil_score", None)
    st.session_state.setdefault("last_rate_result", None)
    st.session_state.setdefault("request_timestamps", [])
    st.session_state.setdefault("session_events", [])


def render_header() -> None:
    st.title("QuickLoan -- FastFinance India")
    st.caption(
        "Pre-qualification information only. Final lending decisions require "
        "verification; this assistant cannot approve a loan."
    )


def latest_session_status(
    interaction: dict[str, object] | None, review_pending: bool
) -> str:
    if review_pending:
        return "Human review pending"
    if interaction is None:
        return "No questions yet"
    if interaction.get("guarded_input") is True:
        reason = interaction.get("guard_reason")
        reason_labels = {
            "pii": "sensitive information",
            "injection": "prompt injection",
            "llamaguard": "safety filter",
            "oversized": "oversized input",
        }
        label = (
            reason_labels.get(reason, "safety check")
            if isinstance(reason, str)
            else "safety check"
        )
        return f"Blocked / flagged ({label})"
    if interaction.get("compliance_status") == "blocked":
        return "Response blocked by compliance check"
    if interaction.get("route") == "OUT_OF_SCOPE":
        return "Out of scope"
    if interaction.get("compliance_status") == "rewritten":
        return "Safety response adjusted"
    if interaction.get("interrupt_payload") is not None:
        return "Review action recorded (demo)"
    return "Handled"


def session_event_counts(events: list[SessionEvent]) -> dict[str, int]:
    return {
        "blocked_or_flagged": sum(
            event["guarded_input"] or event["compliance_status"] == "blocked"
            for event in events
        ),
        "out_of_scope": sum(
            event["route"] == "OUT_OF_SCOPE" and not event["guarded_input"]
            for event in events
        ),
        "human_review": sum(event["review_requested"] for event in events),
    }


def render_sidebar() -> None:
    with st.sidebar:
        st.subheader("Current session")
        st.text(f"Session ID: {st.session_state['thread_id']}")
        messages: list[ChatMessage] = st.session_state["chat_messages"]
        events: list[SessionEvent] = st.session_state["session_events"]
        event_counts = session_event_counts(events)
        question_count = sum(message["role"] == "user" for message in messages)
        st.text(f"Questions asked: {question_count}")
        st.text(f"Messages stored: {len(messages)}")
        st.text(f"Blocked / flagged: {event_counts['blocked_or_flagged']}")
        st.text(f"Out-of-scope requests: {event_counts['out_of_scope']}")
        st.text(f"Human-review cases: {event_counts['human_review']}")
        interaction = st.session_state.get("last_interaction")
        st.caption(
            "Latest status: "
            + latest_session_status(
                interaction, st.session_state["pending_approval"] is not None
            )
        )
        score = st.session_state["cibil_score"]
        masked_score = f"***{str(score)[-3:]}" if score is not None else "Not provided"
        st.text(f"CIBIL score: {masked_score}")

        rate = st.session_state["last_rate_result"]
        st.text("Last rate lookup:")
        if rate and "applicable_rate" in rate:
            st.write(
                f"{rate['applicable_rate']:.2f}% p.a. "
                f"(effective {rate['effective_date']})"
            )
        elif rate and "error" in rate:
            st.write("No matching CIBIL rate slab.")
        else:
            st.write("No rate lookup in this session.")

        if interaction:
            usage = interaction.get("token_usage", {})
            st.text("Last interaction")
            st.write(f"Latency: {interaction.get('latency_ms', 0):.0f} ms")
            st.write(
                f"Tokens: {usage.get('input_tokens', 0)} in / "
                f"{usage.get('output_tokens', 0)} out"
            )
            st.write(
                "Estimated provider cost: "
                f"${interaction.get('estimated_cost_usd', 0):.8f}"
            )
            st.caption(
                "Session-to-date estimate: "
                f"${interaction.get('total_estimated_cost_usd', 0):.8f}"
            )
            st.caption(
                "Estimate uses configurable Groq rates, not a billing statement. "
                "Ollama reports $0 provider API cost and excludes local compute."
            )

        if st.button("Clear this session"):
            graph = get_app()
            graph.checkpointer.delete_thread(st.session_state["thread_id"])
            for key in (
                "thread_id",
                "graph_started",
                "chat_messages",
                "pending_approval",
                "cibil_score",
                "last_rate_result",
                "last_interaction",
                "latest_result",
                "chat_history_date_range",
                "session_events",
            ):
                st.session_state.pop(key, None)
            st.rerun()


def render_chat_history() -> None:
    for message in st.session_state["chat_messages"]:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])


def render_suggested_questions() -> str | None:
    """Render starter prompts for a new conversation and return a selected one."""
    if st.session_state["chat_messages"] or st.session_state["pending_approval"]:
        return None

    st.caption("Popular questions · sample values are fictional")
    columns = st.columns(2)
    for index, (label, question) in enumerate(SUGGESTED_QUESTIONS):
        with columns[index % len(columns)]:
            if st.button(
                label,
                key=f"suggested_question_{index}",
                use_container_width=True,
            ):
                return question
    return None


def filter_chat_messages_by_date(
    messages: list[ChatMessage], start_date: date, end_date: date
) -> list[ChatMessage]:
    """Return messages sent within the inclusive UTC-date range."""
    return [
        message
        for message in messages
        if start_date
        <= message["created_at"].astimezone(timezone.utc).date()
        <= end_date
    ]


def history_day_label(day: date, today: date) -> str:
    if day == today:
        prefix = "Today"
    elif day == today - timedelta(days=1):
        prefix = "Yesterday"
    else:
        prefix = day.strftime("%A")
    formatted_date = day.strftime("%B %d, %Y").replace(" 0", " ")
    return f"{prefix} | {formatted_date}"


def render_history_tab() -> None:
    with st.container(key="history_view"):
        messages: list[ChatMessage] = st.session_state["chat_messages"]
        st.markdown(
            """
            <style>
            .stApp .st-key-history_view {
                padding: clamp(1rem, 3vw, 2rem);
                border: 1px solid color-mix(
                    in srgb, var(--text-color, #20202a) 12%, transparent
                );
                border-radius: 28px;
                background:
                    radial-gradient(circle at 8% 8%, rgba(99, 102, 241, 0.16), transparent 32%),
                    radial-gradient(circle at 92% 18%, rgba(14, 165, 233, 0.14), transparent 28%),
                    color-mix(
                        in srgb, var(--secondary-background-color, #f8fafc) 66%, transparent
                    );
                box-shadow: 0 16px 40px rgba(15, 23, 42, 0.08);
                -webkit-backdrop-filter: blur(20px) saturate(155%);
                backdrop-filter: blur(20px) saturate(155%);
            }
            .stApp .st-key-history_view [data-testid="stChatMessage"] {
                border: 1px solid color-mix(
                    in srgb, var(--text-color, #20202a) 12%, transparent
                );
                border-radius: 20px;
                background: color-mix(
                    in srgb, var(--secondary-background-color, #f8fafc) 58%, transparent
                );
                box-shadow: 0 10px 30px rgba(15, 23, 42, 0.08);
                -webkit-backdrop-filter: blur(18px) saturate(155%);
                backdrop-filter: blur(18px) saturate(155%);
            }
            .stApp .st-key-history_view [data-testid="stAlert"] {
                border: 1px solid color-mix(
                    in srgb, var(--text-color, #20202a) 10%, transparent
                );
                border-radius: 18px;
                background: color-mix(
                    in srgb, var(--secondary-background-color, #f8fafc) 48%, transparent
                );
                -webkit-backdrop-filter: blur(16px);
                backdrop-filter: blur(16px);
            }
            .stApp .st-key-history_view [data-testid="stDateInput"] input {
                border-radius: 14px;
            }
            </style>
            """,
            unsafe_allow_html=True,
        )
        st.subheader("Conversation history")
        st.caption("Current session only | Browse messages by date | Times shown in UTC")
        if not messages:
            st.info("Your chat history will appear here after you start a conversation.")
            return

        message_dates = [
            message["created_at"].astimezone(timezone.utc).date()
            for message in messages
        ]
        date_range = st.date_input(
            "Date range",
            value=(min(message_dates), max(message_dates)),
            min_value=min(message_dates),
            max_value=max(message_dates),
            key="chat_history_date_range",
        )
        if not isinstance(date_range, tuple) or len(date_range) != 2:
            st.caption("Select a start and end date to view messages.")
            return

        filtered_messages = filter_chat_messages_by_date(
            messages, date_range[0], date_range[1]
        )
        st.caption(f"Showing {len(filtered_messages)} of {len(messages)} messages")
        if not filtered_messages:
            st.info("No messages found for this date range.")
            return

        today = datetime.now(timezone.utc).date()
        current_day: date | None = None
        for message in sorted(filtered_messages, key=lambda item: item["created_at"]):
            sent_at = message["created_at"].astimezone(timezone.utc)
            message_day = sent_at.date()
            if message_day != current_day:
                if current_day is not None:
                    st.divider()
                st.markdown(f"#### {history_day_label(message_day, today)}")
                current_day = message_day
            with st.chat_message(message["role"]):
                speaker = "You" if message["role"] == "user" else "QuickLoan"
                st.caption(f"{speaker} | {sent_at.strftime('%I:%M %p')} UTC")
                st.markdown(message["content"])


def render_approval_card() -> None:
    payload: ReviewPayload | None = st.session_state.get("pending_approval")
    if not payload:
        return
    st.warning("Loan-officer review is required for this request.")
    st.write(f"**Applicant message:** {payload['customer_message']}")
    income = payload["income"]
    st.write(
        "**Stated monthly income:** "
        + (f"Rs. {income:,.0f}" if income is not None else "Not provided")
    )
    st.write(f"**CIBIL score:** {payload['cibil_score_masked']}")
    amount = payload["loan_amount_requested"]
    st.write(
        "**Requested amount:** "
        + (f"Rs. {amount:,.0f}" if amount is not None else "Not provided")
    )
    st.write(f"**Reason:** {payload['escalation_reason']}")
    st.caption(
        "Escalation is not sent to an officer by this demo. Contact FastFinance "
        "directly for human assistance."
    )
    qualify_column, escalate_column = st.columns(2)
    with qualify_column:
        if st.button("Qualify Automatically", type="primary"):
            resume_approval("qualify")
    with escalate_column:
        if st.button("Escalate to Loan Officer"):
            resume_approval("escalate")


def resume_approval(decision: Literal["qualify", "escalate"]) -> None:
    graph = get_app()
    config = {"configurable": {"thread_id": st.session_state["thread_id"]}}
    result = invoke_graph(graph, Command(resume=decision), config)
    st.session_state["pending_approval"] = None
    st.session_state["graph_started"] = True
    st.session_state["latest_result"] = result
    st.session_state["cibil_score"] = result.get("stated_cibil_score")
    st.session_state["last_rate_result"] = result.get("last_rate_result")
    st.session_state["last_interaction"] = result
    st.session_state["chat_messages"].append(
        ChatMessage(
            role="assistant",
            content=result["response"],
            created_at=datetime.now(timezone.utc),
        )
    )
    st.rerun()


def submit_question(question: str) -> None:
    allowed, timestamps = consume_request(
        st.session_state["request_timestamps"],
        now=time.monotonic(),
        limit=REQUESTS_PER_SESSION_PER_MINUTE,
    )
    st.session_state["request_timestamps"] = timestamps
    if not allowed:
        st.error(
            "You have reached the request limit for this session. "
            "Wait a minute before trying again."
        )
        return

    user_message_time = datetime.now(timezone.utc)
    st.session_state["chat_messages"].append(
        ChatMessage(
            role="user",
            content=redact_chat_text(question),
            created_at=user_message_time,
        )
    )
    config = {"configurable": {"thread_id": st.session_state["thread_id"]}}
    # Only the first call needs a fully initialized state. Later turns rely on
    # the checkpointer to restore the thread and submit a partial update.
    payload = (
        initial_state(question)
        if not st.session_state["graph_started"]
        else {"customer_message": question}
    )
    result = invoke_graph(get_app(), payload, config)

    st.session_state["chat_messages"][-1] = ChatMessage(
        role="user",
        content=result.get("customer_message", redact_chat_text(question)),
        created_at=user_message_time,
    )
    st.session_state["graph_started"] = True
    st.session_state["latest_result"] = result
    st.session_state["last_interaction"] = result
    st.session_state["cibil_score"] = result.get("stated_cibil_score")
    st.session_state["last_rate_result"] = result.get("last_rate_result")
    interrupts = result.get("__interrupt__", ())
    st.session_state["session_events"].append(
        SessionEvent(
            guarded_input=bool(result.get("guarded_input")),
            compliance_status=str(result.get("compliance_status") or ""),
            route=str(result.get("route") or ""),
            review_requested=bool(interrupts),
        )
    )
    if interrupts:
        st.session_state["pending_approval"] = interrupts[0].value
        st.rerun()
    st.session_state["chat_messages"].append(
        ChatMessage(
            role="assistant",
            content=result["response"],
            created_at=datetime.now(timezone.utc),
        )
    )
    st.rerun()
