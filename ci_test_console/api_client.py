from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

import httpx

from ci_test_console.config import Settings


class ConversationalInsightsApiError(RuntimeError):
    """Raised when the API returns an error response or cannot be reached."""


@dataclass(frozen=True)
class ApiResponse:
    status_code: int
    data: Any
    headers: dict[str, str]


class ConversationalInsightsClient:
    """
    Thin black-box client for the Conversational Insights API.

    This class intentionally does not import Burr or internal application code.
    It should remain an API client so the Streamlit console exercises the same
    contracts as the production frontend.
    """

    def __init__(self, settings: Settings):
        self.settings = settings
        self.base_url = settings.api_base_url.rstrip("/")

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "X-CI-Test-Source": self.settings.source,
        }
        token = self.settings.api_auth_token
        if token:
            if self.settings.api_auth_header_prefix:
                value = f"{self.settings.api_auth_header_prefix} {token}"
            else:
                value = token
            headers[self.settings.api_auth_header_name] = value
        return headers

    def _url(self, path: str) -> str:
        if path.startswith("http://") or path.startswith("https://"):
            return path
        if not path.startswith("/"):
            path = f"/{path}"
        return f"{self.base_url}{path}"

    def _request(self, method: str, path: str, *, json_payload: Any | None = None) -> ApiResponse:
        try:
            with httpx.Client(
                timeout=self.settings.timeout_seconds,
                verify=self.settings.verify_ssl,
                follow_redirects=True,
            ) as client:
                response = client.request(
                    method=method,
                    url=self._url(path),
                    json=json_payload,
                    headers=self._headers(),
                )
        except httpx.HTTPError as exc:
            raise ConversationalInsightsApiError(f"API request failed: {exc}") from exc

        try:
            data = response.json()
        except ValueError:
            data = {"raw_text": response.text}

        if response.status_code >= 400:
            raise ConversationalInsightsApiError(
                f"API returned HTTP {response.status_code}: {data}"
            )

        return ApiResponse(
            status_code=response.status_code,
            data=data,
            headers={k: v for k, v in response.headers.items()},
        )

    def health(self) -> ApiResponse:
        return self._request("GET", self.settings.endpoints.health_path)

    def classify(self, payload: dict[str, Any]) -> ApiResponse:
        return self._request("POST", self.settings.endpoints.classify_path, json_payload=payload)

    def route(self, payload: dict[str, Any]) -> ApiResponse:
        return self._request("POST", self.settings.endpoints.route_path, json_payload=payload)

    def run_workflow(self, workflow_name: str, payload: dict[str, Any]) -> ApiResponse:
        encoded_name = quote(workflow_name, safe="")
        path = self.settings.endpoints.workflow_run_path_template.format(
            workflow_name=encoded_name
        )
        return self._request("POST", path, json_payload=payload)

    def batch_classify(self, payload: dict[str, Any]) -> ApiResponse:
        return self._request("POST", self.settings.endpoints.batch_classify_path, json_payload=payload)

    def list_workflows(self) -> ApiResponse:
        return self._request("GET", self.settings.endpoints.workflows_path)

    def list_topics(self) -> ApiResponse:
        return self._request("GET", self.settings.endpoints.topics_path)

    def get_run(self, run_id: str) -> ApiResponse:
        encoded_run_id = quote(run_id, safe="")
        path = self.settings.endpoints.run_lookup_path_template.format(run_id=encoded_run_id)
        return self._request("GET", path)
