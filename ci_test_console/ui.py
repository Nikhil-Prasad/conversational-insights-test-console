from __future__ import annotations

import json
from dataclasses import replace
from typing import Any

import pandas as pd
import streamlit as st

from ci_test_console.api_client import ConversationalInsightsClient
from ci_test_console.config import EndpointConfig, Settings, load_settings
from ci_test_console.normalization import NormalizedResult, extract_alternatives, normalize_response


@st.cache_data(show_spinner=False)
def _initial_settings() -> Settings:
    return load_settings()


def render_sidebar_settings() -> Settings:
    defaults = _initial_settings()

    st.sidebar.header("API Connection")
    api_base_url = st.sidebar.text_input("API base URL", value=defaults.api_base_url)
    api_auth_token = st.sidebar.text_input(
        "API token",
        value=defaults.api_auth_token or "",
        type="password",
        help="Leave blank if auth is handled by VM/network/session context.",
    )
    timeout_seconds = st.sidebar.number_input(
        "Timeout seconds",
        min_value=5,
        max_value=600,
        value=defaults.timeout_seconds,
        step=5,
    )
    verify_ssl = st.sidebar.checkbox("Verify SSL", value=defaults.verify_ssl)

    st.sidebar.header("Safety")
    force_dry_run = st.sidebar.checkbox(
        "Force dry-run / no side effects",
        value=defaults.force_dry_run,
        help="Recommended for this test console. When enabled, allow_side_effects is forced false.",
    )
    allow_side_effects_default = st.sidebar.checkbox(
        "Allow side effects by default",
        value=defaults.allow_side_effects_default and not force_dry_run,
        disabled=force_dry_run,
    )
    source = st.sidebar.text_input("Source tag", value=defaults.source)

    st.sidebar.header("Payload")
    payload_style = st.sidebar.selectbox(
        "Payload style",
        options=["nested", "flat", "envelope"],
        index=["nested", "flat", "envelope"].index(defaults.payload_style),
    )

    endpoints = defaults.endpoints
    with st.sidebar.expander("Endpoint paths", expanded=False):
        endpoints = EndpointConfig(
            health_path=st.text_input("Health", value=defaults.endpoints.health_path),
            classify_path=st.text_input("Classify", value=defaults.endpoints.classify_path),
            route_path=st.text_input("Route", value=defaults.endpoints.route_path),
            topics_path=st.text_input("Topics", value=defaults.endpoints.topics_path),
            workflows_path=st.text_input("Workflows", value=defaults.endpoints.workflows_path),
            workflow_run_path_template=st.text_input(
                "Workflow run template", value=defaults.endpoints.workflow_run_path_template
            ),
            batch_classify_path=st.text_input(
                "Batch classify", value=defaults.endpoints.batch_classify_path
            ),
            run_lookup_path_template=st.text_input(
                "Run lookup template", value=defaults.endpoints.run_lookup_path_template
            ),
        )

    return replace(
        defaults,
        api_base_url=api_base_url,
        api_auth_token=api_auth_token or None,
        timeout_seconds=int(timeout_seconds),
        verify_ssl=verify_ssl,
        force_dry_run=force_dry_run,
        allow_side_effects_default=allow_side_effects_default,
        source=source,
        payload_style=payload_style,  # type: ignore[arg-type]
        endpoints=endpoints,
    )


def make_client(settings: Settings) -> ConversationalInsightsClient:
    return ConversationalInsightsClient(settings)


def json_area(label: str, value: dict[str, Any] | list[Any], *, height: int = 220) -> Any:
    raw = st.text_area(label, value=json.dumps(value, indent=2, default=str), height=height)
    return json.loads(raw) if raw.strip() else {}


def display_response(data: Any) -> NormalizedResult:
    normalized = normalize_response(data)
    summary = normalized.as_dict()
    non_empty_summary = {key: value for key, value in summary.items() if value is not None}

    if non_empty_summary:
        st.subheader("Normalized summary")
        st.dataframe(pd.DataFrame([non_empty_summary]), use_container_width=True)

    alternatives = extract_alternatives(data)
    if alternatives:
        st.subheader("Alternatives")
        st.dataframe(pd.DataFrame(alternatives).drop(columns=["raw"], errors="ignore"), use_container_width=True)

    st.subheader("Raw response")
    st.json(data)
    return normalized


def display_request_preview(payload: dict[str, Any]) -> dict[str, Any]:
    with st.expander("Request payload", expanded=False):
        edit_payload = st.checkbox("Edit payload before sending", value=False)
        if edit_payload:
            return json_area("Editable JSON payload", payload, height=300)
        st.json(payload)
    return payload


def dataframe_height(row_count: int, *, min_height: int = 180, max_height: int = 520) -> int:
    return min(max(min_height, 38 + row_count * 35), max_height)
