# CLAUDE.md

## Project Overview

> Submission for Attom Lab's **Lean AI Challenge**. The deliverable is a natural-language **recipe** (no arbitrary code permitted in the submission) that converts 30 receipt images into a 7-column expense table using one or more allowed vision LLMs. Scoring rewards both extraction quality and cost-efficiency; this repo exists to iterate the recipe against 9 example receipts and ship the winning prose.

| Attribute | Value |
|-----------|-------|
| **Type** | Prompt-engineering contest / Python eval harness |
| **Status** | active — pre-submission iteration |
| **Language** | Python (harness) + natural-language prose (deliverable) |
| **Framework** | pytest + Pillow + pandas/openpyxl; vendor SDKs: `openai`, `google-genai`, `ollama` |

<!-- AUTO-MANAGED: tech-stack -->
## Tech Stack

| Layer | Technology |
|-------|------------|
| Submission artifact | `recipe.md` (prose, no code) + `process-doc.md` (rationale) |
| Iteration harness | Python 3.12 |
| Test runner / eval | pytest |
| Vision LLM SDKs | `openai`, `google-genai`, `ollama` (local pathway) |
| Image preprocessing | Pillow |
| Reference data I/O | pandas + openpyxl (reads `Example_Reference_Answers.xlsx`) |
| Lint / format | ruff |
| Package management | uv (preferred) or pip |
<!-- /AUTO-MANAGED: tech-stack -->

<!-- AUTO-MANAGED: commands -->
## Essential Commands

| Action | Command |
|--------|---------|
| Install deps | `uv sync` (or `pip install -e ".[dev]"`) |
| Run one extraction against one receipt | `uv run python -m src.extract --model gpt-4.1-nano --receipt docs/.../receipt_01.jpg --prompt prompts/v1.md` |
| Run full eval on the 9 examples | `uv run pytest tests/test_recipe.py -v` |
| Score an output CSV vs reference | `uv run python -m src.score outputs/run_NN.csv` |
| Compute cost for a run | `uv run python -m src.cost outputs/run_NN.json` |
| Lint | `ruff check .` |
| Format | `ruff format .` |
| Type check (if mypy added) | `mypy src/` |
<!-- /AUTO-MANAGED: commands -->

## Conventions

| Concern | Pattern |
|---------|---------|
| Naming | snake_case for functions/modules, PascalCase for classes, UPPER_CASE for constants |
| Errors | Raise specific exceptions at boundaries; vendor SDK errors propagate (don't swallow) |
| Imports | Grouped: stdlib → third-party → local (`src.*`); enforced by ruff `I` rules |
| Structure | Flat `src/` package; one concern per module (`extract.py`, `score.py`, `cost.py`) |
| Tests | `tests/test_*.py`, one assertion per behavior, fixture-loaded receipts |
| Prompts | Versioned under `prompts/vN.md`; never edit a shipped version, always create `vN+1.md` |
| Outputs | One timestamped folder per run under `outputs/`, contains the CSV + raw model responses + cost JSON |

## Project-Specific Rules (Contest Constraints)

**These are non-negotiable — they map directly to scoring:**

- **Schema:** Output is exactly 7 columns — `Vendor Name`, `Date`, `Category`, `Subtotal`, `Tax`, `Tip`, `Total`. No extras, no renames.
- **Categories:** Exactly one of: `Meals & Dining`, `Transportation`, `Lodging`, `Office Supplies`, `Fuel`, `Other`. Any other category is wrong.
- **Date format:** MM/DD/YYYY. For hotel folios use checkout date. For parking receipts use departure date.
- **Tax = sales tax only.** NOT regulatory surcharges, service fees, convenience fees, or donations.
- **Tip = gratuity only.** NOT service fees.
- **Blank ≠ $0.00.** Blank means "not shown on receipt". `$0.00` means "explicitly zero on receipt".
- **Vendor Name = business name as printed,** not a description of the business.
- `Subtotal + Tax + Tip` will not always equal `Total`. That is expected — do NOT add validation that forces equality.

**Submission constraint:** The recipe in `recipe.md` must be executable by a human reading it. **No arbitrary code in the recipe.** Code in this repo is for iteration only and is NOT submitted.

## Scoring (drives every decision)

`Final Score = Quality × (Reference Cost ÷ Your Cost)`

- Quality floor: **<80% → score is zero.** Cost optimization is worthless under that.
- Process documentation adjusts the composite by **±10%** — write it well or lose up to 10%.
- Local-model pricing is structurally cheap (`$0.05/$0.20` per M tok, half of GPT-4.1 Nano). A working local recipe has built-in cost advantage.
- Multi-step / multi-model recipes are allowed — use the cheap model for the easy cases and a smarter model only for hard cases if it raises quality past the floor with net-positive ROI.

## Proof Cycle

Think before editing (SAIV — `.claude/rules/thinking-protocol.md`). After EVERY code change, run the proof cycle: lint → test → cost-check. For prompt/recipe changes: run `pytest tests/test_recipe.py` against the 9 examples and compare quality + cost vs. the prior version. Completion claims require evidence — see `.claude/rules/verification.md`.

## Hooks

Active hooks live in `.claude/settings.json`. If a hook blocks you, read the error — don't bypass. `.claude/hooks/` contains the scripts.

## Project State

- **`CONTEXT.md`**: stable project context — mission, ADRs, contest constraints, glossary. Read at session start.
- **`REQUIREMENTS.md`**: work items (current recipe iteration, evaluation tasks, doc-writing tasks).
- **`KNOWLEDGE.md`**: hard-won insights — receipts that broke a prompt, prompt patterns that fixed an edge case, cost surprises.
- **`SESSIONS.md`**: one line per `/wrap` — the running history of what was tried.

Persist long-running context with `/wrap`; recover at session start with `/recover`.

## Autonomous Mode

When running with `--dangerously-skip-permissions`:
- Hooks are your safety net — don't bypass.
- Commit early and often — small atomic commits, reversible changes.
- After each milestone, run `/wrap` to persist decisions to `CONTEXT.md` (ADRs) and insights to `KNOWLEDGE.md` — don't wait for session end.
- Stay conservative — do exactly what was asked, no opportunistic refactors.
- Verify harder — full proof cycle after every change.

<!-- Generated by c2 v0.9.0 on 2026-05-28 -->
