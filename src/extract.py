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
from pathlib import Path

import ollama

from . import SCHEMA_COLUMNS

LOCAL_MODEL = "qwen2.5vl:7b"


def _blank_row() -> dict:
    return dict.fromkeys(SCHEMA_COLUMNS, "")


def _parse_rows(text: str) -> list[dict]:
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        return [_blank_row()]
    try:
        obj = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return [_blank_row()]
    return [{c: ("" if obj.get(c) is None else str(obj.get(c, ""))) for c in SCHEMA_COLUMNS}]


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
