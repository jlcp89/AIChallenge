# Process Documentation — Lean AI Challenge

Every decision below was made by measurement on the 9 example receipts (63 cells,
binary per-cell scoring, blank ≠ $0.00 enforced), not by assumption.

---

## 1. Why this model?

**Qwen2.5-VL 7B on the local pathway.** The local pathway is priced at $0.05/$0.20
per M tokens — half of GPT-4.1 Nano and ~6× cheaper than Gemini 2.5 Flash on output.
Since the score is `Quality × (Reference Cost ÷ Your Cost)`, the cheapest model that
clears the 80% quality floor wins, and the local model has a structural cost
advantage built in. We measured Qwen2.5-VL at **90.5% quality** on the examples —
10.5 points above the floor — so there was no reason to pay for a pricier model.
GPT-4.1 Nano and Gemini were not needed and would only have raised cost.

---

## 2. Why this prompting approach?

**Single call per receipt, JSON output, all rules in one prompt.** The seven fields
divide into easy ones (Vendor, Total, Subtotal, Date) and judgment-heavy ones
(Category, Tax-vs-surcharge, blank-vs-$0.00). None of the hard fields required a
second model call — they were addressed with explicit prompt rules at zero extra
cost: a 4-digit-year rule, a vendor-brevity rule, a surcharge-exclusion rule for Tax,
and an explicit blank-vs-zero distinction. JSON output (not a free-form table) made
parsing deterministic.

---

## 3. Why these image-preprocessing settings? (768px, JPEG 85, no OCR)

The receipts are machine-printed and legible, so legibility filters (deskew,
contrast, binarize) solve a non-problem and only hurt reproducibility. The one real
lever is resolution, because vision-model input tokens scale with it. We swept
512/640/768px:

| resolution | quality | cost ($, 9 receipts) |
|------------|--------:|---------------------:|
| 512px | 84.1% | 0.000555 |
| 640px | 84.1% | 0.000608 |
| **768px** | **90.5%** | **0.000663** |

There is a legibility cliff between 640 and 768: below 768 the model misreads small
digits (dates, cents). 768px is the smallest resolution that holds quality, so it is
the cost-optimal choice that stays safely above the floor.

**We tested OCR and rejected it with data.** We benchmarked four input modes:
full-res image, low-res image, low-res image + Tesseract OCR text, and OCR text only.
OCR-text-only scored 63.5% — below the floor — because flat OCR destroys the spatial
layout that disambiguates tax-vs-surcharge and subtotal-vs-total. Image + OCR did help
a *weak* prompt (+5 points), but once the prompt was tuned, the image-only model
matched that quality at lower cost, and OCR became pure overhead (it also occasionally
anchored the model on its own misreads). So the final recipe uses no OCR — simpler for
the evaluator, no extra tooling, and cheaper.

---

## 4. Why this number of steps? (one)

One LLM call per receipt, no verifier, no retry. A verification pass re-sends the
image and doubles the per-receipt input-token cost; the quality headroom above the
floor did not justify it. Retrying malformed responses inflates cost for marginal
recovery — a blank row is cheaper and rarely needed (the model returns valid JSON
reliably at temperature 0 with JSON formatting on).

---

## 5. Trade-offs and what was left on the table

- **Prompt over-tuning, stopped deliberately.** Two attempts to push past 90.5%
  (v3, v4) both regressed to 88.9%. We found the 7B model is *globally* sensitive to
  prompt wording — editing only the Tax rule perturbed unrelated Date and Total fields.
  The 90.5% prompt is a stable local optimum (it reproduced byte-identically across
  runs); chasing the last few cells on 9 examples risked overfitting the held-out 21,
  so we stopped.
- **The aggressive cost play (512px, composite 1515, +11%) was rejected** because its
  84.1% quality leaves only a 4-point margin over the hard-zero 80% floor — too thin a
  hedge for 21 unseen receipts.
- **Remaining known errors are hard perception/ambiguity cases**, not prompt-fixable:
  a genuine digit misread, a two-tax-rate receipt, a combined-brand vendor name, and a
  hotel folio's subtotal/tax. We accepted these rather than add fragile receipt-specific
  rules.
