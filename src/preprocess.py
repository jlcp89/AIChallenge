"""Image preprocessing — the largest cost lever for vision models.

`prepare(image_path, max_side, jpeg_quality) -> bytes`
- Returns JPEG bytes suitable for direct upload to a vision API.
- Pillow `thumbnail` preserves aspect ratio (receipts are typically tall & narrow).
- Receipts are machine-printed; legibility floor is well below quality=100.
"""

from pathlib import Path


def prepare(image_path: Path, max_side: int = 1280, jpeg_quality: int = 85) -> bytes:
    raise NotImplementedError("Pillow: open → thumbnail((max_side, max_side)) → save to BytesIO JPEG.")
