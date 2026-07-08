"""Tax-only second-opinion cascade (D1) — measure vs the champion.

Stage 1: champion extraction — prompt v2 + qwen2.5vl:7b @ 768px, all 7 fields.
Stage 2: Tesseract keyword scan ($0 in tokens — an allowed input transform)
         flags receipts whose Tax is ambiguous: multiple tax lines, fee/surcharge
         wording, stage-1 blank while OCR shows a tax line, or a Lodging receipt
         with blank Tax and no OCR evidence (hotel folios near-always have tax).
Stage 3: a second opinion re-decides Tax ONLY on flagged receipts (prompts/tax_v1.md) —
         text-only from the transcribed charge lines, except the Lodging/no-evidence
         case which escalates to the 768px image. The adjudicator model is selectable:
         the same local Qwen with a focused prompt (default, fully local, no API key)
         or GPT-4.1 Nano (`--adjudicator gpt-4.1-nano`, needs OPENAI_API_KEY).

Run: `uv run python -m src.cascade [--dry-run] [--adjudicator local|gpt-4.1-nano]`
`--dry-run` stops after stage 2 and projects the adjudicator cost.
Gate (ADR-002): composite must beat the champion's 1365, or the loss must be
explicitly accepted as bounded floor insurance.
"""

import argparse
import base64
import csv
import json
import os
import re
from datetime import datetime
from pathlib import Path

import ollama
from dotenv import load_dotenv

from . import PRICING_PER_M_TOKENS, SCHEMA_COLUMNS
from .bench import OUT_DIR, RECEIPTS_DIR, REFERENCE_XLSX, load_prompt
from .cost import cost_dollars
from .extract import LOCAL_MODEL, extract_local
from .preprocess import ocr_text, prepare
from .reference import load_reference
from .score import score_rows

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"
NANO_MODEL = "gpt-4.1-nano"
CHEAP_SIDE = 768
ADJ_IMAGE_SIDE = 1024  # folio tax lines need more legibility than the stage-1 768px
CHAMPION_COMPOSITE = 1365.06  # quality / cost, from outputs/champion/champion.json

# Lines sent to Nano as context (broad) vs. lines that trigger a flag (narrow).
# Word boundaries matter: "Coffee" must not match "fee", "Taxi" must not match "tax".
CONTEXT_RE = re.compile(
    r"\b(tax(es)?|fees?|surcharges?|service|gratuity|tips?|donation|assessment|levy)\b", re.I
)
FEE_RE = re.compile(r"\b(fees?|surcharges?|service|donation|assessment|levy)\b", re.I)
TAX_RE = re.compile(r"\btax(es)?\b", re.I)


def charge_lines(text: str) -> list[str]:
    return [ln.strip() for ln in text.splitlines() if CONTEXT_RE.search(ln)]


def flag_reason(row: dict, lines: list[str]) -> tuple[str | None, str]:
    """Why this receipt's Tax needs a second opinion, and the evidence mode for Nano.

    Text evidence only when OCR actually produced it; when OCR is blind but the
    receipt class makes a tax line near-certain (hotel folios), escalate to the
    image. Stage-1 nonblank + no OCR evidence is an OCR failure, NOT a flag —
    overriding it would regress correct cells (receipt_21, receipt_28 in dry run 1).
    """
    tax_lines = [ln for ln in lines if TAX_RE.search(ln)]
    if len(tax_lines) >= 2:
        return "multiple tax lines", "text"
    if any(FEE_RE.search(ln) for ln in lines):
        return "fee/surcharge/service wording present", "text"
    if not row["Tax"].strip() and tax_lines:
        return "stage-1 Tax blank but OCR shows a tax line", "text"
    if row["Category"] == "Lodging" and not tax_lines:
        # Folios near-always carry occupancy tax, and Tesseract reads them poorly.
        # Fires regardless of stage-1's value — stage 1 is not deterministic across
        # runs (receipt_14 Tax: '' twice, then '5.00'), so don't condition on it.
        return "lodging with no OCR tax evidence", "image"
    return None, "text"


def stage1_and_flag(receipts: list[Path], prompt_v2: str) -> tuple[list[dict], list[dict], dict]:
    rows, flags, in_tok, out_tok = [], [], 0, 0
    for path in receipts:
        row_list, usage = extract_local(prompt_v2, image_bytes=prepare(path, max_side=CHEAP_SIDE))
        row = row_list[0]
        in_tok += usage["input_tokens"]
        out_tok += usage["output_tokens"]
        lines = charge_lines(ocr_text(path))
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
    text = tax_prompt + "\n\nReceipt lines (as printed, may contain OCR noise):\n"
    return text + ("\n".join(lines) if lines else "(none readable — use the attached image)")


def _parse_tax(raw: str) -> str | None:
    try:
        return str(json.loads(raw).get("Tax", ""))
    except json.JSONDecodeError:
        return None  # keep stage-1 value; recorded as adjudicated_tax=None in the flag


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


