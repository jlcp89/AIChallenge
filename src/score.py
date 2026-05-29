"""Diff extracted rows against `Example_Reference_Answers.xlsx`.

Quality is cell-level binary correctness across 9 receipts × 7 fields = 63 cells.
Per-column accuracy is reported alongside the aggregate to catch overfit.

BLANK vs $0.00 is a HARD distinction — a receipt without a tax row gets blank,
not zero. The scorer MUST enforce this; do not normalize one to the other.
"""

import csv
from pathlib import Path

from . import SCHEMA_COLUMNS
from .reference import load_reference

MONEY_COLUMNS = {"Subtotal", "Tax", "Tip", "Total"}


def _is_blank(value) -> bool:
    return value is None or str(value).strip() == ""


def _to_float(value) -> float | None:
    try:
        return float(str(value).replace("$", "").replace(",", "").strip())
    except (ValueError, TypeError):
        return None


def _cell_correct(column: str, predicted, reference) -> bool:
    if _is_blank(reference):
        return _is_blank(predicted)  # blank ≠ 0.00 — both sides must be blank
    if _is_blank(predicted):
        return False
    if column in MONEY_COLUMNS:
        pred, ref = _to_float(predicted), _to_float(reference)
        return pred is not None and ref is not None and abs(pred - ref) < 0.005
    return str(predicted).strip().lower() == str(reference).strip().lower()


def score_rows(predicted: list[dict], reference: list[dict]) -> dict:
    per_column = {c: [0, 0] for c in SCHEMA_COLUMNS}
    per_receipt: dict[str, bool] = {}
    errors: list[dict] = []
    for pred, ref in zip(predicted, reference, strict=True):
        filename = ref.get("Filename", "?")
        receipt_ok = True
        for column in SCHEMA_COLUMNS:
            ok = _cell_correct(column, pred.get(column), ref.get(column))
            per_column[column][1] += 1
            per_column[column][0] += int(ok)
            if not ok:
                receipt_ok = False
                errors.append(
                    {
                        "file": filename,
                        "col": column,
                        "pred": pred.get(column),
                        "ref": ref.get(column),
                    }
                )
        per_receipt[filename] = receipt_ok
    correct = sum(v[0] for v in per_column.values())
    total = sum(v[1] for v in per_column.values())
    return {
        "overall": correct / total if total else 0.0,
        "per_column": {c: (v[0] / v[1] if v[1] else 0.0) for c, v in per_column.items()},
        "per_receipt": per_receipt,
        "errors": errors,
    }


def score_run(extracted_csv: Path, reference_xlsx: Path) -> dict:
    reference = load_reference(reference_xlsx)
    ref_by_file = {r["Filename"]: r for r in reference}
    with open(extracted_csv, newline="") as fh:
        predicted_rows = list(csv.DictReader(fh))
    reference_ordered = [ref_by_file[row["Filename"]] for row in predicted_rows]
    return score_rows(predicted_rows, reference_ordered)
