"""Newsletters that parishes upload themselves (GAMEPLAN G1, 03/12/2026).

A parish secretary opens a private link (https://www.parishpress.ie/upload/
#p=<key>&k=<token>), picks the PDF or photos and presses Publish. The page
sends the file to a Google Apps Script web app on Frank's nonprofit Google
account (uploader/apps_script/Code.gs), which checks the per-parish token and
saves it to the "Uploaded by parishes" folder of the Parish Press archive
shared drive as::

    2026-12-03 14-23-05 raphoeparish.pdf      (UTC time, then the parish key)

The harvest jobs copy the last fortnight of that folder into
``_parish_uploads/`` (scripts/fetch_parish_uploads.sh) before ``main.py``
runs. This module then picks, for each parish in the run, the newest upload
made between the Monday before the harvest Sunday and the Saturday after it,
copies it into the raw folder as ``<key>.pdf`` and reports it as an ``ok``
download, so it goes through the same freshness check, mega PDF, OCR, pages
and Drive archive as a scraped newsletter. The parish's own recipe is not
run that week: the parish has told us which file is current.
"""

from __future__ import annotations

import os
import re
import shutil
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_UPLOADS_DIR = REPO_ROOT / "_parish_uploads"
# Shown as the source of an uploaded newsletter. No date in it on purpose:
# the freshness check must read the newsletter, not the upload time.
UPLOAD_SOURCE_URL = "https://www.parishpress.ie/upload/"

UPLOAD_NAME_RE = re.compile(
    r"^(?P<day>\d{4}-\d{2}-\d{2}) (?P<h>\d{2})-(?P<m>\d{2})-(?P<s>\d{2}) "
    r"(?P<key>[a-z0-9_-]{1,80})\.(?P<ext>pdf|jpg|jpeg|png|docx|doc)$"
)

# Uploads from the Monday before the harvest Sunday to the Saturday after it
# count for that Sunday. Harvests only ever target the last Sunday (see
# harvester.config.target_sunday), so a Thursday upload of next Sunday's
# newsletter is used straight away and again by next Sunday's harvest; the
# freshness check still reads the printed date.
WINDOW_BEFORE = timedelta(days=6)
WINDOW_AFTER = timedelta(days=6)


@dataclass(frozen=True)
class ParishUpload:
    key: str
    uploaded_at: datetime  # UTC
    path: Path

    @property
    def ext(self) -> str:
        return self.path.suffix.lower().lstrip(".")


def uploads_dir() -> Path:
    raw = os.environ.get("PARISH_UPLOADS_DIR", "").strip()
    return Path(raw) if raw else DEFAULT_UPLOADS_DIR


def parse_upload_name(name: str) -> tuple[str, datetime] | None:
    m = UPLOAD_NAME_RE.match(name)
    if not m:
        return None
    try:
        when = datetime.strptime(
            f"{m['day']} {m['h']}:{m['m']}:{m['s']}", "%Y-%m-%d %H:%M:%S"
        ).replace(tzinfo=timezone.utc)
    except ValueError:
        return None
    return m["key"], when


def scan_uploads(folder: Path | None = None) -> dict[str, list[ParishUpload]]:
    """All well-named, non-empty uploads in *folder*, newest first per key."""
    folder = folder or uploads_dir()
    found: dict[str, list[ParishUpload]] = {}
    if not folder.is_dir():
        return found
    for path in folder.iterdir():
        if not path.is_file() or path.stat().st_size == 0:
            continue
        parsed = parse_upload_name(path.name)
        if not parsed:
            continue
        key, when = parsed
        found.setdefault(key, []).append(ParishUpload(key, when, path))
    for items in found.values():
        items.sort(key=lambda u: u.uploaded_at, reverse=True)
    return found


def week_window(target: date) -> tuple[date, date]:
    return target - WINDOW_BEFORE, target + WINDOW_AFTER


def upload_for_week(
    uploads: dict[str, list[ParishUpload]], key: str, target: date
) -> ParishUpload | None:
    start, end = week_window(target)
    for upload in uploads.get(key, []):
        if start <= upload.uploaded_at.date() <= end:
            return upload
    return None


