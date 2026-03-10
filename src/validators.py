from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

import yaml


class ConfigError(ValueError):
    pass


SUPPORTED_UNIQUE_KEY_TYPES = {"rich_text", "title", "email", "url", "phone_number", "number", "checkbox", "select", "date"}


def load_yaml(path: str) -> Dict[str, Any]:
    config_path = Path(path)
    if not config_path.exists():
        raise ConfigError(f"Config file not found: {path}")
    with config_path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def validate_config(config: Dict[str, Any]) -> None:
    required_top = ["sheet_name", "header_row", "columns", "unique_key", "notion_properties"]
    missing = [k for k in required_top if k not in config]
    if missing:
        raise ConfigError(f"Missing required config keys: {missing}")

    if not isinstance(config["columns"], dict) or not config["columns"]:
        raise ConfigError("config.columns must be a non-empty mapping")

    unique_key = config["unique_key"]
    if unique_key not in config["columns"].values():
        raise ConfigError("config.unique_key must exist in mapped column aliases")
    if unique_key not in config["notion_properties"]:
        raise ConfigError("config.unique_key must exist in notion_properties")

    unique_key_type = config["notion_properties"][unique_key].get("type")
    if unique_key_type not in SUPPORTED_UNIQUE_KEY_TYPES:
        raise ConfigError(
            "unique key property type is not supported for Notion query: "
            f"{unique_key_type}. Supported: {sorted(SUPPORTED_UNIQUE_KEY_TYPES)}"
        )

    keywords = config.get("keywords")
    if keywords:
        mode = keywords.get("mode")
        if mode not in {"explicit", "prefix"}:
            raise ConfigError("keywords.mode must be either 'explicit' or 'prefix'")
        if mode == "explicit" and not keywords.get("columns"):
            raise ConfigError("keywords.columns is required when keywords.mode=explicit")
        if mode == "prefix" and not keywords.get("prefix"):
            raise ConfigError("keywords.prefix is required when keywords.mode=prefix")


def validate_headers(headers: List[str], required_columns: List[str]) -> None:
    missing = [col for col in required_columns if col not in headers]
    if missing:
        raise ConfigError(f"Excel is missing required columns: {missing}")
