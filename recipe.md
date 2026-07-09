# Recipe — Lean AI Challenge Submission

> A person executes this recipe using the model's API or interface. No code runs from
> this document. Per receipt: **one extraction call**, plus — only for receipts matching
> the checklist in Step 4 — **one short Tax second-opinion call**.

---

## 1. Model and settings (used for every call)

**Qwen2.5-VL 7B** on Ollama, model tag `qwen2.5vl:7b`, **pinned to digest**
`sha256:5ced39dfa4bac325dc183dd1e4febaa1c46b3ea28bce48896c8e69c1e79611cc`.

- After `ollama pull qwen2.5vl:7b`, verify the pin: Ollama's model listing shows a
  12-character model ID — it must read `5ced39dfa4ba`, the first 12 characters of the
  digest above. Model tags are mutable upstream; the quality numbers in our process
  documentation were measured on this exact blob.
- **If the ID does not match** (the upstream tag has moved since submission): proceed
  with the recipe unchanged on the tag's current blob — every step is
  model-version-independent — and note the digest actually used. Ollama cannot pull a
  superseded blob by digest, so this is the defined fallback, not a judgment call.
- Every call uses **temperature 0** and **Ollama's JSON mode** (API parameter
  `format: "json"`). A call's prompt text — and its image, for the calls that send
  one — go together in a **single user message**.
- Local-model pathway → contest pricing **$0.05 / $0.20** per million input/output tokens.

---

## 2. Image preparation — none

Send each receipt image **file exactly as provided**. Do not resize, re-encode, crop,
OCR, deskew, binarize, or adjust contrast. One safety-net exception: if an image
displays rotated on screen, rotate it upright with any image tool before sending —
no example receipt needed this, and it is the only permitted change.

> Why: measured on this model, token cost does not change with image resolution, and
> downscaling caused date misreads. Preprocessing would add risk and save nothing.

---

## 3. Extraction call — once per receipt

