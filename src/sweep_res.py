"""Resolution sweep ABOVE the champion's 768px ceiling, image-only, prompt v2.

ADR-004 swept only 512/640/768 and asserted ">768 only adds tokens". That ceiling
was never measured. Several example receipts have native longest-side > 768
(receipt_03 = 1600, receipt_14 = 999), so the 768 champion is downscaling them.
This sweep raises max_side to 1024 and 1280 to test whether the two surviving
vision misreads (receipt_03 Tax, receipt_14 Subtotal) recover with more pixels.

Note: Pillow `thumbnail` never upscales, so receipts whose native longest side is
already <= 768 (receipt_01 = 348, receipt_16 = 602) are unaffected by this sweep.

Run: `uv run python -m src.sweep_res`.
"""

import json
from pathlib import Path

from .bench import OUT_DIR, RECEIPTS_DIR, REFERENCE_XLSX, load_prompt
from .cost import cost_dollars
from .extract import extract_local
from .preprocess import prepare
from .reference import load_reference
from .score import score_rows

PROMPT_V2 = Path(__file__).resolve().parent.parent / "prompts" / "v2.md"
SIDES = (768, 1024, 1280)


def run_side(side: int, receipts, prompt, reference) -> dict:
    predicted, in_tok, out_tok = [], 0, 0
    for path in receipts:
        rows, usage = extract_local(prompt, image_bytes=prepare(path, max_side=side))
        predicted.append(rows[0])
        in_tok += usage["input_tokens"]
        out_tok += usage["output_tokens"]
    scored = score_rows(predicted, reference)
    return {
        "config": f"img@{side}",
        "side": side,
        "overall": scored["overall"],
        "per_column": scored["per_column"],
        "input_tokens": in_tok,
        "output_tokens": out_tok,
        "cost": cost_dollars("local", in_tok, out_tok),
        "errors": scored["errors"],
    }


def _print_summary(results: list[dict]) -> None:
    print(f"\n{'config':<12} {'quality':>8} {'in_tok':>8} {'cost($)':>10} {'composite':>10}")
    print("-" * 52)
    for r in results:
        composite = r["overall"] / r["cost"]
        floor = "" if r["overall"] >= 0.80 else "  <FLOOR>"
        print(
            f"{r['config']:<12} {r['overall']:>7.1%} {r['input_tokens']:>8} "
            f"{r['cost']:>10.6f} {composite:>10.0f}{floor}"
        )
    print("\nremaining errors by config:")
    for r in results:
        errs = ", ".join(f"{e['file'].split('_')[1].split('.')[0]}:{e['col']}" for e in r["errors"])
        print(f"  {r['config']:<12} {errs}")


def main() -> None:
    receipts = sorted(RECEIPTS_DIR.glob("receipt_*.jpg"))
    ref_by_file = {r["Filename"]: r for r in load_reference(REFERENCE_XLSX)}
    reference = [ref_by_file[p.name] for p in receipts]
    prompt = load_prompt(PROMPT_V2)
    results = [run_side(side, receipts, prompt, reference) for side in SIDES]
    _print_summary(results)
    OUT_DIR.mkdir(exist_ok=True)
    (OUT_DIR / "sweep_res.json").write_text(json.dumps(results, indent=2, default=str))
    print(f"\nWrote {OUT_DIR / 'sweep_res.json'}")


if __name__ == "__main__":
    main()
