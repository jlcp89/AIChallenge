"""Bench the four input modes on the 9 example receipts (local Qwen2.5-VL).

Modes — same model, same prompt, same receipts; only the input representation varies:
  image_full   full-res image (1280px)
  image_cheap  low-res image (768px)
  cheap_ocr    low-res image (768px) + Tesseract OCR text
  ocr_only     Tesseract OCR text, no image

Run: `uv run python -m src.bench`. Decision rule: cheapest mode whose quality holds
with margin over the 80% floor becomes the recipe's input step.
"""

import json
from pathlib import Path

from .cost import cost_dollars
from .extract import extract_local
from .preprocess import ocr_text, prepare
from .reference import load_reference
from .score import score_rows

DOCS = Path(__file__).resolve().parent.parent / "docs" / "Contestant Package - Lean AI Challenge"
RECEIPTS_DIR = DOCS / "Example Receipts (9)"
REFERENCE_XLSX = DOCS / "Example_Reference_Answers.xlsx"
PROMPT_FILE = Path(__file__).resolve().parent.parent / "prompts" / "v1.md"
OUT_DIR = Path(__file__).resolve().parent.parent / "outputs"

MODES = ("image_full", "image_cheap", "cheap_ocr", "ocr_only")
CHEAP_SIDE = 768
FULL_SIDE = 1280


def load_prompt(prompt_file: Path = PROMPT_FILE) -> str:
    text = prompt_file.read_text()
    marker = "## Notes for the iterator"
    body = text.split(marker)[0]
    header = "## System / instruction"
    return body.split(header, 1)[-1].strip() if header in body else body.strip()


def inputs_for_mode(mode: str, path: Path) -> tuple[bytes | None, str | None]:
    if mode == "image_full":
        return prepare(path, max_side=FULL_SIDE), None
    if mode == "image_cheap":
        return prepare(path, max_side=CHEAP_SIDE), None
    if mode == "cheap_ocr":
        return prepare(path, max_side=CHEAP_SIDE), ocr_text(path)
    if mode == "ocr_only":
        return None, ocr_text(path)
    raise ValueError(f"unknown mode {mode!r}")


def run_mode(mode: str, receipts: list[Path], prompt: str, reference: list[dict]) -> dict:
    predicted, in_tok, out_tok = [], 0, 0
    for path in receipts:
        image_bytes, ocr = inputs_for_mode(mode, path)
        rows, usage = extract_local(prompt, image_bytes=image_bytes, ocr_text=ocr)
        predicted.append(rows[0])
        in_tok += usage["input_tokens"]
        out_tok += usage["output_tokens"]
    scored = score_rows(predicted, reference)
    return {
        "mode": mode,
        "overall": scored["overall"],
        "per_column": scored["per_column"],
        "per_receipt": scored["per_receipt"],
        "errors": scored["errors"],
        "input_tokens": in_tok,
        "output_tokens": out_tok,
        "cost": cost_dollars("local", in_tok, out_tok),
        "predicted": predicted,
    }


def _print_summary(results: list[dict]) -> None:
    print(f"\n{'mode':<12} {'quality':>8} {'in_tok':>8} {'out_tok':>8} {'cost($)':>10}")
    print("-" * 50)
    for r in results:
        print(
            f"{r['mode']:<12} {r['overall']:>7.1%} {r['input_tokens']:>8} "
            f"{r['output_tokens']:>8} {r['cost']:>10.6f}"
        )
    print("\nper-column quality:")
    cols = list(results[0]["per_column"].keys())
    print(f"{'mode':<12} " + " ".join(f"{c[:8]:>8}" for c in cols))
    for r in results:
        print(f"{r['mode']:<12} " + " ".join(f"{r['per_column'][c]:>7.0%} " for c in cols))


def main() -> None:
    receipts = sorted(RECEIPTS_DIR.glob("receipt_*.jpg"))
    ref_by_file = {r["Filename"]: r for r in load_reference(REFERENCE_XLSX)}
    reference = [ref_by_file[p.name] for p in receipts]
    prompt = load_prompt()
    results = [run_mode(mode, receipts, prompt, reference) for mode in MODES]
    _print_summary(results)
    OUT_DIR.mkdir(exist_ok=True)
    (OUT_DIR / "bench_input_modes.json").write_text(json.dumps(results, indent=2, default=str))
    print(f"\nWrote {OUT_DIR / 'bench_input_modes.json'}")


if __name__ == "__main__":
    main()
