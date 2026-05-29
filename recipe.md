# Recipe — Lean AI Challenge Submission

> **Status: DRAFT.** This is the artifact submitted to Attom Lab. A human executes this recipe by hand using the chosen model's API or interface. No code runs from this document.

---

## 1. Choose your model

_(Fill once a champion is chosen. Until then: `GPT-4.1 Nano` is the working assumption.)_

**Model:** GPT-4.1 Nano (via OpenAI API).
**Input cost (per M tokens, contest pricing):** $0.10
**Output cost (per M tokens, contest pricing):** $0.40

---

## 2. Prepare each receipt image

For each `receipt_NN.jpg`:

1. Resize so the longest side is no greater than `1280` pixels, preserving aspect ratio.
2. Re-encode as JPEG at quality `85`.

(This is a cost lever. Smaller images = fewer input tokens. The receipts are machine-printed and remain legible at these settings.)

---

## 3. Call the model

Send one API call per receipt. Use a vision-capable chat completion. Attach the preprocessed image and the prompt below.

### Prompt to send

_(Copied from `prompts/vN.md` — to be finalized.)_

```
You are an expense extraction assistant. Given one machine-printed receipt image, return a JSON object with exactly these 7 keys: "Vendor Name", "Date", "Category", "Subtotal", "Tax", "Tip", "Total".

[…full prompt body to be finalized; see prompts/v1.md for the working draft…]
```

---

## 4. Parse the model response

For each receipt, the model returns a JSON object. Read the 7 fields.

If the model returns malformed JSON or wrong-keyed JSON, record the failure and leave the row blank for that receipt. Do not retry. (Retrying inflates cost; one clean attempt per receipt is the contest math.)

---

## 5. Assemble the final table

Create a CSV (or table) with one header row and 30 data rows, in this column order:

| Vendor Name | Date | Category | Subtotal | Tax | Tip | Total |

Row order matches `receipt_01.jpg` through `receipt_30.jpg`.

---

## 6. Output format conventions

- Dates: `MM/DD/YYYY`.
- Money: number with two decimals, no currency symbol (e.g., `23.50`).
- Blank cells (not shown on receipt): leave empty.
- $0.00 cells (explicitly zero on receipt): write `0.00`.
- `Subtotal + Tax + Tip` will not always equal `Total`. That is expected.

---

## 7. Done

The 30-row table is the working expense report. Submit alongside `process-doc.md`.
