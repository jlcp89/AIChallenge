"""Regression gates for the recipe.

Fast gate (default): re-scores the stored champion CSV against the reference
xlsx. This pins BOTH the scorer semantics and the champion artifact to the
measured 57/63 with its exact known error set — any drift fails loudly.

Live gate (`-m slow`): re-runs the champion config end-to-end through Ollama
and asserts the 80% contest floor plus no per-column regression vs champion.
"""

import json
import re
from pathlib import Path

import pytest

from src.score import score_run

REPO = Path(__file__).resolve().parent.parent
CHAMPION_DIR = REPO / "outputs" / "champion"

CHAMPION_QUALITY = 59 / 63
CHAMPION_KNOWN_ERRORS = {
    ("receipt_12.jpg", "Vendor Name"),
    ("receipt_12.jpg", "Subtotal"),
    ("receipt_14.jpg", "Subtotal"),
    ("receipt_14.jpg", "Total"),
}


def test_champion_csv_scores_the_measured_quality(reference_xlsx_path):
    scored = score_run(CHAMPION_DIR / "rows.csv", reference_xlsx_path)
    assert scored["overall"] == pytest.approx(CHAMPION_QUALITY)
    assert {(e["file"], e["col"]) for e in scored["errors"]} == CHAMPION_KNOWN_ERRORS


def test_champion_clears_the_contest_floor(reference_xlsx_path):
    scored = score_run(CHAMPION_DIR / "rows.csv", reference_xlsx_path)
    assert scored["overall"] >= 0.80


def _ollama_ready() -> bool:
    try:
        import ollama

        return any("qwen2.5vl:7b" in m.model for m in ollama.list().models)
    except Exception:
        return False


@pytest.mark.slow
def test_live_champion_run_holds_floor_and_columns(reference_xlsx_path):
    if not _ollama_ready():
        pytest.skip("Ollama server or qwen2.5vl:7b not available")
    from src.cascade import run_cascade

    result, _, _ = run_cascade(dry_run=False, variant="a", native_stage1=True)
    champion = json.loads((CHAMPION_DIR / "champion.json").read_text())
    assert result["quality"] >= 0.80
    one_cell = 1 / 9  # ADR-002: no column may regress by more than 1 cell
    for column, accuracy in result["per_column"].items():
        assert accuracy >= champion["per_column"][column] - one_cell - 1e-9, column


def test_recipe_embeds_the_exact_measured_prompts():
    """recipe.md's fenced prompt blocks must be byte-identical to what the
    harness sends (bench.load_prompt) — shipping an unmeasured prompt variant
    is loss mode #1 for this submission."""
    from src.bench import load_prompt

    recipe = (REPO / "recipe.md").read_text()
    blocks = re.findall(r"^````text\n(.*?)\n````$", recipe, flags=re.S | re.M)
    assert len(blocks) == 2, "recipe.md must embed exactly two ````text prompt blocks"
    assert blocks[0] == load_prompt(REPO / "prompts" / "v2.md")
    assert blocks[1] == load_prompt(REPO / "prompts" / "tax_v4.md")
