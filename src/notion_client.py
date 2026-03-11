from __future__ import annotations

import time
from typing import Any, Dict, Optional

import requests

NOTION_VERSION = "2022-06-28"
BASE_URL = "https://api.notion.com/v1"


class NotionClient:
    def __init__(self, token: str, database_id: str, timeout: int = 20, max_retries: int = 3):
        self.database_id = database_id
        self.timeout = timeout
        self.max_retries = max_retries
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {token}",
                "Notion-Version": NOTION_VERSION,
                "Content-Type": "application/json",
            }
        )

    def query_by_unique_key(self, property_name: str, property_type: str, value: Any) -> Optional[Dict[str, Any]]:
        payload = {
            "filter": {
                "property": property_name,
                **self._build_query_filter(property_type, value),
            },
            "page_size": 1,
        }
        res = self._request("POST", f"/databases/{self.database_id}/query", json=payload)
        results = res.get("results", [])
        return results[0] if results else None

    def create_page(self, properties: Dict[str, Any]) -> Dict[str, Any]:
        payload = {"parent": {"database_id": self.database_id}, "properties": properties}
        return self._request("POST", "/pages", json=payload)

    def update_page(self, page_id: str, properties: Dict[str, Any]) -> Dict[str, Any]:
        return self._request("PATCH", f"/pages/{page_id}", json={"properties": properties})

    def _request(self, method: str, endpoint: str, json: Dict[str, Any]) -> Dict[str, Any]:
        last_error: Optional[Exception] = None
        for attempt in range(1, self.max_retries + 1):
            try:
                response = self.session.request(
                    method,
                    BASE_URL + endpoint,
                    json=json,
                    timeout=self.timeout,
                )
                if response.status_code == 429:
                    retry_after = int(response.headers.get("Retry-After", "1"))
                    time.sleep(retry_after)
                    continue
                response.raise_for_status()
                return response.json()
            except requests.RequestException as e:
                last_error = e
                if attempt == self.max_retries:
                    break
                time.sleep(attempt)
        raise RuntimeError(f"Notion API request failed after retries: {last_error}")

    @staticmethod
    def _build_query_filter(property_type: str, value: Any) -> Dict[str, Any]:
        normalized = str(value)
        if property_type in {"rich_text", "title", "email", "url", "phone_number"}:
            return {property_type: {"equals": normalized}}
        if property_type == "number":
            return {"number": {"equals": float(value)}}
        if property_type == "checkbox":
            return {"checkbox": {"equals": bool(value)}}
        if property_type == "select":
            return {"select": {"equals": normalized}}
        if property_type == "date":
            return {"date": {"equals": normalized}}
        raise ValueError(f"Unsupported unique-key property type for query: {property_type}")
