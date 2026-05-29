"""Resolution sweep on the two surviving input modes, using prompt v2.

Survivors from the v1 bench: image-only and image+OCR (ocr_only fell below the
floor; full-res was dominated). Here we sweep the image's max side across
512/640/768 for each, under prompt v2, to find the cheapest (side, mode) whose
quality holds with margin over the 80% floor.

Run: `uv run python -m src.sweep`. OCR text is computed once per receipt at native
resolution and reused across sides (OCR is independent of the downscaled image).
"""

import json
from pathlib import Path

from .bench import OUT_DIR, RECEIPTS_DIR, REFERENCE_XLSX, load_prompt
from .cost import cost_dollars
from .extract import extract_local
from .preprocess import ocr_text, prepare
from .reference import load_reference
from .score import score_rows

PROMPT_V2 = Path(__file__).resolve().parent.parent / "prompts" / "v2.md"
SIDES = (512, 640, 768)


def run_config(side: int, use_ocr: bool, receipts, prompt, reference, ocr_cache) -> dict:
    predicted, in_tok, out_tok = [], 0, 0
    for path in receipts:
        ocr = ocr_cache[path] if use_ocr else None
        rows, usage = extract_local(prompt, image_bytes=prepare(path, max_side=side), ocr_text=ocr)
        predicted.append(rows[0])
        in_tok += usage["input_tokens"]
        out_tok += usage["output_tokens"]
    scored = score_rows(predicted, reference)
    return {
        "config": f"{'img+ocr' if use_ocr else 'img'}@{side}",
        "side": side,
        "use_ocr": use_ocr,
        "overall": scored["overall"],
        "per_column": scored["per_column"],
        "input_tokens": in_tok,
        "output_tokens": out_tok,
        "cost": cost_dollars("local", in_tok, out_tok),
        "errors": scored["errors"],
    }


def _print_summary(results: list[dict]) -> None:
    print(f"\n{'config':<14} {'quality':>8} {'in_tok':>8} {'cost($)':>10} {'composite':>10}")
    print("-" * 54)
    for r in sorted(results, key=lambda x: -x["overall"] / x["cost"]):
        composite = r["overall"] / r["cost"]
        floor = "" if r["overall"] >= 0.80 else "  <FLOOR>"
        print(
            f"{r['config']:<14} {r['overall']:>7.1%} {r['input_tokens']:>8} "
            f"{r['cost']:>10.6f} {composite:>10.0f}{floor}"
        )


def main() -> None:
    receipts = sorted(RECEIPTS_DIR.glob("receipt_*.jpg"))
    ref_by_file = {r["Filename"]: r for r in load_reference(REFERENCE_XLSX)}
    reference = [ref_by_file[p.name] for p in receipts]
    prompt = load_prompt(PROMPT_V2)
    ocr_cache = {p: ocr_text(p) for p in receipts}
    results = [
        run_config(side, use_ocr, receipts, prompt, reference, ocr_cache)
        for side in SIDES
        for use_ocr in (False, True)
    ]
    _print_summary(results)
    OUT_DIR.mkdir(exist_ok=True)
    (OUT_DIR / "sweep_v2.json").write_text(json.dumps(results, indent=2, default=str))
    print(f"\nWrote {OUT_DIR / 'sweep_v2.json'}")


if __name__ == "__main__":
    main()
