from __future__ import annotations

from pathlib import Path
from typing import Dict, Generator, List, Tuple


def load_sheet_rows(
    excel_path: str,
    sheet_name: str,
    header_row: int,
) -> Tuple[List[str], Generator[Dict[str, object], None, None]]:
    from openpyxl import load_workbook

    path = Path(excel_path)
    if not path.exists():
        raise FileNotFoundError(f"Excel file not found: {excel_path}")

    wb = load_workbook(filename=excel_path, data_only=True, read_only=True)
    if sheet_name not in wb.sheetnames:
        raise ValueError(f"Sheet '{sheet_name}' not found. Available: {wb.sheetnames}")

    ws = wb[sheet_name]
    header_cells = list(ws.iter_rows(min_row=header_row, max_row=header_row, values_only=True))[0]
    headers = [str(cell).strip() if cell is not None else "" for cell in header_cells]

    def _iter_rows() -> Generator[Dict[str, object], None, None]:
        for idx, row in enumerate(ws.iter_rows(min_row=header_row + 1, values_only=True), start=header_row + 1):
            row_dict = {headers[i]: row[i] if i < len(row) else None for i in range(len(headers)) if headers[i]}
            row_dict["_row_number"] = idx
            yield row_dict

    return headers, _iter_rows()
