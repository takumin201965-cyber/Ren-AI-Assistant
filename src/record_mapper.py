from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List


def extract_keywords(row: Dict[str, Any], keywords_cfg: Dict[str, Any]) -> List[str]:
    mode = keywords_cfg.get("mode")
    values: List[str] = []

    if mode == "explicit":
        for col in keywords_cfg.get("columns", []):
            value = row.get(col)
            if value not in (None, ""):
                values.extend(_split_keyword_value(value, keywords_cfg.get("delimiter", ",")))

    elif mode == "prefix":
        prefix = keywords_cfg.get("prefix", "")
        for key, value in row.items():
            if key.startswith(prefix) and value not in (None, ""):
                values.extend(_split_keyword_value(value, keywords_cfg.get("delimiter", ",")))

    normalized = [v.strip() for v in values if str(v).strip()]
    deduped = []
    seen = set()
    for item in normalized:
        if item not in seen:
            deduped.append(item)
            seen.add(item)
    return deduped


def map_excel_row_to_record(row: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
    mapped: Dict[str, Any] = {
        alias: row.get(excel_col)
        for excel_col, alias in config["columns"].items()
    }

    keywords_cfg = config.get("keywords")
    if keywords_cfg:
        mapped["keywords"] = extract_keywords(row, keywords_cfg)

    return mapped


def build_notion_properties(record: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
    result: Dict[str, Any] = {}
    properties_cfg = config["notion_properties"]

    for source_key, prop_cfg in properties_cfg.items():
        value = record.get(source_key)
        notion_name = prop_cfg["name"]
        p_type = prop_cfg["type"]
        result[notion_name] = _to_notion_value(p_type, value)

    keywords_cfg = config.get("keywords")
    if keywords_cfg:
        prop_name = keywords_cfg.get("target_property_name", "Keywords")
        keywords = record.get("keywords", [])
        result[prop_name] = {
            "multi_select": [{"name": kw} for kw in keywords]
        }

    return result


def _to_notion_value(p_type: str, value: Any) -> Dict[str, Any]:
    if p_type == "title":
        return {"title": [{"text": {"content": "" if value is None else str(value)}}]}
    if p_type == "rich_text":
        return {"rich_text": [{"text": {"content": "" if value is None else str(value)}}]}
    if p_type == "select":
        return {"select": None if value in (None, "") else {"name": str(value)}}
    if p_type == "date":
        iso = _to_iso_date(value)
        return {"date": None if iso is None else {"start": iso}}
    if p_type == "number":
        return {"number": None if value in (None, "") else float(value)}
    if p_type == "checkbox":
        return {"checkbox": bool(value)}
    raise ValueError(f"Unsupported Notion property type: {p_type}")


def _to_iso_date(value: Any) -> str | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def _split_keyword_value(value: Any, delimiter: str) -> List[str]:
    if isinstance(value, str):
        return [v.strip() for v in value.split(delimiter)]
    return [str(value)]
