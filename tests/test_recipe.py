"""End-to-end eval: run the current prompt against the 9 example receipts.

This is the regression gate. A candidate prompt promotes to champion only when:
  1. Quality >= the champion's quality, AND
  2. Quality x (RefCost / YourCost) > champion's same number, AND
  3. No column regresses by more than 1 cell vs champion.
"""

from pathlib import Path

import pytest

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"


@pytest.mark.slow
def test_v1_baseline(example_receipts, reference_rows):
    pytest.skip("Implement once src/extract.py is wired for gpt-4.1-nano.")
