# KNOWLEDGE.md — Persistent Insights

Debugging insights, environment quirks, and dependency gotchas that survive across sessions. Updated by `/wrap`, read by `/recover`.

## Troubleshooting Patterns

<!-- Entry format:
### {Short title}
- **Context**: When does this happen?
- **Problem**: What goes wrong?
- **Solution**: What fixes it?
- **Prevention**: How to avoid it next time?
-->

### `uv run pytest` fails with ModuleNotFoundError while `uv run python` works
- **Context**: Running the proof cycle after `uv sync`; the bench ran fine but `uv run pytest` errored on `import openpyxl`.
- **Problem**: `uv sync` installs default deps but NOT the `[project.optional-dependencies].dev` *extra*, so pytest was never in `.venv`. `uv run pytest` then fell back to a global `~/.local/bin/pytest` whose environment lacks the project deps.
- **Solution**: `uv sync --extra dev` (installs pytest/ruff/pytest-xdist into `.venv`); run tests as `uv run python -m pytest` to force the venv interpreter.
- **Prevention**: Treat `--extra dev` (or a `[dependency-groups]` migration) as part of bootstrap; verify with `uv run which pytest` pointing inside `.venv`.

### Qwen2.5-VL 7B is globally sensitive to prompt wording
- **Context**: Iterating prompt versions to fix specific field errors (v2 → v3/v4).
- **Problem**: Editing ONLY the Tax rule (v4) broke unrelated fields — receipt_14 Date and receipt_20 Total — that were correct in v2. v3 did the same (broke receipt_20 + receipt_21). Both attempts regressed 90.5% → 88.9%.
- **Solution**: Treat the prompt as a global object, not a set of independent rules. v2 reproduced byte-identically across runs (model is deterministic at temp 0), so the regressions were real prompt effects, not noise. Kept v2 as the stable local optimum.
- **Prevention**: Don't chase single-cell fixes on a 9-example set — collateral damage on unrelated fields + overfit risk to the held-out 21. Stop when two independent improvement attempts both regress.

## Environment Quirks

<!-- Specific to this project's dev environment, CI, or deployment -->

### Ollama vision-model tag is `qwen2.5vl:7b` (no hyphen)
- `ollama pull qwen2.5-vl:7b` fails with "pull model manifest: file does not exist". The canonical tag is `qwen2.5vl:7b`.
- Tesseract must be installed at the OS level (`apt-get install tesseract-ocr`) before `pytesseract` works — sudo required, not pip-installable. (Now moot: the champion recipe uses no OCR.)
- Local Python is 3.14 though pyproject pins `>=3.12`; `uv sync` resolves fine.

## Eval Findings (9 examples, local qwen2.5vl:7b)

### Input-mode bench — OCR is a trap once the prompt is good
- **ocr_only = 63.5%** (below the 80% floor): flat OCR destroys spatial layout, killing Vendor/Subtotal/Tax/Total which depend on *where* a number sits.
- **OCR + image** helped a weak prompt (+5pts: fixed dates, tax, category) but ALSO introduced anchoring errors (trusted an OCR digit misread). Once prompt v2 fixed the same fields, image-only matched OCR quality at lower cost → OCR retired.
- **Resolution cliff between 640 and 768px**: 84.1% at ≤640, 90.5% at 768. Below 768 the model misreads small digits (cents, dates). 768 is the cost-optimal resolution.

### Reference-answer scoring gotchas
- Blanks in `Example_Reference_Answers.xlsx` are `None`, NOT `"0.00"` — scorer must keep them distinct (e.g. Costco fuel tax, Uber tax/tip, receipt_21 date are all blank).
- Money cells are stored as numbers (`234`, `8.2`) → compare numerically with tolerance, not string-equal.
- Hard cases that survive a tuned prompt: two-tax-rate receipts (receipt_03), combined-brand vendors ("Office Depot/Office Max"), hotel-folio subtotal/tax (receipt_14), genuine digit misreads (receipt_01 date).

## Dependencies & Gotchas

<!-- Unexpected behavior from libraries, version-specific issues, upgrade notes -->
- `pytesseract` added to deps for the OCR-mode bench; the champion recipe does not use it, but it stays for future input-mode experiments.
