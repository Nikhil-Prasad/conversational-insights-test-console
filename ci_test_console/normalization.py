from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

Path = tuple[str, ...]


@dataclass(frozen=True)
class NormalizedResult:
    intent: str | None = None
    confidence: float | None = None
    route: str | None = None
    workflow_name: str | None = None
    status: str | None = None
    run_id: str | None = None
    request_id: str | None = None
    error: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "intent": self.intent,
            "confidence": self.confidence,
            "route": self.route,
            "workflow_name": self.workflow_name,
            "status": self.status,
            "run_id": self.run_id,
            "request_id": self.request_id,
            "error": self.error,
        }


INTENT_PATHS: tuple[Path, ...] = (
    ("intent",),
    ("topic",),
    ("classification",),
    ("classification_label",),
    ("label",),
    ("result", "intent"),
    ("result", "topic"),
    ("result", "classification"),
    ("result", "label"),
    ("classification", "intent"),
    ("classification", "topic"),
    ("classification", "label"),
    ("prediction", "intent"),
    ("prediction", "label"),
)

CONFIDENCE_PATHS: tuple[Path, ...] = (
    ("confidence",),
    ("score",),
    ("probability",),
    ("result", "confidence"),
    ("classification", "confidence"),
    ("prediction", "confidence"),
)

ROUTE_PATHS: tuple[Path, ...] = (
    ("route",),
    ("routing_key",),
    ("selected_route",),
    ("workflow",),
    ("result", "route"),
    ("result", "routing_key"),
    ("routing", "route"),
)

WORKFLOW_PATHS: tuple[Path, ...] = (
    ("workflow_name",),
    ("workflow",),
    ("burr_workflow",),
    ("result", "workflow_name"),
    ("routing", "workflow_name"),
)

STATUS_PATHS: tuple[Path, ...] = (
    ("status",),
    ("state",),
    ("workflow_status",),
    ("result", "status"),
    ("run", "status"),
)

RUN_ID_PATHS: tuple[Path, ...] = (
    ("run_id",),
    ("burr_run_id",),
    ("workflow_run_id",),
    ("result", "run_id"),
    ("run", "id"),
)

REQUEST_ID_PATHS: tuple[Path, ...] = (
    ("request_id",),
    ("trace_id",),
    ("correlation_id",),
    ("result", "request_id"),
    ("metadata", "request_id"),
)

ERROR_PATHS: tuple[Path, ...] = (
    ("error",),
    ("message",),
    ("detail",),
    ("result", "error"),
)


def deep_get(data: Any, path: Path) -> Any:
    current = data
    for key in path:
        if isinstance(current, dict) and key in current:
            current = current[key]
        else:
            return None
    return current


def first_value(data: Any, paths: Iterable[Path]) -> Any:
    for path in paths:
        value = deep_get(data, path)
        if value is not None and value != "":
            return value
    return None


def coerce_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def coerce_str(value: Any) -> str | None:
    if value is None or value == "":
        return None
    if isinstance(value, dict):
        # Common pattern: {"label": "tax_forms", "confidence": 0.9}
        for key in ("label", "intent", "topic", "name", "value"):
            if key in value and value[key]:
                return str(value[key])
        return None
    return str(value)


def normalize_response(data: Any) -> NormalizedResult:
    return NormalizedResult(
        intent=coerce_str(first_value(data, INTENT_PATHS)),
        confidence=coerce_float(first_value(data, CONFIDENCE_PATHS)),
        route=coerce_str(first_value(data, ROUTE_PATHS)),
        workflow_name=coerce_str(first_value(data, WORKFLOW_PATHS)),
        status=coerce_str(first_value(data, STATUS_PATHS)),
        run_id=coerce_str(first_value(data, RUN_ID_PATHS)),
        request_id=coerce_str(first_value(data, REQUEST_ID_PATHS)),
        error=coerce_str(first_value(data, ERROR_PATHS)),
    )


def extract_alternatives(data: Any) -> list[dict[str, Any]]:
    """Try to find common shapes for alternative classifications."""
    if not isinstance(data, dict):
        return []
    candidates = None
    for path in (
        ("alternatives",),
        ("candidates",),
        ("topics",),
        ("result", "alternatives"),
        ("classification", "alternatives"),
        ("prediction", "alternatives"),
    ):
        candidates = deep_get(data, path)
        if candidates:
            break

    if not isinstance(candidates, list):
        return []

    rows: list[dict[str, Any]] = []
    for item in candidates:
        if isinstance(item, dict):
            rows.append(
                {
                    "label": coerce_str(
                        item.get("intent")
                        or item.get("topic")
                        or item.get("label")
                        or item.get("name")
                    ),
                    "confidence": coerce_float(
                        item.get("confidence") or item.get("score") or item.get("probability")
                    ),
                    "raw": item,
                }
            )
        else:
            rows.append({"label": str(item), "confidence": None, "raw": item})
    return rows
