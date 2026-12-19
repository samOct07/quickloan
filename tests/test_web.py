"""Tests for Streamlit chat-history helpers."""

from datetime import date, datetime, timezone

from streamlit.testing.v1 import AppTest

from quickloan.agents.policy import deterministic_route
from quickloan.state import initial_state
from quickloan.web import (
    SUGGESTED_QUESTIONS,
    filter_chat_messages_by_date,
    history_day_label,
    latest_session_status,
    session_event_counts,
)


def _render_suggestion_test_app():
    import streamlit as st

    from quickloan.web import render_suggested_questions

    st.session_state.setdefault("chat_messages", [])
    st.session_state.setdefault("pending_approval", None)
    selected_question = render_suggested_questions()
    st.markdown(selected_question or "")


def test_suggested_question_button_returns_prompt():
    app = AppTest.from_function(_render_suggestion_test_app).run()

    app.button[2].click().run()

    assert any(
        "What documents do I need for a personal loan?" in element.value
        for element in app.markdown
    ), [element.value for element in app.markdown]


def test_suggested_questions_hide_after_conversation_starts():
    app = AppTest.from_function(_render_suggestion_test_app).run()
    app.session_state["chat_messages"] = [{"role": "user", "content": "Hello"}]

    app.run()

    assert not app.button


def test_suggested_prompts_include_details_for_supported_routes():
    prompts = [question for _, question in SUGGESTED_QUESTIONS]
    states = [initial_state(question) for question in prompts]

    routes = [
        deterministic_route(question, state)[0]
        for question, state in zip(prompts, states, strict=True)
    ]

    assert routes == ["SIMPLE-RATE", "SIMPLE-DOC", "SIMPLE-RATE", "SIMPLE-EMI"]
    assert states[0]["stated_income"] == 45_000
    assert states[0]["stated_cibil_score"] == 710
    assert states[0]["loan_amount_requested"] == 1_000_000
    assert states[0]["tenure_months"] == 36
    assert states[2]["stated_cibil_score"] == 755
    assert states[3]["loan_amount_requested"] == 100_000
    assert states[3]["annual_rate_pct"] == 12
    assert states[3]["tenure_months"] == 12


def test_latest_session_status_reports_safety_and_review_state():
    assert latest_session_status(
        {"guarded_input": True, "guard_reason": "injection"}, False
    ) == "Blocked / flagged (prompt injection)"
    assert latest_session_status({"route": "OUT_OF_SCOPE"}, False) == "Out of scope"
    assert latest_session_status({"guarded_input": True}, True) == "Human review pending"
    assert latest_session_status(
        {"interrupt_payload": {}}, False
    ) == "Review action recorded (demo)"


def test_session_event_counts_distinguish_blocks_scope_and_reviews():
    events = [
        {
            "guarded_input": True,
            "compliance_status": "passed",
            "route": "OUT_OF_SCOPE",
            "review_requested": False,
        },
        {
            "guarded_input": False,
            "compliance_status": "blocked",
            "route": "SIMPLE-EMI",
            "review_requested": False,
        },
        {
            "guarded_input": False,
            "compliance_status": "passed",
            "route": "OUT_OF_SCOPE",
            "review_requested": False,
        },
        {
            "guarded_input": False,
            "compliance_status": "passed",
            "route": "COMPLEX",
            "review_requested": True,
        },
    ]

    assert session_event_counts(events) == {
        "blocked_or_flagged": 2,
        "out_of_scope": 1,
        "human_review": 1,
    }


def test_filter_chat_messages_by_inclusive_local_date_range():
    messages = [
        {
            "role": "user",
            "content": "first",
            "created_at": datetime(2026, 12, 17, 12, tzinfo=timezone.utc),
        },
        {
            "role": "assistant",
            "content": "second",
            "created_at": datetime(2026, 12, 18, 12, tzinfo=timezone.utc),
        },
        {
            "role": "user",
            "content": "third",
            "created_at": datetime(2026, 12, 19, 12, tzinfo=timezone.utc),
        },
    ]

    selected_date = messages[1]["created_at"].astimezone(timezone.utc).date()
    filtered = filter_chat_messages_by_date(messages, selected_date, selected_date)

    assert [message["content"] for message in filtered] == ["second"]


def test_history_day_label_distinguishes_today_yesterday_and_older_dates():
    today = date(2026, 12, 19)

    assert history_day_label(today, today) == "Today | December 19, 2026"
    assert history_day_label(date(2026, 12, 18), today) == "Yesterday | December 18, 2026"
    assert history_day_label(date(2026, 12, 17), today) == "Thursday | December 17, 2026"
