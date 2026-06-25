from __future__ import annotations

import time
from typing import Any

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Batch Excel Upload", page_icon="📊", layout="wide")

from ci_test_console.api_client import ConversationalInsightsApiError
from ci_test_console.excel_io import (
    dataframe_to_excel_bytes,
    normalize_cell,
    read_uploaded_table,
    validate_email_table,
)
from ci_test_console.normalization import normalize_response
from ci_test_console.schema_adapter import EmailInput, build_payload, parse_json_object
from ci_test_console.ui import dataframe_height, make_client, render_sidebar_settings

settings = render_sidebar_settings()
client = make_client(settings)

st.title("Batch Excel Upload")
st.caption("Upload email rows and run them through classify, route, or a selected workflow.")

uploaded = st.file_uploader("Upload .xlsx, .xls, or .csv", type=["xlsx", "xls", "csv"])

with st.expander("Expected columns", expanded=False):
    st.markdown(
        """
Required: `subject`, `body`  
Optional: `email_id`, `sender`, `expected_intent`, `notes`
"""
    )

if uploaded is None:
    st.stop()

try:
    df = read_uploaded_table(uploaded)
except Exception as exc:
    st.error(f"Could not read upload: {exc}")
    st.stop()

st.subheader("Preview")
st.dataframe(df.head(25), use_container_width=True, height=dataframe_height(min(len(df), 25)))

errors = validate_email_table(df)
if errors:
    for error in errors:
        st.error(error)
    st.stop()

left, right = st.columns([1, 1])
with left:
    mode = st.selectbox(
        "Batch mode",
        ["Classify only", "Classify + route dry-run", "Run selected workflow dry-run"],
    )
    workflow_name = ""
    if mode == "Run selected workflow dry-run":
        workflow_name = st.text_input("Workflow name", value="trade_agent")
    max_rows = st.number_input("Max rows to run", min_value=1, max_value=len(df), value=min(len(df), 50))
with right:
    dry_run = st.checkbox("Dry-run", value=True, disabled=settings.force_dry_run)
    allow_side_effects = st.checkbox(
        "Allow side effects", value=settings.allow_side_effects_default, disabled=settings.force_dry_run
    )
    per_row_sleep = st.number_input(
        "Sleep between rows seconds", min_value=0.0, max_value=10.0, value=0.0, step=0.25
    )
    include_raw = st.checkbox("Include raw response in export", value=True)

extra_raw = st.text_area(
    "Extra request fields JSON optional",
    value="{}",
    height=100,
    help="Merged into each row payload. Useful for API-specific flags like model_version or topic_set.",
)

if st.button("Run batch"):
    try:
        extra = parse_json_object(extra_raw, "Extra request fields JSON")
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

    rows: list[dict[str, Any]] = []
    progress = st.progress(0)
    status_box = st.empty()
    selected_df = df.head(int(max_rows)).copy()

    for pos, (_, row) in enumerate(selected_df.iterrows(), start=1):
        subject = normalize_cell(row.get("subject"))
        body = normalize_cell(row.get("body"))
        sender = normalize_cell(row.get("sender")) or None
        email_id = normalize_cell(row.get("email_id")) or str(pos)
        expected_intent = normalize_cell(row.get("expected_intent")) or None

        status_box.write(f"Running row {pos} of {len(selected_df)}: `{email_id}`")
        result_row: dict[str, Any] = {
            "row_num": pos,
            "email_id": email_id,
            "subject": subject,
            "sender": sender,
            "expected_intent": expected_intent,
        }

        try:
            email = EmailInput(
                subject=subject,
                body=body,
                sender=sender,
                email_id=email_id,
                metadata={"batch_row_num": pos},
            )
            payload = build_payload(
                email=email,
                settings=settings,
                dry_run=dry_run,
                allow_side_effects=allow_side_effects,
                workflow_name=workflow_name or None,
                extra=extra,
            )

            if mode == "Classify only":
                response = client.classify(payload)
            elif mode == "Classify + route dry-run":
                response = client.route(payload)
            else:
                response = client.run_workflow(workflow_name.strip(), payload)

            normalized = normalize_response(response.data)
            result_row.update(normalized.as_dict())
            result_row["http_status"] = response.status_code
            result_row["passed"] = (
                expected_intent == normalized.intent if expected_intent and normalized.intent else None
            )
            result_row["api_error"] = None
            if include_raw:
                result_row["raw_response"] = response.data

        except ConversationalInsightsApiError as exc:
            result_row.update(
                {
                    "intent": None,
                    "confidence": None,
                    "route": None,
                    "workflow_name": workflow_name or None,
                    "status": "api_error",
                    "run_id": None,
                    "request_id": None,
                    "error": str(exc),
                    "http_status": None,
                    "passed": False if expected_intent else None,
                    "api_error": str(exc),
                }
            )
        except Exception as exc:
            result_row.update(
                {
                    "intent": None,
                    "confidence": None,
                    "route": None,
                    "workflow_name": workflow_name or None,
                    "status": "client_error",
                    "run_id": None,
                    "request_id": None,
                    "error": str(exc),
                    "http_status": None,
                    "passed": False if expected_intent else None,
                    "api_error": str(exc),
                }
            )

        rows.append(result_row)
        progress.progress(pos / len(selected_df))
        if per_row_sleep:
            time.sleep(float(per_row_sleep))

    results_df = pd.DataFrame(rows)
    st.session_state["batch_results_df"] = results_df
    status_box.empty()

if "batch_results_df" in st.session_state:
    results_df = st.session_state["batch_results_df"]
    st.subheader("Results")
    st.dataframe(results_df, use_container_width=True, height=dataframe_height(len(results_df)))

    if "passed" in results_df.columns and results_df["passed"].notna().any():
        evaluated = results_df["passed"].dropna()
        st.metric("Evaluated accuracy", f"{evaluated.mean():.1%}")

    csv_bytes = results_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download CSV",
        data=csv_bytes,
        file_name="conversational_insights_batch_results.csv",
        mime="text/csv",
    )

    xlsx_bytes = dataframe_to_excel_bytes(results_df)
    st.download_button(
        "Download Excel",
        data=xlsx_bytes,
        file_name="conversational_insights_batch_results.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