def adjudicate_tax_nano(
    client, tax_prompt: str, lines: list[str], image_bytes: bytes | None = None
) -> tuple[str | None, dict]:
    content: list[dict] = [{"type": "text", "text": _evidence_text(tax_prompt, lines)}]
    if image_bytes is not None:
        b64 = base64.b64encode(image_bytes).decode()
        content.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}})
    resp = client.chat.completions.create(
        model=NANO_MODEL,
        messages=[{"role": "user", "content": content}],
        temperature=0,
        response_format={"type": "json_object"},
    )
    usage = {
        "input_tokens": resp.usage.prompt_tokens,
        "output_tokens": resp.usage.completion_tokens,
    }
    return _parse_tax(resp.choices[0].message.content), usage


def _nano_client():
    from openai import OpenAI

    load_dotenv()
    if not os.environ.get("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY not set — create .env (see CLAUDE.local.md).")
    return OpenAI()


def stage3_adjudicate(
    rows: list[dict], flags: list[dict], tax_prompt: str, adjudicator: str
) -> dict:
    client = _nano_client() if adjudicator != "local" else None
    in_tok = out_tok = 0
    for row, flag in zip(rows, flags, strict=True):
        if not flag["reason"]:
            continue
        image = None
        if flag["mode"] == "image":
            image = prepare(RECEIPTS_DIR / flag["file"], max_side=ADJ_IMAGE_SIDE)
        if adjudicator == "local":
            second_tax, usage = adjudicate_tax_local(tax_prompt, flag["lines"], image)
        else:
            second_tax, usage = adjudicate_tax_nano(client, tax_prompt, flag["lines"], image)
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


def _print_summary(result: dict) -> None:
    print(f"\nquality:    {result['quality']:.1%} (champion 90.5%)")
    print(f"Tax column: {result['per_column']['Tax']:.0%} (champion 67%)")
    print(f"cost:       ${result['cost_usd']:.6f} (champion $0.000663)")
    print(f"composite:  {result['composite']:.0f} vs champion {CHAMPION_COMPOSITE:.0f}")
    for err in result["errors"]:
        print(f"  MISS {err['file']} {err['col']}: pred={err['pred']!r} ref={err['ref']!r}")


def run_cascade(dry_run: bool, adjudicator: str) -> tuple[dict, list[dict], list[Path]]:
    receipts = sorted(RECEIPTS_DIR.glob("receipt_*.jpg"))
    ref_by_file = {r["Filename"]: r for r in load_reference(REFERENCE_XLSX)}
    reference = [ref_by_file[p.name] for p in receipts]
    rows, flags, local_usage = stage1_and_flag(receipts, load_prompt(PROMPTS_DIR / "v2.md"))
    flagged = [f for f in flags if f["reason"]]
    print(f"flagged {len(flagged)}/{len(receipts)} receipts:")
    for f in flagged:
        print(f"  {f['file']}: {f['reason']} (stage-1 Tax={f['stage1_tax']!r})")
    adj_usage = {"input_tokens": 0, "output_tokens": 0}
    adj_price_key = "local" if adjudicator == "local" else NANO_MODEL
    if dry_run:
        n_text = sum(1 for f in flagged if f["mode"] == "text")
        n_image = len(flagged) - n_text
        est = n_text * 450 + n_image * 1900  # prompt + charge lines / + 768px image, rough
        rate = PRICING_PER_M_TOKENS[adj_price_key]["input"]
        print(f"\ndry run — projected {adjudicator} input ~{est} tok ≈ ${est * rate / 1e6:.6f}")
    else:
        adj_usage = stage3_adjudicate(
            rows, flags, load_prompt(PROMPTS_DIR / "tax_v3.md"), adjudicator
        )
    scored = score_rows(rows, reference)
    cost = cost_dollars("local", local_usage["input_tokens"], local_usage["output_tokens"])
    cost += cost_dollars(adj_price_key, adj_usage["input_tokens"], adj_usage["output_tokens"])
    result = {
        "design": f"D1: v2 local + Tesseract flag + {adjudicator} tax_v3 second opinion",
        "adjudicator": adjudicator,
        "dry_run": dry_run,
        "quality": scored["overall"],
        "per_column": scored["per_column"],
        "per_receipt": scored["per_receipt"],
        "errors": scored["errors"],
        "flags": flags,
        "local_usage": local_usage,
        "adjudicator_usage": adj_usage,
        "cost_usd": cost,
        "composite": scored["overall"] / cost if cost else 0.0,
        "champion_composite": CHAMPION_COMPOSITE,
    }
    _print_summary(result)
    return result, rows, receipts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="stop after stage 2")
    parser.add_argument(
        "--adjudicator",
        choices=("local", NANO_MODEL),
        default="local",
        help="stage-3 second-opinion model (default: local — no API key needed)",
    )
    args = parser.parse_args()
    result, rows, receipts = run_cascade(dry_run=args.dry_run, adjudicator=args.adjudicator)
    run_dir = OUT_DIR / f"run_{datetime.now():%Y%m%d_%H%M%S}_cascade_tax_v1"
    write_run(run_dir, receipts, rows, result)
    print(f"\nWrote {run_dir}")


if __name__ == "__main__":
    main()
