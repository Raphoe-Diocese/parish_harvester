"""Reuse slow PDF reads inside one OCR run (02/12/2026).

One diocese goes through ``convert_bulletin.py`` and then
``generate_bulletin_pages.py`` — two processes that read the same mega PDF.
Before this cache the embedded text of every page was extracted 4–6 times
per diocese, and smashed image pages were rendered and read by Tesseract
twice (once in convert, again when the viewer was polished).

Results are keyed by the PDF's content hash, so a changed PDF is never
served old text. The cache is **off** unless ``OCR_PAGE_CACHE_DIR`` is set
(the OCR workflow sets it to a folder in the runner's temp space, which
is thrown away when the job ends). Harvest and tests run uncached.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Callable

CACHE_VERSION = "1"
_DIGESTS: dict[tuple[str, int, int], str] = {}
_MEMO: dict[tuple[str, str, str], str] = {}


def cache_dir() -> Path | None:
    raw = (os.environ.get("OCR_PAGE_CACHE_DIR") or "").strip()
    return Path(raw) if raw else None


def pdf_digest(pdf_path: str | Path) -> str | None:
    try:
        path = Path(pdf_path).resolve()
        stat = path.stat()
    except OSError:
        return None
    key = (str(path), stat.st_mtime_ns, stat.st_size)
    digest = _DIGESTS.get(key)
    if digest is None:
        sha = hashlib.sha256()
        try:
            with path.open("rb") as handle:
                for block in iter(lambda: handle.read(1 << 20), b""):
                    sha.update(block)
        except OSError:
            return None
        digest = sha.hexdigest()
        _DIGESTS[key] = digest
    return digest


def cached_pdf_result(kind: str, pdf_path: str | Path, extra: str, compute: Callable[[], Any]) -> Any:
    """Return ``compute()``, remembered per PDF content when the cache is on.

    Values must be JSON-serialisable. Each call gets a fresh copy, so a
    caller that edits the lists it gets back cannot change the cache.
    """
    folder = cache_dir()
    if folder is None:
        return compute()
    digest = pdf_digest(pdf_path)
    if digest is None:
        return compute()
    memo_key = (kind, digest, extra)
    raw = _MEMO.get(memo_key)
    disk_path = folder / f"{kind}-v{CACHE_VERSION}-{digest[:32]}-{hashlib.sha1(extra.encode()).hexdigest()[:12]}.json"
    if raw is None:
        try:
            raw = disk_path.read_text(encoding="utf-8")
        except OSError:
            raw = None
    if raw is None:
        value = compute()
        try:
            raw = json.dumps(value)
        except (TypeError, ValueError):
            return value
        try:
            folder.mkdir(parents=True, exist_ok=True)
            tmp = disk_path.with_suffix(f".{os.getpid()}.tmp")
            tmp.write_text(raw, encoding="utf-8")
            os.replace(tmp, disk_path)
        except OSError:
            pass
    _MEMO[memo_key] = raw
    return json.loads(raw)
