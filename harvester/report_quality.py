"""Reject non-bulletin diocesan directory pages mislabelled as HTML PDFs.

Only blocks known diocese *directory* HTML captures, not actual downloadable
PDFs or genuine parish newsletter articles. Used at harvest and mega stitch.
"""
from __future__ import annotations

from urllib.parse import urlparse
from datetime import date, timedelta
from pathlib import Path
import re

_DIOCESE_DIRECTORY_HOSTS = {
    "cashel-emly.ie",
    "clonfertgalway.ie",
    "achonryelphin.ie",
    "killaladiocese.org",
    "dioceseofmeath.ie",
}
_DIRECTORY_PATH = re.compile(
    r"(?:/map-of-parishes/?$|/parishes-ministries/parish-details/?"
    r"|/parish-details/?|/parishes/?$|/parish/[^/]+/?$)",
    re.IGNORECASE,
)


def is_directory_html_result(row: dict) -> bool:
    """True for generic diocese parish directory pages printed as a PDF."""
    if str(row.get("file_type") or "").lower() not in {"html_render", "html_to_pdf"}:
        return False
    url = str(row.get("url") or "")
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower().removeprefix("www.")
    if host not in _DIOCESE_DIRECTORY_HOSTS:
        return False
    return bool(_DIRECTORY_PATH.search(parsed.path))


def reject_directory_downloads(report: dict) -> int:
    """Move counterfeit HTML directory PDFs from downloaded to failed.

    Preserve audit evidence and exclude files from later mega stitch. Does not
    delete documents or suppress any genuine parish PDF hosted by a diocese.
    """
    good = []
    rejected = []
    for row in report.get("downloaded") or []:
        if not isinstance(row, dict) or not is_directory_html_result(row):
            good.append(row)
            continue
        rejected.append({
            "parish": row.get("parish"),
            "display_name": row.get("display_name"),
            "url": row.get("url"),
            "error": "Diocesan parish-directory HTML is not a weekly bulletin",
            "reason": "directory_html_false_positive",
        })
    if not rejected:
        return 0
    report["downloaded"] = good
    report.setdefault("failed", []).extend(rejected)
    summary = report.setdefault("summary", {})
    summary["downloaded"] = len(good)
    summary["failed"] = len(report["failed"])
    summary["directory_html_rejected"] = len(rejected)
    return len(rejected)


def _redate_to_target(row: dict, target: date, printed: str) -> None:
    """A proved range bulletin is this Sunday's: keep the printed end date aside."""
    row["issue_range_end"] = printed
    row["bulletin_date"] = target.isoformat()
    row["bulletin_date_uk"] = target.strftime("%d/%m/%Y")


def reject_future_dated_downloads(
    report: dict, *, current_dir: Path | None = None
) -> int:
    """Reject unproved future issues, while retaining a verified weekly range.

    A weekly bulletin can be dated at the end of its coverage range (for
    example 20–28 November) even though it contains the target Sunday. Keep
    that exception narrow: the issue date must be within seven days, and the
    saved PDF must explicitly show the target Sunday and a Mass time.
    """
    try:
        target = date.fromisoformat(str(report.get("target_date") or ""))
    except ValueError:
        return 0

    if current_dir is None:
        repo_current = Path(__file__).resolve().parent.parent / "Bulletins" / "current"
        current_dir = repo_current if repo_current.is_dir() else None

    good = []
    rejected = []
    for row in report.get("downloaded") or []:
        if not isinstance(row, dict):
            continue
        raw_date = str(row.get("bulletin_date") or "")
        try:
            issue = date.fromisoformat(raw_date)
        except ValueError:
            issue = None
        if issue is None or issue <= target:
            good.append(row)
            continue

        # 07/12/2026 Kincasslagh: "Nesletter-4th-12th-Dec.pdf" is this week's
        # paper. A later run (another diocese's late pickup) has no PDF on
        # disk to re-prove it, so the link's own range is the proof, and the
        # row is re-dated to the Sunday it covers so it never flips again.
        from .bulletin_freshness import range_covering_target

        if issue <= target + timedelta(days=14) and range_covering_target(
            str(row.get("url") or ""), target
        ):
            _redate_to_target(row, target, raw_date)
            good.append(row)
            continue

        pdf_path = None
        if current_dir is not None:
            key = str(row.get("parish") or "").strip()
            file_name = str(row.get("file") or f"{key}.pdf").strip() or f"{key}.pdf"
            for candidate in (
                Path(current_dir) / file_name,
                Path(current_dir) / f"{key}.pdf",
                Path(current_dir).parent / f"{key}.pdf",
            ):
                if candidate.is_file():
                    pdf_path = candidate
                    break

        if pdf_path is None and issue <= target + timedelta(days=7):
            from .bulletin_freshness import accepted_this_week_elsewhere

            if accepted_this_week_elsewhere(row, target):
                # Proved by the run that saved the PDF (07/12/2026).
                good.append(row)
                continue

        if (
            issue <= target + timedelta(days=7)
            and pdf_path is not None
        ):
            from .bulletin_freshness import _issue_schedule_covers_target_sunday

            if _issue_schedule_covers_target_sunday(pdf_path, target, issue):
                _redate_to_target(row, target, raw_date)
                good.append(row)
                continue

        rejected.append({
            "parish": row.get("parish"),
            "display_name": row.get("display_name"),
            "url": row.get("url"),
            "bulletin_date": raw_date,
            "reason": "date_ahead_of_target",
            "error": f"Bulletin date {raw_date} is later than harvest target {target}",
        })
    if not rejected:
        return 0
    report["downloaded"] = good
    report.setdefault("stale_rejected", []).extend(rejected)
    summary = report.setdefault("summary", {})
    summary["downloaded"] = len(good)
    summary["stale_rejected"] = len(report["stale_rejected"])
    summary["future_dated_rejected"] = len(rejected)
    return len(rejected)


