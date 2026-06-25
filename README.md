# Conversational Insights Test Console

A standalone Streamlit frontend for testing the Conversational Insights API from a VM or local dev environment.

The design goal is intentionally simple:

```text
Production frontend  ───────┐
                            │
                            ▼
                     Conversational Insights API
                            │
                            ▼
                       Burr workflows

Streamlit test UI  ─────────┘
```

This app should remain a black-box API client. It should not import Burr workflows, classifier code, or production frontend code.

## What is included

- Single email testing
- Batch `.xlsx`, `.xls`, and `.csv` upload
- Direct workflow playground for routes like `trade_agent`
- Topic/candidate-label comparison page
- Run/trace lookup page
- Flexible endpoint path configuration
- Flexible payload wrapper: `nested`, `flat`, or `envelope`
- Conservative dry-run defaults
- CSV and Excel export for batch results

## Quick start with uv

```bash
cd conversational-insights-test-console
cp .env.example .env
uv sync --group dev
uv run streamlit run app.py
```

Then open the Streamlit URL and point the sidebar to the VM-local API base URL.

## Environment configuration

Set these in `.env`, shell env vars, or `.streamlit/secrets.toml`.

```bash
CI_API_BASE_URL=http://localhost:8000
CI_API_AUTH_TOKEN=
CI_PAYLOAD_STYLE=nested
CI_FORCE_DRY_RUN=true
CI_ALLOW_SIDE_EFFECTS_DEFAULT=false

CI_CLASSIFY_PATH=/classify
CI_ROUTE_PATH=/route
CI_WORKFLOWS_PATH=/workflows
CI_WORKFLOW_RUN_PATH_TEMPLATE=/workflows/{workflow_name}/run
CI_TOPICS_PATH=/topics
CI_RUN_LOOKUP_PATH_TEMPLATE=/runs/{run_id}
```

## Integration points for the VM-side agent

The real API shape is intentionally unknown in this scaffold. Start by editing only these areas:

1. `.env`
   - API base URL
   - auth token/header behavior
   - endpoint paths
   - payload style

2. `ci_test_console/schema_adapter.py`
   - How a subject/body/sender row becomes the actual request JSON
   - Where `dry_run`, `test_mode`, `source`, and `allow_side_effects` should live
   - Any API-specific fields like `advisor_id`, `mailbox_id`, `model_version`, or `topic_set`

3. `ci_test_console/normalization.py`
   - How responses are converted into normalized fields:
     - `intent`
     - `confidence`
     - `route`
     - `workflow_name`
     - `status`
     - `run_id`
     - `request_id`

4. `ci_test_console/api_client.py`
   - Only if the backend needs non-JSON payloads, custom auth, streaming, or unusual HTTP behavior.

## Batch upload schema

Required columns:

```text
subject, body
```

Optional columns:

```text
email_id, sender, expected_intent, notes
```

A sample CSV is included at:

```text
examples/sample_emails.csv
```

## Safety model

By default:

```bash
CI_FORCE_DRY_RUN=true
CI_ALLOW_SIDE_EFFECTS_DEFAULT=false
```

The payload builder sends:

```json
{
  "source": "streamlit_test_ui",
  "test_mode": true,
  "dry_run": true,
  "allow_side_effects": false
}
```

The backend should still enforce dry-run behavior. This frontend is a client-side guardrail, not the final safety boundary.

## Suggested backend contract

These routes are configurable, but the scaffold assumes this general shape:

```text
GET  /health
POST /classify
POST /route
GET  /topics
GET  /workflows
POST /workflows/{workflow_name}/run
GET  /runs/{run_id}
```

Batch mode currently loops row-by-row from the Streamlit app. If the backend exposes a true batch route, wire `client.batch_classify()` into `pages/2_Batch_Excel_Upload.py`.

## Development

```bash
uv run pytest
uv run ruff check .
uv run ruff format .
```

## Notes

This is meant to help you move fast without coupling the test UI to production internals. Keep the Streamlit app stateless and boring; make the API own routing, classification, workflow execution, trace IDs, and dry-run enforcement.
