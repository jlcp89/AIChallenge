"""Promotion ceremony — snapshot a MEASURED run into `outputs/champion/`.

The champion is never re-derived at promotion time: it is copied from an
existing run directory (rows.csv + result.json) so the champion artifact is
byte-identical to something that actually ran. `outputs/champion/` is
deny-guarded; run this yourself:
    uv run python -m src.promote outputs/run_<id>/
"""

import json
import shutil
import sys
from pathlib import Path

from .cascade import VARIANT_PROMPT, real_composite

REPO = Path(__file__).resolve().parent.parent
CHAMPION_DIR = REPO / "outputs" / "champion"
STAGE1_PROMPT = REPO / "prompts" / "v2.md"


def main(run_dir: Path) -> None:
    result = json.loads((run_dir / "result.json").read_text())
    n = len(result["per_receipt"])
    meta = {
        "promoted_from": run_dir.name,
        "design": result["design"],
        "model": "qwen2.5vl:7b",
        "model_digest": result["model_digest"],
        "stage1_input": result.get("stage1_input", "unknown"),
        "quality": result["quality"],
        "vendor_exact_case": result.get("vendor_exact_case"),
        "cost_usd_9examples": result["cost_usd"],
        "cost_per_receipt": result["cost_usd"] / n,
        "composite_real": real_composite(result["quality"], result["cost_usd"], n),
        "per_column": result["per_column"],
        "per_receipt": result["per_receipt"],
        "errors": result["errors"],
        "flags": result["flags"],
        "local_usage": result["local_usage"],
        "adjudicator_usage": result["adjudicator_usage"],
    }
    CHAMPION_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy(run_dir / "rows.csv", CHAMPION_DIR / "rows.csv")
    (CHAMPION_DIR / "champion.json").write_text(json.dumps(meta, indent=2, default=str))
    shutil.copy(STAGE1_PROMPT, CHAMPION_DIR / "prompt.md")
    tax_prompt = REPO / "prompts" / VARIANT_PROMPT.get(result.get("variant", "a"), "tax_v4.md")
    shutil.copy(tax_prompt, CHAMPION_DIR / "tax_prompt.md")
    print(
        f"CHAMPION promoted from {run_dir.name}: quality={result['quality']:.2%} "
        f"cost(9ex)=${result['cost_usd']:.6f} composite={meta['composite_real']:.3f}"
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
