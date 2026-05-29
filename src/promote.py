"""Promotion ceremony — snapshot the current champion into `outputs/champion/`.

Re-runs the champion config (prompt v2, local qwen2.5vl:7b, 768px image, no OCR)
on the 9 examples and writes the prediction table + scored metadata + the prompt.
`outputs/champion/` is deny-guarded; run this yourself: `uv run python -m src.promote`.
"""

import csv
import json
import shutil
from pathlib import Path

from . import SCHEMA_COLUMNS
from .bench import RECEIPTS_DIR, REFERENCE_XLSX, load_prompt
from .cost import cost_dollars
from .extract import extract_local
from .preprocess import prepare
from .reference import load_reference
from .score import score_rows

CHAMPION_DIR = Path(__file__).resolve().parent.parent / "outputs" / "champion"
PROMPT_FILE = Path(__file__).resolve().parent.parent / "prompts" / "v2.md"
RESOLUTION = 768


def _run() -> tuple[list[Path], list[dict], dict, float]:
    receipts = sorted(RECEIPTS_DIR.glob("receipt_*.jpg"))
    ref_by_file = {r["Filename"]: r for r in load_reference(REFERENCE_XLSX)}
    reference = [ref_by_file[p.name] for p in receipts]
    prompt = load_prompt(PROMPT_FILE)
    predicted, in_tok, out_tok = [], 0, 0
    for path in receipts:
        rows, usage = extract_local(prompt, image_bytes=prepare(path, max_side=RESOLUTION))
        predicted.append(rows[0])
        in_tok += usage["input_tokens"]
        out_tok += usage["output_tokens"]
    scored = score_rows(predicted, reference)
    scored["_tokens"] = {"input": in_tok, "output": out_tok}
    return receipts, predicted, scored, cost_dollars("local", in_tok, out_tok)


def _write_rows(receipts: list[Path], predicted: list[dict]) -> None:
    with open(CHAMPION_DIR / "rows.csv", "w", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["Filename", *SCHEMA_COLUMNS])
        for path, row in zip(receipts, predicted, strict=True):
            writer.writerow([path.name, *[row[c] for c in SCHEMA_COLUMNS]])


def main() -> None:
    CHAMPION_DIR.mkdir(parents=True, exist_ok=True)
    receipts, predicted, scored, cost = _run()
    _write_rows(receipts, predicted)
    meta = {
        "prompt": "v2",
        "model": "qwen2.5vl:7b",
        "pathway": "local",
        "resolution_px": RESOLUTION,
        "jpeg_quality": 85,
        "ocr": False,
        "input_tokens": scored["_tokens"]["input"],
        "output_tokens": scored["_tokens"]["output"],
        "cost_usd_9examples": cost,
        "quality": scored["overall"],
        "composite_vs_ref": scored["overall"] / cost,
        "per_column": scored["per_column"],
        "per_receipt": scored["per_receipt"],
        "errors": scored["errors"],
    }
    (CHAMPION_DIR / "champion.json").write_text(json.dumps(meta, indent=2, default=str))
    shutil.copy(PROMPT_FILE, CHAMPION_DIR / "prompt.md")
    print(f"CHAMPION promoted: quality={scored['overall']:.1%} cost(9ex)=${cost:.6f}")
    print(f"wrote {CHAMPION_DIR}/rows.csv, champion.json, prompt.md")


if __name__ == "__main__":
    main()
