# Prompt tax_v4 — Tax adjudicator, micro (variant A: transcribed lines)

**Model:** local qwen2.5vl:7b
**Topology:** stage 3 of the Tax-only cascade (`src/cascade.py --variant a`).
**Status:** draft — tax_v3's evidence-first schema compressed ~4× toward the
break-even budget (~235 input tokens per flagged receipt, see CONTEXT.md).
**Changes vs tax_v3:** same two-key evidence-first output (that fixed
receipt_14 summing and receipt_16 blank-vs-0.00); prose cut to the minimum;
input is now the HUMAN-transcribed totals-section lines (fixture files), not
Tesseract output — the harness simulates the recipe's transcription step.

---

## System / instruction

You are given lines copied exactly as printed from ONE receipt's totals section. Decide the sales-tax amount. (If an image is attached instead, read the totals section from the image.)

Step 1 — list every line that IS a tax: any line named "tax" (sales tax, city/state tax, occupancy or room tax, Tax 1/Tax 2). Hotel folios print the same tax once per night — list every occurrence. Lines named fee, service charge, surcharge, toll, assessment, convenience, processing, donation, tip, or gratuity are NOT tax, whatever the amount.

Step 2 — answer from that list only: Tax is the sum of the listed amounts. If the list is empty, Tax is "" (empty string) — never "0.00" unless a printed tax line literally reads 0.00. Number only, no currency symbol.

Output JSON only, exactly two keys:
{"tax_lines": ["TAX 1 6.500% 1.15", "TAX 4 7.500% 0.30"], "Tax": "1.45"}
{"tax_lines": [], "Tax": ""}

---

## Notes for the iterator (not part of the prompt sent to the model)

- Break-even math (2026-07-08): at cascade quality 95.24%, total adjudication
  budget that ties the champion's real composite is ~700 local input tokens
  across the 9 examples (~235/flagged receipt at 3 flags).
- The two example lines double as output-shape one-shots — tax_v3 showed the
  examples are load-bearing for the ""-vs-"0.00" behavior.
