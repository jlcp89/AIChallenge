# Project Context: AIChallenge

*Last updated: 2026-05-28. Updated by `/wrap` when project-level context changes (architecture decisions, conventions, domain language). Day-to-day work goes to `REQUIREMENTS.md`, not here.*

## Mission

Win Attom Lab's **Lean AI Challenge**. The contest converts 30 machine-printed receipt images into a 7-column expense table. Submission is a natural-language **recipe** + **process documentation**. Scoring: `Quality × (Reference Cost ÷ Your Cost)` with an 80% quality floor and ±10% doc adjustment. The repo's only purpose is to iterate the recipe against 9 example receipts and ship the winning prose.

## Stakeholders

- **Primary user**: jlcarrillop89@gmail.com (sole contestant)
- **Evaluator**: Attom Lab — runs the submitted recipe against the 21 held-out receipts

## Domain Language

<!-- Maintained by /grill — terms specific to this contest, with aliases to avoid. -->

**Recipe**: the natural-language instructions that constitute the submission. Lives in `recipe.md`. A person reading it must be able to execute it by hand using the chosen model(s)' API or interface. _Avoid_: "prompt", "script", "pipeline" — those imply code; the recipe is prose.

**Champion**: the current best-scoring recipe + model combination on the 9 example receipts. Lives in `outputs/champion/`. A candidate run only replaces the champion if it beats the champion's `Quality × (RefCost / YourCost)`.

**Quality**: cell-level binary correctness across 30 receipts × 7 fields = 210 cells. NOT a fuzzy metric. _Avoid_: "accuracy" (overloaded), "score" (means the final composite, not quality).

**Reference Cost**: the cost of running Attom Lab's reference recipe on the 30 receipts. Sets the denominator in the cost ratio. The repo does NOT know this value; only Attom Lab does. Treat your cost as something to minimize without overspending below the quality floor. _Avoid_: thinking "lower cost is better" — only "lower cost at this quality floor" is better.

**Held-out 21**: the 21 receipts evaluators run the submitted recipe against. Never seen by the contestant. Building margin to the 80% floor on the 9 examples is how we hedge against these.

## Architecture Decisions

### ADR-001: Python + pytest as the iteration harness language
- **Status**: accepted (2026-05-28)
- **Context**: The submission is natural-language prose, but iterating the recipe requires repeatedly running candidate prompts against the 9 example receipts, diffing model output against `Example_Reference_Answers.xlsx`, and computing cost. Need first-class SDKs for all 3 allowed model paths (OpenAI GPT-4.1 Nano, Google Gemini 2.5 Flash, Ollama local), image preprocessing (Pillow), and spreadsheet I/O (pandas + openpyxl). Alternatives considered: TypeScript/Bun (less mature LLM eval ecosystem, especially Ollama integration), no-code manual iteration (much slower loop, likely loses the contest).
- **Decision**: Python 3.12 with uv for env management, ruff for lint/format, pytest as both the test runner AND the eval harness, vendor SDKs `openai` / `google-genai` / `ollama`, Pillow for image preprocessing, pandas+openpyxl for the reference xlsx.
- **Consequences**: The harness is throwaway — not graded, not submitted. Keep `src/` small (~300 LOC target). The Python code MUST NOT leak into `recipe.md`; the recipe is prose only.

### ADR-002: Per-cell binary quality, not aggregate
- **Status**: accepted (2026-05-28)
- **Context**: A single aggregate accuracy number masks per-column regressions. The held-out 21 receipts will have a different field-error distribution than the 9 examples; tuning aggregate score on dev is the most likely overfit mode.
- **Decision**: `src/score.py` computes per-column accuracy AND per-receipt accuracy. The run report shows both. Promotion to champion requires the candidate to beat the champion on `Quality × (RefCost / YourCost)` AND not regress any column by more than 1 cell on the 9 examples.
- **Consequences**: More verbose run reports; slightly more eval code. Worth it — this is the single biggest overfit guard.

### ADR-003: Versioned prompt files, never edited in place
- **Status**: accepted (2026-05-28)
- **Context**: Mid-contest, comparing "the prompt I had two days ago" against "the prompt I have now" is the most common diagnostic move. In-place edits erase that history.
- **Decision**: Prompts live under `prompts/vN.md`. Shipped versions are immutable. New iterations create `prompts/vN+1.md`. The currently-submitted recipe is `recipe.md` at the repo root, separate from prompts/.
- **Consequences**: A growing `prompts/` directory. Acceptable — small markdown files.

## Constraints & Non-Negotiables

- **No arbitrary code in the submission.** The deliverable is prose. Python code is for iteration only.
- **Output schema is exactly 7 columns:** Vendor Name, Date, Category, Subtotal, Tax, Tip, Total. No extras, no renames.
- **Categories are exactly 6:** Meals & Dining, Transportation, Lodging, Office Supplies, Fuel, Other.
- **Date format MM/DD/YYYY** with hotel-checkout / parking-departure date rules.
- **Tax = sales tax only.** NOT regulatory surcharges, service fees, convenience fees, donations.
- **Tip = gratuity only.** NOT service fees.
- **Blank ≠ $0.00.** Blank = not on receipt; $0.00 = explicitly shown as zero. The scorer MUST distinguish.
- **Cost computation uses contest pricing** (`$0.10/$0.40`, `$0.30/$2.50`, `$0.05/$0.20` per M tokens), NOT vendor real-world prices.
- **`outputs/champion/` is read-only by hooks.** Never overwrite the champion without an explicit promotion ceremony.

## ADR Archive

<!-- Superseded ADRs compressed to one-line summaries. -->
