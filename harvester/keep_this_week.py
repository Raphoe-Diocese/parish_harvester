"""Keep a parish's newsletter for this week when a later re-run fails.

A mid-week re-harvest (late pickup, Thursday re-runs) fetches every parish
again. On 03/12/2026 a re-run of 13 dioceses found 13 new parishes but lost
18 that already had the 29/11 newsletter: sites timed out, or had already
moved on to next week's page. This module stops that: if the new attempt
fails, and parish_status shows a file was accepted for this same target week,
and its published PDF (docs/parishes/<diocese>/<key>.pdf) is still there, the
harvest reuses that PDF instead of dropping the parish.

It never applies across weeks: on Sunday the target week is new, so last
week's file is never reused.
"""
from __future__ import annotations

import json
import shutil
from datetime import date
from pathlib import Path

from harvester.config import BASE_DIR, PARISH_STATUS_JSON

PUBLISHED_PARISH_PDFS = BASE_DIR / "docs" / "parishes"
MIN_PDF_BYTES = 2048


def _status_rows(path: Path) -> dict:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    rows = data.get("parishes", data) if isinstance(data, dict) else {}
    return rows if isinstance(rows, dict) else {}


def _published_pdf(key: str, root: Path) -> Path | None:
    for path in sorted(Path(root).glob(f"*/{key}.pdf")):
        try:
            if path.stat().st_size > MIN_PDF_BYTES and path.read_bytes()[:5] == b"%PDF-":
                return path
        except OSError:
            continue
    return None


def keep_this_weeks_good(
    results: list,
    target: date,
    raw_dir: Path,
    status_path: Path = PARISH_STATUS_JSON,
    published_root: Path = PUBLISHED_PARISH_PDFS,
) -> list[str]:
    """Swap failed results for this week's already-published PDF. Returns kept keys."""
    from harvester.fetcher import FetchResult

    rows = _status_rows(status_path)
    week = target.isoformat()
    kept: list[str] = []
    for i, result in enumerate(results):
        if getattr(result, "status", "") == "ok":
            continue
        row = rows.get(result.key)
        # last_pdf_week only moves when a harvest accepts a file, and the
        # published slice is deleted once a parish stops being ok at OCR time,
        # so together they prove an accepted file for this week. The row's
        # outcome itself may already say failed from an earlier re-run.
        if not isinstance(row, dict) or row.get("outcome") == "disabled":
            continue
        if str(row.get("last_pdf_week") or "") != week:
            continue
        source = _published_pdf(result.key, published_root)
        if source is None:
            continue
        raw_dir = Path(raw_dir)
        raw_dir.mkdir(parents=True, exist_ok=True)
        dest = raw_dir / f"{result.key}.pdf"
        shutil.copyfile(source, dest)
        results[i] = FetchResult(
            key=result.key,
            display_name=result.display_name,
            status="ok",
            url=str(row.get("url") or result.url or ""),
            file_path=dest,
            file_type="pdf",
            diagnosis={
                "source": "kept_this_week",
                "kept_from": str(source.relative_to(BASE_DIR)) if source.is_relative_to(BASE_DIR) else str(source),
                "new_attempt_error": str(getattr(result, "error", "") or "")[:300],
            },
        )
        kept.append(result.key)
    return kept
