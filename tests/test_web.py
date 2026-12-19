"""Tests for Streamlit chat-history helpers."""

from datetime import date, datetime

from quickloan.web import filter_chat_messages_by_date


def test_filter_chat_messages_by_inclusive_local_date_range():
    messages = [
        {
            "role": "user",
            "content": "first",
            "created_at": datetime(2026, 12, 17, 12).astimezone(),
        },
        {
            "role": "assistant",
            "content": "second",
            "created_at": datetime(2026, 12, 18, 12).astimezone(),
        },
        {
            "role": "user",
            "content": "third",
            "created_at": datetime(2026, 12, 19, 12).astimezone(),
        },
    ]

    selected_date = messages[1]["created_at"].astimezone().date()
    filtered = filter_chat_messages_by_date(messages, selected_date, selected_date)

    assert [message["content"] for message in filtered] == ["second"]
