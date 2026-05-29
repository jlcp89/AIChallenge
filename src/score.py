"""Diff extracted rows against `Example_Reference_Answers.xlsx`.

Quality is cell-level binary correctness across 9 receipts × 7 fields = 63 cells.
Per-column accuracy is reported alongside the aggregate to catch overfit.

BLANK vs $0.00 is a HARD distinction — a receipt without a tax row gets blank,
not zero. The scorer MUST enforce this; do not normalize one to the other.
"""

from pathlib import Path


def score_run(extracted_csv: Path, reference_xlsx: Path) -> dict:
    raise NotImplementedError(
        "Return: {overall: float, per_column: dict[str, float], per_receipt: dict[str, bool], "
        "errors: list[dict]}. Do NOT collapse blank and '$0.00' to the same value."
    )
