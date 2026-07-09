# HANDOFF

**Task:** Submission is feature-complete and review-hardened — remaining work is pre-submission verification and the portal submission itself (deadline July 31, 2026).

**Context:** Champion (promoted 2026-07-08, `outputs/champion/`): native image bytes (zero preprocessing) + prompt v2 verbatim + Tax-only second-opinion cascade A′ on local `qwen2.5vl:7b` pinned to digest `5ced39dfa4ba…` — **93.65% quality (Tax 100%), $0.000108/receipt, real composite 2.059**, two byte-identical runs. `recipe.md` + `process-doc.md` rewritten to measured truth and hardened by a 4-lens adversarial review (13 confirmed findings fixed: digest-mismatch fallback, §4/§6 arithmetic reconciled to pinned-blob numbers, compliance case for human transcription argued explicitly, token-level cost arithmetic added). Harness: full-set scorer, 36 unit tests incl. a byte-fidelity test pinning recipe.md's prompt blocks to `load_prompt()` output.

**Tried:** June numbers (90.5% champion, 95.24% cascade) are RETIRED — the model tag moved blobs (see KNOWLEDGE.md); cascade variant B and the Nano adjudicator are measured/projected-dominated and dead; resolution is no longer a cost lever (token counts resolution-invariant on the pinned blob).

**Next:** (1) Optional: one throttled end-to-end rerun as final pre-submission verification plus `pytest -m slow` for the live gate. (2) Fill the portal template at https://contest-portal-u7in.onrender.com/ from recipe.md + process-doc.md before July 31, 11:59 PM ET. (3) If the upstream tag moves again before submission, re-verify and re-pin the digest. (4) Run /wrap to log this session in SESSIONS.md (not hand-edited per its header).
