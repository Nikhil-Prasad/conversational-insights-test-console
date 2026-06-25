from __future__ import annotations

import os
from dataclasses import dataclass, replace
from typing import Literal

try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:
    # The app still works in environments that inject env vars directly.
    pass

PayloadStyle = Literal["flat", "nested", "envelope"]


def _streamlit_secret(key: str) -> str | None:
    """Read a Streamlit secret when running under Streamlit, otherwise return None."""
    try:
        import streamlit as st

        value = st.secrets.get(key)
        if value is None:
            return None
        return str(value)
    except Exception:
        return None


def _read_str(key: str, default: str = "") -> str:
    return os.getenv(key) or _streamlit_secret(key) or default


def _read_optional_str(key: str) -> str | None:
    value = _read_str(key, "").strip()
    return value or None


def _read_bool(key: str, default: bool) -> bool:
    raw = _read_str(key, str(default)).strip().lower()
    return raw in {"1", "true", "yes", "y", "on"}


def _read_int(key: str, default: int) -> int:
    raw = _read_str(key, str(default)).strip()
    try:
        return int(raw)
    except ValueError:
        return default


@dataclass(frozen=True)
class EndpointConfig:
    health_path: str = "/health"
    classify_path: str = "/classify"
    route_path: str = "/route"
    topics_path: str = "/topics"
    workflows_path: str = "/workflows"
    workflow_run_path_template: str = "/workflows/{workflow_name}/run"
    batch_classify_path: str = "/batch/classify"
    run_lookup_path_template: str = "/runs/{run_id}"


@dataclass(frozen=True)
class Settings:
    api_base_url: str = "http://localhost:8000"
    api_auth_token: str | None = None
    api_auth_header_name: str = "Authorization"
    api_auth_header_prefix: str = "Bearer"
    timeout_seconds: int = 120
    verify_ssl: bool = True
    payload_style: PayloadStyle = "nested"
    source: str = "streamlit_test_ui"
    force_dry_run: bool = True
    allow_side_effects_default: bool = False
    endpoints: EndpointConfig = EndpointConfig()

    def with_updates(self, **kwargs: object) -> "Settings":
        return replace(self, **kwargs)


def load_settings() -> Settings:
    payload_style = _read_str("CI_PAYLOAD_STYLE", "nested").strip().lower()
    if payload_style not in {"flat", "nested", "envelope"}:
        payload_style = "nested"

    endpoints = EndpointConfig(
        health_path=_read_str("CI_HEALTH_PATH", "/health"),
        classify_path=_read_str("CI_CLASSIFY_PATH", "/classify"),
        route_path=_read_str("CI_ROUTE_PATH", "/route"),
        topics_path=_read_str("CI_TOPICS_PATH", "/topics"),
        workflows_path=_read_str("CI_WORKFLOWS_PATH", "/workflows"),
        workflow_run_path_template=_read_str(
            "CI_WORKFLOW_RUN_PATH_TEMPLATE", "/workflows/{workflow_name}/run"
        ),
        batch_classify_path=_read_str("CI_BATCH_CLASSIFY_PATH", "/batch/classify"),
        run_lookup_path_template=_read_str("CI_RUN_LOOKUP_PATH_TEMPLATE", "/runs/{run_id}"),
    )

    return Settings(
        api_base_url=_read_str("CI_API_BASE_URL", "http://localhost:8000"),
        api_auth_token=_read_optional_str("CI_API_AUTH_TOKEN"),
        api_auth_header_name=_read_str("CI_API_AUTH_HEADER_NAME", "Authorization"),
        api_auth_header_prefix=_read_str("CI_API_AUTH_HEADER_PREFIX", "Bearer"),
        timeout_seconds=_read_int("CI_TIMEOUT_SECONDS", 120),
        verify_ssl=_read_bool("CI_VERIFY_SSL", True),
        payload_style=payload_style,  # type: ignore[arg-type]
        source=_read_str("CI_SOURCE", "streamlit_test_ui"),
        force_dry_run=_read_bool("CI_FORCE_DRY_RUN", True),
        allow_side_effects_default=_read_bool("CI_ALLOW_SIDE_EFFECTS_DEFAULT", False),
        endpoints=endpoints,
    )
