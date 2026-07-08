"""Pytest fixtures for the AIChallenge eval harness.

The reference xlsx is loaded once per session and exposed as `reference_rows`.
The 9 receipt image paths are exposed as `example_receipts`.
"""

from pathlib import Path

import pytest

DOCS_ROOT = (
    Path(__file__).resolve().parent.parent / "docs" / "Contestant Package - Lean AI Challenge"
)
RECEIPTS_DIR = DOCS_ROOT / "Example Receipts (9)"
REFERENCE_XLSX = DOCS_ROOT / "Example_Reference_Answers.xlsx"


@pytest.fixture(scope="session")
def reference_xlsx_path() -> Path:
    assert REFERENCE_XLSX.exists(), f"Missing reference xlsx at {REFERENCE_XLSX}"
    return REFERENCE_XLSX


@pytest.fixture(scope="session")
def reference_rows(reference_xlsx_path: Path) -> list[dict]:
    """One dict per receipt (`Filename` + SCHEMA_COLUMNS), via the same loader
    the harness scores with — no second xlsx-parsing path to drift."""
    from src.reference import load_reference

    return load_reference(reference_xlsx_path)


@pytest.fixture(scope="session")
def example_receipts() -> list[Path]:
    paths = sorted(RECEIPTS_DIR.glob("receipt_*.jpg"))
    if not paths:
        paths = sorted(RECEIPTS_DIR.glob("*.jpg"))
    assert paths, f"No receipt images found in {RECEIPTS_DIR}"
    return paths
