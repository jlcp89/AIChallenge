"""Pytest fixtures for the AIChallenge eval harness.

The reference xlsx is loaded once per session and exposed as `reference_rows`.
The 9 receipt image paths are exposed as `example_receipts`.
"""

from pathlib import Path

import pytest

DOCS_ROOT = Path(__file__).resolve().parent.parent / "docs" / "Contestant Package - Lean AI Challenge"
RECEIPTS_DIR = DOCS_ROOT / "Example Receipts (9)"
REFERENCE_XLSX = DOCS_ROOT / "Example_Reference_Answers.xlsx"


@pytest.fixture(scope="session")
def reference_xlsx_path() -> Path:
    assert REFERENCE_XLSX.exists(), f"Missing reference xlsx at {REFERENCE_XLSX}"
    return REFERENCE_XLSX


@pytest.fixture(scope="session")
def reference_rows(reference_xlsx_path: Path) -> list[dict]:
    """Loaded from Example_Reference_Answers.xlsx.

    Returns one dict per receipt with keys matching SCHEMA_COLUMNS.
    The actual column names in the xlsx may differ — inspect first and normalize here.
    """
    import openpyxl  # local import keeps test collection fast when pytest is just listing

    wb = openpyxl.load_workbook(reference_xlsx_path, read_only=True, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    headers = [str(h) if h is not None else "" for h in rows[0]]
    return [dict(zip(headers, row, strict=False)) for row in rows[1:]]


@pytest.fixture(scope="session")
def example_receipts() -> list[Path]:
    paths = sorted(RECEIPTS_DIR.glob("receipt_*.jpg"))
    if not paths:
        paths = sorted(RECEIPTS_DIR.glob("*.jpg"))
    assert paths, f"No receipt images found in {RECEIPTS_DIR}"
    return paths
