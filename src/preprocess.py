"""Image preprocessing — the largest cost lever for vision models.

`prepare(image_path, max_side, jpeg_quality) -> bytes`
- Returns JPEG bytes suitable for direct upload to a vision API.
- Pillow `thumbnail` preserves aspect ratio (receipts are typically tall & narrow).
- Receipts are machine-printed; legibility floor is well below quality=100.

`ocr_text(image_path) -> str`
- Tesseract OCR transcription. An *input transform* (allowed in the recipe),
  not answer-derivation. Used to bench OCR-assisted input modes.
"""

import io
from pathlib import Path

import pytesseract
from PIL import Image, ImageOps


def prepare(image_path: Path, max_side: int = 1280, jpeg_quality: int = 85) -> bytes:
    with Image.open(image_path) as img:
        upright = ImageOps.exif_transpose(
            img
        )  # honor Orientation tag — phone photos arrive rotated
        rgb = upright.convert("RGB")
        rgb.thumbnail((max_side, max_side))  # downscale-only: never upscales below-max_side images
        buf = io.BytesIO()
        rgb.save(buf, format="JPEG", quality=jpeg_quality)
        return buf.getvalue()


def ocr_text(image_path: Path) -> str:
    with Image.open(image_path) as img:
        return pytesseract.image_to_string(img).strip()
