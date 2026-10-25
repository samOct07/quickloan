"""Streamlit application entry point."""

import streamlit as st

from quickloan.web import (
    initialize_session,
    render_approval_card,
    render_chat_history,
    render_header,
    render_sidebar,
    submit_question,
)

st.set_page_config(page_title="QuickLoan", page_icon="💳")
initialize_session()
render_header()
render_sidebar()
render_chat_history()
render_approval_card()

question = st.chat_input(
    "Ask about loans, eligibility, documents, rates, or EMI...",
    disabled=st.session_state["pending_approval"] is not None,
)
if question:
    submit_question(question)
