from __future__ import annotations

import streamlit as st

st.set_page_config(page_title="Run Lookup", page_icon="🔎", layout="wide")

from ci_test_console.api_client import ConversationalInsightsApiError
from ci_test_console.ui import display_response, make_client, render_sidebar_settings

settings = render_sidebar_settings()
client = make_client(settings)

st.title("Run Lookup")
st.caption("Fetch API/Burr run or trace details by ID, if the backend exposes a lookup route.")

run_id = st.text_input("Run ID / request ID / trace ID", value="")

if st.button("Lookup run"):
    if not run_id.strip():
        st.error("Enter an ID first.")
        st.stop()
    try:
        with st.spinner("Looking up run..."):
            response = client.get_run(run_id.strip())
        st.success(f"Lookup succeeded with HTTP {response.status_code}.")
        display_response(response.data)
    except ConversationalInsightsApiError as exc:
        st.error(str(exc))
