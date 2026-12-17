"""Checks before a diocese patch and before releasing a late diocesan book."""
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import json


def in_window(target, now=None):
    today = (now or datetime.now(ZoneInfo("Europe/Dublin"))).date()
    return target.weekday() == 6 and target <= today <= target + timedelta(days=3)


def screen(results, target, status_path, *, late=False):
    from .parish_identity import guard_results
    from .shared_bulletins import reject_wrong_copies
    from .bulletin_freshness import saved_bulletin_issue_date, pdf_sha256
    from .report import _pdf_error_page_reason

    status = json.loads(status_path.read_text(encoding="utf-8"))
    rows = status["parishes"]
    if late and (not in_window(target) or status.get("target_date") != str(target)):
        raise ValueError("Pickup must match the published Sunday and finish by Wednesday")
    rejected = reject_wrong_copies(results, target, rows)
    refused, warnings = guard_results(results, target)
    rejected.update(refused)
    for result in results:
        if result.status != "ok" or result.is_stale:
            continue
        key = result.key
        reason = rejected.get(key)
        path = result.file_path
        if not path or not Path(path).is_file():
            reason = "Missing download"
        elif not reason:
            reason = _pdf_error_page_reason(path)
        if late and not reason:
            row = rows.get(key, {})
            if row.get("outcome") == "ok":
                if not row.get("last_pdf_sha256") or pdf_sha256(path) != row["last_pdf_sha256"]:
                    raise ValueError(f"{key}: pickup cannot replace a published file")
            elif key in warnings or not row.get("diocese") or Path(path).suffix.lower() != ".pdf":
                reason = "Pickup needs manual parish verification"
            else:
                found, method = saved_bulletin_issue_date(Path(path), target=target, url=None)
                if found != target or method != "front_page":
                    reason = "Pickup needs the printed Sunday on page one"
        if reason:
            result.status = "error"
            result.error = reason
            result.file_path = None


def book_keys(index, target):
    data = json.loads(index.read_text(encoding="utf-8"))
    if data["date"] != str(target) or not data["parishes"]:
        raise ValueError("Missing or wrong-week diocesan index")
    return set(data["parishes"])


def verify_book(old_index, new_index, target, approved):
    if not in_window(target):
        raise ValueError("Pickup window closed")
    before = book_keys(old_index, target)
    after = book_keys(new_index, target)
    if not before < after or not after <= approved:
        raise ValueError("Pickup requires a net addition, no lost parishes and only approved files")
    old, new = rendered_pages(old_index), rendered_pages(new_index)
    if any(old[key] != new[key] for key in before):
        raise ValueError("A published parish would lose or change pages")


def rendered_pages(index):
    """Compare what readers see, independently of page numbers or PDF compression."""
    import hashlib
    import fitz
    data = json.loads(index.read_text(encoding="utf-8"))
    pdf = index.with_name(index.name.replace(".pages.json", ".pdf"))
    if data["pdf"] != pdf.name:
        raise ValueError("Wrong diocesan book")
    result = {}
    with fitz.open(str(pdf)) as doc:
        start = 1
        for key, entry in sorted(data["parishes"].items(), key=lambda pair: pair[1]["start_page"]):
            end = entry["end_page"]
            if entry["start_page"] != start or not start <= end <= len(doc):
                raise ValueError("Gap, overlap or invalid parish range")
            hashes = []
            for i in range(start - 1, end):
                pix = doc[i].get_pixmap()
                hashes.append((pix.width, pix.height, hashlib.sha256(pix.samples).digest()))
            result[key] = hashes
            start = end + 1
        if start != len(doc) + 1:
            raise ValueError("Unindexed pages")
    return result


def require_previous(rows, approved):
    missing = {key for key, row in rows.items() if row.get("outcome") == "ok"} - approved
    if missing:
        raise ValueError("Pickup would lose previous downloads: " + ", ".join(sorted(missing)))
