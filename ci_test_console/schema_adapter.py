from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from ci_test_console.config import Settings


@dataclass(frozen=True)
class EmailInput:
    subject: str
    body: str
    sender: str | None = None
    email_id: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def as_email_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "subject": self.subject,
            "body": self.body,
        }
        if self.sender:
            payload["sender"] = self.sender
        if self.email_id:
            payload["email_id"] = self.email_id
        if self.metadata:
            payload["metadata"] = self.metadata
        return payload


def parse_json_object(raw: str, field_name: str = "JSON") -> dict[str, Any]:
    """Parse optional JSON object text from the UI."""
    if not raw.strip():
        return {}

    parsed = json.loads(raw)
    if not isinstance(parsed, dict):
        raise ValueError(f"{field_name} must be a JSON object, not {type(parsed).__name__}.")
    return parsed


def build_control_block(
    *,
    settings: Settings,
    dry_run: bool,
    allow_side_effects: bool,
    workflow_name: str | None = None,
    candidate_topics: list[str] | None = None,
) -> dict[str, Any]:
    effective_dry_run = True if settings.force_dry_run else dry_run
    effective_allow_side_effects = False if settings.force_dry_run else allow_side_effects

    control: dict[str, Any] = {
        "source": settings.source,
        "test_mode": True,
        "dry_run": effective_dry_run,
        "allow_side_effects": effective_allow_side_effects,
    }
    if workflow_name:
        control["workflow_name"] = workflow_name
    if candidate_topics:
        control["candidate_topics"] = candidate_topics
    return control


def build_payload(
    *,
    email: EmailInput,
    settings: Settings,
    dry_run: bool = True,
    allow_side_effects: bool = False,
    workflow_name: str | None = None,
    candidate_topics: list[str] | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Build a request payload for the unknown production API shape.

    The VM integration agent should usually only need to change this file and/or
    .env endpoint paths if the production API differs.
    """
    email_dict = email.as_email_dict()
    control = build_control_block(
        settings=settings,
        dry_run=dry_run,
        allow_side_effects=allow_side_effects,
        workflow_name=workflow_name,
        candidate_topics=candidate_topics,
    )
    extra = extra or {}

    if settings.payload_style == "flat":
        payload = {**email_dict, **control, **extra}
    elif settings.payload_style == "envelope":
        payload = {
            "input": {"email": email_dict},
            "config": control,
            **extra,
        }
    else:
        payload = {
            "email": email_dict,
            **control,
            **extra,
        }

    return payload


def parse_candidate_topics(raw: str) -> list[str]:
    """Parse newline/comma separated topic labels."""
    if not raw.strip():
        return []
    normalized = raw.replace(",", "\n")
    return [item.strip() for item in normalized.splitlines() if item.strip()]
