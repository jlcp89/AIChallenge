# Requirements

Work items for the Lean AI Challenge submission. Use `/new-feature` to add items, `/wrap` to update status.

**Status values:** `not-started` | `in-progress` | `blocked` | `done`

---

## Bootstrap the iteration harness

**Status:** not-started
**Created:** 2026-05-28
**Priority:** high

### Problem
The repo has the contest brief and example data, but no Python harness, no `recipe.md`, and no `prompts/v1.md`. Without these, every iteration has to be done by hand in a vendor playground, which is too slow to reach a winning submission.

### Acceptance Criteria
- [ ] `pyproject.toml` exists with deps: `openai`, `google-genai`, `ollama`, `pillow`, `pandas`, `openpyxl`, `pytest`, `ruff`.
- [ ] `src/extract.py`, `src/score.py`, `src/cost.py`, `src/preprocess.py` exist with documented signatures (even if stub bodies).
- [ ] `tests/conftest.py` loads `Example_Reference_Answers.xlsx` into a session fixture.
- [ ] `tests/test_recipe.py` parametrizes over the 9 receipts and asserts schema + quality threshold.
- [ ] `prompts/v1.md` contains a first-draft prompt for single-shot extraction.
- [ ] `recipe.md` exists with a stub structure (Title, Model Choice, Step-by-Step, Expected Output Format).
- [ ] `process-doc.md` exists with section headings for each major design decision.

### Scope

**In scope:**
- Project scaffolding files (pyproject.toml, src/, tests/, prompts/v1.md, recipe.md, process-doc.md).
- Stub implementations that show the intended interface.

**Out of scope:**
- A working v1 recipe at the 80% quality floor (that's a separate work item once the harness exists).
- Ollama/local-model integration (start with GPT-4.1 Nano; add others after v1).

### Technical Approach
Follow the layout in `CLAUDE.md` § Tech Stack and the structure in `CONTEXT.md` ADR-001. Stub each module's public function with a docstring and `raise NotImplementedError`; tests exercise the interface, not the implementation.

### Implementation Sequence
1. Create `pyproject.toml` with deps and ruff/pytest config.
2. Create `src/` modules with documented signatures.
3. Create `tests/conftest.py` loading the reference xlsx.
4. Create `tests/test_recipe.py` with one parametrized failing test.
5. Create `prompts/v1.md`, `recipe.md`, `process-doc.md` stubs.

### Risks
- Reference xlsx schema mismatch (column names differ from contest brief) → mitigation: inspect the xlsx first, document the exact schema in `conftest.py` docstring.
- Vendor SDK version churn → mitigation: pin major versions in `pyproject.toml`.

### Edge Cases
- Receipt image with extreme aspect ratio (very tall folio) → handling: Pillow `thumbnail` preserves aspect; verify legibility at `max_side=1280` before committing to it.

---

## First end-to-end run on GPT-4.1 Nano

**Status:** not-started
**Created:** 2026-05-28
**Priority:** high

### Problem
We need a baseline number on the cheapest non-local allowed model to anchor every subsequent optimization. Without a baseline, we can't tell whether a prompt change is a real win.

### Acceptance Criteria
- [ ] `prompts/v1.md` runs through `src/extract.py` against all 9 example receipts using GPT-4.1 Nano.
- [ ] `outputs/run_NNN/` contains `rows.csv`, `raw_responses.jsonl`, `cost.json`, `metadata.json`.
- [ ] `src/score.py` reports per-column accuracy and overall quality (≥80% targeted, but baseline is whatever it is).
- [ ] Cost per receipt is logged in dollars using contest pricing.
- [ ] `outputs/champion/` is initialized to this first run.

### Scope
**In scope:** GPT-4.1 Nano, single-shot prompt, default image preprocessing (no downscale yet).
**Out of scope:** Other models, multi-step recipes, image preprocessing optimization.

### Technical Approach
Use OpenAI's `chat.completions.create` with vision (image as base64 data URL or URL). Ask for JSON matching the 7-column schema. Parse, validate, write to CSV.

### Implementation Sequence
1. Wire `src/extract.py` for `gpt-4.1-nano`.
2. Run `pytest tests/test_recipe.py -v` and inspect the per-receipt failures.
3. Copy the run dir to `outputs/champion/`.
4. Log the result as a new entry in `KNOWLEDGE.md`.

### Risks
- The model returns malformed JSON occasionally → mitigation: ask for JSON in the prompt explicitly; on parse failure, log and skip (do not retry — measure the failure rate).
- Cost surprise → mitigation: cost ceiling in test (`cost_per_run < $0.10` for 9 receipts).

---

## Parking Lot

Future items, move up when ready.

- Image-preprocessing sweep (`max_side ∈ {1024, 1280, 1568, 2048}` × `jpeg_quality ∈ {75, 85, 95}`).
- Gemini 2.5 Flash pathway alongside GPT-4.1 Nano (same prompt, A/B comparison).
- Ollama local-model pathway (Qwen2.5-VL 7B as the first candidate).
- Multi-step recipe: cheap extract → expensive verifier for ambiguous categories only.
- Few-shot prompt with 2-3 hard examples in-context.
- Process documentation draft (must be polished — ±10% of final score).
