---
paths:
  - "src/**"
  - "tests/**"
  - "**/*.py"
  - "pyproject.toml"
---

# Toolchain Quick Reference

Single lookup table for all project commands. No searching across files.

## Commands

| Concern | Command | Notes |
|---------|---------|-------|
| Install deps | `uv sync` | First run; also after editing `pyproject.toml` |
| Lint | `ruff check .` | Run after every code change |
| Format | `ruff format .` | Run before commit |
| Format check | `ruff format --check .` | Read-only — use in CI / proof cycle |
| Test (all) | `uv run pytest` | Runs the 9-receipt eval + unit tests |
| Test (one receipt) | `uv run pytest -k receipt_01` | Filter by parametrized id |
| Test (edge cases only) | `uv run pytest -m edge_case` | Use marker subsets |
| Extract one receipt | `uv run python -m src.extract --model <m> --receipt <path> --prompt prompts/vN.md` | Ad-hoc single-shot |
| Score a run | `uv run python -m src.score outputs/run_<id>/rows.csv` | Diffs vs reference xlsx |
| Compute cost | `uv run python -m src.cost outputs/run_<id>/raw_responses.jsonl` | Uses contest pricing |
| Type check (optional) | `mypy src/` | Only if mypy is configured |
| Secret scan | `bash .claude/hooks/scan-secrets.sh` | Pre-commit hook |

## Stack

| Aspect | Value |
|--------|-------|
| Language | Python 3.12 |
| Framework | pytest (eval) + Pillow + pandas/openpyxl + vendor SDKs (`openai`, `google-genai`, `ollama`) |
| Test runner | pytest |
| Formatter | ruff format |
| Linter | ruff check |
| Package manager | uv (preferred) or pip |

## Config Files

| File | Purpose |
|------|---------|
| `pyproject.toml` | Project metadata, dependencies, ruff config, pytest config |
| `.env` (gitignored) | `OPENAI_API_KEY`, `GEMINI_API_KEY`, `OLLAMA_BASE_URL` |
| `prompts/vN.md` | Versioned prompt iterations — never edit a shipped version |
| `outputs/run_<id>/` | Per-run artifacts (CSV, raw JSONL, cost JSON, metadata) |
| `outputs/champion/` | Current best run — regression target |
| `recipe.md` | THE submission artifact (prose recipe) |
| `process-doc.md` | THE submission rationale |
