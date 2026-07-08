"""Diff extracted rows against `Example_Reference_Answers.xlsx`.

Quality is cell-level binary correctness across 9 receipts × 7 fields = 63 cells.
Per-column accuracy is reported alongside the aggregate to catch overfit.

BLANK vs $0.00 is a HARD distinction — a receipt without a tax row gets blank,
not zero. The scorer MUST enforce this; do not normalize one to the other.

The denominator is ALWAYS the full reference set: a receipt missing from a run
scores 0/7. A truncated or crashed run must never look better than a complete one.
"""

import csv
from pathlib import Path

from . import SCHEMA_COLUMNS
from .reference import load_reference

MONEY_COLUMNS = {"Subtotal", "Tax", "Tip", "Total"}
MISSING_ROW = "<missing row>"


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


def _vendor_exact(predicted, reference) -> bool:
    """Case-sensitive Vendor Name match — the worst-case 'as printed' grader."""
    if _is_blank(reference):
        return _is_blank(predicted)
    if _is_blank(predicted):
        return False
    return str(predicted).strip() == str(reference).strip()


def score_rows(predicted: list[dict | None], reference: list[dict]) -> dict:
    """Score aligned rows. A `None` prediction (missing row) scores 0/7."""
    per_column = {c: [0, 0] for c in SCHEMA_COLUMNS}
    per_receipt: dict[str, bool] = {}
    errors: list[dict] = []
    vendor_exact = [0, 0]
    for pred, ref in zip(predicted, reference, strict=True):
        filename = ref.get("Filename", "?")
        receipt_ok = True
        for column in SCHEMA_COLUMNS:
            value = MISSING_ROW if pred is None else pred.get(column)
            ok = pred is not None and _cell_correct(column, value, ref.get(column))
            per_column[column][1] += 1
            per_column[column][0] += int(ok)
            if not ok:
                receipt_ok = False
                errors.append(
                    {"file": filename, "col": column, "pred": value, "ref": ref.get(column)}
                )
        vendor_exact[1] += 1
        vendor_exact[0] += int(
            pred is not None and _vendor_exact(pred.get("Vendor Name"), ref.get("Vendor Name"))
        )
        per_receipt[filename] = receipt_ok
    correct = sum(v[0] for v in per_column.values())
    total = sum(v[1] for v in per_column.values())
    return {
        "overall": correct / total if total else 0.0,
        "per_column": {c: (v[0] / v[1] if v[1] else 0.0) for c, v in per_column.items()},
        "vendor_exact_case": vendor_exact[0] / vendor_exact[1] if vendor_exact[1] else 0.0,
        "per_receipt": per_receipt,
        "errors": errors,
    }


def score_run(extracted_csv: Path, reference_xlsx: Path) -> dict:
    """Score a run CSV against the FULL reference set.

    Duplicate or unknown Filename values are hard errors, not silent skips.
    """
    reference = load_reference(reference_xlsx)
    with open(extracted_csv, newline="") as fh:
        predicted_rows = list(csv.DictReader(fh))
    names = [row.get("Filename", "") for row in predicted_rows]
    duplicates = sorted({n for n in names if names.count(n) > 1})
    if duplicates:
        raise ValueError(f"duplicate Filename rows in {extracted_csv}: {duplicates}")
    unknown = sorted(set(names) - {r["Filename"] for r in reference})
    if unknown:
        raise ValueError(f"Filename(s) not in reference: {unknown}")
    pred_by_file = {row["Filename"]: row for row in predicted_rows}
    predicted = [pred_by_file.get(r["Filename"]) for r in reference]
    return score_rows(predicted, reference)
