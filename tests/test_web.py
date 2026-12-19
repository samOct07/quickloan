"""Tests for Streamlit chat-history helpers."""

from datetime import date, datetime, timezone

from quickloan.web import filter_chat_messages_by_date, history_day_label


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
