"""Unit tests for the scorer — the blank/0.00/money/date rules the contest grades on.

These pin the cell-comparison semantics so a future edit cannot silently break
the blank-vs-$0.00 rule or the money tolerance while everything stays green.
"""

import csv
from pathlib import Path

import openpyxl
import pytest

from src import SCHEMA_COLUMNS
from src.score import _cell_correct, score_rows, score_run

# --- blank vs $0.00 -------------------------------------------------------


def test_blank_reference_accepts_blank_prediction():
    assert _cell_correct("Tax", "", None)
    assert _cell_correct("Tax", None, "")


def test_zero_prediction_fails_blank_reference():
    assert not _cell_correct("Tax", "0.00", None)


def test_blank_prediction_fails_explicit_zero_reference():
    assert not _cell_correct("Tax", "", 0.0)


def test_zero_prediction_matches_explicit_zero_reference():
    assert _cell_correct("Tax", "0.00", 0.0)


# --- money ----------------------------------------------------------------


def test_money_string_matches_xlsx_numeric():
    assert _cell_correct("Subtotal", "234.00", 234)
    assert _cell_correct("Total", "$1,234.50", 1234.5)


def test_money_off_by_a_cent_is_wrong():
    assert not _cell_correct("Tax", "1.46", 1.45)


def test_non_numeric_money_prediction_is_wrong():
    assert not _cell_correct("Tax", "n/a", 1.45)


# --- date and text --------------------------------------------------------


def test_date_is_exact_string_match():
    assert _cell_correct("Date", "08/23/2024", "08/23/2024")
    assert not _cell_correct("Date", "8/23/2024", "08/23/2024")


def test_text_match_is_case_insensitive():
    # Documented assumption; `vendor_exact_case` reports the strict number.
    assert _cell_correct("Vendor Name", "office depot", "Office Depot")


# --- score_rows: missing rows ----------------------------------------------


def _ref_row(filename: str, **cells) -> dict:
    row = {"Filename": filename, **dict.fromkeys(SCHEMA_COLUMNS)}
    row.update(cells)
    return row


def test_missing_prediction_scores_zero_of_seven():
    reference = [_ref_row("receipt_01.jpg", **{"Vendor Name": "Costco", "Total": 25.46})]
    scored = score_rows([None], reference)
    assert scored["overall"] == 0.0
    assert len(scored["errors"]) == len(SCHEMA_COLUMNS)


def test_vendor_exact_case_is_stricter_than_overall():
    reference = [_ref_row("r.jpg", **{"Vendor Name": "Office Depot"})]
    predicted = [{c: "" for c in SCHEMA_COLUMNS} | {"Vendor Name": "office depot"}]
    scored = score_rows(predicted, reference)
    assert scored["per_column"]["Vendor Name"] == 1.0
    assert scored["vendor_exact_case"] == 0.0


# --- score_run: denominator integrity ---------------------------------------


def _write_xlsx(path: Path, rows: list[dict]) -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Filename", *SCHEMA_COLUMNS])
    for row in rows:
        ws.append([row["Filename"], *[row.get(c) for c in SCHEMA_COLUMNS]])
    wb.save(path)


def _write_csv(path: Path, rows: list[dict]) -> None:
    with open(path, "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["Filename", *SCHEMA_COLUMNS])
        writer.writeheader()
        writer.writerows(rows)


@pytest.fixture
def two_receipt_reference(tmp_path: Path) -> Path:
    xlsx = tmp_path / "ref.xlsx"
    _write_xlsx(
        xlsx,
        [
            _ref_row("a.jpg", **{"Vendor Name": "A", "Total": 1.0}),
            _ref_row("b.jpg", **{"Vendor Name": "B", "Total": 2.0}),
        ],
    )
    return xlsx


def _full_row(filename: str, vendor: str, total: str) -> dict:
    return dict.fromkeys(SCHEMA_COLUMNS, "") | {
        "Filename": filename,
        "Vendor Name": vendor,
        "Total": total,
    }


def test_missing_receipt_does_not_shrink_denominator(tmp_path, two_receipt_reference):
    csv_path = tmp_path / "run.csv"
    _write_csv(csv_path, [_full_row("a.jpg", "A", "1.00")])  # b.jpg never extracted
    scored = score_run(csv_path, two_receipt_reference)
    assert scored["overall"] == pytest.approx(7 / 14)
    assert scored["per_receipt"]["b.jpg"] is False


def test_duplicate_filename_is_a_hard_error(tmp_path, two_receipt_reference):
    csv_path = tmp_path / "run.csv"
    _write_csv(csv_path, [_full_row("a.jpg", "A", "1.00"), _full_row("a.jpg", "A", "1.00")])
    with pytest.raises(ValueError, match="duplicate"):
        score_run(csv_path, two_receipt_reference)


def test_unknown_filename_is_a_hard_error(tmp_path, two_receipt_reference):
    csv_path = tmp_path / "run.csv"
    _write_csv(csv_path, [_full_row("zz.jpg", "Z", "9.00")])
    with pytest.raises(ValueError, match="not in reference"):
        score_run(csv_path, two_receipt_reference)
