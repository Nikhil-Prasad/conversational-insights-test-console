from __future__ import annotations

import streamlit as st

st.set_page_config(page_title="Single Email Test", page_icon="✉️", layout="wide")

from ci_test_console.api_client import ConversationalInsightsApiError
from ci_test_console.schema_adapter import EmailInput, build_payload, parse_json_object
from ci_test_console.ui import display_request_preview, display_response, make_client, render_sidebar_settings

settings = render_sidebar_settings()
client = make_client(settings)

st.title("Single Email Test")
st.caption("Paste an email and test classification, routing, or a selected workflow.")

with st.form("single_email_form"):
    col1, col2 = st.columns([2, 1])
    with col1:
        subject = st.text_input("Subject", value="")
        body = st.text_area("Email body", value="", height=260)
    with col2:
        email_id = st.text_input("Email ID", value="")
        sender = st.text_input("Sender", value="")
        mode = st.selectbox(
            "Test mode",
            ["Classify only", "Classify + route dry-run", "Run selected workflow dry-run"],
        )
        workflow_name = ""
        if mode == "Run selected workflow dry-run":
            workflow_name = st.text_input("Workflow name", value="trade_agent")
        dry_run = st.checkbox("Dry-run", value=True, disabled=settings.force_dry_run)
        allow_side_effects = st.checkbox(
            "Allow side effects",
            value=settings.allow_side_effects_default,
            disabled=settings.force_dry_run,
        )

    metadata_raw = st.text_area(
        "Metadata JSON optional",
        value="{}",
        height=110,
        help="Use this for FA/client IDs, source mailbox, environment tags, etc.",
    )
    extra_raw = st.text_area(
        "Extra request fields JSON optional",
        value="{}",
        height=110,
        help="Merged into the top-level request payload. Useful while adapting to the real API shape.",
    )

    submitted = st.form_submit_button("Build request")

if submitted:
    if not body.strip() and not subject.strip():
        st.error("Provide at least a subject or body.")
        st.stop()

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
        workflow_name=workflow_name or None,
        extra=extra,
    )
    st.session_state["single_email_payload"] = payload
    st.session_state["single_email_mode"] = mode
    st.session_state["single_email_workflow_name"] = workflow_name

if "single_email_payload" in st.session_state:
    payload = display_request_preview(st.session_state["single_email_payload"])
    mode = st.session_state["single_email_mode"]
    workflow_name = st.session_state.get("single_email_workflow_name") or ""

    if st.button("Send request"):
        try:
            with st.spinner("Calling Conversational Insights API..."):
                if mode == "Classify only":
                    response = client.classify(payload)
                elif mode == "Classify + route dry-run":
                    response = client.route(payload)
                else:
                    if not workflow_name.strip():
                        st.error("Workflow name is required.")
                        st.stop()
                    response = client.run_workflow(workflow_name.strip(), payload)
            st.success(f"Request succeeded with HTTP {response.status_code}.")
            display_response(response.data)
        except ConversationalInsightsApiError as exc:
            st.error(str(exc))
