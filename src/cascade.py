"""Tax-only second-opinion cascade — prose-safe rebuild, measured vs the champion.

Stage 1: champion extraction — prompt v2 + qwen2.5vl:7b @ 768px, all 7 fields.
Stage 2: flag receipts whose Tax needs a second opinion, using the receipt's
         printed totals-section lines. In the submitted recipe a PERSON applies
         these rules while glancing at the receipt; the harness simulates that
         person with hand-checked transcripts (tests/fixtures/transcripts/*.txt),
         NOT Tesseract — OCR is blind on exactly the folio case (receipt_14).
Stage 3: re-decide Tax ONLY on flagged receipts. Two prose-safe variants:
           --variant a  (default) transcribed lines + micro prompt (prompts/tax_v4.md)
           --variant b  1024px image re-send + prompts/tax_v3.md
         The adjudicator is the same local Qwen. The GPT-4.1 Nano branch was
         ABANDONED 2026-07-08 (never actually run; projects worse at 2× token
         pricing) and removed — see CONTEXT.md "Submission strategy".

Run: `uv run python -m src.cascade [--dry-run] [--variant a|b]`
Gate (ADR-002, REAL composite scale): quality × ($0.000238 ÷ cost-per-receipt)
must beat the champion's, or the loss is explicitly accepted as floor insurance.
"""

import argparse
import csv
import json
import re
from datetime import datetime
from pathlib import Path

import ollama

from . import SCHEMA_COLUMNS
from .bench import OUT_DIR, RECEIPTS_DIR, REFERENCE_XLSX, load_prompt
from .cost import cost_dollars
from .extract import LOCAL_MODEL, extract_local, model_digest
from .preprocess import prepare
from .reference import load_reference
from .score import score_rows

REPO = Path(__file__).resolve().parent.parent
PROMPTS_DIR = REPO / "prompts"
TRANSCRIPTS_DIR = REPO / "tests" / "fixtures" / "transcripts"
CHAMPION_JSON = REPO / "outputs" / "champion" / "champion.json"
CHEAP_SIDE = 768
ADJ_IMAGE_SIDE = 1024  # folio tax lines need more legibility than stage-1's 768px
REF_COST_PER_RECEIPT = 0.000238  # published in Problem_Statement.docx, "How You're Scored"
VARIANT_PROMPT = {"a": "tax_v4.md", "b": "tax_v3.md"}

TAX_RE = re.compile(r"\btax(es)?\b", re.I)
# "Service Fee" is caught by fees?; bare "service" must NOT flag ("Customer Service").
FEE_RE = re.compile(
    r"\b(fees?|surcharges?|service\s+(charge|chg)s?|donation|assessment|levy)\b", re.I
)


def real_composite(quality: float, cost_usd: float, n_receipts: int) -> float:
    return quality * REF_COST_PER_RECEIPT / (cost_usd / n_receipts)


def transcript_lines(filename: str) -> list[str]:
    """What a careful person following the recipe's transcription instruction copies."""
    path = TRANSCRIPTS_DIR / f"{Path(filename).stem}.txt"
    if not path.exists():
        raise FileNotFoundError(
            f"missing human-transcript fixture {path} — flags/adjudication simulate "
            "the recipe's manual step and must not silently fall back to OCR"
        )
    return [ln.rstrip() for ln in path.read_text().splitlines() if ln.strip()]


def flag_reason(row: dict, lines: list[str]) -> tuple[str | None, str]:
    """Why this receipt's Tax needs a second opinion, and the evidence mode.

    Rules a person can apply while glancing at the receipt's totals block.
    Stage-1 nonblank + no printed tax line is NOT a flag — overriding it would
    regress correct cells (receipt_21's tax label is thumb-covered but stage-1
    still reads 1.66 correctly from the image).
    """
    tax_lines = [ln for ln in lines if TAX_RE.search(ln)]
    if len(tax_lines) >= 2:
        return "two or more printed tax lines", "text"
    if row["Tax"].strip() and any(FEE_RE.search(ln) for ln in lines):
        # Fee wording only matters if stage 1 may have absorbed a fee INTO Tax
        # (nonblank). Adjudicating an already-blank Tax on a no-tax-line receipt
        # can only confirm or break it — measured 2026-07-08: broke receipt_16.
        return "fee/surcharge wording and a nonblank extracted Tax", "text"
    if not row["Tax"].strip() and tax_lines:
        return "extracted Tax blank but a tax line is printed", "text"
    if row["Category"] == "Lodging" and not tax_lines:
        return "lodging with no readable tax line", "image"  # folio backstop
    return None, "text"


