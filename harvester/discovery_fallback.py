"""Conservative, current-week recovery from the saved batch discovery ledger.

A failed trained recipe must not hide a PDF that the independent parallel
scanner already found. This fallback re-downloads and verifies the PDF itself;
it does not treat a ledger row, changed URL, or HTTP 200 as proof of freshness.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen

from .utils import mcn_upload_church_id
from .discovery_identity import disproved_parish_origin

_LEDGER = Path(__file__).resolve().parent.parent / "docs" / "discovery" / "batch-bulletin-probes.json"
_SHARED_HOSTS = {
    "churchtv.ie",
    "parishestogether.ie",
    "bantryfamilyofparishes.ie",
    "sma.ie",
    "dioceseofkerry.ie",
}


# A masthead-proved row, or one whose bytes and link date match this Sunday.
# Either way fetch_verified_discovery_pdf re-downloads the file and accepts it
# only when the printed heading date is this Sunday, so a ledger row alone is
# never proof. 02/12/2026: 13 parishes had current files the scanner proved by
# bytes + link date while week-old pinned recipes kept them stale.
_ELIGIBLE_VERDICTS = {
    "candidate_verified_masthead",
    "candidate_verified_bytes_and_link_date",
}


def _host(url: str) -> str:
    parsed = urlparse(url or "")
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return ""
    return parsed.hostname.lower().removeprefix("www.")


def eligible_discovery_url(
    parish_key: str,
    target: date,
    origins: list[str],
    *,
    ledger_path: Path = _LEDGER,
) -> str | None:
    """Only exact current-week PDF matches on the parish's own host."""
    try:
        ledger = json.loads(Path(ledger_path).read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return None
    if not isinstance(ledger, dict) or ledger.get("target_date") != target.isoformat():
        return None
    origin_hosts = {_host(source) for source in origins if source}
    # The parish's own site found from its diocese card (GAMEPLAN F1).
    from .replay import _is_non_bulletin_url
    from .site_discovery import found_website_for
    origin_hosts.add(_host(found_website_for(parish_key)))
    origin_hosts.discard("")
    if not origin_hosts:
        return None
    for row in reversed(ledger.get("rows") or []):
        if not isinstance(row, dict):
            continue
        if (
            str(row.get("parish") or "") != parish_key
            or row.get("verdict") not in _ELIGIBLE_VERDICTS
            or row.get("issue_date") != target.isoformat()
            or row.get("file_kind") != "pdf"
        ):
            continue
        # The scanner sometimes keeps a stray fragment from the page's HTML
        # (Newmarket 29/11/2026: '…2026.pdf#"'). The fragment is never sent.
        url = str(row.get("document_url") or "").strip().split("#", 1)[0]
        if disproved_parish_origin(parish_key, url, str(row.get("seed") or ""),
                                    str(row.get("fallback_website") or ""), str(row.get("found_on") or "")):
            continue
        if _is_non_bulletin_url(url):
            continue  # Ballyfermot, 23/12/2026: the diocese's "look" sheet was refused three times, and the parish's own page never asked
        parsed = urlparse(url)
        host = _host(url)
        if host == "d3gxiup807zlof.cloudfront.net":
            church_id = mcn_upload_church_id(url)
            if not church_id or not any(mcn_upload_church_id(o) == church_id for o in origins if o):
                continue
        if (
            parsed.scheme not in ("http", "https")  # http-only parish sites count (Frank)
            or not parsed.path.lower().endswith(".pdf")
            or host not in origin_hosts
            or host in _SHARED_HOSTS
            or parsed.username is not None
            or parsed.password is not None
        ):
            continue
        return url
    return None


def fetch_verified_discovery_pdf(
    parish_key: str,
    target: date,
    origins: list[str],
    dest: Path,
    *,
    ledger_path: Path = _LEDGER,
) -> str | None:
    """Download current-week bytes and re-check the printed PDF masthead.

    Caller runs this via asyncio.to_thread on a failed recipe, and then uses
    the ordinary PDF/size/page/staleness referee before accepting the result.
    """
    url = eligible_discovery_url(
        parish_key, target, origins, ledger_path=ledger_path
    )
    if not url:
        return None
    from .replay import _fetch_bytes_with_retries
    from .bulletin_freshness import heading_date_in_pdf_bytes

    church_id = mcn_upload_church_id(url)
    if church_id:
        try:
            with urlopen(url, timeout=12) as response:
                if mcn_upload_church_id(response.geturl()) != church_id:
                    return None
                body = response.read(12_000_001)
        except (OSError, ValueError):
            return None
        if len(body) > 12_000_000:
            return None
    else:
        hit = _fetch_bytes_with_retries(
            url, max_attempts=4, per_attempt_timeout_s=8.0,
            total_budget_s=25.0, want_file=True,
        )
        if not hit:
            return None
        body, _headers = hit
    if not body.startswith(b"%PDF-") or len(body) < 4096:
        return None
    printed = heading_date_in_pdf_bytes(body, target=target)
    if printed is not None and printed != target:
        # An older printed Sunday is never rescued by a newer file name.
        return None
    if printed is None and heading_date_in_pdf_bytes(body, target=target, url=url) != target:
        # Second look with the harvest's own reader for a saved file: same
        # text rules plus free first-page tesseract OCR for photo scans.
        # 02/12/2026: Monkstown, Donaghmore-Knockea, Togher and
        # Termonmaguirc had this Sunday's file but no date the bytes-only
        # reader could see. A different printed date still rejects.
        from .bulletin_freshness import heading_date_in_pdf

        Path(dest).parent.mkdir(parents=True, exist_ok=True)
        probe = Path(dest).with_name(Path(dest).name + ".check.pdf")
        try:
            probe.write_bytes(body)
            if heading_date_in_pdf(probe, target=target, url=url) != target:
                return None
        finally:
            probe.unlink(missing_ok=True)
    Path(dest).parent.mkdir(parents=True, exist_ok=True)
    Path(dest).write_bytes(body)
    return url
