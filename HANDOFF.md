# HANDOFF

**Task:** Add a Tax-only second-opinion step — local Qwen2.5-VL extracts all 7 fields, GPT-4.1 Nano re-decides **Tax only** on receipts where it's ambiguous — and measure net quality gain vs added cost against the champion.

**Context:** Champion is prompt v2 + `qwen2.5vl:7b` @768px (`outputs/champion/`, 90.5%); Tax is the lone weak column at 67% (errors: receipt_03 two-rate, receipt_14 hotel folio, receipt_16 surcharge), and it's the main floor risk for the held-out 21; pricing constants for `gpt-4.1-nano` already exist in `src/__init__.py`, but there is **no `.env`** yet (needs `OPENAI_API_KEY`).

**Tried:** Pure-prompt Tax fixes regressed twice (v3 88.9%, v4 88.9%) because the 7B model is globally prompt-sensitive — so the path forward is a separate model step on Tax, not more prompt rules.

**Next:** Create `.env` with `OPENAI_API_KEY`, wire a `gpt-4.1-nano` branch in `src/extract.py`, then add a cascade that re-asks Nano for Tax only and score it vs `outputs/champion/` on the 9 examples (composite must beat 1365 to be worth it).