def stage1_and_flag(
    receipts: list[Path], prompt_v2: str, native: bool = False
) -> tuple[list[dict], list[dict], dict]:
    rows, flags, in_tok, out_tok = [], [], 0, 0
    for path in receipts:
        image = path.read_bytes() if native else prepare(path, max_side=CHEAP_SIDE)
        row_list, usage = extract_local(prompt_v2, image_bytes=image)
        row = row_list[0]
        in_tok += usage["input_tokens"]
        out_tok += usage["output_tokens"]
        lines = transcript_lines(path.name)
        reason, mode = flag_reason(row, lines)
        flags.append(
            {
                "file": path.name,
                "stage1_tax": row["Tax"],
                "lines": lines,
                "reason": reason,
                "mode": mode,
            }
        )
        rows.append(row)
    return rows, flags, {"input_tokens": in_tok, "output_tokens": out_tok}


def _evidence_text(tax_prompt: str, lines: list[str]) -> str:
    text = tax_prompt + "\n\nReceipt lines (copied exactly as printed):\n"
    return text + ("\n".join(lines) if lines else "(none provided — use the attached image)")


def _parse_tax(raw: str) -> str | None:
    """None = no usable answer; the caller MUST keep the stage-1 value."""
    try:
        obj = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if not isinstance(obj, dict) or "Tax" not in obj:
        return None  # a reply missing the key must not blank a correct stage-1 cell
    value = obj["Tax"]
    return "" if value is None else str(value)


def adjudicate_tax_local(
    tax_prompt: str, lines: list[str], image_bytes: bytes | None = None
) -> tuple[str | None, dict]:
    message: dict = {"role": "user", "content": _evidence_text(tax_prompt, lines)}
    if image_bytes is not None:
        message["images"] = [image_bytes]
    resp = ollama.chat(
        model=LOCAL_MODEL, messages=[message], format="json", options={"temperature": 0}
    )
    usage = {
        "input_tokens": resp.get("prompt_eval_count", 0),
        "output_tokens": resp.get("eval_count", 0),
    }
    return _parse_tax(resp["message"]["content"]), usage


def stage3_adjudicate(rows: list[dict], flags: list[dict], tax_prompt: str, variant: str) -> dict:
    in_tok = out_tok = 0
    for row, flag in zip(rows, flags, strict=True):
        if not flag["reason"]:
            continue
        use_image = variant == "b" or flag["mode"] == "image"
        image = None
        if use_image:
            src_path = RECEIPTS_DIR / flag["file"]
            # variant a matches the recipe's no-preprocessing rule (original bytes);
            # variant b keeps the 1024px form its runs were measured with.
            image = src_path.read_bytes() if variant == "a" else prepare(src_path, ADJ_IMAGE_SIDE)
        lines = [] if use_image else flag["lines"]
        second_tax, usage = adjudicate_tax_local(tax_prompt, lines, image)
        in_tok += usage["input_tokens"]
        out_tok += usage["output_tokens"]
        flag["adjudicated_tax"] = second_tax
        flag["overrode"] = second_tax is not None and second_tax != row["Tax"]
        if flag["overrode"]:
            row["Tax"] = second_tax
    return {"input_tokens": in_tok, "output_tokens": out_tok}


