"""Streamlit application entry point."""

import os

import streamlit as st

st.set_page_config(page_title="QuickLoan", page_icon="💳")

try:
    streamlit_secrets = dict(st.secrets)
except FileNotFoundError:
    streamlit_secrets = {}

for secret_name, secret_value in streamlit_secrets.items():
    if isinstance(secret_value, (str, int, float, bool)):
        os.environ.setdefault(secret_name, str(secret_value))

from quickloan.bootstrap import bootstrap
from quickloan.web import (
    initialize_session,
    render_approval_card,
    render_chat_history,
    render_history_tab,
    render_header,
    render_sidebar,
    render_suggested_questions,
    submit_question,
)


@st.cache_resource
def initialize_data() -> bool:
    bootstrap()
    return True


initialize_data()
initialize_session()
render_header()
render_sidebar()

chat_tab, history_tab = st.tabs(["Chat", "History"])
with chat_tab:
    render_chat_history()
    render_approval_card()

    suggested_question = render_suggested_questions()
    if suggested_question:
        submit_question(suggested_question)

    question = st.chat_input(
        "Ask about loans, eligibility, documents, rates, or EMI...",
        disabled=st.session_state["pending_approval"] is not None,
    )
    if question:
        submit_question(question)

with history_tab:
    render_history_tab()
