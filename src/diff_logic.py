from __future__ import annotations

from typing import Any, Dict, List


SCALAR_TYPES = {"number", "checkbox"}
TEXT_TYPES = {"title", "rich_text"}


def should_update(existing_props: Dict[str, Any], new_props: Dict[str, Any]) -> bool:
    for key, new_value in new_props.items():
        existing_value = existing_props.get(key)
        if _canonicalize_existing(existing_value) != _canonicalize_new(new_value):
            return True
    return False


def _canonicalize_new(prop_payload: Dict[str, Any]) -> Any:
    if not isinstance(prop_payload, dict) or not prop_payload:
        return prop_payload

    p_type = next(iter(prop_payload.keys()))
    value = prop_payload[p_type]

    if p_type in TEXT_TYPES:
        return _collect_text_fragments(value)
    if p_type in SCALAR_TYPES:
        return value
    if p_type == "select":
        return None if value is None else value.get("name")
    if p_type == "date":
        return None if value is None else value.get("start")
    if p_type == "multi_select":
        return sorted(item.get("name") for item in value if isinstance(item, dict))
    return value


def _canonicalize_existing(prop_payload: Dict[str, Any]) -> Any:
    if not isinstance(prop_payload, dict) or "type" not in prop_payload:
        return prop_payload

    p_type = prop_payload.get("type")
    value = prop_payload.get(p_type)

    if p_type in TEXT_TYPES:
        return _collect_text_fragments(value)
    if p_type in SCALAR_TYPES:
        return value
    if p_type == "select":
        return None if value is None else value.get("name")
    if p_type == "date":
        return None if value is None else value.get("start")
    if p_type == "multi_select":
        return sorted(item.get("name") for item in value if isinstance(item, dict))
    return value


def _collect_text_fragments(items: List[Dict[str, Any]] | None) -> str:
    if not items:
        return ""
    return "".join(
        part.get("plain_text") or part.get("text", {}).get("content", "")
        for part in items
        if isinstance(part, dict)
    )
