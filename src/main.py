from __future__ import annotations

import argparse
import os
from typing import Dict


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Sync Excel rows into Notion database")
    parser.add_argument("--excel-path", required=True, help="Path to source Excel file")
    parser.add_argument("--config-path", default=os.getenv("MAPPING_CONFIG_PATH", "config/mapping.example.yaml"))
    parser.add_argument("--sheet-name", default=None, help="Override sheet name from config")
    parser.add_argument("--dry-run", action="store_true", help="Parse and diff only; no Notion API writes")
    parser.add_argument("--limit", type=int, default=None, help="Process first N rows only")
    parser.add_argument("--log-level", default="INFO")
    return parser.parse_args()


def _load_dotenv_if_available() -> None:
    try:
        from dotenv import load_dotenv  # type: ignore
    except Exception:
        return
    load_dotenv()


def main() -> int:
    args = parse_args()

    from .diff_logic import should_update
    from .excel_loader import load_sheet_rows
    from .logger_util import build_logger
    from .record_mapper import build_notion_properties, map_excel_row_to_record
    from .validators import ConfigError, load_yaml, validate_config, validate_headers

    _load_dotenv_if_available()
    logger = build_logger(args.log_level)

    try:
        config = load_yaml(args.config_path)
        validate_config(config)
    except ConfigError as e:
        logger.error(str(e))
        return 2

    if args.sheet_name:
        config["sheet_name"] = args.sheet_name

    try:
        headers, rows = load_sheet_rows(
            excel_path=args.excel_path,
            sheet_name=config["sheet_name"],
            header_row=config["header_row"],
        )
    except Exception as e:
        logger.error(f"Failed to load Excel: {e}")
        return 2

    try:
        validate_headers(headers, config.get("required_columns", []))
    except ConfigError as e:
        logger.error(str(e))
        return 2

    notion = None
    unique_key_alias = config["unique_key"]
    unique_key_prop_cfg = config["notion_properties"][unique_key_alias]
    unique_key_prop_name = unique_key_prop_cfg["name"]
    unique_key_prop_type = unique_key_prop_cfg["type"]

    if not args.dry_run:
        token = os.getenv("NOTION_TOKEN")
        database_id = os.getenv("NOTION_DATABASE_ID")
        if not token or not database_id:
            logger.error("NOTION_TOKEN and NOTION_DATABASE_ID are required for non-dry-run")
            return 2
        from .notion_client import NotionClient

        notion_cfg = config.get("notion", {})
        notion = NotionClient(
            token=token,
            database_id=database_id,
            timeout=notion_cfg.get("request_timeout_sec", 20),
            max_retries=notion_cfg.get("max_retries", 3),
        )

    stats: Dict[str, int] = {"create": 0, "update": 0, "skip": 0, "error": 0}

    for i, row in enumerate(rows, start=1):
        if args.limit and i > args.limit:
            break

        record = map_excel_row_to_record(row, config)
        record_key = record.get(unique_key_alias)
        properties = build_notion_properties(record, config)
        extra = {"record_key": record_key, "row_number": row.get("_row_number")}

        if args.dry_run:
            logger.info(
                "dry-run mapped record",
                extra={"extra_payload": {**extra, "action": "preview", "properties": properties}},
            )
            continue

        try:
            if record_key in (None, ""):
                raise ValueError(f"unique_key '{unique_key_alias}' is empty")

            existing_page = notion.query_by_unique_key(
                property_name=unique_key_prop_name,
                property_type=unique_key_prop_type,
                value=record_key,
            ) if notion else None

            if not existing_page:
                notion.create_page(properties)
                stats["create"] += 1
                logger.info("created page", extra={"extra_payload": {**extra, "action": "create"}})
                continue

            existing_props = existing_page.get("properties", {})
            if should_update(existing_props, properties):
                notion.update_page(existing_page["id"], properties)
                stats["update"] += 1
                logger.info("updated page", extra={"extra_payload": {**extra, "action": "update"}})
            else:
                stats["skip"] += 1
                logger.info("skipped page", extra={"extra_payload": {**extra, "action": "skip"}})

        except Exception as e:
            stats["error"] += 1
            logger.error(
                f"record sync failed: {e}",
                extra={"extra_payload": {**extra, "action": "error"}},
            )

    logger.info("sync finished", extra={"extra_payload": {"action": "summary", **stats}})
    return 0 if stats["error"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