def write_run(run_dir: Path, receipts: list[Path], rows: list[dict], result: dict) -> None:
    run_dir.mkdir(parents=True)
    with open(run_dir / "rows.csv", "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["Filename", *SCHEMA_COLUMNS])
        writer.writeheader()
        for path, row in zip(receipts, rows, strict=True):
            writer.writerow({"Filename": path.name, **row})
    (run_dir / "result.json").write_text(json.dumps(result, indent=2, default=str))


def _print_summary(result: dict, champ: dict) -> None:
    print(f"\nquality:    {result['quality']:.2%} (champion {champ['quality']:.2%})")
    print(
        f"Tax column: {result['per_column']['Tax']:.0%} (champion {champ['per_column']['Tax']:.0%})"
    )
    print(f"cost:       ${result['cost_usd']:.6f} (champion ${champ['cost_usd_9examples']:.6f})")
    print(
        f"composite:  {result['composite_real']:.3f} vs champion {result['champion_composite_real']:.3f}"
    )
    for err in result["errors"]:
        print(f"  MISS {err['file']} {err['col']}: pred={err['pred']!r} ref={err['ref']!r}")


def run_cascade(
    dry_run: bool, variant: str, native_stage1: bool = False
) -> tuple[dict, list[dict], list[Path]]:
    receipts = sorted(RECEIPTS_DIR.glob("receipt_*.jpg"))
    ref_by_file = {r["Filename"]: r for r in load_reference(REFERENCE_XLSX)}
    reference = [ref_by_file[p.name] for p in receipts]
    champ = json.loads(CHAMPION_JSON.read_text())
    rows, flags, local_usage = stage1_and_flag(
        receipts, load_prompt(PROMPTS_DIR / "v2.md"), native=native_stage1
    )
    flagged = [f for f in flags if f["reason"]]
    print(f"flagged {len(flagged)}/{len(receipts)} receipts:")
    for f in flagged:
        print(f"  {f['file']}: {f['reason']} (stage-1 Tax={f['stage1_tax']!r})")
    adj_usage = {"input_tokens": 0, "output_tokens": 0}
    prompt_name = VARIANT_PROMPT[variant]
    if dry_run:
        n_image = sum(1 for f in flagged if variant == "b" or f["mode"] == "image")
        n_text = len(flagged) - n_image
        est_in, est_out = n_text * 240 + n_image * 1400, len(flagged) * 45
        est_cost = cost_dollars("local", est_in, est_out)
        print(f"\ndry run — projected adjudication ~{est_in}+{est_out} tok ≈ ${est_cost:.6f}")
    else:
        adj_usage = stage3_adjudicate(rows, flags, load_prompt(PROMPTS_DIR / prompt_name), variant)
    scored = score_rows(rows, reference)
    cost = cost_dollars("local", local_usage["input_tokens"], local_usage["output_tokens"])
    cost += cost_dollars("local", adj_usage["input_tokens"], adj_usage["output_tokens"])
    result = {
        "design": f"cascade-{variant}: v2 local stage1 "
        f"({'native bytes' if native_stage1 else f'{CHEAP_SIDE}px'}) + human-transcript flags "
        f"+ local {prompt_name} ({'image@1024' if variant == 'b' else 'text lines'})",
        "stage1_input": "native" if native_stage1 else f"{CHEAP_SIDE}px jpeg85",
        "variant": variant,
        "tax_prompt": prompt_name,
        "model_digest": model_digest(),
        "dry_run": dry_run,
        "quality": scored["overall"],
        "per_column": scored["per_column"],
        "vendor_exact_case": scored["vendor_exact_case"],
        "per_receipt": scored["per_receipt"],
        "errors": scored["errors"],
        "flags": flags,
        "local_usage": local_usage,
        "adjudicator_usage": adj_usage,
        "cost_usd": cost,
        "composite_real": real_composite(scored["overall"], cost, len(receipts)),
        "champion_composite_real": real_composite(
            champ["quality"], champ["cost_usd_9examples"], len(receipts)
        ),
    }
    _print_summary(result, champ)
    return result, rows, receipts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="stop after stage 2")
    parser.add_argument("--variant", choices=("a", "b"), default="a")
    parser.add_argument("--native-stage1", action="store_true", help="send original file bytes")
    args = parser.parse_args()
    result, rows, receipts = run_cascade(
        dry_run=args.dry_run, variant=args.variant, native_stage1=args.native_stage1
    )
    stem = Path(VARIANT_PROMPT[args.variant]).stem
    native_tag = "_native" if args.native_stage1 else ""
    run_dir = (
        OUT_DIR / f"run_{datetime.now():%Y%m%d_%H%M%S}_cascade_{args.variant}_{stem}{native_tag}"
    )
    write_run(run_dir, receipts, rows, result)
    print(f"\nWrote {run_dir}")


if __name__ == "__main__":
    main()
