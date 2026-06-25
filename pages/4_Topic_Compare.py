from __future__ import annotations

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Topic Compare", page_icon="🏷️", layout="wide")

from ci_test_console.api_client import ConversationalInsightsApiError
from ci_test_console.normalization import extract_alternatives
from ci_test_console.schema_adapter import (
    EmailInput,
    build_payload,
    parse_candidate_topics,
    parse_json_object,
)
from ci_test_console.ui import display_request_preview, display_response, make_client, render_sidebar_settings

settings = render_sidebar_settings()
client = make_client(settings)

st.title("Topic Compare")
st.caption("Send candidate classifications/topic labels if your API supports constrained classification.")

if st.button("Fetch topics from API"):
    try:
        response = client.list_topics()
        data = response.data
        if isinstance(data, dict):
            values = data.get("topics") or data.get("labels") or data.get("items") or data.get("data") or []
        else:
            values = data
        if isinstance(values, list):
            topics = [str(item.get("name", item)) if isinstance(item, dict) else str(item) for item in values]
            st.session_state["topic_options"] = topics
            st.success(f"Fetched {len(topics)} topic(s).")
        else:
            st.warning("Could not normalize topics list. Raw response below.")
            st.json(data)
    except ConversationalInsightsApiError as exc:
        st.error(str(exc))

known_topics = st.session_state.get("topic_options", [])

subject = st.text_input("Subject", value="")
body = st.text_area("Email body", value="", height=240)
sender = st.text_input("Sender", value="")

if known_topics:
    selected_topics = st.multiselect("Candidate topics", known_topics, default=known_topics[: min(5, len(known_topics))])
    manual_topics_raw = st.text_area("Additional candidate topics", value="", height=100)
    candidate_topics = selected_topics + parse_candidate_topics(manual_topics_raw)
else:
    manual_topics_raw = st.text_area(
        "Candidate topics, one per line or comma-separated",
        value="schedule_meeting\ntax_forms\ntrade_agent",
        height=130,
    )
    candidate_topics = parse_candidate_topics(manual_topics_raw)

extra_raw = st.text_area(
    "Extra request fields JSON optional",
    value="{}",
    height=100,
    help="Some APIs expect fields like topic_set, classifier_name, model_version, or compare_mode.",
)

if st.button("Build topic-compare request"):
    try:
        extra = parse_json_object(extra_raw, "Extra request fields JSON")
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

    email = EmailInput(subject=subject, body=body, sender=sender or None)
    payload = build_payload(
        email=email,
        settings=settings,
        dry_run=True,
        allow_side_effects=False,
        candidate_topics=candidate_topics,
        extra=extra,
    )
    st.session_state["topic_payload"] = payload

if "topic_payload" in st.session_state:
    payload = display_request_preview(st.session_state["topic_payload"])

    if st.button("Classify against candidate topics"):
        try:
            with st.spinner("Calling classifier endpoint..."):
                response = client.classify(payload)
            st.success(f"Classifier request succeeded with HTTP {response.status_code}.")
            normalized = display_response(response.data)

            alternatives = extract_alternatives(response.data)
            if alternatives:
                st.subheader("Topic ranking")
                ranking_df = pd.DataFrame(alternatives).drop(columns=["raw"], errors="ignore")
                st.dataframe(ranking_df, use_container_width=True)
            elif normalized.intent:
                st.info("API returned a top classification but no alternatives list.")
        except ConversationalInsightsApiError as exc:
            st.error(str(exc))
