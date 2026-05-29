"""Vendor-agnostic extraction interface.

`extract(model, image_path, prompt_text) -> (rows, usage)`
- `rows`: list[dict] matching `SCHEMA_COLUMNS`, one row per receipt in the image
  (almost always 1 row, but the interface is plural to accommodate future multi-receipt images).
- `usage`: dict with `input_tokens` and `output_tokens` (raw integers, no rounding).
"""

from pathlib import Path


def extract(model: str, image_path: Path, prompt_text: str) -> tuple[list[dict], dict]:
    raise NotImplementedError(
        "Implement one branch per model: 'gpt-4.1-nano', 'gemini-2.5-flash', 'local'."
    )