def reject_known_diocesan_admin_downloads(report: dict) -> int:
    """Block known one-off central documents repeatedly picked for parishes.

    This does not reject genuine parish weekly editions with 'safeguarding'
    in a notice; the exact document identity is required.
    """
    suspects = {
        "kandle.ie/wp-content/uploads/2026/02/safeguarding-sunday-newsletter-2026.pdf": (
            "Generic February diocesan Safeguarding Sunday file is not a current parish newsletter",
            "diocesan_admin_document_false_positive",
        ),
        "kincasslagh.ie/app/uploads/2017/07/april-easter-2014.pdf": (
            "Historical 2014 Kincasslagh PDF is not a current weekly bulletin",
            "historical_bulletin_false_positive",
        ),
    }
    good = []
    rejected = []
    for row in report.get("downloaded") or []:
        if not isinstance(row, dict):
            continue
        url = str(row.get("url") or "").lower()
        matched = next((details for marker, details in suspects.items() if marker in url), None)
        if matched is None:
            good.append(row)
            continue
        error, reason = matched
        rejected.append({
            "parish": row.get("parish"),
            "display_name": row.get("display_name"),
            "url": row.get("url"),
            "error": error,
            "reason": reason,
        })
    if not rejected:
        return 0
    report["downloaded"] = good
    report.setdefault("failed", []).extend(rejected)
    summary = report.setdefault("summary", {})
    summary["downloaded"] = len(good)
    summary["failed"] = len(report["failed"])
    summary["diocesan_admin_rejected"] = len(rejected)
    return len(rejected)


# Captures made by printing a web page (not a bulletin file). When several
# parishes' "bulletins" are a print of the same page, it is a shared site
# page (a diocese or platform homepage), not each parish's newsletter.
_RENDERED_FILE_TYPES = {"html_render", "html", "html_print", "print_to_pdf", "screenshot"}


_NEWSLETTER_PATH = re.compile(r"newsletter|bulletin|nuacht", re.IGNORECASE)


def _dated_shared_newsletter_page(rows: list[dict], target: date | None) -> bool:
    """One dated newsletter article printed for a group of parishes.

    07/12/2026: Ardfinnan, Newcastle and Touraneena share St Carlo Acutis
    parish's "newsletter-5th-6th-december-2026" page; all three were failed
    as "same web page". A site homepage (Meath, 29/11) has no dated
    newsletter path and is still rejected.
    """
    if target is None:
        return False
    from .bulletin_freshness import extract_bulletin_date, range_covering_target, week_window

    urls = {str(row.get("url") or "").split("#")[0].rstrip("/") for row in rows}
    if len(urls) != 1:
        return False
    url = next(iter(urls))
    path = urlparse(url).path
    if not _NEWSLETTER_PATH.search(path):
        return False
    if range_covering_target(path, target):
        return True
    found = extract_bulletin_date(path)
    start, end = week_window(target)
    return found is not None and start <= found <= end


def reject_duplicate_page_renders(report: dict) -> int:
    """Move identical web-page prints shared by several parishes to failed.

    29/11/2026: 37 Meath parishes were 'ok' with the same print of
    dioceseofmeath.ie (one text fingerprint). A real shared bulletin — one
    PDF for a group of parishes — is a PDF/image file and is kept; only
    page *prints* with identical text across two or more parishes are
    rejected, so the parishes show up as needing a real recipe.
    """
    downloaded = [row for row in report.get("downloaded") or [] if isinstance(row, dict)]
    by_text: dict[str, list[dict]] = {}
    for row in downloaded:
        file_type = str(row.get("file_type") or "").strip().lower()
        digest = str(row.get("last_pdf_text_sha256") or "").strip()
        if digest and file_type in _RENDERED_FILE_TYPES:
            by_text.setdefault(digest, []).append(row)
    target = None
    try:
        target = date.fromisoformat(str(report.get("target_date") or ""))
    except ValueError:
        pass
    duplicate_ids = {
        id(row)
        for rows in by_text.values()
        if len(rows) >= 2 and not _dated_shared_newsletter_page(rows, target)
        for row in rows
    }
    if not duplicate_ids:
        return 0
    good = []
    rejected = []
    for row in report.get("downloaded") or []:
        if not isinstance(row, dict) or id(row) not in duplicate_ids:
            good.append(row)
            continue
        twins = len(by_text[str(row.get("last_pdf_text_sha256"))]) - 1
        rejected.append({
            "parish": row.get("parish"),
            "display_name": row.get("display_name"),
            "url": row.get("url"),
            "error": (
                f"Same web page as {twins} other parish{'es' if twins != 1 else ''} "
                "(a site page, not this parish's bulletin)"
            ),
            "reason": "duplicate_page_render",
        })
    report["downloaded"] = good
    report.setdefault("failed", []).extend(rejected)
    summary = report.setdefault("summary", {})
    summary["downloaded"] = len(good)
    summary["failed"] = len(report["failed"])
    summary["duplicate_page_rejected"] = len(rejected)
    return len(rejected)
