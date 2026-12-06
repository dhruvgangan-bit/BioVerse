"""Require the hosted access code before showing app data or tools."""

import hmac
import os

import streamlit as st


def require_access() -> None:
    code = os.getenv("BIOVERSE_ACCESS_CODE", "")
    if not code or st.session_state.get("access_granted"):
        return

    st.title("BioVerse Admin")
    with st.form("bioverse_access"):
        entry = st.text_input("Access code", type="password")
        submitted = st.form_submit_button("Open admin tools")
    if submitted and hmac.compare_digest(entry.encode(), code.encode()):
        st.session_state.access_granted = True
        st.rerun()
    if submitted:
        st.error("That access code didn’t match.")
    st.markdown("[Back to public chat](/)")
    st.stop()
