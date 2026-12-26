"""Skip dioceses whose mega PDF has not changed since their last OCR.

Every late-pickup / one-diocese harvest uploads all 25 mega PDFs, and the
OCR job used to read all 25 again each time. On 01–02/12/2026 the OCR queue
ran eight times overnight (≈55 min each) for eight one-diocese harvests,
burnt Gemini's 500 free reads a day on pages it had already read, and then
overwrote good event lists with "AI unavailable".

``Bulletins/ocr_done.json`` remembers, per diocese, the week and a
fingerprint of the mega PDF that was last turned into pages. The
fingerprint covers the page map, each page's text and the raw bytes of
each page's images. Reuse also requires a receipt for the exact staged
PDF, page map, dated viewer and dated standalone text. A re-stitch with
identical content but different bytes needs a new receipt from a real
OCR run; the per-page OCR cache can still avoid duplicate reads.

    python -m ocr.ocr_done check  DIOCESE WEEK PDF   # exit 0 = unchanged, skip
    python -m ocr.ocr_done record DIOCESE WEEK PDF   # after pages were written
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from scripts.verify_ocr_sources import candidate_is_bound

REPO_ROOT = Path(__file__).resolve().parent.parent
RECORD_PATH = REPO_ROOT / "Bulletins" / "ocr_done.json"
VIEWER_DIR = REPO_ROOT / "docs" / "bulletins"
FINGERPRINT_VERSION = "1"
MOST_TRIES = 3


def mega_fingerprint(pdf_path: str | Path) -> str | None:
    """Hash of the page map + every page's text and image bytes, or None."""
    try:
        import pymupdf
    except ImportError:
        return None
    pdf_path = Path(pdf_path)
    sha = hashlib.sha256(f"v{FINGERPRINT_VERSION}\n".encode())
    index = pdf_path.with_suffix(".pages.json")
    if index.is_file():
        try:
            parishes = json.loads(index.read_text(encoding="utf-8")).get("parishes")
        except (OSError, ValueError):
            parishes = None
        sha.update(json.dumps(parishes, sort_keys=True).encode())
    try:
        doc = pymupdf.open(str(pdf_path))
    except Exception:
        return None
    try:
        sha.update(f"pages={doc.page_count}\n".encode())
        seen: dict[int, str] = {}
        for page in doc:
            rect = page.rect
            sha.update(f"\f{rect.width:.1f}x{rect.height:.1f}r{page.rotation}\n".encode())
            sha.update((page.get_text("text") or "").encode("utf-8", "replace"))
            for image in page.get_images(full=True):
                xref = image[0]
                digest = seen.get(xref)
                if digest is None:
                    try:
                        digest = hashlib.sha256(doc.xref_stream_raw(xref) or b"").hexdigest()
                    except Exception:
                        digest = "unreadable"
                    seen[xref] = digest
                sha.update(f"\nimg {image[2]}x{image[3]} {digest}".encode())
    except Exception:
        return None
    finally:
        doc.close()
    return sha.hexdigest()


def _load() -> dict:
    try:
        data = json.loads(RECORD_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def unchanged(diocese: str, week: str, pdf_path: str | Path) -> bool:
    """True when this week's pages already came from an identical PDF."""
    row = (_load().get("dioceses") or {}).get(diocese) or {}
    if row.get("week") != week or not row.get("fingerprint"):
        return False
    pdf = Path(pdf_path)
    if pdf.name != f"{diocese}_mega_bulletin.pdf":
        return False
    try:
        edition = json.loads(pdf.with_suffix(".pages.json").read_text(encoding="utf-8")).get("date")
    except (OSError, ValueError, AttributeError):
        return False
    if edition != week or not candidate_is_bound(pdf, VIEWER_DIR):
        return False
    return mega_fingerprint(pdf) == row["fingerprint"]


def record(diocese: str, week: str, pdf_path: str | Path) -> None:
    fingerprint = mega_fingerprint(pdf_path)
    if not fingerprint:
        return
    # A picture that nobody can read says so on its page. After this many runs with the same newsletters the diocese is not read again for it.
    data = _load()
    rows = data.setdefault("dioceses", {})
    waiting = data.setdefault("waiting", {})
    before = waiting.get(diocese) or {}
    tries = 1 + (int(before.get("tries") or 0) if (before.get("week"), before.get("fingerprint")) == (week, fingerprint) else 0)
    waiting.pop(diocese, None)
    if waits_for_a_reader(diocese, week) and tries < MOST_TRIES:
        rows.pop(diocese, None)  # the next run reads what this one had no reader or no time for
        waiting[diocese] = {"week": week, "fingerprint": fingerprint, "tries": tries}
        _save(data)
        return
    rows[diocese] = {
        "week": week,
        "fingerprint": fingerprint,
        "ocr_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "run_id": os.environ.get("GITHUB_RUN_ID", ""),
    }
    data["dioceses"] = dict(sorted(rows.items()))
    _save(data)


def _save(data: dict) -> None:
    RECORD_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = RECORD_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, RECORD_PATH)


def waits_for_a_reader(diocese: str, week: str) -> bool:
    """Does the diocese's text say of a picture that it was not read, or not all of it?"""
    from ocr.picture_words import NOT_READ
    from ocr.sparse_page_ocr import CUT_NOTE, PART_NOTE, UNREAD_NOTE

    try:
        text = (VIEWER_DIR / f"{diocese}-{week}-ocr.html").read_text(encoding="utf-8")
    except OSError:
        return False
    return any(note in text for note in (NOT_READ, PART_NOTE, UNREAD_NOTE, CUT_NOTE))


def main(argv: list[str]) -> int:
    if len(argv) != 4 or argv[0] not in {"check", "record"}:
        print(__doc__)
        return 2
    action, diocese, week, pdf = argv
    if action == "check":
        return 0 if unchanged(diocese, week, pdf) else 1
    record(diocese, week, pdf)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
