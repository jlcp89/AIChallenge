# Process Documentation — Lean AI Challenge

Every decision below was made by measurement on the 9 example receipts (63 cells,
binary per-cell scoring with blank ≠ $0.00 enforced by a unit-tested scorer). The
final configuration was run twice end-to-end and reproduced **byte-identically**.
All numbers belong to the exact model blob pinned in the recipe.

---

## 1. Model choice — and why the recipe pins a digest

**Qwen2.5-VL 7B on the local pathway** ($0.05/$0.20 per M tokens — the cheapest tier;
half of GPT-4.1 Nano, ~6× under Gemini 2.5 Flash on output). Since the score is
`Quality × (Reference Cost ÷ Your Cost)`, the cheapest model that clears the 80%
floor with margin wins. Measured final quality: **93.65%** — 13.65 points above the
hard-zero floor. The commercial models were never needed.

**Why the digest pin:** during iteration we re-pulled `qwen2.5vl:7b` and the same
tag delivered a *different* model — quality moved 90.5% → 87.3% on identical inputs
and the error profile changed. Ollama tags are mutable; a recipe that names only a
tag is unreproducible. The recipe therefore pins the exact blob digest, so the
evaluation runs the model we measured.

## 2. Input representation — send the original image, untouched

We benchmarked four input modes (full-res image, downscaled image, image + Tesseract
OCR text, OCR text only). OCR-text-only scored 63.5% — below the floor — because flat
text destroys the layout that separates tax from surcharge and subtotal from total;
image+OCR added cost without quality once the prompt was tuned. OCR was dropped.

We then swept resolution on the pinned blob: 512, 640, 768, 1024 px and native all
produce the **same input-token count** (the model's vision frontend normalizes
internally), so resolution is not a cost lever at all. Quality-wise, downscaling
actively hurt: at 768px the model misread a hotel checkout date and a date digit
that it reads correctly from the original bytes. Final decision: **no preprocessing
of any kind** — cheapest to describe, nothing for an evaluator to get wrong, and
measurably better than any resized variant.

## 3. Prompting — one extraction call, schema rules + a one-shot example

A single JSON-mode call per receipt at temperature 0. The prompt carries hard rules
for the judgment-heavy fields (tax-vs-surcharge exclusion, blank-vs-`0.00`,
checkout-date for folios, vendor brevity, the six categories) plus a one-shot
example row that anchors the output shape. The recipe embeds the prompt
**byte-for-byte as measured** — we measured this model regressing ~1.6 points from
cosmetic wording edits (twice), so the submitted text is exactly the tested string,
odd-looking separators included.

## 4. Step count — one call, plus a bounded second opinion on Tax only

Tax was the weakest column single-pass (67%), failing on three receipt archetypes:
two-rate receipts (`TAX 1` + `TAX 4`), hotel folios printing the same tax per night,
and fee lines absorbed into Tax. These are exactly the archetypes likely to recur in
the held-out set, and Tax misses are the main floor risk.

The fix is a **person-applied checklist** (4 rules read off the printed totals
lines) that flags a receipt for one extra ~200-token text call: the person copies
the totals-section lines as printed, and the model — given only that evidence — must
first list the genuine tax lines, then sum them (empty list → blank, never `0.00`).
On the examples this flags 2 of 9 receipts, costs **+$0.00005 per 9 receipts**, and
takes the Tax column from 67% to **100%** (+4.8 points overall for −0.7% composite).

Rejected alternatives, all measured or projected: re-sending the image for
adjudication (identical quality, +19% cost); a full second extraction pass (~2×
cost); a GPT-4.1 Nano adjudicator (2× token price — projected strictly worse).
Two guard rails came from observed failures, not caution: a receipt whose Tax is
already blank is never adjudicated on fee wording alone (doing so broke a correct
cell — the model invented a tax from fee lines), and a malformed or key-less reply
never overrides the first answer.

## 5. Output handling — deterministic, by hand

Two normalization rules a person applies to the model's reply: dates padded to
`MM/DD/YYYY` with 2-digit years expanded to `20YY`, and money written bare with two
decimals. This fixed a format-only date miss for free. Blank and `0.00` are carried
through unchanged in both directions — the scorer that produced every number in
this document enforces that distinction, so the recipe's outputs are graded exactly
as measured.

## 6. Cost and score arithmetic

Final measured run (twice, byte-identical): quality **93.65%**, total cost
**$0.000974 per 9 receipts = $0.000108 per receipt**, against the published
reference cost of $0.000238 per receipt → cost multiplier **2.20×**, composite
**≈ 2.06**. Token counts are the runtime's own accounting (vision tokens included)
and were identical across repeated runs.

We deliberately did **not** ship the cheapest measured variant (no second opinion:
composite ≈ 2.10–2.14 at 90.5–92.1% quality). The cascade's ~3% composite price
buys a 100% Tax column and +3 points of floor margin on the receipt archetypes most
likely to repeat among the 21 unseen receipts. With a hard-zero floor at 80%, that
insurance is worth more than a 3% composite edge — the composite spread between our
variants is smaller than this document's own ±10% modifier.

## 7. Known limits, stated plainly

The four residual example errors are perception/ambiguity cases (a combined-brand
vendor name, a "You Pay"-vs-"Retail" discount subtotal, a folio's subtotal/total
pairing). Receipt-specific prompt rules could chase them, but on a 9-example
development set that is overfitting risk, not quality — we declined. Single-pass
extraction shows occasional one-cell run-to-run variance on two known cells; the
flag-and-adjudicate layer itself reproduced byte-identically in every measurement.
