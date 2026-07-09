# Process Documentation — Lean AI Challenge

Every decision below was made by measurement on the 9 example receipts (63 cells,
binary per-cell scoring with blank ≠ $0.00 enforced by a unit-tested scorer). The
submitted configuration was run twice end-to-end and reproduced **byte-identically**.
Every number describing the submitted configuration was measured on the exact model
blob pinned in the recipe; two figures from earlier design history are labeled as
such where they appear.

---

## 1. Model choice — and why the recipe pins a digest

**Qwen2.5-VL 7B on the local pathway** ($0.05/$0.20 per M tokens — the cheapest tier;
half of GPT-4.1 Nano's rates, 12.5× under Gemini 2.5 Flash on output). Since the score is
`Quality × (Reference Cost ÷ Your Cost)`, the cheapest model that clears the 80%
floor with margin wins. Measured final quality: **93.65%** — 13.65 points above the
hard-zero floor. The commercial models were never needed.

**Why the digest pin:** during iteration we re-pulled `qwen2.5vl:7b` and the same
tag delivered a *different* model — quality moved 90.5% → 87.3% on identical inputs
and the error profile changed. Ollama tags are mutable; a recipe that names only a
tag is unreproducible. The recipe therefore pins the exact blob digest so the
evaluation can confirm it runs the model we measured — and because a superseded blob
cannot be re-pulled, the recipe also defines the fallback (proceed on the tag's
current blob and record its digest), so a moved tag never leaves the evaluator
guessing. Every procedure in the recipe is model-version-independent; only the
quoted numbers are blob-specific.

## 2. Input representation — send the original image, untouched

We benchmarked four input modes early in the design (on an earlier blob of the same
model — labeled history, not a pinned-blob number): full-res image, downscaled image,
image + Tesseract OCR text, OCR text only. OCR-text-only scored 63.5% — below the
floor — because flat text destroys the layout that separates tax from surcharge and
subtotal from total; image+OCR added cost without quality once the prompt was tuned.
OCR was dropped and stayed dropped.

We then swept resolution on the pinned blob: 512, 640, 768, 1024 px and native all
produce essentially the **same input-token count** (within 1%; the model's vision
frontend normalizes internally), so resolution is not a cost lever at all. Quality-wise, downscaling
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

Tax is the floor-risk column: single-pass extraction on the pinned blob got 7 of 9
Tax cells (77.8%), failing on two receipt archetypes — a two-rate receipt (`TAX 1` +
`TAX 4` summed wrongly) and a hotel folio that prints the same tax once per night
(left blank). The design originated on the earlier blob, where these archetypes plus
a fee-absorbed-into-Tax case put the column at 67%. The archetypes are generic, so
they plausibly recur in the held-out set.

The fix is a **person-applied checklist** (4 routing rules read off the printed
totals lines) that flags a receipt for one extra short call: the person copies the
totals-section lines verbatim, and the model — given only that evidence — must first
list the genuine tax lines, then sum them (empty list → blank, never `0.00`). On the
examples this flags 2 of 9 receipts; the adjudication measured 740 input + 75 output
tokens in total (~410 tokens per call, **+$0.000052 per 9 receipts**) and took the
Tax column from 77.8% to **100%** — overall quality from 90.5–92.1% (the measured
no-second-opinion runs) to **93.65%**, a 2.0–3.6% composite price. One rule (a
lodging folio with no readable tax line) escalates to attaching the receipt image
instead of lines; it fired on none of the 9 examples and exists as a safety net.

**Division of labor, stated for compliance:** the rules require a recipe "executable
by a person using the model's interface or API", and multi-step recipes are
explicitly permitted — so a person necessarily routes calls, handles output, and
assembles the table. In this step the person only *routes* (a 4-item checklist) and
*copies verbatim* ("do not correct, dedupe, or reinterpret"); every semantic
decision — which lines are tax rather than fee, and what amount results — is the
model's. And if the second opinion were discounted entirely, the measured
single-call configuration still scores 90.5–92.1%, above the floor on its own.

Rejected alternatives, all measured or projected: re-sending the image for
adjudication (identical quality, +19% cost); a full second extraction pass (~2×
cost); a GPT-4.1 Nano adjudicator (2× token price — projected strictly worse).
Two guard rails came from observed failures, not caution: a receipt whose Tax is
already blank is never adjudicated on fee wording alone (doing so broke a correct
cell — the model invented a tax from fee lines), and a malformed or key-less reply
never overrides the first answer. The recipe's retry-once rule for unparseable
replies follows the same philosophy: never triggered in measurement (JSON mode at
temperature 0 always parsed), it caps the worst case at one extra call instead of
forfeiting a 7-cell row.

## 5. Output handling — deterministic, by hand

Two normalization rules a person applies to the model's reply: dates padded to
`MM/DD/YYYY` with 2-digit years expanded to `20YY`, and money written bare with two
decimals. This fixed a format-only date miss for free. Blank and `0.00` are carried
through unchanged in both directions — the scorer that produced every number in
this document enforces that distinction, so the recipe's outputs are graded exactly
as measured.

## 6. Cost and score arithmetic

Final measured run (twice, byte-identical): quality **93.65%**. Tokens, from the
runtime's own accounting (vision tokens included, identical across repeated runs):
extraction 15,854 in + 647 out; adjudication 740 in + 75 out. At the local pathway's
$0.05/$0.20 per M tokens: (16,594 × 0.05 + 722 × 0.20) ÷ 10⁶ = **$0.000974 per
9 receipts = $0.000108 per receipt**. Against the published reference cost of
$0.000238 per receipt → cost multiplier **2.20×**, composite **0.9365 × 2.20 ≈ 2.06**.

We deliberately did **not** ship the cheapest measured variant (no second opinion:
composite ≈ 2.10–2.14 at 90.5–92.1% quality). The second-opinion step's 2.0–3.6%
composite price buys a 100% Tax column and +1.6 to +3.2 points of floor margin on
the receipt archetypes most likely to repeat among the 21 unseen receipts. With a
hard-zero floor at 80%, that insurance is worth more than a ~3% composite edge — the
composite spread between our variants is smaller than this document's own ±10%
modifier.

## 7. Known limits, stated plainly

The four residual example errors are perception/ambiguity cases (a combined-brand
vendor name, a "You Pay"-vs-"Retail" discount subtotal, a folio's subtotal/total
pairing). Receipt-specific prompt rules could chase them, but on a 9-example
development set that is overfitting risk, not quality — we declined.

On reproducibility, precisely: the two end-to-end runs of the submitted
configuration matched byte-for-byte. Separately, during development we observed
single-pass extraction flip one cell between otherwise-identical runs of *other*
configurations (two known cells). So we quote 93.65% from the reproduced runs and
treat ±1–2 cells as the honest uncertainty on unseen data; the flag-and-adjudicate
layer itself reproduced byte-identically in every measurement that included it.
