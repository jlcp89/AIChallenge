"""Load `Example_Reference_Answers.xlsx` into normalized reference rows.

Each row is a dict with `Filename` + the 7 `SCHEMA_COLUMNS`. Money cells arrive
as float/int (or None for blank); text cells as str (or None). Blank (None) is
preserved verbatim — the scorer relies on None ≠ "0.00".
"""

from pathlib import Path

import openpyxl

from . import SCHEMA_COLUMNS


def load_reference(xlsx_path: Path) -> list[dict]:
    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    headers = [str(h).strip() if h is not None else "" for h in rows[0]]
    out = []
    for raw in rows[1:]:
        record = dict(zip(headers, raw, strict=False))
        normalized = {"Filename": record.get("Filename")}
        for col in SCHEMA_COLUMNS:
            normalized[col] = record.get(col)
        out.append(normalized)
    return out
