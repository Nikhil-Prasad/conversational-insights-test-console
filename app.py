from __future__ import annotations

import streamlit as st

st.set_page_config(
    page_title="Conversational Insights Test Console",
    page_icon="🧪",
    layout="wide",
)

from ci_test_console.api_client import ConversationalInsightsApiError
from ci_test_console.ui import make_client, render_sidebar_settings


settings = render_sidebar_settings()
client = make_client(settings)

st.title("Conversational Insights Test Console")
st.caption("Standalone Streamlit client for testing the existing API routes and Burr-backed workflows.")

st.markdown(
    """
This console is intentionally a **second frontend**. It should call the same API layer as the production frontend and should not import classifier or Burr internals.

Use the sidebar to point at the VM-local API and adjust endpoint paths/payload style while syncing to the real service contract.
"""
)

left, right = st.columns([1, 2])

with left:
    st.subheader("Connection")
    st.write(f"Base URL: `{settings.api_base_url}`")
    st.write(f"Payload style: `{settings.payload_style}`")
    st.write(f"Force dry-run: `{settings.force_dry_run}`")

    if st.button("Health check"):
        try:
            response = client.health()
            st.success(f"Health check succeeded with HTTP {response.status_code}.")
            st.json(response.data)
        except ConversationalInsightsApiError as exc:
            st.error(str(exc))

with right:
    st.subheader("Available pages")
    st.markdown(
        """
- **Single Email Test**: paste one email, classify it, route it, or run a workflow dry-run.
- **Batch Excel Upload**: upload `.xlsx`, `.xls`, or `.csv` email rows and export results.
- **Workflow Playground**: bypass classification and target a specific workflow.
- **Topic Compare**: pass candidate topics / labels to the classifier if your API supports it.
- **Run Lookup**: fetch prior run / trace information by ID.
"""
    )

st.info(
    "Integration tip: once this is on the VM, the most likely files to modify are `.env`, "
    "`ci_test_console/schema_adapter.py`, and `ci_test_console/normalization.py`."
)