Send the following prompt **byte-for-byte**, together with the receipt image, as one
user message. The block below intentionally contains horizontal rules, an
"## Example output" heading, and a ```json fence — they are part of the prompt.
Send everything inside the outer fence exactly as printed.

````text
You are an expense extraction assistant. Given one machine-printed receipt image, return a JSON object with exactly these 7 keys: `Vendor Name`, `Date`, `Category`, `Subtotal`, `Tax`, `Tip`, `Total`.

**Schema rules — non-negotiable:**

- `Vendor Name`: the business's common brand name as printed. Use the SHORTEST form that identifies the brand. Drop sub-descriptors (e.g. "Inn & Suites by Wyndham"), legal suffixes ("Inc.", "LLC"), location names, and store numbers. Example: print "La Quinta", not "La Quinta Inn & Suites by Wyndham Forsyth". If the header prints a combined brand (e.g. "Office Depot/Office Max"), keep it as printed.
- `Date`: transaction date in `MM/DD/YYYY` format. The year MUST be 4 digits — if the receipt prints a 2-digit year (e.g. "24" or "/17"), expand it to the full year (2024, 2017). For hotel folios, use the checkout (departure) date. For parking receipts, use the departure date.
- `Category`: exactly one of `Meals & Dining`, `Transportation`, `Lodging`, `Office Supplies`, `Fuel`, `Other`. Use `Other` if the receipt does not cleanly fit the first five. A general retail or craft store is `Other`, not `Office Supplies`, unless it is specifically an office-supply store.
- `Subtotal`: pre-tax amount for items/services. Number only, no currency symbol. On a hotel folio this is the room charge before taxes — it is NOT the final Total. Never copy the Total into Subtotal.
- `Tax`: sales/occupancy tax amount only. NOT regulatory surcharges, service fees, convenience fees, or donations. If the receipt shows more than one tax line, sum them. Read tax even on multi-line folios — do not leave it blank if a tax line is present. Empty string `""` if no tax is shown on the receipt.
- `Tip`: gratuity amount only. NOT service fees. Empty string `""` if not shown.
- `Total`: total amount charged. Number only.

**Blank vs zero:**
- Use `""` (empty string) when a field is NOT shown on the receipt.
- Use `"0.00"` when the field IS shown and explicitly says zero.
- `""` and `"0.00"` mean different things — do not collapse them.

**Math:** `Subtotal + Tax + Tip` will NOT always equal `Total`. That is expected (charges like regulatory fees don't belong in any of our columns). Do not invent values to make the math balance.

**Output:** JSON object only. No prose, no markdown, no code fences.

---

## Example output

```json
{"Vendor Name": "Joe's Diner", "Date": "03/14/2026", "Category": "Meals & Dining", "Subtotal": "23.50", "Tax": "1.88", "Tip": "5.00", "Total": "30.38"}
```

---
````

---

## 4. Second opinion on Tax — only for flagged receipts

Look at the receipt's totals/charges area (the lines after the itemized goods).
**Flag** the receipt if ANY of the following is true:

1. **Two or more printed tax lines** — e.g. `TAX 1` and `TAX 4` at different rates, or
   a hotel folio printing the same room-tax line once per night.
2. Any line whose label mentions a **fee, surcharge, service charge, donation,
   assessment, or levy** — *and* Step 3 returned a **nonblank** `Tax`.
3. Step 3 returned a **blank** `Tax`, but a tax line **is printed** on the receipt.
4. The receipt is **Lodging** and you cannot read any tax line.

Leave every unflagged receipt untouched. (On the 9 example receipts, exactly 2 flag.)

For each flagged receipt:

**a. Transcribe the charge lines.** From the totals/charges area, copy **exactly as
printed** every line whose label mentions tax, fee, charge, service, surcharge, toll,
assessment, tip, gratuity, donation, subtotal, or total, together with its amount.
If a line appears several times (per-night folio taxes), copy it once per occurrence.
Do not correct, dedupe, or reinterpret anything.

**b. Send the adjudication call**, same settings as Step 1. For flag cases 1–3 it is
a **text-only** call (no image): the prompt below byte-for-byte, then the header line
`Receipt lines (copied exactly as printed):`, then your transcribed lines. For flag
case 4 only, it is a vision call: write `(none provided — use the attached image)` in
place of the lines and attach the original receipt image.

````text
You are given lines copied exactly as printed from ONE receipt's totals section. Decide the sales-tax amount. (If an image is attached instead, read the totals section from the image.)

Step 1 — list every line that IS a tax: any line named "tax" (sales tax, city/state tax, occupancy or room tax, Tax 1/Tax 2). Hotel folios print the same tax once per night — list every occurrence. Lines named fee, service charge, surcharge, toll, assessment, convenience, processing, donation, tip, or gratuity are NOT tax, whatever the amount.

Step 2 — answer from that list only: Tax is the sum of the listed amounts. If the list is empty, Tax is "" (empty string) — never "0.00" unless a printed tax line literally reads 0.00. Number only, no currency symbol.

Output JSON only, exactly two keys:
{"tax_lines": ["TAX 1 6.500% 1.15", "TAX 4 7.500% 0.30"], "Tax": "1.45"}
{"tax_lines": [], "Tax": ""}

---
````

**c. Merge.** If the reply is a JSON object containing a `Tax` key, replace ONLY the
`Tax` value from Step 3 with the reply's value. If the reply is malformed or lacks a
`Tax` key, keep Step 3's value. Never change any other field.

---

## 5. Handle each model response

From the Step-3 reply, read exactly the 7 keys. A key that is missing or `null`
counts as blank. If a reply is not parseable JSON at all, send the identical call
once more; if the second reply is also unparseable, record a fully blank row for
that receipt and move on. (No measured call ever needed the retry.)

Then normalize each field by hand — including a Tax value merged in Step 4c:

- **Date** → `MM/DD/YYYY`: pad month and day to two digits; if the model wrote a
  2-digit year, prepend `20` (e.g. `8/23/24` → `08/23/2024`).
- **Money** (Subtotal, Tax, Tip, Total): remove any `$` and thousands commas; write
  with exactly two decimals (e.g. `5` → `5.00`). A blank stays blank — never turn a
  blank into `0.00`, and never turn `0.00` into a blank.
- All other fields: keep exactly as returned.

---

## 6. Assemble the final table

Produce one file (CSV, or whatever tabular format the evaluation requests): one
header row, then one row per receipt in **ascending numeric filename order**,
columns exactly:

| Vendor Name | Date | Category | Subtotal | Tax | Tip | Total |

Conventions:

- Blank cell = the information is not shown on the receipt.
- `0.00` = the receipt explicitly prints zero. Blank ≠ `0.00`.
- `Subtotal + Tax + Tip` will not always equal `Total`. That is expected (fees and
  surcharges belong to no column) — do not adjust anything to force the math.
