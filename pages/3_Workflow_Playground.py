from __future__ import annotations

import streamlit as st

st.set_page_config(page_title="Workflow Playground", page_icon="🧭", layout="wide")

from ci_test_console.api_client import ConversationalInsightsApiError
from ci_test_console.schema_adapter import EmailInput, build_payload, parse_json_object
from ci_test_console.ui import display_request_preview, display_response, make_client, render_sidebar_settings

settings = render_sidebar_settings()
client = make_client(settings)

st.title("Workflow Playground")
st.caption("Bypass classification and directly exercise a selected workflow route.")

workflow_options: list[str] = []
if st.button("Fetch workflows from API"):
    try:
        response = client.list_workflows()
        data = response.data
        if isinstance(data, dict):
            values = data.get("workflows") or data.get("items") or data.get("data") or []
        else:
            values = data
        if isinstance(values, list):
            workflow_options = [str(item.get("name", item)) if isinstance(item, dict) else str(item) for item in values]
            st.session_state["workflow_options"] = workflow_options
            st.success(f"Fetched {len(workflow_options)} workflow(s).")
        else:
            st.warning("Could not normalize workflow list. Raw response below.")
            st.json(data)
    except ConversationalInsightsApiError as exc:
        st.error(str(exc))

workflow_options = st.session_state.get("workflow_options", [])

if workflow_options:
    workflow_name = st.selectbox("Workflow", workflow_options)
else:
    workflow_name = st.text_input("Workflow name", value="trade_agent")

col1, col2 = st.columns([2, 1])
with col1:
    subject = st.text_input("Subject", value="")
    body = st.text_area("Email body", value="", height=260)
with col2:
    email_id = st.text_input("Email ID", value="")
    sender = st.text_input("Sender", value="")
    dry_run = st.checkbox("Dry-run", value=True, disabled=settings.force_dry_run)
    allow_side_effects = st.checkbox(
        "Allow side effects", value=settings.allow_side_effects_default, disabled=settings.force_dry_run
    )

metadata_raw = st.text_area("Metadata JSON optional", value="{}", height=100)
extra_raw = st.text_area("Extra request fields JSON optional", value="{}", height=100)

if st.button("Build workflow request"):
    try:
        metadata = parse_json_object(metadata_raw, "Metadata JSON")
        extra = parse_json_object(extra_raw, "Extra request fields JSON")
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

    email = EmailInput(
        subject=subject,
        body=body,
        sender=sender or None,
        email_id=email_id or None,
        metadata=metadata,
    )
    payload = build_payload(
        email=email,
        settings=settings,
        dry_run=dry_run,
        allow_side_effects=allow_side_effects,
        workflow_name=workflow_name,
        extra=extra,
    )
    st.session_state["workflow_payload"] = payload
    st.session_state["workflow_name"] = workflow_name

if "workflow_payload" in st.session_state:
    payload = display_request_preview(st.session_state["workflow_payload"])
    workflow_name = st.session_state["workflow_name"]

    if st.button("Run workflow"):
        try:
            with st.spinner("Calling workflow endpoint..."):
                response = client.run_workflow(workflow_name, payload)
            st.success(f"Workflow request succeeded with HTTP {response.status_code}.")
            display_response(response.data)
        except ConversationalInsightsApiError as exc:
            st.error(str(exc))
