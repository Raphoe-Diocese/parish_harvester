"""Saved vision reads, so a page is never sent to a free AI reader twice.

03/12/2026: Gemini's 500 free requests a day and Groq's 200,000 tokens a
day were used up after one diocese, because every OCR run (seven on
02/12) sent the same scanned pages again. A page image is keyed by the
sha256 of its pixels; a read is kept for KEEP_DAYS days in
``Bulletins/ocr_vision_cache.json`` (committed with the other OCR state).
"""

from __future__ import annotations

import hashlib
import json
from datetime import date, timedelta
from pathlib import Path

from ocr.second_look import MISSING_IN_A_ROW

STATE_REL = Path("Bulletins") / "ocr_vision_cache.json"
KEEP_DAYS = 14
# A read from one of these is plain OCR: an AI reader is tried first when
# it has allowance left, and the saved plain read is the fallback.
WEAK_READERS = ("OCR.space",)


def image_key(image) -> str:
    rgb = image.convert("RGB") if getattr(image, "mode", "RGB") != "RGB" else image
    digest = hashlib.sha256()
    digest.update(f"{rgb.size[0]}x{rgb.size[1]}".encode())
    digest.update(rgb.tobytes())
    return digest.hexdigest()


def _path(root: Path) -> Path:
    return root / STATE_REL


def load(root: Path) -> dict:
    try:
        data = json.loads(_path(root).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save(root: Path, data: dict, today: date | None = None) -> None:
    cutoff = ((today or date.today()) - timedelta(days=KEEP_DAYS)).isoformat()
    kept = {k: v for k, v in data.items() if isinstance(v, dict) and str(v.get("saved", "")) >= cutoff}
    path = _path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(kept, ensure_ascii=False, sort_keys=True, indent=0) + "\n", encoding="utf-8")


def is_weak(entry: dict) -> bool:
    plain = any(name in str(entry.get("reader", "")) for name in WEAK_READERS)
    return plain or cut_off(entry) or int(entry.get("missing") or 0) >= MISSING_IN_A_ROW


def cut_off(entry: dict) -> bool:
    """Groq answers with 950 tokens at most, and nobody asked it until 25/12/2026 whether that was the end of the page. A long answer of its
    is taken for half a page: another reader is asked, and it only stands when there is none."""
    return "Groq" in str(entry.get("reader", "")) and sum(len(line) for line in entry.get("lines") or []) >= 2400


def remember(
    data: dict, key: str, lines: list[str], reader: str, today: date | None = None,
    missing: int | None = None, asked: set[str] | None = None,
) -> None:
    """*missing*: the words in a row that the plain reader found and *lines* have not (``second_look``). *asked*: who has read this picture."""
    if not lines:
        return  # an empty answer is not worth keeping
    old = data.get(key)
    if old and not is_weak(old) and any(name in reader for name in WEAK_READERS):
        return  # never replace an AI read with plain OCR
    data[key] = {"lines": list(lines), "reader": reader, "saved": (today or date.today()).isoformat()}
    if missing is not None:
        data[key]["missing"] = missing
    if asked:
        data[key]["asked"] = sorted(asked)