def _image_to_pdf(src: Path, dest: Path) -> None:
    from PIL import Image, ImageOps

    with Image.open(src) as img:
        img = ImageOps.exif_transpose(img)
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
        img.save(dest, "PDF", resolution=150.0)


def _docx_to_pdf(src: Path, dest: Path) -> None:
    """Word .docx or old Word .doc (OLE) → PDF; the converter tells them apart by their bytes."""
    import asyncio

    from harvester.replay import _convert_docx_to_pdf_bytes

    dest.write_bytes(asyncio.run(_convert_docx_to_pdf_bytes(src.read_bytes())))


def _looks_like_pdf(path: Path) -> bool:
    with path.open("rb") as fh:
        return b"%PDF-" in fh.read(1024)


OLE_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


def _looks_like_old_word(path: Path) -> bool:
    with path.open("rb") as fh:
        return fh.read(8) == OLE_MAGIC


def copy_upload_as_pdf(upload: ParishUpload, raw_dir: Path) -> tuple[Path, str]:
    """Write the upload to ``raw_dir/<key>.pdf``; return (path, file_type)."""
    from harvester.utils import safe_filename

    raw_dir.mkdir(parents=True, exist_ok=True)
    dest = raw_dir / safe_filename(upload.key, ".pdf")
    if upload.ext == "pdf":
        if not _looks_like_pdf(upload.path):
            raise ValueError("uploaded file is not a PDF")
        shutil.copyfile(upload.path, dest)
        return dest, "pdf"
    if upload.ext in ("jpg", "jpeg", "png"):
        _image_to_pdf(upload.path, dest)
        return dest, "image_to_pdf"
    if upload.ext == "doc" and not _looks_like_old_word(upload.path):
        raise ValueError("uploaded .doc file is not an old Word document")
    _docx_to_pdf(upload.path, dest)
    return dest, "docx_to_pdf"


def _upload_printed_before_week(path: Path, target: date) -> bool:
    """True when the upload's own printed date is before this harvest week."""
    try:
        from harvester.bulletin_freshness import pdf_date_before_harvest_week

        return pdf_date_before_harvest_week(path, target) is not None
    except Exception:
        return False


def take_uploaded_entries(entries: Iterable, target: date, raw_dir: Path,
                          folder: Path | None = None) -> tuple[list, list]:
    """Split *entries* into (entries still to fetch, FetchResults from uploads).

    A parish whose upload cannot be read falls back to its normal recipe, so a
    bad upload never loses a newsletter we could have scraped.
    """
    from harvester.fetcher import FetchResult

    entries = list(entries)
    uploads = scan_uploads(folder)
    if not uploads:
        return entries, []
    remaining: list = []
    results: list = []
    for entry in entries:
        upload = upload_for_week(uploads, entry.key, target)
        if upload is None:
            remaining.append(entry)
            continue
        try:
            dest, file_type = copy_upload_as_pdf(upload, raw_dir)
        except Exception as exc:  # unreadable upload → scrape as usual
            print(f"  ⚠️  Upload for {entry.display_name} could not be read ({exc}); using the recipe.")
            remaining.append(entry)
            continue
        if _upload_printed_before_week(dest, target):
            # 07/12/2026 Inver: a Saturday upload printed 29/11 replaced the
            # recipe, was then left out of the book, and the recipe's own
            # source (MCN) already had 06/12. An old upload must not win.
            print(f"  ⚠️  Upload for {entry.display_name} is an older issue; using the recipe.")
            try:
                dest.unlink()
            except OSError:
                pass
            remaining.append(entry)
            continue
        stamp = upload.uploaded_at.strftime("%Y-%m-%dT%H:%M:%SZ")
        results.append(
            FetchResult(
                key=entry.key,
                display_name=entry.display_name,
                status="ok",
                url=UPLOAD_SOURCE_URL,
                file_path=dest,
                file_type=file_type,
                diagnosis={"source": "parish_upload", "uploaded_at": stamp},
            )
        )
        print(f"  📤 Parish upload: {entry.display_name} ({upload.path.name})")
    return remaining, results
