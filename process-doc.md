# Process Documentation — Lean AI Challenge

> **Status: DRAFT.** This is submitted alongside `recipe.md` and adjusts the final score by up to ±10%. Fill as decisions are made — do NOT defer to the deadline; the reasoning evaporates.

---

## 1. Why this model?

_(To be written once the model is chosen.)_

Candidates considered:
- **GPT-4.1 Nano** ($0.10/$0.40 per M tokens) — strong reasoning at low cost.
- **Gemini 2.5 Flash** ($0.30/$2.50 per M tokens) — 6× output cost vs. Nano; need strong quality lift to justify.
- **Local model** ($0.05/$0.20 per M tokens — Qwen2.5-VL or MiniCPM via Ollama) — half the cost of Nano; need to validate quality holds.

Decision: …

---

## 2. Why this prompting approach?

_(Single-step vs. multi-step vs. multi-model? JSON output vs. table? Few-shot vs. zero-shot?)_

Decision: …

---

## 3. Why these image-preprocessing settings?

_(max_side, jpeg_quality — how chosen and what was measured.)_

Decision: …

---

## 4. Why this number of steps?

_(One LLM call per receipt vs. extract → verify vs. extract → categorize vs. multi-model cascade.)_

Decision: …

---

## 5. Trade-offs and what was left on the table

_(Things tried that didn't pay off, things considered but not tried, and why.)_
