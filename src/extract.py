"""Vendor-agnostic extraction interface.

`extract(model, image_path, prompt_text) -> (rows, usage)`
- `rows`: list[dict] matching `SCHEMA_COLUMNS`, one row per receipt in the image
  (almost always 1 row, but the interface is plural to accommodate future multi-receipt images).
- `usage`: dict with `input_tokens` and `output_tokens` (raw integers, no rounding).

`extract_local(prompt_text, image_bytes, ocr_text, model)` is the bench primitive:
it supports the four input modes (image only / image + OCR / OCR only) by passing
`image_bytes` and/or `ocr_text`. Token counts come straight from Ollama's
`prompt_eval_count` / `eval_count`.
"""

import json
import re
from pathlib import Path

import ollama

from . import SCHEMA_COLUMNS

LOCAL_MODEL = "qwen2.5vl:7b"
MONEY_COLUMNS = {"Subtotal", "Tax", "Tip", "Total"}
_DATE_RE = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{2}|\d{4})$")


def _blank_row() -> dict:
    return dict.fromkeys(SCHEMA_COLUMNS, "")


def _normalize(column: str, value: str) -> str:
    """Deterministic output handling, exactly as the recipe words it for a person:
    dates → two-digit month/day + four-digit year (prepend 20 to a short year);
    money → strip currency symbols, two decimals. Blank stays blank."""
    value = value.strip()
    if not value:
        return value
    if column == "Date":
        m = _DATE_RE.match(value)
        if m:
            mm, dd, yy = m.groups()
            return f"{int(mm):02d}/{int(dd):02d}/{yy if len(yy) == 4 else '20' + yy}"
        return value
    if column in MONEY_COLUMNS:
        try:
            return f"{float(value.replace('$', '').replace(',', '')):.2f}"
        except ValueError:
            return value
    return value


def _parse_rows(text: str) -> list[dict]:
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        return [_blank_row()]
    try:
        obj = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return [_blank_row()]
    return [
        {
            c: _normalize(c, "" if obj.get(c) is None else str(obj.get(c, "")))
            for c in SCHEMA_COLUMNS
        }
    ]


def model_digest(model: str = LOCAL_MODEL) -> str:
    """Digest of the local model blob — recorded per run since the June→July
    qwen2.5vl:7b re-pull silently changed quality (90.5% → 87.3%)."""
    try:
        return next((m.digest for m in ollama.list().models if m.model == model), "unknown")
    except Exception:
        return "unavailable"


def extract_local(
    prompt_text: str,
    image_bytes: bytes | None = None,
    ocr_text: str | None = None,
    model: str = LOCAL_MODEL,
) -> tuple[list[dict], dict]:
    content = prompt_text
    if ocr_text is not None:
        content += "\n\nOCR-extracted text of the receipt:\n" + ocr_text
    message: dict = {"role": "user", "content": content}
    if image_bytes is not None:
        message["images"] = [image_bytes]
    resp = ollama.chat(model=model, messages=[message], format="json", options={"temperature": 0})
    rows = _parse_rows(resp["message"]["content"])
    usage = {
        "input_tokens": resp.get("prompt_eval_count", 0),
        "output_tokens": resp.get("eval_count", 0),
    }
    return rows, usage


def extract(model: str, image_path: Path, prompt_text: str) -> tuple[list[dict], dict]:
    if model in ("local", LOCAL_MODEL):
        from .preprocess import prepare

        return extract_local(prompt_text, image_bytes=prepare(image_path), model=LOCAL_MODEL)
    raise NotImplementedError(f"Only the local pathway is wired; got model={model!r}.")
