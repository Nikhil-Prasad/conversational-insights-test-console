from __future__ import annotations

from ci_test_console.normalization import extract_alternatives, normalize_response


def test_normalize_top_level_intent() -> None:
    result = normalize_response({"intent": "tax_forms", "confidence": 0.91})
    assert result.intent == "tax_forms"
    assert result.confidence == 0.91


def test_normalize_nested_prediction() -> None:
    result = normalize_response(
        {
            "prediction": {"label": "schedule_meeting", "confidence": "0.77"},
            "run": {"id": "run-123", "status": "completed"},
        }
    )
    assert result.intent == "schedule_meeting"
    assert result.confidence == 0.77
    assert result.run_id == "run-123"
    assert result.status == "completed"


def test_extract_alternatives() -> None:
    rows = extract_alternatives(
        {
            "alternatives": [
                {"label": "tax_forms", "score": 0.9},
                {"label": "schedule_meeting", "score": 0.1},
            ]
        }
    )
    assert rows[0]["label"] == "tax_forms"
    assert rows[0]["confidence"] == 0.9
