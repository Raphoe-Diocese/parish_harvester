"""Never replace a parish's current-week newsletter with an older or undated file.

14/12/2026 (Frank): a late pickup replaced correct 13/12/2026 Ossory
newsletters with a January 2025 issue (Ballyhale), the 17/03/2026 St Patrick's
Day issue (Thomastown) and a parish accounts page (Mooncoin). parish_status
said "ok" with no bulletin_date, so no date guard fired.

Rule. When parish_status already shows an accepted file for *this* harvest
week (``last_pdf_week``) and that file is still on disk, a newly fetched file
replaces it only when it is

  * the same issue (same file or same text), or
  * a newsletter whose printed issue date the harvester can read, inside this
    harvest week, and not older than the current file's own printed date.

Anything else (older issue, no readable issue date, a website error page, an
archive landing page) is rejected: the current file is kept and the reason is
written to the report row (``kept_current``) and parish_status. With no
current-week file yet, nothing changes: the new file is judged by the usual
freshness gates only.

The issue date is read by ``bulletin_freshness.saved_bulletin_issue_date``,
the same reader every other freshness check uses.
"""
from __future__ import annotations

import shutil
from datetime import date
from pathlib import Path

from harvester.config import BASE_DIR, CURRENT_DIR, PARISH_STATUS_JSON
from harvester.keep_this_week import (
    PUBLISHED_PARISH_PDFS,
    _published_pdf,
    _status_rows,
    is_archive_landing_page,
)

REJECT_DIRNAME = "_rejected_by_guard"


def _existing_current_file(row: dict, key: str, target: date, current_dir: Path, published_root: Path) -> Path | None:
    """The file already accepted for *target*'s week, or None."""
    from harvester.report import _copy_dated_this_week, _same_file_as, _saved_copies

    copies = _saved_copies(Path(current_dir), key)
    proof = _same_file_as(row, copies) or _copy_dated_this_week(row, copies, target)
    if proof is not None:
        return proof
    # Same trust as keep_this_week: last_pdf_week only moves when a harvest
    # accepts a file, and the published slice is removed when a parish stops
    # being ok, so a published copy is the accepted file.
    published = _published_pdf(key, published_root)
    if published is not None and not is_archive_landing_page(published):
        return published
    return None


def _same_issue(candidate: Path, row: dict, existing: Path) -> bool:
    from harvester.bulletin_freshness import pdf_sha256, pdf_text_sha256

    digest = pdf_sha256(candidate)
    text_digest = pdf_text_sha256(candidate)
    for sha, text_sha in (
        (row.get("last_pdf_sha256"), row.get("last_pdf_text_sha256")),
        (pdf_sha256(existing), pdf_text_sha256(existing)),
    ):
        if digest and sha and digest == sha:
            return True
        if text_digest and text_sha and text_digest == text_sha:
            return True
    return False


def refusal_for_candidate(
    candidate: Path, existing: Path, row: dict, target: date, url: str | None
) -> tuple[str, str, date | None] | None:
    """(reason_code, human detail, printed issue date) when *candidate* must not
    replace *existing*; None when it may."""
    from harvester.bulletin_freshness import old_issue_for_mega, saved_bulletin_issue_date
    from harvester.report import _pdf_error_page_reason

    if _same_issue(candidate, row, existing):
        return None
    error = _pdf_error_page_reason(candidate)
    if error:
        return "not_a_newsletter", error, None
    if is_archive_landing_page(candidate):
        return "not_a_newsletter", "a website page listing many dated issues, not one newsletter", None
    found, _way = saved_bulletin_issue_date(candidate, target=target, url=url or None)
    if found is None:
        old = old_issue_for_mega(candidate, target)
        if old is not None:
            return "older_issue", f"printed issue date {old.isoformat()} is before this week", old
        return "no_issue_date", "no readable printed issue date", None
    current, _ = saved_bulletin_issue_date(existing, target=target)
    if current is not None and found < current:
        return "older_issue", f"printed issue date {found.isoformat()} is older than the current file's {current.isoformat()}", found
    return None


def guard_current_newsletters(
    results: list,
    target: date,
    raw_dir: Path,
    status_path: Path = PARISH_STATUS_JSON,
    current_dir: Path = CURRENT_DIR,
    published_root: Path = PUBLISHED_PARISH_PDFS,
) -> list[dict]:
    """Swap an unfit new file for the current-week file already accepted.

    Returns one record per parish kept (also stored in the swapped result's
    ``diagnosis["kept_current_guard"]`` so the report row shows it).
    """
    from harvester.fetcher import FetchResult

    rows = _status_rows(status_path)
    week = target.isoformat()
    kept: list[dict] = []
    for i, result in enumerate(results):
        path = getattr(result, "file_path", None)
        if getattr(result, "status", "") != "ok" or getattr(result, "is_stale", False) or not path:
            continue
        diag = getattr(result, "diagnosis", None)
        if isinstance(diag, dict) and diag.get("source") == "kept_this_week":
            continue
        path = Path(path)
        row = rows.get(result.key)
        if not path.is_file() or not isinstance(row, dict) or row.get("outcome") == "disabled":
            continue
        if str(row.get("last_pdf_week") or "") != week:
            continue
        existing = _existing_current_file(row, result.key, target, current_dir, published_root)
        if existing is None:
            continue
        try:
            if existing.resolve() == path.resolve():
                continue
        except OSError:
            continue
        verdict = refusal_for_candidate(path, existing, row, target, getattr(result, "url", "") or "")
        if verdict is None:
            continue
        code, detail, printed = verdict
        raw_dir = Path(raw_dir)
        reject_dir = raw_dir / REJECT_DIRNAME
        reject_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, reject_dir / f"{result.key}.pdf")
        dest = raw_dir / f"{result.key}.pdf"
        shutil.copyfile(existing, dest)
        record = {
            "reason": code,
            "detail": detail,
            "rejected_url": str(getattr(result, "url", "") or ""),
            "rejected_issue_date": printed.isoformat() if printed else None,
            "kept_from": str(existing.relative_to(BASE_DIR)) if existing.is_relative_to(BASE_DIR) else str(existing),
            "week": week,
        }
        results[i] = FetchResult(
            key=result.key,
            display_name=result.display_name,
            status="ok",
            url=str(row.get("url") or result.url or ""),
            file_path=dest,
            file_type="pdf",
            diagnosis={"source": "kept_current_guard", "kept_current_guard": record},
        )
        kept.append({"key": result.key, **record})
    return kept
