# Recipe — Lean AI Challenge Submission

> A human executes this recipe by hand using the chosen model's API or interface.
> No code runs from this document. One model, one call per receipt, no OCR, no second pass.

---

## 1. Model

**Qwen2.5-VL 7B**, run locally on Ollama (model tag `qwen2.5vl:7b`).

- Local-model pathway → contest pricing **$0.05 / $0.20** per million input/output tokens (half of GPT-4.1 Nano).
- One model only. No cascade, no verifier model.

---

## 2. Preprocess each receipt image

For each `receipt_NN.jpg`:

1. Resize so the **longest side is 768 pixels**, preserving aspect ratio.
2. Re-encode as **JPEG, quality 85**.

That is the only preprocessing. Do not OCR, deskew, binarize, or adjust contrast.

> Why 768: it is the smallest resolution that keeps small printed digits legible.
> Dropping to 640px loses ~6 quality points (digit misreads); going above 768px
> raises token cost with no quality gain.

---

## 3. Call the model — once per receipt

Send the preprocessed image together with the prompt below to `qwen2.5vl:7b`.

Settings:
- **temperature: 0** (reproducible output)
- **response format: JSON**
- One call per receipt. Do not retry. Do not send a second verification pass.

### Prompt to send (verbatim)

```
You are an expense extraction assistant. Given one machine-printed receipt image, return a JSON object with exactly these 7 keys: `Vendor Name`, `Date`, `Category`, `Subtotal`, `Tax`, `Tip`, `Total`.

Schema rules — non-negotiable:

- `Vendor Name`: the business's common brand name as printed. Use the SHORTEST form that identifies the brand. Drop sub-descriptors (e.g. "Inn & Suites by Wyndham"), legal suffixes ("Inc.", "LLC"), location names, and store numbers. Example: print "La Quinta", not "La Quinta Inn & Suites by Wyndham Forsyth". If the header prints a combined brand (e.g. "Office Depot/Office Max"), keep it as printed.
- `Date`: transaction date in `MM/DD/YYYY` format. The year MUST be 4 digits — if the receipt prints a 2-digit year (e.g. "24" or "/17"), expand it to the full year (2024, 2017). For hotel folios, use the checkout (departure) date. For parking receipts, use the departure date.
- `Category`: exactly one of `Meals & Dining`, `Transportation`, `Lodging`, `Office Supplies`, `Fuel`, `Other`. Use `Other` if the receipt does not cleanly fit the first five. A general retail or craft store is `Other`, not `Office Supplies`, unless it is specifically an office-supply store.
- `Subtotal`: pre-tax amount for items/services. Number only, no currency symbol. On a hotel folio this is the room charge before taxes — it is NOT the final Total. Never copy the Total into Subtotal.
- `Tax`: sales/occupancy tax amount only. NOT regulatory surcharges, service fees, convenience fees, or donations. If the receipt shows more than one tax line, sum them. Read tax even on multi-line folios — do not leave it blank if a tax line is present. Empty string "" if no tax is shown on the receipt.
- `Tip`: gratuity amount only. NOT service fees. Empty string "" if not shown.
- `Total`: total amount charged. Number only.

Blank vs zero:
- Use "" (empty string) when a field is NOT shown on the receipt.
- Use "0.00" when the field IS shown and explicitly says zero.
- "" and "0.00" mean different things — do not collapse them.

Math: `Subtotal + Tax + Tip` will NOT always equal `Total`. That is expected (charges like regulatory fees don't belong in any of our columns). Do not invent values to make the math balance.

Output: JSON object only. No prose, no markdown, no code fences.
```

---

## 4. Parse the model response

For each receipt, read the 7 keys from the returned JSON object.

If the model returns malformed or wrong-keyed JSON, record a blank row for that
receipt and move on. Do not retry — one clean attempt per receipt is the contest math.

---

## 5. Assemble the final table

One header row + 30 data rows, in this column order:

| Vendor Name | Date | Category | Subtotal | Tax | Tip | Total |

Row order matches `receipt_01.jpg` through `receipt_30.jpg`.

---

## 6. Output format conventions

- Dates: `MM/DD/YYYY` (4-digit year).
- Money: number with two decimals, no currency symbol (e.g. `23.50`).
- Blank cell (not shown on receipt): leave empty.
- `0.00` (explicitly zero on receipt): write `0.00`. Blank ≠ `0.00`.
- `Subtotal + Tax + Tip` will not always equal `Total`. That is expected — do not adjust.
