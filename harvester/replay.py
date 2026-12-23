from __future__ import annotations

import asyncio
import base64
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturesTimeout
import fnmatch
import io
import os
import json
import html as html_lib
import re
import socket
import ssl
import subprocess
import tempfile
import time
from datetime import date, datetime, timedelta
from http.client import HTTPConnection, HTTPSConnection
from pathlib import Path
from urllib.error import HTTPError
from html import unescape
from urllib.parse import parse_qs, unquote, urljoin, urlparse
from http.cookiejar import CookieJar
from urllib.request import (
    HTTPCookieProcessor,
    HTTPHandler,
    HTTPSHandler,
    Request,
    build_opener,
    urlopen,
)

from playwright.async_api import (
    Browser,
    Error as PlaywrightError,
    Page,
    TimeoutError as PlaywrightTimeoutError,
)
from pypdf import PdfReader

from .bulletin_freshness import (
    _issue_schedule_covers_target_sunday,
    bulletin_url_changed,
    check_bulletin_freshness,
    extract_bulletin_date,
    previous_harvest_url,
)
from .cloud_folders import (
    drive_folder_id_from_url,
    drive_year_folder_id,
    is_cloud_folder_click_step,
    is_cloud_folder_url,
    is_year_folder_click_step,
    listing_looks_like_year_folders,
    newest_drive_pdf_on_or_before,
    newest_yy_mm_dd_label,
    parse_drive_embedded_entries,
    parse_dotted_download_name,
    parse_yy_mm_dd,
    rewrite_cloud_folder_click_step,
    rewrite_year_folder_click_step,
    recipe_uses_cloud_folder,
)
from .cloud_urls import (
    gdrive_confirm_token,
    gdrive_confirm_uuid,
    gdrive_download_url_with_confirm,
    is_cloud_document_url,
    normalize_document_url,
    unwrap_docs_viewer_url,
)
from .config import MAX_BULLETIN_PAGES, PAGE_LOAD_TIMEOUT_MS, PARISHES_DIR
from .liturgical import liturgical_date_from_text, year_hint_from_upload_url
from .utils import (
    _is_within_opaque_hash,
    _opaque_hash_spans,
    dropfiles_task_download_url,
    extract_date_from_slug,
    extract_date_from_string,
    image_newsletter_is_newer,
    newest_dated_url_on_or_before,
    churchmedia_channel_about_url,
    churchmedia_newsletter_url_from_about,
    churchmedia_newsletter_upload_sunday,
    churchmedia_slug_from_url,
    extract_mcn_church_id,
    extract_newsletter_number,
    looks_like_image_bytes,
    looks_like_permanent_bulletin_url,
    parishpress_weekly_upload_url,
    mcn_newsletter_stated_date,
    mcn_newsletter_url_from_profile,
    mcn_profile_data_url,
    url_with_stated_issue_date,
    oneweb_newsletter_download_urls,
    parish_uploader_bulletin_candidates,
    predict_dropfiles_bulletin_urls,
    predicted_dated_upload_urls,
    predicted_wordpress_dated_post_urls,
    quote_http_url,
    rewrite_date_url,
    rewrite_newsletter_number_for_target,
    wix_dated_slug_candidates,
    write_image_bytes_as_pdf,
    yearless_slug_date,
)


class RecipeReplayError(RuntimeError):
    """Raised when replaying a trained parish recipe fails."""


class UnverifiedParishMediaError(RecipeReplayError):
    """The shared host provided no attachment belonging to this parish."""


DOCX_CONVERSION_TIMEOUT_S = 60
RECIPE_STEP_TIMEOUT_MS = PAGE_LOAD_TIMEOUT_MS
POST_CLICK_WAIT_TIMEOUT_MS = 3_000
# Extra grace period to wait for a native download event after a click when
# none has arrived yet. _click_locator_match's own settle window
# (POST_CLICK_WAIT_TIMEOUT_MS) is tuned for navigation, but some servers are
# slow enough (~2.5-3s observed) that the download event fires just *after*
# that window closes — the download was genuinely in flight, not missing.
# Without this, replay falls through to fallback discovery chains that don't
# apply to the recipe and eventually times out (found 2026-08-09,
# parishoflisburn).
DELAYED_DOWNLOAD_WAIT_MS = 10_000
MAX_SELECTOR_ERRORS = 3
DROPFILES_DOWNLOAD_SELECTORS = (
    ".mod_dropfiles_latest a.mod_downloadlink[href]",
    ".mod_dropfiles_list a.mod_downloadlink[href]",
    "a.mod_downloadlink[href]",
)
_DROPFILES_FILE_ID_RE = re.compile(
    r"/(?:Newsletters|Weekly-Bulletins|Bulletins)/(\d+)/",
    re.IGNORECASE,
)
# Matches a Joomla Dropfiles download anchor regardless of whether the
# mod_downloadlink class appears before or after the href attribute in the
# raw HTML (both orders seen in the wild).
_MOD_DOWNLOADLINK_HREF_RE = re.compile(
    r'<a\b[^>]*?(?:\bmod_downloadlink\b[^>]*?\bhref="([^"]+)"'
    r'|\bhref="([^"]+)"[^>]*?\bmod_downloadlink\b)',
    re.IGNORECASE,
)
# threepatrons.org / stmarysportglenone.org (both Joomla Dropfiles on the same
# SiteGround-hosted infra) front their whole origin with an "sg-captcha"
# challenge that is PROBABILISTIC, not deterministic — plain HTTP requests
# (curl/urllib) got through with a real 200 + file roughly 1 attempt in 5-10
# in manual testing (found 2026-08-10), while a full Playwright headless
# browser navigation to the exact same URL failed 0/20 times in a row. The
# browser's TLS/JS fingerprint appears to be flagged far more consistently
# than a bare urllib request, so retrying via page.goto (the old approach)
# almost never worked even though the underlying file was never actually
# unreachable. Retrying a plain HTTP GET a couple of dozen times is fast
# (~0.3-1.5s per attempt) and far more reliable for this specific WAF.
_DROPFILES_HTTP_ATTEMPTS = 60
_DROPFILES_HTTP_PER_ATTEMPT_TIMEOUT_S = 5.0
_DROPFILES_HTTP_LISTING_BUDGET_S = 45.0
_DROPFILES_HTTP_FILE_BUDGET_S = 45.0
_DROPFILES_HTTP_PREDICTED_BUDGET_S = 20.0
_DROPFILES_HTTP_OVERALL_BUDGET_S = 100.0
# waf_retry_wordpress needs a bigger shared budget than the dropfiles path:
# it can require up to 3 sequential HTTP-retry stages (listing -> post ->
# file, sometimes several files for a multi-page image bulletin) against the
# same probabilistic sg-captcha challenge, each of which may need its own
# handful of retries. Must stay comfortably under a recipe's total_timeout_s
# (190s for these recipes) including the ~5s safety margin per stage.
_WAF_RETRY_OVERALL_BUDGET_S = 160.0
PDFEMB_SELECTOR = "a.pdfemb-viewer[href]"
PDFEMB_HREF_EXTRACT_JS = "(els) => els.map(el => el.getAttribute('href')).filter(Boolean)"

_ALWAYS_NON_BULLETIN_RE = re.compile(
    r"gdpr|\bprivacy\b|privacy[-_\s]?policy|wedding[-_\s]?parish|\bwedding\b|"
    r"order[-_\s]?of[-_\s]?mass|giftaid|gift[-_\s]?aid|"
    r"financial[-_\s]?statement|income[-_\s]?(?:&|and)?[-_\s]?expenditure|"
    r"dataentry|data[-_\s]?entry|new[-_\s]?parishioner|parishioner[-_\s]?form|"
    # LOOK! is a children's leaflet many parishes post beside the newsletter; the
    # diocese's safeguarding newsletter went up as Sutton's (14/12 and 20/12/2026).
    r"/look[-_\s!]+(?:sunday|\d)|safeguarding[-_\s]*newsletter|"
    # Wrong papers of the 20/12/2026 run, by website: elsewhere the same words can name the real
    # newsletter (Ballinteer's "Sunday Message", Clonmellon's "Missalette"). In order: a prayer leaflet,
    # a children's sheet, a Mass leaflet twice, a blurred thumbnail, Mass leaflet pictures, posters
    # (Dromore's bulletins are under /wp-content/gallery/), and a family leaflet.
    r"stcronanscluster\.ie/.*missalette|edgeworthstownparish\.ie/.*(?:thought[-_\s]for[-_\s]the[-_\s]week|kids[-_\s]bulletin)|"
    r"stgerardsparish\.org/.*sunday[-_\s]message|gkpastoralarea\.ie/.*bfi_thumb|"
    r"wexfordparish\.com/.*/sunday-(?:january|february|march|april|may|june|july|august|september|october|november|december)-|"
    r"dromorecatholicparish\.com/wp-content/uploads/|dungarvanparish\.ie/.*faith[-_\s]at[-_\s]home",
    re.IGNORECASE,
)
_NON_BULLETIN_RE = re.compile(
    r"dataentry|giftaid|standingorder|donation|prayer|safeguarding|privacy|gdpr|diocese|"
    r"sitemap|application|registration|volunteer|finances|financial|parishdraw|mcn\s*media|"
    r"gaza|bishops-call|bishops?[-_]?letter|pastoral[-_]?letter|draw_poster|poster_20\d{2}|"
    r"order[-_]?of[-_]?mass|catholicbishops\.ie|wedding[-_]?parish|"
    r"fbcdn\.net|facebook\.com",
    re.IGNORECASE,
)
_BULLETIN_KEYWORD_RE = re.compile(r"\b(bulletin|newsletter)\b", re.IGNORECASE)
_D_M_YY_IN_URL_RE = re.compile(r"(?<!\d)(\d{1,2})-(\d{1,2})-(\d{2})(?!\d)")
# Dot-separated DD.MM.YY (UK convention) — e.g. stbrigidsparishbelfast.org's
# "Parish-Bulletin-09.08.26-FOR-PRINTING.pdf". harvester.utils.extract_date_from_string
# treats this same N.N.NN dot shape as YY.MM.DD (needed for Google Drive folder-row
# dates and locked in by tests/test_cloud_folders.py), which silently misreads UK
# DD.MM.YY filenames — "09.08.26" as YY.MM.DD is 2009-08-26, so it always lost to an
# older bulletin whose digits happened to parse as a more "recent-looking" fake
# YY.MM.DD year (found live: 26.07.26 beat 09.08.26 because misread as 2026-07-26).
# Score both interpretations and let max() pick whichever is more plausible.
_D_M_YY_DOT_IN_URL_RE = re.compile(r"(?<!\d)(\d{1,2})\.(\d{1,2})\.(\d{2})(?!\d)")
# WordPress media folders (/wp-content/uploads/YYYY/MM/) are authoritative for the
# *upload* month even when the filename itself carries no date at all (e.g. a slug
# named after the liturgical feast: "Sixteenth-Sunday-of-Ordinary-Time.pdf"). Used
# as a score floor so a recent undated bulletin still outranks an old but
# explicitly-dated one from a prior year (see glenariffeparish 2026-08-09 fix).
# WordPress and Kirby/custom parish CMS folders. kincasslagh.ie uses
# /app/uploads/YYYY/MM/ not /wp-content/uploads/ — without that, an
# undated Newsletter-21st-Aug.pdf scored 0 and lost to 20260705.pdf
# (found 2026-08-23).
_WP_UPLOADS_YEAR_MONTH_RE = re.compile(
    r"/(?:wp-content/|app/)?uploads/(20\d{2})/(0?[1-9]|1[0-2])/",
    re.IGNORECASE,
)


def _is_non_bulletin_url(url: str) -> bool:
    text = unquote(url or "")
    if _ALWAYS_NON_BULLETIN_RE.search(text):
        return True
    if _BULLETIN_KEYWORD_RE.search(text):
        return False
    from .newsletter_brain import is_diocese_profile

    if is_diocese_profile(text):
        return True
    parsed = urlparse(text)
    host = parsed.netloc or ""
    if re.search(r"catholicbishops\.ie|facebook\.com|fbcdn\.net", host, re.I):
        return True
    # "dioceseofkerry.ie" is the parish file host. Do not reject that word
    # in the website name. Keep the check on the file path.
    path_text = f"{parsed.path or ''} {parsed.query or ''}"
    return bool(_NON_BULLETIN_RE.search(path_text))


def _normalized_href_patterns(values) -> list[str]:
    if not isinstance(values, list):
        return []
    return [str(p).strip().lower() for p in values if str(p).strip()]


def _click_href_filters(step: dict, recipe: dict | None) -> tuple[list[str], list[str]]:
    recipe = recipe or {}
    patterns = _normalized_href_patterns(recipe.get("href_patterns"))
    patterns.extend(_normalized_href_patterns(step.get("href_patterns")))
    skips = _normalized_href_patterns(recipe.get("href_skip_patterns"))
    skips.extend(_normalized_href_patterns(step.get("href_skip_patterns")))
    return patterns, skips


def _href_is_skipped(url: str, skip_patterns: list[str]) -> bool:
    if not skip_patterns:
        return False
    blob = _href_match_blob(url)
    return any(pat.replace(" ", "-") in blob or pat in blob for pat in skip_patterns)


def _href_allowed_for_click(
    url: str,
    href_patterns: list[str] | None = None,
    href_skip: list[str] | None = None,
) -> bool:
    if _is_non_bulletin_url(url):
        return False
    if _href_is_skipped(url, href_skip or []):
        return False
    if href_patterns and not _href_matches_patterns(url, href_patterns):
        return False
    return True


def _looks_like_http_url(url: str) -> bool:
    return (url or "").strip().lower().startswith(("http://", "https://"))


def _looks_like_direct_document_url(url: str) -> bool:
    lower = unquote((url or "").strip()).lower()
    if not _looks_like_http_url(lower):
        return False
    if "drive.usercontent.google.com/download" in lower:
        return True
    if looks_like_permanent_bulletin_url(url):
        return True
    path = urlparse(lower).path
    return path.endswith((".pdf", ".docx", ".doc", ".png", ".jpg", ".jpeg", ".webp")) or "/pdf/" in path


def _looks_like_uploaded_file_url(url: str) -> bool:
    """True for a real PDF/DOCX/image path — not a ParishPress HTML permanent link."""
    lower = unquote((url or "").strip()).lower()
    if not _looks_like_http_url(lower):
        return False
    if "drive.usercontent.google.com/download" in lower:
        return True
    path = urlparse(lower).path
    return path.endswith((".pdf", ".docx", ".doc", ".png", ".jpg", ".jpeg", ".webp")) or "/pdf/" in path


def _recipe_recorded_file_urls(recipe: dict) -> list[str]:
    """PDF/DOCX URLs already on the recipe — try these before a listing 403."""
    seen: list[str] = []

    def _add(raw: str) -> None:
        url = (raw or "").strip()
        if url and _looks_like_uploaded_file_url(url) and url not in seen:
            seen.append(url)

    _add(str(recipe.get("example_url") or ""))
    for extra in recipe.get("fallback_document_urls") or []:
        _add(str(extra or ""))
    for step in recipe.get("steps") or []:
        if not isinstance(step, dict):
            continue
        _add(str(step.get("url") or ""))
        _add(str(step.get("href") or ""))
    return seen


def _recipe_fresh_recorded_file_urls(
    recipe: dict,
    target_date: date | None,
) -> list[str]:
    """Recorded PDF/DOCX URLs that are not obviously last-month pins."""
    out: list[str] = []
    for url in _recipe_recorded_file_urls(recipe):
        if target_date is not None and check_bulletin_freshness(url, target_date).status == "stale":
            continue
        out.append(url)
    return out


def _same_dated_image_group(urls: list[str]) -> list[str]:
    """Return 2+ image URLs that share one bulletin date.

    Claregalway 13/11/2026 is page-001 and page-002, both 08/11/2026.
    A single direct download would keep the front and drop the back page.
    A PDF in the list, or two different dates, stays on the one-file path.
    """
    if len(urls) < 2:
        return []
    groups: dict[date, list[str]] = {}
    for url in urls:
        path = urlparse(unquote(url or "")).path.lower()
        if not path.endswith((".png", ".jpg", ".jpeg", ".webp")):
            return []
        found = extract_bulletin_date(url)
        if found is None:
            return []
        groups.setdefault(found, []).append(url)
    if len(groups) != 1:
        return []
    found_urls = next(iter(groups.values()))
    if len(found_urls) < 2:
        return []
    return sorted(found_urls)


def _recipe_example_document_url(recipe: dict) -> str:
    """Direct PDF/DOCX example from recipe fields or a download/click step."""
    for key in ("example_url", "start_url"):
        raw = str(recipe.get(key) or "").strip()
        if raw and _looks_like_direct_document_url(raw):
            return raw
    for step in recipe.get("steps") or []:
        if not isinstance(step, dict):
            continue
        for key in ("url", "href"):
            raw = str(step.get(key) or "").strip()
            if raw and _looks_like_direct_document_url(raw):
                return raw
    return ""


def _recipe_week_span(
    recipe: dict, *, back_default: int = 8, ahead_default: int = 0
) -> tuple[int, int]:
    """Read weeks_back / weeks_ahead. JSON 0 is a real window, not missing.

    ``int(recipe.get("weeks_back") or 8)`` turns Beaumont's 0 into 8, so
    predicted then accepts Newsletter25.10.26.pdf after the 9.7MB 8 November
    file times out of the 12s budget.
    """

    def _int(key: str, default: int) -> int:
        raw = recipe.get(key)
        if raw is None or raw == "":
            return default
        return int(raw)

    return _int("weeks_back", back_default), _int("weeks_ahead", ahead_default)


def _is_gdrive_usercontent_url(url: str) -> bool:
    return "drive.usercontent.google.com/download" in unquote((url or "").strip()).lower()


def _recipe_is_gdrive_static(recipe: dict) -> bool:
    if str(recipe.get("site_type") or "").strip().lower() == "google_drive_static":
        return True
    if _is_gdrive_usercontent_url(str(recipe.get("start_url") or "")):
        return True
    for step in recipe.get("steps") or []:
        if not isinstance(step, dict):
            continue
        if str(step.get("action") or "").strip().lower() != "download":
            continue
        if _is_gdrive_usercontent_url(str(step.get("url") or "")):
            return True
    return False


def _gdrive_download_url_from_recipe(recipe: dict) -> str:
    for step in recipe.get("steps") or []:
        if not isinstance(step, dict):
            continue
        if str(step.get("action") or "").strip().lower() == "download":
            url = str(step.get("url") or "").strip()
            if url:
                return normalize_document_url(url)
    start = str(recipe.get("start_url") or "").strip()
    return normalize_document_url(start) if start else ""


async def _goto_or_download(
    page: Page,
    dest: Path,
    url: str,
    downloads: list,
    timeout_ms: int,
    *,
    wait_until: str = "domcontentloaded",
) -> tuple[Path, str, str] | None:
    """Navigate or fetch a direct document URL (Drive downloads abort normal goto)."""
    if _looks_like_direct_document_url(url):
        # HTTP first — Drive usercontent URLs abort Playwright goto with ERR_ABORTED.
        # Parish Press Uploader parishes may have swapped this week's file to a
        # different extension (docx/jpg/...); try every candidate here so the
        # goto step succeeds directly instead of falling through to a slower
        # browser-nav fallback and then the recipe's separate download step.
        for candidate in parish_uploader_bulletin_candidates(url) or [url]:
            tried = await _try_download_page_url(page, dest, candidate, timeout_ms=timeout_ms)
            if tried:
                return dest, tried[1], tried[0]
        if not _is_gdrive_usercontent_url(url):
            tried = await _try_browser_nav_download(page, dest, url, timeout_ms)
            if tried:
                return dest, tried[1], tried[0]
        return None
    try:
        await _navigate_page(page, url, timeout_ms, wait_until=wait_until)
    except PlaywrightError as exc:
        if "ERR_ABORTED" not in str(exc):
            raise
        # Chromium aborts goto() when the target is a redirect straight to a
        # file download (e.g. a "Current Newsletter" page that 302s to that
        # week's PDF) — the download itself already fired and landed in
        # *downloads* via the page-level listener set up in replay_recipe,
        # same as the existing click-step ERR_ABORTED handling (see
        # _click_locator_match). Without this, any goto step pointed at such
        # a redirect-to-download URL was misreported as "recipe replay
        # failed" even though the file downloaded successfully (found
        # 2026-08-10, bellaghyparish: /current-newsletter/ redirects straight
        # to that week's uploads/.../DD-Month-YYYY.pdf).
    return await _capture_document_after_navigation(page, dest, url, downloads, timeout_ms)


async def _capture_document_after_navigation(
    page: Page,
    dest: Path,
    nav_url: str,
    downloads: list,
    timeout_ms: int,
) -> tuple[Path, str, str] | None:
    if downloads:
        download = downloads.pop(0)
        file_type = await _save_download_to_pdf(download, dest)
        source_url = _download_source_url(download, page)
        return dest, file_type, source_url if source_url != page.url else (nav_url or page.url)
    if nav_url and _looks_like_direct_document_url(nav_url):
        tried = await _try_download_page_url(page, dest, nav_url, timeout_ms=timeout_ms)
        if tried:
            return dest, tried[1], tried[0]
    if _looks_like_http_url(page.url) and _is_document_url(page.url):
        source_url, file_type = await _download_document_url(
            page, page.url, dest, timeout_ms=timeout_ms
        )
        return dest, file_type, source_url
    return None


def _score_bulletin_url(url: str) -> tuple[int, int]:
    """Higher = better. (date_score, keyword_bonus)."""
    text = unquote(url or "").lower()
    keyword_bonus = 10 if _BULLETIN_KEYWORD_RE.search(text) else 0
    date_score = 0
    hash_spans = _opaque_hash_spans(text)
    for match in _D_M_YY_IN_URL_RE.finditer(text):
        if _is_within_opaque_hash(hash_spans, match.start(), match.end()):
            continue
        try:
            day, month, year = int(match.group(1)), int(match.group(2)), 2000 + int(match.group(3))
            date(year, month, day)  # validate before scoring — see UUID note below
            date_score = max(date_score, year * 10000 + month * 100 + day)
        except ValueError:
            continue
    for match in _D_M_YY_DOT_IN_URL_RE.finditer(text):
        if _is_within_opaque_hash(hash_spans, match.start(), match.end()):
            continue
        try:
            day, month, year = int(match.group(1)), int(match.group(2)), 2000 + int(match.group(3))
            date(year, month, day)
            date_score = max(date_score, year * 10000 + month * 100 + day)
        except ValueError:
            continue
    # BUG (found 2026-08-09, saintmichaelthearchangel): a GoDaddy/wsimg CDN
    # UUID path segment like ".../108951e4-fc38-.../Parish-Bulletin-31st..."
    # isn't caught by _opaque_hash_spans (each dash-separated UUID group is
    # <16 hex chars, below the "long opaque hash" threshold), so "108951"
    # inside "108951e4" matched this 6-digit DDMMYY probe as day=10 month=89
    # year=2051 — an *unvalidated* month=89 still produced a huge bogus score
    # (20518910) that beat every real, correctly-dated candidate on the page.
    # Constructing a real date() (below) rejects invalid month/day combos
    # regardless of whether the hash-span guard catches the token.
    for m in re.finditer(r"(?<!\d)(\d{2})(\d{2})(\d{2})(?!\d)", text):
        if _is_within_opaque_hash(hash_spans, m.start(), m.end()):
            continue
        try:
            day, month, year = int(m.group(1)), int(m.group(2)), 2000 + int(m.group(3))
            date(year, month, day)
            date_score = max(date_score, year * 10000 + month * 100 + day)
        except ValueError:
            continue
    parsed = extract_date_from_string(text)
    if parsed:
        date_score = max(date_score, parsed.year * 10000 + parsed.month * 100 + parsed.day)
    today = date.today()
    yearless = yearless_slug_date(text, today.year, near=today)
    if yearless:
        date_score = max(
            date_score, yearless.year * 10000 + yearless.month * 100 + yearless.day
        )
    liturgical = liturgical_date_from_text(
        text, year_hint_from_upload_url(text, today.year)
    )
    if liturgical:
        date_score = max(
            date_score,
            liturgical.year * 10000 + liturgical.month * 100 + liturgical.day,
        )
    # Floor: an undated slug still belongs to its upload month (WordPress
    # /uploads/YYYY/MM/ folder), so it should outrank an older bulletin that
    # merely happens to have an explicit (but stale) date in its filename.
    wp_folder = _WP_UPLOADS_YEAR_MONTH_RE.search(text)
    if wp_folder:
        try:
            folder_score = int(wp_folder.group(1)) * 10000 + int(wp_folder.group(2)) * 100 + 1
            date_score = max(date_score, folder_score)
        except ValueError:
            pass
    return date_score, keyword_bonus


def _score_bulletin_link(href: str, label: str = "") -> tuple[int, int, int]:
    """Return (total_score, date_score, dom_tiebreak) for ranking bulletin links."""
    combined = f"{unquote(href or '')} {label or ''}"
    date_score, keyword_bonus = _score_bulletin_url(combined)
    notice_bonus = 5 if re.search(r"\b(notice|parish news|latest bulletin)\b", combined, re.I) else 0
    total = date_score * 100 + keyword_bonus + notice_bonus
    return total, date_score, keyword_bonus


def _url_matches_pattern(url: str, pattern: str) -> bool:
    lower = unquote(url).lower()
    pat = (pattern or "*.pdf").strip().lower() or "*.pdf"
    if fnmatch.fnmatch(lower, pat):
        return True
    if pat == "*.pdf":
        return ".pdf" in lower or "mdocs-file=" in lower
    if pat == "*.docx":
        return ".docx" in lower
    return False


def _pattern_prefers_docx(pattern: str) -> bool:
    pat = (pattern or "").strip().lower()
    return ".docx" in pat or pat.endswith("docx")


async def _collect_document_candidates(page: Page, pattern: str) -> list[str]:
    """Unwrap viewer URLs, drop admin docs, prefer newest newsletter."""
    pdfemb_links = await page.eval_on_selector_all(PDFEMB_SELECTOR, PDFEMB_HREF_EXTRACT_JS)
    raw_links = await page.eval_on_selector_all(
        "a[href],iframe[src],embed[src],object[data]",
        """
        (els) => els.map(el => el.getAttribute('href') || el.getAttribute('src') || el.getAttribute('data') || '').filter(Boolean)
        """,
    )
    seen: set[str] = set()
    candidates: list[str] = []
    for raw in [*pdfemb_links, *raw_links]:
        if not isinstance(raw, str) or not raw.strip():
            continue
        resolved = unwrap_docs_viewer_url(urljoin(page.url, raw.strip()))
        if not _url_matches_pattern(resolved, pattern):
            continue
        if _is_non_bulletin_url(resolved):
            continue
        if resolved in seen:
            continue
        seen.add(resolved)
        candidates.append(resolved)
    candidates.sort(
        key=lambda u: (_score_bulletin_url(u)[0], _score_bulletin_url(u)[1]),
        reverse=True,
    )
    return candidates


def _recipe_start_url(recipe: dict) -> str:
    """Recipe start URL — fall back to first goto step when start_url omitted."""
    start = (recipe.get("start_url") or "").strip()
    if start:
        return start
    for step in recipe.get("steps") or []:
        if not isinstance(step, dict):
            continue
        if str(step.get("action") or "").strip().lower() == "goto":
            url = (step.get("url") or "").strip()
            if url:
                return url
    return ""


def _recipe_step_timeout_ms(recipe: dict) -> int:
    """Per-step Playwright timeout — recipe value merged with host_profiles.json."""
    raw = recipe.get("timeout_ms", recipe.get("timeout"))
    try:
        if raw is None:
            base = RECIPE_STEP_TIMEOUT_MS
        else:
            base = min(max(int(raw), 1_000), 180_000)
    except (TypeError, ValueError):
        base = RECIPE_STEP_TIMEOUT_MS

    host_ms = int(
        _host_profile_for_start_url(_recipe_start_url(recipe)).get("navigation_timeout_ms") or 0
    )
    if host_ms > 0:
        base = max(base, host_ms)
    return base


_VALID_NAV_WAIT_UNTIL = frozenset({"commit", "domcontentloaded", "load", "networkidle"})
_HOST_PROFILES_RAW: dict | None = None


def _load_host_profiles_raw() -> dict:
    global _HOST_PROFILES_RAW
    if _HOST_PROFILES_RAW is not None:
        return _HOST_PROFILES_RAW
    fallback: dict = {"_default": {}, "hosts": {}}
    profiles_path = PARISHES_DIR / "host_profiles.json"
    try:
        loaded = json.loads(profiles_path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            if isinstance(loaded.get("_default"), dict):
                fallback["_default"] = loaded["_default"]
            if isinstance(loaded.get("hosts"), dict):
                fallback["hosts"] = loaded["hosts"]
    except Exception:
        pass
    _HOST_PROFILES_RAW = fallback
    return fallback


def _host_profile_for_start_url(start_url: str) -> dict:
    profiles = _load_host_profiles_raw()
    merged = dict(profiles.get("_default", {}))
    host = urlparse(start_url).netloc.lower().split(":", 1)[0]
    candidates = [host]
    if host.startswith("www."):
        candidates.append(host[4:])
    elif host:
        candidates.append(f"www.{host}")
    hosts = profiles.get("hosts", {})
    if isinstance(hosts, dict):
        for key in candidates:
            override = hosts.get(key)
            if isinstance(override, dict):
                merged.update(override)
                break
    return merged


def _apply_recipe_host_overrides(host_profile: dict, recipe: dict | None) -> dict:
    """Merge recipe TLS / host knobs onto the host_profiles.json baseline."""
    merged = dict(host_profile or {})
    if not isinstance(recipe, dict):
        return merged
    if "ignore_https_errors" in recipe:
        merged["ignore_https_errors"] = bool(recipe.get("ignore_https_errors"))
    return merged


def _recipe_navigation_wait_until(recipe: dict) -> str:
    """How eagerly goto waits — slow WordPress hosts often need ``commit``."""
    raw = str(recipe.get("navigation_wait_until") or "").strip().lower()
    if raw in _VALID_NAV_WAIT_UNTIL:
        return raw
    host_wait = str(
        _host_profile_for_start_url(_recipe_start_url(recipe)).get("navigation_wait_until") or ""
    ).strip().lower()
    if host_wait in _VALID_NAV_WAIT_UNTIL:
        return host_wait
    return "domcontentloaded"


_MDOCS_FILE_ID_RE = re.compile(r"[?&]mdocs-file=(\d+)", re.I)
_MDOCS_TABLE_ROW_RE = re.compile(r"<tr\b[^>]*>.*?</tr>", re.I | re.S)
_MDOCS_DOWNLOAD_HREF_RE = re.compile(
    r"""(?:href|data-download)=["']([^"']*mdocs-file=\d+[^"']*)["']""",
    re.I,
)


def _mdocs_file_id(url: str) -> int:
    match = _MDOCS_FILE_ID_RE.search(url or "")
    return int(match.group(1)) if match else 0


async def _find_mdocs_pdf_urls(page: Page) -> list[str]:
    """mDocs plugin lists — latest bulletin is first row (site copy)."""
    raw_links = await page.eval_on_selector_all(
        "table.mdocs a[href], table#mdocs-list-table a[href], "
        "a.mdocs-download[href], a[href*='mdocs-file'], "
        ".mdocs a[href], .mdocs-file a[href]",
        "(els) => els.map(el => el.getAttribute('href') || '').filter(Boolean)",
    )
    seen: set[str] = set()
    candidates: list[str] = []
    for raw in raw_links:
        if not isinstance(raw, str) or not raw.strip():
            continue
        resolved = urljoin(page.url, raw.strip())
        lower = resolved.lower()
        if ".pdf" not in lower and "mdocs-file=" not in lower:
            continue
        if _is_non_bulletin_url(resolved):
            continue
        if resolved in seen:
            continue
        seen.add(resolved)
        candidates.append(resolved)
    candidates.sort(
        key=lambda u: (
            _score_bulletin_url(u)[0],
            _score_bulletin_url(u)[1],
            _mdocs_file_id(u),
        ),
        reverse=True,
    )
    return candidates


async def _wait_for_bulletin_content(page: Page, recipe: dict, timeout_ms: int) -> None:
    """Slow hosts: wait for mdocs table, wp-block-file embed, or pdfemb links after commit navigation."""
    playbook = str(recipe.get("playbook_type") or recipe.get("site_type") or "").lower()
    probes: list[str] = []
    pdfemb_site = "pdfemb" in playbook or "wp_pdfemb" in playbook
    if pdfemb_site:
        # Newer PDF Embedder paints canvases and fetches PDFs over the network —
        # often with NO a.pdfemb-viewer[href]. Prefer canvas, then poll network PDFs.
        probes.extend(
            [
                "canvas.pdfemb-viewer",
                "div.pdfemb-viewer canvas",
                "a.pdfemb-viewer[href]",
                'a[class*="pdfemb"][href*=".pdf"]',
            ]
        )
    if "mdocs" in playbook:
        probes.extend(
            [
                "table.mdocs",
                "table#mdocs-list-table",
                "a.mdocs-download",
                "a[href*='mdocs-file']",
                ".mdocs a[href]",
            ]
        )
    if "wp_block" in playbook or "permanent_bulletin" in playbook:
        probes.extend(["object.wp-block-file__embed", ".wp-block-file a[href$='.pdf']"])
    if "mcn_live" in playbook or "mcn_pdf" in playbook:
        probes.extend(
            [
                "a[href$='.pdf']",
                "a[href*='.pdf']",
                "a[href*='bulletin']",
                "a[href*='download']",
            ]
        )
    if "churchmedia" in playbook:
        probes.extend(
            [
                "a[href*='/newsletter/'][href*='.pdf']",
                "a[href*='churchmedia.tv/newsletter/']",
            ]
        )
    if "wix" in playbook:
        probes.extend(
            [
                'article[data-hook="post"]',
                '[data-hook="post-title"]',
                "article",
            ]
        )
    if not probes:
        probes = [
            "a.pdfemb-viewer[href]",
            "table.mdocs",
            "object.wp-block-file__embed",
            "a[href$='.pdf']",
        ]
    budget = min(max(int(timeout_ms), 15_000), 240_000)
    if pdfemb_site:
        per_sel = min(8_000, max(3_000, budget // max(len(probes), 1)))
        for sel in probes:
            try:
                await page.wait_for_selector(sel, timeout=per_sel)
                break
            except PlaywrightTimeoutError:
                continue
        deadline = asyncio.get_event_loop().time() + min(budget / 1000, 25)
        while asyncio.get_event_loop().time() < deadline:
            try:
                found = await page.evaluate(
                    """() => performance.getEntriesByType('resource')
                        .some(r => /\\.pdf($|\\?)/i.test(r.name))"""
                )
            except Exception:
                found = False
            if found:
                return
            await asyncio.sleep(0.5)
        return
    # BUG (found 2026-08-09): this used to give EACH probe the full `budget`
    # timeout, so a recipe with no site_type/playbook_type (falls through to
    # the 4-selector default list above) could burn 4x the per-step timeout
    # just on this one wait — e.g. 4x40s=160s — before ever reaching the
    # click/download steps. That alone accounted for most of the "Total
    # timeout exceeded" failures across a whole diocese (Down & Connor:
    # drumquinparish, carrickparish, holy-familyparish, saintannesparish,
    # glenariffeparish, and ~15 more all share this exact recipe shape).
    #
    # BUG 2 (found 2026-08-09, later same day): dividing the budget still
    # checked probes ONE AT A TIME in sequence, so a slow-rendering site
    # (e.g. holyrosaryparishbelfast's Wix page) burned the full divided
    # timeout on each of the 3 probes that never match (pdfemb/mdocs/
    # wp-block markup this site doesn't use) before finally reaching the
    # 4th ("a[href$='.pdf']") — which the download step's own instant DOM
    # query finds immediately once the page has actually finished
    # rendering. Waiting on all probes AT ONCE (comma-joined CSS selector,
    # matches if ANY of them appears) returns as soon as the real content
    # shows up instead of wasting time walking irrelevant probes first.
    try:
        await page.wait_for_selector(", ".join(probes), timeout=budget)
        return
    except PlaywrightTimeoutError:
        pass
    try:
        wait_after = int(
            _host_profile_for_start_url(recipe.get("start_url") or page.url).get(
                "wait_after_load_ms"
            )
            or 0
        )
    except (TypeError, ValueError):
        wait_after = 0
    if wait_after > 0:
        await asyncio.sleep(min(wait_after / 1000, 120))


_BOT_BLOCK_HTTP_STATUSES = frozenset({403, 429, 503})


def _raise_if_blocked_response(response, url: str) -> None:
    """Surface WAF/bot-block responses distinctly instead of letting the page
    silently render as an error page that later fails with a confusing
    'recipe outdated' selector-not-found message."""
    if response is None:
        return
    status = response.status
    if status in _BOT_BLOCK_HTTP_STATUSES:
        raise RecipeReplayError(
            f"HTTP {status} for {url} — site may be blocking automated access "
            "(not a recipe/selector problem)"
        )


async def _navigate_page(
    page: Page,
    url: str,
    timeout_ms: int,
    *,
    wait_until: str = "domcontentloaded",
) -> None:
    """Navigate with recipe/host wait policy — commit avoids hung domcontentloaded."""
    mode = wait_until if wait_until in _VALID_NAV_WAIT_UNTIL else "domcontentloaded"
    if mode == "commit":
        response = await page.goto(url, timeout=timeout_ms, wait_until="commit")
        _raise_if_blocked_response(response, url)
        try:
            await page.wait_for_load_state(
                "domcontentloaded",
                timeout=min(max(timeout_ms // 2, 15_000), 90_000),
            )
        except PlaywrightTimeoutError:
            pass
        return
    response = await page.goto(url, timeout=timeout_ms, wait_until=mode)
    _raise_if_blocked_response(response, url)


def recipe_path_for(parish_key: str, parishes_dir: Path = PARISHES_DIR) -> Path:
    """Return the path to the recipe JSON for *parish_key*.

    Searches diocese subfolders (derry/, down_and_connor/, unknown/, and any
    other subdirectory) before falling back to the legacy flat path so that
    both old flat layouts and the new subfolder layout work transparently.

    When two dioceses share the same parish_key (Donaghmore: armagh skip vs
    dromore active), prefer an active recipe over skip/inactive.
    """
    recipes_dir = parishes_dir / "recipes"
    candidates: list[Path] = []
    for sub in sorted(recipes_dir.iterdir()) if recipes_dir.exists() else []:
        if sub.is_dir():
            candidate = sub / f"{parish_key}.json"
            if candidate.exists():
                candidates.append(candidate)
    flat = recipes_dir / f"{parish_key}.json"
    if flat.exists() and flat not in candidates:
        candidates.append(flat)
    if not candidates:
        return flat

    def _is_active(path: Path) -> bool:
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except Exception:
            return False
        if not isinstance(data, dict):
            return False
        status = str(data.get("status", "")).strip().lower()
        if data.get("skip") or status in {"dead_url", "inactive"}:
            return False
        return True

    for candidate in candidates:
        if _is_active(candidate):
            return candidate
    return candidates[0]


def load_recipe(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError as exc:
        raise RecipeReplayError(f"Recipe not found: {path}") from exc
    except Exception as exc:
        raise RecipeReplayError(f"Invalid recipe JSON: {path}") from exc

    steps = data.get("steps")
    if not isinstance(steps, list) or not steps:
        raise RecipeReplayError("Recipe has no steps")
    return data


def _is_pdf_content(data: bytes) -> bool:
    return data[:4] == b"%PDF"


def _is_document_url(url: str) -> bool:
    return is_cloud_document_url(url)


def _normalize_doc_url(url: str) -> str:
    return normalize_document_url(url)


def _office_bytes_look_like_rtf(body: bytes) -> bool:
    return body.lstrip()[:5].startswith(b"{\\rtf")


async def _convert_docx_to_pdf_bytes(docx_bytes: bytes) -> bytes:
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        suffix = (
            ".rtf" if _office_bytes_look_like_rtf(docx_bytes)
            else ".doc" if docx_bytes[:4] == b"\xd0\xcf\x11\xe0"
            else ".docx"
        )
        docx_path = tmp_path / f"bulletin{suffix}"
        out_pdf = tmp_path / "bulletin.pdf"
        docx_path.write_bytes(docx_bytes)
        libreoffice_error = ""

        try:
            result = subprocess.run(
                [
                    "libreoffice",
                    "--headless",
                    "--convert-to",
                    "pdf",
                    "--outdir",
                    str(tmp_path),
                    str(docx_path),
                ],
                capture_output=True,
                timeout=DOCX_CONVERSION_TIMEOUT_S,
            )
            if result.returncode == 0 and out_pdf.exists():
                return out_pdf.read_bytes()
            libreoffice_error = (result.stderr or b"").decode("utf-8", errors="ignore").strip()
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass

        if suffix == ".rtf":
            extra = f" LibreOffice error: {libreoffice_error}" if libreoffice_error else ""
            raise RecipeReplayError(
                f"Could not convert RTF newsletter to PDF (needs LibreOffice).{extra}"
            )

        try:
            import docx as _docx  # type: ignore[import]
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.lib.units import cm
            from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
        except ImportError as exc:
            suffix = f" LibreOffice error: {libreoffice_error}" if libreoffice_error else ""
            raise RecipeReplayError(
                f"Could not convert DOCX to PDF (missing converter dependencies).{suffix}"
            ) from exc

        doc = _docx.Document(str(docx_path))
        lines = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
        if not lines:
            raise RecipeReplayError("DOCX has no text content")

        fallback_pdf = tmp_path / "fallback.pdf"
        styles = getSampleStyleSheet()
        pdf_doc = SimpleDocTemplate(
            str(fallback_pdf),
            pagesize=A4,
            topMargin=2 * cm,
            bottomMargin=2 * cm,
            leftMargin=2.5 * cm,
            rightMargin=2.5 * cm,
        )
        story = []
        for line in lines:
            safe = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            story.append(Paragraph(safe, styles["Normal"]))
            story.append(Spacer(1, 0.15 * cm))
        pdf_doc.build(story)
        return fallback_pdf.read_bytes()


_PAGE_ISSUE_DATES: dict[int, date] = {}


def _remember_page_issue_date(page: Page, stated: date | None) -> None:
    """Keep a Drive row date for the download URL that comes back later.

    Bruckless clicks 26.10.18.pdf, then Drive redirects to a file-id link
    with no date. The date has to travel with the page, not only the first URL.
    """
    if page is None or stated is None:
        return
    _PAGE_ISSUE_DATES[id(page)] = stated


def _with_remembered_issue_date(page: Page | None, url: str) -> str:
    stated = _PAGE_ISSUE_DATES.get(id(page)) if page is not None else None
    if stated is None:
        return url
    return url_with_stated_issue_date(url or "", stated)


def _download_source_url(download, page: Page) -> str:
    """Prefer the download's own resource URL over page.url.

    Native browser downloads (e.g. a Wix/GoDaddy ``<a href>`` to a .docx/.pdf
    with no in-page navigation) commonly leave ``page.url`` pointing at the
    listing page the link was clicked from, not the dated file itself. That
    silently defeats URL-based staleness detection (harvester.fetcher calls
    check_bulletin_freshness(result.url, target)) — a 9-week-stale bulletin
    reported as the listing page URL has no date to detect and always passes
    as fresh (found 2026-08-09, parishofhannahstown). ``download.url`` is the
    actual resource the browser fetched and should be used whenever it looks
    like a real document URL.
    """
    try:
        url = (download.url or "").strip()
    except Exception:
        url = ""
    chosen = url if url and _looks_like_http_url(url) else page.url
    suggested = ""
    try:
        suggested = download.suggested_filename or ""
    except Exception:
        suggested = ""
    named = parse_dotted_download_name(suggested)
    if named is not None:
        chosen = url_with_stated_issue_date(chosen, named)
        _remember_page_issue_date(page, named)
    return _with_remembered_issue_date(page, chosen)


async def _save_download_to_pdf(download, dest: Path) -> str:
    suggested = (download.suggested_filename or "").lower()
    if suggested.endswith(".docx") or suggested.endswith(".doc"):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_docx = Path(tmpdir) / "download.docx"
            await download.save_as(str(tmp_docx))
            pdf_bytes = await _convert_docx_to_pdf_bytes(tmp_docx.read_bytes())
            dest.write_bytes(pdf_bytes)
            return "docx_to_pdf"

    await download.save_as(str(dest))
    return "pdf"


async def _download_document_url(
    page: Page,
    raw_url: str,
    dest: Path,
    *,
    timeout_ms: int = PAGE_LOAD_TIMEOUT_MS,
) -> tuple[str, str]:
    url = _normalize_doc_url(raw_url)
    if _is_non_bulletin_url(url):
        raise RecipeReplayError(f"Refusing non-bulletin document URL: {raw_url}")
    response = await page.request.get(url, timeout=timeout_ms)
    if not response.ok:
        raise RecipeReplayError(f"HTTP {response.status} for {raw_url}")

    body = await response.body()
    content_type = response.headers.get("content-type", "")
    if (
        "text/html" in content_type
        and "drive.usercontent.google.com/download" in url.lower()
        and not _is_pdf_content(body)
    ):
        interstitial_html = body.decode("utf-8", errors="ignore")
        confirm = gdrive_confirm_token(interstitial_html)
        if confirm:
            uuid = gdrive_confirm_uuid(interstitial_html)
            confirm_url = gdrive_download_url_with_confirm(url, confirm, uuid)
            response = await page.request.get(confirm_url, timeout=timeout_ms)
            if not response.ok:
                raise RecipeReplayError(f"HTTP {response.status} for {confirm_url}")
            body = await response.body()
            content_type = response.headers.get("content-type", "")

    path = urlparse(url.lower()).path
    def _done(kind: str) -> tuple[str, str]:
        return _with_remembered_issue_date(page, raw_url), kind

    if path.endswith(".docx"):
        pdf_bytes = await _convert_docx_to_pdf_bytes(body)
        dest.write_bytes(pdf_bytes)
        return _done("docx_to_pdf")

    if _is_pdf_content(body):
        dest.write_bytes(body)
        return _done("pdf")

    if looks_like_image_bytes(body):
        try:
            write_image_bytes_as_pdf(dest, body)
            return _done("image_to_pdf")
        except Exception as exc:
            raise RecipeReplayError(f"Invalid image content for bulletin conversion: {raw_url}") from exc

    if "text/html" in content_type:
        raise RecipeReplayError(f"Server returned HTML instead of document for {raw_url}")

    dest.write_bytes(body)
    return _done("pdf")


async def _click_dropfiles_locator_download(
    page: Page,
    locator,
    dest: Path,
    timeout_ms: int,
) -> tuple[str, str] | None:
    """Click one Dropfiles download locator and convert the result to PDF."""
    try:
        await locator.wait_for(state="visible", timeout=min(timeout_ms, 10_000))
        href = (await locator.get_attribute("href") or "").strip()
        async with page.expect_download(timeout=timeout_ms) as dl_info:
            await locator.click(timeout=timeout_ms)
        download = await dl_info.value
        file_type = await _save_download_to_pdf(download, dest)
        source = urljoin(page.url, href) if href else page.url
        return source, file_type
    except Exception:
        return None


def _dropfiles_example_href_from_recipe(recipe: dict) -> str:
    for step in recipe.get("steps") or []:
        if not isinstance(step, dict):
            continue
        href = str(step.get("href") or "").strip()
        if href and extract_newsletter_number(href) is not None:
            return href
        url = str(step.get("url") or "").strip()
        if url and extract_newsletter_number(url) is not None:
            return url
    return ""


def _create_connection_ipv4(
    address,
    timeout=socket._GLOBAL_DEFAULT_TIMEOUT,
    source_address=None,
    *args,
    **kwargs,
):
    """Connect using A-records only so a blackholed IPv6 never eats the budget.

    GitHub Actions often has AAAA first; urllib then sits on IPv6 until the
    per-attempt timeout and never reaches a working IPv4 path (Limavady /
    Claudy onewebmedia). If the host has no A record, fall back to the
    default resolver (IPv6-only hosts).
    """
    host, port = address
    try:
        addrinfo = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
    except OSError:
        addrinfo = []
    if not addrinfo:
        return socket.create_connection(address, timeout, source_address, *args, **kwargs)
    err: OSError | None = None
    for family, socktype, proto, _canon, sockaddr in addrinfo:
        sock = None
        try:
            sock = socket.socket(family, socktype, proto)
            if timeout is not socket._GLOBAL_DEFAULT_TIMEOUT:
                sock.settimeout(timeout)
            else:
                sock.settimeout(socket.getdefaulttimeout())
            if source_address:
                sock.bind(source_address)
            sock.connect(sockaddr)
            return sock
        except OSError as exc:
            err = exc
            if sock is not None:
                sock.close()
    if err is not None:
        raise err
    raise OSError(f"IPv4 connect failed for {host}:{port}")


class _IPv4HTTPConnection(HTTPConnection):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._create_connection = _create_connection_ipv4


class _IPv4HTTPSConnection(HTTPSConnection):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._create_connection = _create_connection_ipv4


class _IPv4HTTPHandler(HTTPHandler):
    def http_open(self, req):
        return self.do_open(_IPv4HTTPConnection, req)


class _IPv4HTTPSHandler(HTTPSHandler):
    def https_open(self, req):
        return self.do_open(_IPv4HTTPSConnection, req, context=self._context)


def _urlopen_ipv4(request, timeout=None, context=None, cookie_jar=None):
    """urlopen-compatible GET that connects via IPv4 A-records first.

    *cookie_jar* is kept across retries. A SiteGround challenge sets a
    cookie on the first answer. The next try with that cookie is the file.
    """
    handlers = []
    if cookie_jar is not None:
        handlers.append(HTTPCookieProcessor(cookie_jar))
    if context is None:
        handlers.extend((_IPv4HTTPHandler, _IPv4HTTPSHandler()))
    else:
        handlers.extend((_IPv4HTTPHandler, _IPv4HTTPSHandler(context=context)))
    opener = build_opener(*handlers)
    return opener.open(request, timeout=timeout)


def _ok_http_body(response) -> tuple[bytes, dict[str, str]] | None:
    """Accept HTTP 200, or a body with no status (file:// via FileHandler)."""
    body = response.read()
    status = getattr(response, "status", None)
    if not body or status not in {None, 200}:
        return None
    headers = {k.lower(): v for k, v in response.headers.items()}
    return body, headers


def _hard_page_forbidden(exc: HTTPError) -> bool:
    """A static 403 page. Retrying urllib never turns it into the PDF.

    Cloyne 24/10/2026: HEAD is the newsletter, urllib and curl GET are this
    HTML page, and a Chrome TLS fingerprint GET is the PDF.
    """
    if getattr(exc, "code", None) != 403:
        return False
    try:
        snippet = (exc.read(2000) or b"").lower()
    except Exception:
        return False
    return (
        b"access to this page is forbidden" in snippet
        or b"<title>403 - forbidden</title>" in snippet
    )


def _chrome_impersonation_get(
    url: str,
    timeout_s: float,
) -> tuple[bytes, dict[str, str]] | None:
    """One Chrome-fingerprint GET. The caller caps how long this may run."""
    try:
        from curl_cffi import requests as curl_requests
    except ImportError:
        return None
    try:
        response = curl_requests.get(
            url,
            impersonate="chrome",
            timeout=max(5.0, float(timeout_s)),
            allow_redirects=True,
        )
    except Exception:
        return None
    if getattr(response, "status_code", None) != 200:
        return None
    body = getattr(response, "content", None) or b""
    if not body:
        return None
    raw_headers = getattr(response, "headers", {}) or {}
    headers = {str(key).lower(): str(value) for key, value in raw_headers.items()}
    return body, headers


def _fetch_with_chrome_impersonation(
    url: str,
    timeout_s: float,
) -> tuple[bytes, dict[str, str]] | None:
    """One GET using Chrome's TLS fingerprint. Only after a hard 403.

    A stuck handshake must not hold the parish until the 190s budget dies.
    The worker is not waited on after the cap.
    """
    cap = max(5.0, float(timeout_s))
    pool = ThreadPoolExecutor(max_workers=1)
    try:
        future = pool.submit(_chrome_impersonation_get, url, cap)
        return future.result(timeout=cap + 2)
    except FuturesTimeout:
        return None
    except Exception:
        return None
    finally:
        pool.shutdown(wait=False, cancel_futures=True)


def _fetch_pdf_short_ua(url: str, timeout_s: float) -> tuple[int | None, bytes]:
    """GET with a short browser token.

    Cloyne 24/10/2026 returns the PDF to ``Mozilla/5.0`` and a 403 page to
    the long Chrome token the normal downloader sends.
    """
    request = Request(quote_http_url(url), headers={"User-Agent": "Mozilla/5.0"})
    try:
        with _urlopen_ipv4(request, timeout=timeout_s) as response:
            body = response.read()
            status = getattr(response, "status", None)
            return status, body or b""
    except HTTPError as exc:
        return exc.code, b""
    except Exception:
        return None, b""


def _fetch_short_ua_hit(
    url: str,
    timeout_s: float,
    cookie_jar: CookieJar | None = None,
    context: ssl.SSLContext | None = None,
) -> tuple[bytes, dict[str, str]] | None:
    """Short-token GET. SiteGround's long Chrome token often stays on 202.

    13/11/2026: Assumption Ballyfermot, Cloyne, and Crossmolina returned the
    PDF to ``Mozilla/5.0`` and an sgcaptcha page to the long Chrome token.
    Foxrock's WAF 403s that same short browser token from some cloud IPs and
    still returns the PDF to ``curl/8.5.0``.
    """
    # Batch discovery run 44843561638 recovered real current-week files on
    # three SiteGround/WAF parishes using this third, truthful project UA while
    # their WAF replay recipes failed under Chrome/short/curl tokens.
    for user_agent in (
        "Mozilla/5.0",
        "curl/8.5.0",
        "ParishPress-BatchDiscovery/1.0 (+https://www.parishpress.ie/)",
    ):
        request = Request(
            quote_http_url(url),
            headers={"User-Agent": user_agent, "Accept": "*/*"},
        )
        try:
            with _urlopen_ipv4(
                request,
                timeout=timeout_s,
                context=context,
                cookie_jar=cookie_jar,
            ) as response:
                hit = _ok_http_body(response)
                if hit:
                    return hit
        except Exception:
            continue
    return None


def _http_body_is_html(body: bytes, headers: dict[str, str]) -> bool:
    """True for a 200 HTML page. PDFs and empty bodies are not printable HTML."""
    if not body or body[:5] == b"%PDF-":
        return False
    ctype = (headers.get("content-type") or "").lower()
    stripped = body.lstrip()[:64].lower()
    if "html" in ctype:
        return True
    return stripped.startswith(b"<!doctype html") or stripped.startswith(b"<html")


def _inject_html_base_href(html: str, url: str) -> str:
    """Keep the fetched HTML. Add a base href so relative URLs resolve locally."""
    href = (url or "").replace("&", "&amp;").replace('"', "&quot;")
    base = f'<base href="{href}">'
    if re.search(r"<head\b", html, re.I):
        return re.sub(r"(<head\b[^>]*>)", r"\1" + base, html, count=1, flags=re.I)
    return f"<!DOCTYPE html><html><head>{base}</head><body>{html}</body></html>"


def _recipe_http_first_html(recipe: dict) -> bool:
    """Pinned HTML post: GET over HTTP/1.1, then print. Do not Playwright goto."""
    if not recipe.get("http_first"):
        return False
    for step in reversed(recipe.get("steps") or []):
        if not isinstance(step, dict):
            continue
        action = str(step.get("action") or "").strip()
        if action in {"print_to_pdf", "html"}:
            return True
        if action:
            return False
    return False


def _recipe_print_skip_listing_nav(recipe: dict) -> bool:
    for step in reversed(recipe.get("steps") or []):
        if not isinstance(step, dict):
            continue
        if str(step.get("action") or "").strip() in {"print_to_pdf", "html"}:
            return bool(step.get("skip_listing_nav", True))
    return True


async def _try_http_first_html_print(
    url: str,
    dest: Path,
    browser: Browser,
    target_date: date | None,
    recipe: dict,
) -> tuple[str, str] | None:
    """GET HTML with Mozilla/5.0 then curl/8.5.0, then print_to_pdf.

    Chromium Page.goto of magherafeltparish.org hits ERR_HTTP2_PROTOCOL_ERROR.
    urllib is HTTP/1.1. Fail-fast if the GET misses — do not goto the live URL.
    Abort page subresources so print does not reopen HTTP2.
    """
    hit = await asyncio.to_thread(_fetch_short_ua_hit, url, 20)
    if not hit:
        return None
    body, headers = hit
    if not _http_body_is_html(body, headers):
        return None
    if recipe.get("weekly_html_archive") == "dated_sunday_h1":
        from .weekly_html_archive import write_weekly_html_issue

        if not target_date or not write_weekly_html_issue(body.decode("utf-8", "replace"), target_date, dest):
            return None
        _verify_bulletin_pdf(dest, recipe.get("max_bulletin_pages"), target=target_date)
        return url, "print_to_pdf"
    if scope := recipe.get("rolling_html_issue"):
        from .rolling_html_issue import write_rolling_html_issue

        if not target_date or not write_rolling_html_issue(
            body.decode("utf-8", "replace"), target_date, dest, scope
        ):
            return None
        _verify_bulletin_pdf(dest, recipe.get("max_bulletin_pages"), target=target_date)
        return url, "print_to_pdf"
    html = _inject_html_base_href(body.decode("utf-8", "ignore"), url)
    context = await browser.new_context(accept_downloads=True)
    page = await context.new_page()
    try:

        async def _abort_network(route):
            try:
                await route.abort()
            except Exception:
                pass

        try:
            await page.route("**/*", _abort_network)
        except Exception:
            pass
        await page.set_content(html, wait_until="domcontentloaded")
        print_target = target_date if target_date is not None else date.today()
        await _smart_print_page_to_pdf(
            page,
            dest,
            print_target,
            wait_ms=400,
            skip_listing_nav=_recipe_print_skip_listing_nav(recipe),
            max_pages=recipe.get("max_bulletin_pages"),
        )
        return url, "print_to_pdf"
    finally:
        await context.close()


def _fetch_sunday_pdf_bytes(url: str) -> bytes | None:
    """One Sunday upload. 404 is a miss. A 403 page gets one Chrome GET."""
    status, body = _fetch_pdf_short_ua(url, 12)
    if body[:5] == b"%PDF-":
        return body
    if status == 404:
        return None
    hit = _fetch_with_chrome_impersonation(url, 12)
    if hit and hit[0][:5] == b"%PDF-":
        return hit[0]
    return None


async def _browser_pdf_bytes(browser: Browser, url: str) -> bytes | None:
    """Read the PDF through the browser's own network stack.

    urllib's long Chrome token gets a 403 page. The browser GET of the same
    uploads URL is the file. Cloyne, 24/10/2026.
    """
    captured: dict[str, bytes] = {}
    context = await browser.new_context()
    page = await context.new_page()

    async def handle(route):
        try:
            response = await route.fetch(timeout=15_000)
            body = await response.body()
            captured["body"] = body
            await route.fulfill(
                status=response.status,
                headers=dict(response.headers),
                body=body,
            )
        except Exception:
            try:
                await route.abort()
            except Exception:
                pass

    try:
        await page.route("**/*", handle)
        try:
            await page.goto(url, wait_until="commit", timeout=20_000)
        except Exception:
            pass
        body = captured.get("body") or b""
        if body[:5] == b"%PDF-":
            return body
        return None
    finally:
        await context.close()


async def _try_sunday_upload_pdf(
    start_url: str,
    dest: Path,
    target_date: date,
    browser: Browser | None = None,
) -> tuple[str, str] | None:
    """This Sunday's uploads file, before the media library.

    The browser's own network stack is asked first. urllib's long token
    gets a 403 page from this site. A 404 is a miss.
    """
    from .newsletter_brain import extra_sunday_names, filename_shapes

    parsed = urlparse(start_url)
    if not parsed.scheme or not parsed.netloc:
        return None
    origin = f"{parsed.scheme}://{parsed.netloc}"
    folder = (
        f"{origin}/wp-content/uploads/{target_date.year}/"
        f"{target_date.month:02d}/"
    )
    host_names = extra_sunday_names(parsed.netloc, target_date)
    names = host_names + [
        name for name in filename_shapes(target_date) if name.lower().endswith(".pdf")
    ]
    names.sort(
        key=lambda name: (
            0 if name in host_names else 1,
            0 if name.lower().startswith("newsletter-") else 1,
            name,
        )
    )
    if browser is not None and names:
        first = host_names[0] if host_names else next(
            (name for name in names if name.lower().startswith("newsletter-")),
            names[0],
        )
        url = folder + first
        try:
            body = await asyncio.wait_for(_browser_pdf_bytes(browser, url), 25)
        except Exception:
            body = None
        print(
            f"  sunday browser {first}: {'pdf' if body else 'miss'}",
            flush=True,
        )
        if body and body[:5] == b"%PDF-":
            dest.write_bytes(body)
            return url, "pdf"
    for name in names[:3]:
        url = folder + name
        body = await asyncio.to_thread(_fetch_sunday_pdf_bytes, url)
        if body and body[:5] == b"%PDF-":
            dest.write_bytes(body)
            return url, "pdf"
    return None


def _chrome_file_or_none(
    url: str,
    timeout_s: float,
    want_file: bool,
) -> tuple[bytes, dict[str, str]] | None:
    hit = _fetch_with_chrome_impersonation(url, timeout_s)
    if hit and (
        not want_file or _dropfiles_body_looks_like_file(hit[1], hit[0])
    ):
        return hit
    return None


def _fetch_bytes_with_retries(
    url: str,
    *,
    max_attempts: int,
    per_attempt_timeout_s: float,
    total_budget_s: float,
    want_file: bool = False,
) -> tuple[bytes, dict[str, str]] | None:
    """Plain-HTTP (no browser) GET with retries, run off the event loop.

    See the module-level _DROPFILES_HTTP_* comment for why this exists —
    urllib gets through the sg-captcha challenge far more often than a full
    Playwright navigation to the identical URL. Redirects are followed
    (SEF URL -> index.php?task=frontfile.download -> file). Connects IPv4
    first so a blackholed AAAA cannot burn the attempt. Tries verified TLS
    first; one unverified retry only when the cert is expired / unverifiable.
    Do not raise per_attempt_timeout_s or total_budget_s to paper over this.
    """
    started = time.monotonic()
    attempts = 0
    cookie_jar = CookieJar()
    headers_out = {"User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
    )}
    url = quote_http_url(url)
    if not url:
        return None
    insecure_ctx: ssl.SSLContext | None = None
    prefer_unverified = False
    tried_short_ua = False
    while attempts < max_attempts and (time.monotonic() - started) < total_budget_s:
        attempts += 1
        request = Request(url, headers=headers_out)
        try:
            ctx = insecure_ctx if prefer_unverified else None
            with _urlopen_ipv4(
                request,
                timeout=per_attempt_timeout_s,
                context=ctx,
                cookie_jar=cookie_jar,
            ) as response:
                status = getattr(response, "status", None)
                if status not in {None, 200}:
                    # 202 is a bot challenge, not an HTTP error. One short
                    # token. Cong Cross & The Neale (05/12/2026): its 202 body
                    # did not say "sgcaptcha", the long token stayed on 202/502
                    # and Mozilla/5.0, curl and the ParishPress token all got
                    # the 200 page — so any 202 earns the short-token try.
                    if status == 202 and not tried_short_ua:
                        tried_short_ua = True
                        short_hit = _fetch_short_ua_hit(
                            url, per_attempt_timeout_s, None
                        )
                        if short_hit and (
                            not want_file
                            or _dropfiles_body_looks_like_file(
                                short_hit[1], short_hit[0]
                            )
                        ):
                            return short_hit
                    continue
                hit = _ok_http_body(response)
                if hit and (
                    not want_file
                    or _dropfiles_body_looks_like_file(hit[1], hit[0])
                ):
                    return hit
        except HTTPError as exc:
            # Missing predicted files are a hard miss — do not burn the
            # shared retry budget on 404/410 (newtownkillea dated uploads).
            if exc.code in {404, 410}:
                return None
            # A 5xx/429 to the long Chrome token (Cong's host: 502 to Chrome,
            # 200 to short tokens, 05/12/2026). One short-token try first.
            if exc.code in {429, 500, 502, 503, 504} and not tried_short_ua:
                tried_short_ua = True
                short_hit = _fetch_short_ua_hit(url, per_attempt_timeout_s, None)
                if short_hit and (
                    not want_file
                    or _dropfiles_body_looks_like_file(short_hit[1], short_hit[0])
                ):
                    return short_hit
            # 403 is final for the long Chrome token. One short token
            # (Cloyne / Churchtown Apache page), then one Chrome GET.
            # Do not loop the long token until the parish budget dies.
            if exc.code == 403:
                if not tried_short_ua:
                    tried_short_ua = True
                    short_hit = _fetch_short_ua_hit(
                        url, per_attempt_timeout_s, None
                    )
                    if short_hit and (
                        not want_file
                        or _dropfiles_body_looks_like_file(
                            short_hit[1], short_hit[0]
                        )
                    ):
                        return short_hit
                return _chrome_file_or_none(
                    url, per_attempt_timeout_s, want_file
                )
            if _hard_page_forbidden(exc):
                return _chrome_file_or_none(
                    url, per_attempt_timeout_s, want_file
                )
        except Exception as exc:
            cert_error = _is_certificate_verify_error(exc)
            # SiteGround sometimes drops the long Chrome token (RemoteDisconnected)
            # instead of returning the 202 page. One short token, same as 202.
            # Do not do that on an expired certificate: the next try is unverified TLS.
            if not cert_error and not tried_short_ua:
                tried_short_ua = True
                short_hit = _fetch_short_ua_hit(url, per_attempt_timeout_s, None)
                if short_hit and (
                    not want_file
                    or _dropfiles_body_looks_like_file(short_hit[1], short_hit[0])
                ):
                    return short_hit
            if prefer_unverified or not cert_error:
                continue
            # Expired leaf (limavadyparish.org) or missing intermediate
            # (mucknoparish.ie). Retry this URL once without verify.
            prefer_unverified = True
            if insecure_ctx is None:
                insecure_ctx = _insecure_ssl_context()
            try:
                with _urlopen_ipv4(
                    request,
                    timeout=per_attempt_timeout_s,
                    context=insecure_ctx,
                    cookie_jar=cookie_jar,
                ) as response:
                    hit = _ok_http_body(response)
                    if hit and (
                        not want_file
                        or _dropfiles_body_looks_like_file(hit[1], hit[0])
                    ):
                        return hit
            except HTTPError as ssl_exc:
                if ssl_exc.code in {404, 410}:
                    return None
                # Muckno (04/12/2026): broken certificate chain AND a WAF that
                # 403s the long Chrome token. The short-token retry above ran
                # with verification on, so it never got past the certificate.
                # Try the short/honest tokens unverified before giving up.
                if ssl_exc.code == 403:
                    short_hit = _fetch_short_ua_hit(
                        url, per_attempt_timeout_s, None, context=insecure_ctx
                    )
                    if short_hit and (
                        not want_file
                        or _dropfiles_body_looks_like_file(short_hit[1], short_hit[0])
                    ):
                        return short_hit
                if _hard_page_forbidden(ssl_exc):
                    return _chrome_file_or_none(
                        url, per_attempt_timeout_s, want_file
                    )
            except Exception:
                pass
    return None


def _dropfiles_body_looks_like_file(headers: dict[str, str], body: bytes) -> bool:
    """Distinguish a real downloaded file from a challenge-passed-through page.

    A successful HTTP 200 through the WAF isn't automatically the right
    answer — a wrong/nonexistent predicted item ID also returns 200, just
    with the ordinary homepage HTML (Joomla silently redirects unknown
    Itemids home) instead of a Content-Disposition: attachment file.
    """
    if not body:
        return False
    content_type = (headers.get("content-type") or "").lower()
    content_disposition = (headers.get("content-disposition") or "").lower()
    if "attachment" in content_disposition:
        return True
    if _is_pdf_content(body) or body[:2] == b"PK" or _office_bytes_look_like_rtf(body):
        return True
    if body[:3] == b"\xff\xd8\xff" or body[:8] == b"\x89PNG\r\n\x1a\n":  # JPEG / PNG
        return True
    if "text/html" in content_type:
        return False
    return content_type.startswith(("application/", "image/"))


async def _save_dropfiles_bytes_to_pdf(
    body: bytes, headers: dict[str, str], url: str, dest: Path
) -> str:
    content_disposition = headers.get("content-disposition") or ""
    name_match = re.search(r'filename="?([^";]+)"?', content_disposition, re.IGNORECASE)
    filename = (name_match.group(1) if name_match else urlparse(url).path).lower()
    if _is_pdf_content(body):
        dest.write_bytes(body)
        return "pdf"
    if filename.endswith((".docx", ".doc")) or body[:2] == b"PK":
        pdf_bytes = await _convert_docx_to_pdf_bytes(body)
        dest.write_bytes(pdf_bytes)
        return "docx_to_pdf"
    if looks_like_image_bytes(body):
        # JPEG, PNG, and WEBP (Our Lady of Victories Newsletter-8-Nov-26.webp).
        write_image_bytes_as_pdf(dest, body)
        return "image_to_pdf"
    raise RecipeReplayError(f"Unrecognized Dropfiles file content for {url}")


def _mcn_fetch_newsletter_url(
    camera_url: str, church_id_hint: int | None = None
) -> tuple[str, date | None] | None:
    """Read MCN's newsletter JSON using its verified church ID.

    A camera page may be unavailable or blocked even while its JSON API
    works. Trained MCN recipes already record a numeric church ID, so that
    is the preferred stable identifier; otherwise discover it from HTML.
    Only accept a hint for a genuine mcn.live /Camera/ URL. Never pin the
    changing newsletter UUID or accept an arbitrary third-party endpoint.
    """
    parsed = urlparse(camera_url)
    if (
        parsed.scheme != "https"
        or (parsed.hostname or "").lower() not in {"mcn.live", "www.mcn.live"}
        or not parsed.path.lower().startswith("/camera/")
    ):
        return None
    church_id = ""
    if isinstance(church_id_hint, int) and 0 < church_id_hint < 100000:
        church_id = str(church_id_hint)
    if not church_id:
        html_hit = _fetch_bytes_with_retries(
            camera_url,
            max_attempts=2,
            per_attempt_timeout_s=15,
            total_budget_s=25,
        )
        if not html_hit:
            return None
        body, _headers = html_hit
        church_id = extract_mcn_church_id(body.decode("utf-8", "ignore"))
    if not church_id:
        return None
    api = mcn_profile_data_url(camera_url, church_id)
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
        ),
        "Content-Type": "application/json;charset=UTF-8",
        "Accept": "application/json",
    }
    try:
        request = Request(api, data=b"{}", method="POST", headers=headers)
        with urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8", "ignore") or "{}")
    except Exception:
        return None
    if not isinstance(payload, dict):
        return None
    newsletter_url = mcn_newsletter_url_from_profile(payload)
    if not newsletter_url:
        return None
    return newsletter_url, mcn_newsletter_stated_date(payload)


async def _try_http_document_url(url: str, dest: Path) -> tuple[str, str] | None:
    """Follow redirects and save PDF/DOCX/image without opening Playwright."""
    hit = _fetch_bytes_with_retries(
        url,
        max_attempts=3,
        per_attempt_timeout_s=20,
        total_budget_s=40,
    )
    if not hit:
        return None
    body, headers = hit
    if not _dropfiles_body_looks_like_file(headers, body):
        return None
    try:
        kind = await _save_dropfiles_bytes_to_pdf(body, headers, url, dest)
    except RecipeReplayError:
        return None
    return url, kind


async def _try_mcn_live_newsletter(
    start_url: str, dest: Path, *, church_id_hint: int | None = None
) -> tuple[str, str] | None:
    if church_id_hint is None:
        fetched = await asyncio.to_thread(_mcn_fetch_newsletter_url, start_url)
    else:
        fetched = await asyncio.to_thread(
            _mcn_fetch_newsletter_url, start_url, church_id_hint
        )
    if not fetched:
        return None
    newsletter_url, stated = fetched
    downloaded = await _try_http_document_url(newsletter_url, dest)
    if not downloaded:
        return None
    saved_url, kind = downloaded
    # The cloudfront id has no date. Keep the card date so an older line
    # inside the PDF cannot mark this week's file as last month.
    if stated is not None and extract_bulletin_date(saved_url) is None:
        saved_url = url_with_stated_issue_date(saved_url, stated)
    return saved_url, kind


async def _try_drive_year_folder_pdf(
    start_url: str,
    dest: Path,
    target: date,
) -> tuple[str, str] | None:
    """Open the parent Drive folder, then the year folder, then the newest PDF.

    The year name comes from the harvest Sunday (2026, 2027, …). The year
    folder id is not stored on the recipe, because next year's folder is new.
    Download is plain HTTP. A browser goto of the Drive download link aborts.
    """
    parent_id = drive_folder_id_from_url(start_url)
    if not parent_id:
        return None

    def _list(folder_id: str) -> str | None:
        hit = _fetch_bytes_with_retries(
            f"https://drive.google.com/embeddedfolderview?id={folder_id}",
            max_attempts=2,
            per_attempt_timeout_s=20,
            total_budget_s=35,
        )
        if not hit:
            return None
        return hit[0].decode("utf-8", "replace")

    parent_html = await asyncio.to_thread(_list, parent_id)
    if not parent_html:
        return None
    year_id = drive_year_folder_id(
        parse_drive_embedded_entries(parent_html), target.year
    )
    if not year_id:
        return None
    year_html = await asyncio.to_thread(_list, year_id)
    if not year_html:
        return None
    picked = newest_drive_pdf_on_or_before(
        parse_drive_embedded_entries(year_html), target
    )
    if not picked:
        return None
    found_date, file_id = picked
    # The file id has no date. Bruckless names the Sunday in the row
    # (26.10.18.pdf). An older line inside the PDF must not replace it.
    download_url = url_with_stated_issue_date(
        "https://drive.usercontent.google.com/download"
        f"?id={file_id}&export=download",
        found_date,
    )
    saved = await _try_http_document_url(download_url, dest)
    if saved:
        return url_with_stated_issue_date(saved[0], found_date), saved[1]
    hit = await asyncio.to_thread(
        _fetch_bytes_with_retries,
        download_url,
        max_attempts=2,
        per_attempt_timeout_s=20,
        total_budget_s=35,
    )
    if not hit:
        return None
    html = hit[0].decode("utf-8", "replace")
    confirm = gdrive_confirm_token(html)
    if not confirm:
        return None
    confirmed = gdrive_download_url_with_confirm(
        download_url, confirm, gdrive_confirm_uuid(html)
    )
    saved = await _try_http_document_url(confirmed, dest)
    if not saved:
        return None
    return url_with_stated_issue_date(saved[0], found_date), saved[1]


def _churchmedia_fetch_newsletter_url(listing_url: str, slug: str = "") -> str | None:
    """Plain-HTTP: listing slug → getChannelAbout → newsletter_url (no ?cb=)."""
    token = (slug or "").strip() or (churchmedia_slug_from_url(listing_url) or "")
    if not token:
        return None
    api = churchmedia_channel_about_url(token)
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json",
    }
    try:
        request = Request(api, headers=headers)
        with urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8", "ignore") or "{}")
    except Exception:
        return None
    body = payload if isinstance(payload, dict) else None
    url = churchmedia_newsletter_url_from_about(body)
    sunday = churchmedia_newsletter_upload_sunday(body)
    if url and sunday is not None and extract_bulletin_date(url) is None:
        url = url_with_stated_issue_date(url, sunday)
    return url


async def _try_churchmedia_newsletter(
    start_url: str,
    dest: Path,
    recipe: dict | None = None,
) -> tuple[str, str] | None:
    """HTTP-first: current churchmedia newsletter, then optional fallback PDFs."""
    slug = ""
    fallbacks: list[str] = []
    if isinstance(recipe, dict):
        slug = str(recipe.get("churchmedia_slug") or "").strip()
        raw_fallbacks = recipe.get("fallback_document_urls") or []
        if isinstance(raw_fallbacks, list):
            fallbacks = [
                str(item).strip()
                for item in raw_fallbacks
                if isinstance(item, str) and str(item).strip()
            ]
    newsletter_url = await asyncio.to_thread(
        _churchmedia_fetch_newsletter_url, start_url, slug
    )
    candidates: list[str] = []
    if newsletter_url:
        candidates.append(newsletter_url)
    for extra in fallbacks:
        if extra not in candidates:
            candidates.append(extra)
    for url in candidates:
        found = await _try_http_document_url(url, dest)
        if found:
            return found
    return None


def _extract_mdocs_dated_downloads(
    html: str,
    base_url: str,
    *,
    year_hint: int,
) -> list[tuple[date, str]]:
    """Pair each mDocs ?mdocs-file= download with the date on its table row."""
    from .bulletin_freshness import extract_bulletin_date

    scored: list[tuple[date, str]] = []
    yearless_rows: list[tuple[date, str]] = []
    seen: set[str] = set()
    for row in _MDOCS_TABLE_ROW_RE.findall(html or ""):
        href_match = _MDOCS_DOWNLOAD_HREF_RE.search(row)
        if not href_match:
            continue
        url = urljoin(base_url, href_match.group(1).strip())
        if not url or url in seen or _is_non_bulletin_url(url):
            continue
        text = unquote(re.sub(r"<[^>]+>", " ", row))
        found = extract_date_from_string(text) or extract_bulletin_date(text)
        if found is None:
            yearless = yearless_slug_date(text, year_hint)
            if yearless is not None:
                seen.add(url)
                yearless_rows.append((yearless, url))
            continue
        seen.add(url)
        scored.append((found, url))
    # A row titled only "6th December" gets this year's date. Portstewart's
    # listing (03/12/2026) has an old ?mdocs-file=5241 row like that (a 2020
    # bulletin), which beat the real 29/11/2026 row (9619). Trust a yearless
    # row only when its file id is at least as new as every row with a year.
    newest_dated_id = max((_mdocs_file_id(u) for _, u in scored), default=0)
    scored.extend(
        (found, url)
        for found, url in yearless_rows
        if _mdocs_file_id(url) >= newest_dated_id
    )
    return scored


def _pick_newest_mdocs_download(
    scored: list[tuple[date, str]],
    target_date: date,
) -> str | None:
    """Newest dated mDocs file, allowing next-Sunday posts within the scrape window."""
    ahead = target_date + timedelta(days=_HTTP_SCRAPE_AHEAD_DAYS)
    eligible = [(found, url) for found, url in scored if found <= ahead]
    if not eligible:
        return None
    found, url = max(eligible, key=lambda item: (item[0], _mdocs_file_id(item[1])))
    return url


def _mdocs_listing_url_candidates(listing_url: str) -> list[str]:
    """Try the recorded listing, then the opposite HTTP/HTTPS scheme."""
    url = (listing_url or "").strip()
    if not url:
        return []
    out = [url]
    parsed = urlparse(url)
    if parsed.scheme == "https":
        out.append("http://" + url[len("https://") :])
    elif parsed.scheme == "http":
        out.append("https://" + url[len("http://") :])
    seen: set[str] = set()
    unique: list[str] = []
    for item in out:
        if item not in seen:
            seen.add(item)
            unique.append(item)
    return unique


async def _try_http_scrape_mdocs(
    listing_url: str,
    dest: Path,
    target_date: date,
) -> tuple[str, str] | None:
    """Fetch the mDocs listing via plain HTTP and download the newest dated PDF.

    Portstewart (and other Memphis Documents tables) server-render
    ``?mdocs-file=NNNN`` download links. Those URLs have no ``.pdf`` suffix, so
    the generic HTTP-scrape helper misses them, and a Playwright click on the
    title dropdown (``href="#"``) never captures a file.
    """
    for url in _mdocs_listing_url_candidates(listing_url):
        listing_result = await asyncio.to_thread(
            _fetch_bytes_with_retries,
            url,
            max_attempts=_DROPFILES_HTTP_ATTEMPTS,
            per_attempt_timeout_s=_DROPFILES_HTTP_PER_ATTEMPT_TIMEOUT_S,
            total_budget_s=_DROPFILES_HTTP_LISTING_BUDGET_S,
        )
        if not listing_result:
            continue
        listing_body, listing_headers = listing_result
        if "text/html" not in (listing_headers.get("content-type") or "").lower():
            continue
        listing_html = listing_body.decode("utf-8", errors="ignore")
        scored = _extract_mdocs_dated_downloads(
            listing_html, url, year_hint=target_date.year
        )
        pdf_url = _pick_newest_mdocs_download(scored, target_date)
        if not pdf_url:
            continue
        found = await _try_http_document_url(pdf_url, dest)
        if found:
            return found
    return None


def _extract_dropfiles_candidates_from_html(html: str, base_url: str) -> list[tuple[int, str]]:
    """Find real mod_downloadlink hrefs in raw listing HTML (no bs4 dependency)."""
    out: list[tuple[int, str]] = []
    for match in _MOD_DOWNLOADLINK_HREF_RE.finditer(html):
        href = match.group(1) or match.group(2)
        if not href:
            continue
        absolute = urljoin(base_url, href)
        id_match = _DROPFILES_FILE_ID_RE.search(absolute)
        if id_match:
            out.append((int(id_match.group(1)), absolute))
    return out


def _dropfiles_download_url_variants(url: str) -> list[str]:
    """SEF Dropfiles href plus the unblocked ``task=frontfile.download`` form."""
    out: list[str] = []
    url = (url or "").strip()
    if url:
        out.append(url)
    task = dropfiles_task_download_url(url)
    if task and task not in out:
        out.append(task)
    return out


_WIX_ERROR_PAGE_RE = re.compile(
    r"page you.?re looking for|isn.?t here|doesn.?t exist|errorPage|wix-error",
    re.IGNORECASE,
)


def _wix_html_looks_live(url: str, headers: dict[str, str], body: bytes) -> bool:
    """True when a Wix dated-slug GET is a real bulletin page, not a 404 shell."""
    if not body:
        return False
    if body[:4] == b"%PDF":
        return True
    if len(body) < 80_000:
        return False
    ct = (headers.get("content-type") or "").lower()
    if "html" not in ct and not body[:30].lower().lstrip().startswith((b"<!doctype", b"<html")):
        return False
    text = body.decode("utf-8", errors="replace")
    if _WIX_ERROR_PAGE_RE.search(text[:20_000]):
        return False
    leaf = urlparse(url).path.rstrip("/").rsplit("/", 1)[-1]
    leaf = re.sub(r"^copy-of-", "", leaf, flags=re.IGNORECASE)
    slug_bits = leaf.replace("-", "_")
    return bool(slug_bits) and slug_bits.lower() in text.lower().replace("-", "_")


async def _try_resolve_wix_dated_slug(
    example_urls: list[str],
    target_date: date,
    *,
    weeks_back: int = 3,
) -> str | None:
    """HTTP-probe canonical and ``copy-of-`` Wix slugs; return the first live page."""
    candidates: list[str] = []
    for example in example_urls:
        example = (example or "").strip()
        if not example:
            continue
        for url in wix_dated_slug_candidates(
            example, target_date, weeks_back=weeks_back
        ):
            if url not in candidates:
                candidates.append(url)
    for url in candidates:
        result = await asyncio.to_thread(
            _fetch_bytes_with_retries,
            url,
            max_attempts=2,
            per_attempt_timeout_s=8.0,
            total_budget_s=10.0,
        )
        if not result:
            continue
        body, headers = result
        if _wix_html_looks_live(url, headers, body):
            return url
    return None


async def _try_dropfiles_predicted_downloads(
    page: Page,
    dest: Path,
    example_href: str,
    timeout_ms: int,
    *,
    target_date: date | None,
) -> tuple[str, str] | None:
    """Fallback 3 for WAF-flaky Joomla Dropfiles sites (threepatrons.org,
    stmarysportglenone.org — same SiteGround-hosted sg-captcha challenge).

    Tier 1: plain-HTTP-retry the listing page itself (bypasses the browser
            fingerprint the WAF flags) and parse out the REAL newest
            mod_downloadlink href — preferred over guessing, since the site
            doesn't always post on the expected weekly cadence (confirmed
            2026-08-10: stmarysportglenone.org was still one Sunday behind).
    Tier 2: if the listing itself can't be fetched within budget, fall back
            to sequential-ID + liturgical-title URL prediction (existing
            predict_dropfiles_bulletin_urls), each tried via plain-HTTP-retry.
    Tier 3: last resort, the original browser-navigation probe — kept in case
            some other WAF variant responds better to a real browser.
    """
    if target_date is None:
        return None
    started = time.monotonic()

    def _remaining_budget(safety_margin_s: float = 5.0) -> float:
        return _DROPFILES_HTTP_OVERALL_BUDGET_S - (time.monotonic() - started) - safety_margin_s

    listing_url = page.url if page and _looks_like_http_url(page.url) else ""
    if listing_url and _remaining_budget() > 0:
        listing_result = await asyncio.to_thread(
            _fetch_bytes_with_retries,
            listing_url,
            max_attempts=_DROPFILES_HTTP_ATTEMPTS,
            per_attempt_timeout_s=_DROPFILES_HTTP_PER_ATTEMPT_TIMEOUT_S,
            total_budget_s=min(_DROPFILES_HTTP_LISTING_BUDGET_S, _remaining_budget()),
        )
        if listing_result:
            listing_body, listing_headers = listing_result
            if "text/html" in (listing_headers.get("content-type") or "").lower():
                html = listing_body.decode("utf-8", errors="ignore")
                candidates = _extract_dropfiles_candidates_from_html(html, listing_url)
                if candidates and _remaining_budget() > 0:
                    _best_id, best_url = max(candidates)
                    for file_url in _dropfiles_download_url_variants(best_url):
                        if _remaining_budget() <= 0:
                            break
                        file_result = await asyncio.to_thread(
                            _fetch_bytes_with_retries,
                            file_url,
                            max_attempts=_DROPFILES_HTTP_ATTEMPTS,
                            per_attempt_timeout_s=_DROPFILES_HTTP_PER_ATTEMPT_TIMEOUT_S,
                            total_budget_s=min(_DROPFILES_HTTP_FILE_BUDGET_S, _remaining_budget()),
                        )
                        if not file_result:
                            continue
                        file_body, file_headers = file_result
                        if _dropfiles_body_looks_like_file(file_headers, file_body):
                            try:
                                file_type = await _save_dropfiles_bytes_to_pdf(
                                    file_body, file_headers, file_url, dest
                                )
                                return file_url, file_type
                            except RecipeReplayError:
                                continue

    if example_href:
        predicted: list[str] = []
        for candidate in predict_dropfiles_bulletin_urls(example_href, target_date)[:4]:
            for variant in _dropfiles_download_url_variants(candidate):
                if variant not in predicted:
                    predicted.append(variant)
        for candidate in predicted:
            if _remaining_budget() <= 0:
                break
            candidate_result = await asyncio.to_thread(
                _fetch_bytes_with_retries,
                candidate,
                max_attempts=_DROPFILES_HTTP_ATTEMPTS,
                per_attempt_timeout_s=_DROPFILES_HTTP_PER_ATTEMPT_TIMEOUT_S,
                total_budget_s=min(_DROPFILES_HTTP_PREDICTED_BUDGET_S, _remaining_budget()),
            )
            if not candidate_result:
                continue
            candidate_body, candidate_headers = candidate_result
            if not _dropfiles_body_looks_like_file(candidate_headers, candidate_body):
                continue
            try:
                file_type = await _save_dropfiles_bytes_to_pdf(
                    candidate_body, candidate_headers, candidate, dest
                )
                return candidate, file_type
            except RecipeReplayError:
                continue

    if not example_href:
        return None

    # Tier 3 (last resort): original browser-navigation probe.
    probe_timeout_ms = min(max(int(timeout_ms), 1), 12_000)
    block_hits = 0
    for candidate in predict_dropfiles_bulletin_urls(example_href, target_date)[:6]:
        # Direct browser download only — do not recurse into listing discovery.
        try:
            async with page.expect_download(timeout=probe_timeout_ms) as dl_info:
                response = await page.goto(
                    candidate, timeout=probe_timeout_ms, wait_until="commit"
                )
            if response is not None and response.status in _BOT_BLOCK_HTTP_STATUSES:
                block_hits += 1
                if block_hits >= 2:
                    return None
                continue
            download = await dl_info.value
            file_type = await _save_download_to_pdf(download, dest)
            return candidate, file_type
        except Exception:
            pass
        try:
            return await _download_document_url(
                page, candidate, dest, timeout_ms=probe_timeout_ms
            )
        except RecipeReplayError as exc:
            if "blocking automated access" in str(exc).lower() or "HTTP 403" in str(exc):
                block_hits += 1
                if block_hits >= 2:
                    return None
            continue
    return None


_PDFEMB_IFRAME_SRC_RE = re.compile(
    r'\bpdfembed-iframe\b[^>]*\bsrc="([^"]+)"|\bsrc="([^"]+)"[^>]*\bpdfembed-iframe\b',
    re.IGNORECASE,
)
_WP_UPLOAD_IMAGE_RE = re.compile(
    r"(?:(?P<origin>https?://[^\s\"'<>]+?)/)?wp-content/uploads/"
    r"(?P<year>20\d{2})/(?P<month>0[1-9]|1[0-2])/"
    r"(?P<name>[A-Za-z0-9_.%\-]+\.(?:png|jpe?g))",
    re.IGNORECASE,
)
# Flat wp-content/uploads/Name-25-Oct-2026.jpg (no /YYYY/MM/ folder).
# Rathdrum proved 02/11/2026: Newsletter-Sunday-25-Oct-2026-Page-1….jpg.
# Require a digit in the basename so logos/icons without dates stay out.
_WP_FLAT_UPLOAD_IMAGE_RE = re.compile(
    r"(?:(?P<origin>https?://[^\s\"'<>]+?)/)?wp-content/uploads/"
    r"(?P<name>[A-Za-z0-9_.%\-]*\d[A-Za-z0-9_.%\-]*\.(?:png|jpe?g))",
    re.IGNORECASE,
)
# Squarespace Church Newsletter PNGs (Newtowncashel): absolute CDN URLs with
# Newsletter_YYYYMMDD in the basename. Query/srcset tails are stripped.
_SQUARESPACE_DATED_NEWSLETTER_IMAGE_RE = re.compile(
    r"(?P<url>https?://images\.squarespace-cdn\.com/content/"
    r"[^\s\"'<>]+/(?P<name>Newsletter_\d{8}\.(?:png|jpe?g)))"
    r"(?:\?[^\s\"'<>]*)?",
    re.IGNORECASE,
)
# WP thumbs: -726x1024.jpg and -726x1024-1.jpg (Rathdrum). Keep -scaled.jpg.
_RESIZED_IMAGE_SUFFIX_RE = re.compile(
    r"-\d+x\d+(?:-\d+)?\.(?:png|jpe?g)$", re.IGNORECASE
)
# Ardlea / St John Vianney: newsletters.php lists
# /resources/8%20Nov%202026%2C%20page%20one.jpg (not wp-content/uploads).
_RESOURCE_DATED_IMAGE_RE = re.compile(
    r"""(?:src|href)\s*=\s*["']([^"']*resources/[^"']+\.(?:jpe?g|png))""",
    re.IGNORECASE,
)


def _wp_upload_abs_url(match: re.Match[str], base_url: str) -> str:
    """Keep Jetpack/CDN hosts from the page. Do not rewrite i0.wp.com to origin."""
    year = int(match.group("year"))
    month = int(match.group("month"))
    name = match.group("name")
    origin = match.group("origin")
    if origin:
        return f"{origin}/wp-content/uploads/{year:04d}/{month:02d}/{name}"
    return urljoin(base_url, f"/wp-content/uploads/{year:04d}/{month:02d}/{name}")


def _wp_flat_upload_abs_url(match: re.Match[str], base_url: str) -> str:
    """Absolute URL for flat /wp-content/uploads/<file> (no year/month folder)."""
    name = match.group("name")
    origin = match.group("origin")
    if origin:
        return f"{origin}/wp-content/uploads/{name}"
    return urljoin(base_url, f"/wp-content/uploads/{name}")


def _href_match_blob(url: str) -> str:
    """Lowercased href with %20/spaces folded to hyphens for pattern checks.

    Muckno filenames are usually hyphenated (clontibret-muckno-bulletin) but
    the same words can appear as ``F Clontibret Muckno Bulletin 23rd AUG.pdf``.
    """
    return unquote(url or "").lower().replace(" ", "-")


def _is_certificate_verify_error(exc: BaseException) -> bool:
    if isinstance(exc, ssl.SSLCertVerificationError):
        return True
    reason = getattr(exc, "reason", None)
    if isinstance(reason, ssl.SSLCertVerificationError):
        return True
    text = f"{type(reason).__name__ if reason is not None else ''} {reason} {exc}".lower()
    return (
        "certificate_verify" in text
        or "certificate verify failed" in text
        or "sslcertverificationerror" in text
        or "certificate has expired" in text
        or "certificate expired" in text
    )


def _insecure_ssl_context() -> ssl.SSLContext:
    """Last-resort context for parish hosts that omit the CA intermediate.

    mucknoparish.ie (proved 23/08/2026) sends only the leaf cert signed by
    Sectigo Public Server Authentication CA DV R36. urlopen then fails with
    CERTIFICATE_VERIFY_FAILED and the scrape reports a false 'no PDF'.
    """
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


_A_HREF_WITH_TEXT_RE = re.compile(
    r"""<a\b[^>]*\bhref=["']([^"']+)["'][^>]*>(.*?)</a>""",
    re.IGNORECASE | re.DOTALL,
)
_IFRAME_OR_EMBED_SRC_RE = re.compile(
    r"""<(?:iframe|embed)\b[^>]*?\bsrc=["']([^"']+)["']""",
    re.IGNORECASE,
)
_OBJECT_DATA_RE = re.compile(
    r"""<object\b[^>]*?\bdata=["']([^"']+)["']""",
    re.IGNORECASE,
)
_QUERY_URL_PARAM_RE = re.compile(r"""[?&]url=([^&"'#\s]+)""", re.IGNORECASE)


def _listing_src_to_file_url(raw: str, base_url: str) -> str:
    """Turn an iframe src / viewer wrapper / url= value into the real file URL."""
    text = (raw or "").strip()
    if not text:
        return ""
    absolute = urljoin(base_url, text)
    unwrapped = unwrap_docs_viewer_url(absolute)
    if unwrapped and unwrapped != absolute:
        return unwrapped
    decoded = unquote(text)
    if decoded.lower().startswith(("http://", "https://")):
        return unwrap_docs_viewer_url(decoded) or decoded
    return urljoin(base_url, decoded)


def _anchor_inner_text(inner: str) -> str:
    text = re.sub(r"<[^>]+>", " ", inner or "")
    return re.sub(r"\s+", " ", text).strip()


_DFLIP_SOURCE_ATTR_RE = re.compile(
    r"""\b(?:data-)?source\s*=\s*["']([^"']+?\.pdf(?:\?[^"']*)?)["']""", re.IGNORECASE
)
_DFLIP_SOURCE_JSON_RE = re.compile(
    r'"source"\s*:\s*"([^"]+?\.pdf(?:\?[^"]*)?)"', re.IGNORECASE
)
# Wix "pdf-flipbook" widget (Holy Rosary Belfast, 07/12/2026): the PDF is in a
# widget-data JSON attribute as "fileUrl":"...pdf","fileTitle":"PDF Bulletin
# Sunday 6th December 2026.pdf" -- the hashed file name carries no date, the
# title does, so keep the title as the link text.
_WIX_FLIPBOOK_RE = re.compile(
    r'"fileUrl"\s*:\s*"([^"]+?\.pdf(?:\?[^"]*)?)"\s*,\s*"fileTitle"\s*:\s*"([^"]*)"',
    re.IGNORECASE,
)


def _extract_matching_href_texts(
    html: str, base_url: str, keyword_patterns: list[str]
) -> list[tuple[str, str]]:
    """Return (absolute_href, link_text) pairs for matching listing links.

    Hashed One.com files (Galloon / Newtownbutler ``S25C-*.pdf``) have no
    date in the URL — the Sunday is only in the anchor text. Keep href-only
    leftovers so PDF Embedder / bare ``href`` still scrape.
    """
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    patterns = [str(p).lower() for p in keyword_patterns if p]

    def _want(href: str) -> bool:
        if not patterns:
            return False
        blob = _href_match_blob(href)
        return any(pat in blob for pat in patterns)

    index: dict[str, int] = {}
    for href, inner in _A_HREF_WITH_TEXT_RE.findall(html or ""):
        href = unescape(href or "")
        if not _want(href):
            continue
        absolute = urljoin(base_url, href)
        text = _anchor_inner_text(inner)
        if absolute in seen:
            # Dungannon 06/12/2026: picture link (no text) first, then the title
            # link, then "Read more". Keep the title, not the first empty text.
            i = index.get(absolute)
            if i is not None and text and not re.fullmatch(r"(?i)\s*(read more|more|view|open|download)\W*", text):
                old_text = out[i][1]
                if not old_text or re.fullmatch(r"(?i)\s*(read more|more|view|open|download)\W*", old_text):
                    out[i] = (absolute, text)
            continue
        seen.add(absolute)
        index[absolute] = len(out)
        out.append((absolute, text))
    for href in re.findall(r"""href=["']([^"']+)["']""", html or "", re.IGNORECASE):
        href = unescape(href or "")
        if not _want(href):
            continue
        absolute = urljoin(base_url, href)
        if absolute in seen:
            continue
        seen.add(absolute)
        out.append((absolute, ""))
    # PDF Embedder writes &#038; between query args. Unescape before the
    # iframe / url= search or the real PDF never scores (Terenure 10/11/2026).
    plain = unescape(html or "")
    extra_raw: list[str] = []
    extra_raw.extend(_IFRAME_OR_EMBED_SRC_RE.findall(plain))
    extra_raw.extend(_OBJECT_DATA_RE.findall(plain))
    extra_raw.extend(_QUERY_URL_PARAM_RE.findall(plain))
    # DearFlip flipbooks keep the PDF in source="..." / data-source="..." or
    # in a JSON "source":"https:\/\/...pdf" option, never in an <a href>
    # (Blessington newsletter posts, 13/11/2026).
    extra_raw.extend(_DFLIP_SOURCE_ATTR_RE.findall(plain))
    extra_raw.extend(
        raw.replace("\\/", "/") for raw in _DFLIP_SOURCE_JSON_RE.findall(plain)
    )
    for raw in extra_raw:
        file_url = _listing_src_to_file_url(raw, base_url)
        if not file_url:
            continue
        if not (_want(file_url) or _want(raw)):
            continue
        if file_url in seen:
            continue
        seen.add(file_url)
        out.append((file_url, ""))
    for raw, title in _WIX_FLIPBOOK_RE.findall(plain):
        file_url = _listing_src_to_file_url(raw.replace("\\/", "/"), base_url)
        if not file_url or not (_want(file_url) or _want(raw)):
            continue
        if file_url in seen:
            continue
        seen.add(file_url)
        out.append((file_url, title))
    # WordPress Download Manager (Charleville, 05/12/2026): each newsletter is
    # a package card — title "6th December 2026", then a button whose
    # ?wpdmdl=<id> link sits in a data/onclick attribute, never an <a href>.
    # Pair each link with the last title text before it.
    for m in _WPDM_LINK_RE.finditer(plain):
        file_url = urljoin(base_url, m.group(1).replace("&amp;", "&"))
        if not _want(file_url) or file_url in seen:
            continue
        before = re.sub(r"<[^>]+>", " ", plain[max(0, m.start() - 2500): m.start()])
        dates = _WPDM_TITLE_DATE_RE.findall(before)
        seen.add(file_url)
        out.append((file_url, dates[-1] if dates else ""))
    return out


_WPDM_LINK_RE = re.compile(r"""(https?://[^"'\s<>]*?[?&](?:amp;)?wpdmdl=\d+[^"'\s<>]*)""", re.I)
_WPDM_TITLE_DATE_RE = re.compile(
    r"\b\d{1,2}(?:st|nd|rd|th)?\s+(?:January|February|March|April|May|June|July|August|"
    r"September|October|November|December)\s+20\d\d\b",
    re.I,
)


def _extract_matching_hrefs(html: str, base_url: str, keyword_patterns: list[str]) -> list[str]:
    """Plain-regex href extraction (no bs4 dependency) for WAF-flaky sites where
    we fetch raw HTML via plain HTTP retries instead of a Playwright DOM."""
    out: list[str] = []
    seen: set[str] = set()
    patterns = [str(p).lower() for p in keyword_patterns if p]
    for href in re.findall(r"""href=["']([^"']+)["']""", html, re.IGNORECASE):
        blob = _href_match_blob(href)
        if not any(pat in blob for pat in patterns):
            continue
        absolute = urljoin(base_url, href)
        if absolute not in seen:
            seen.add(absolute)
            out.append(absolute)
    return out


# Harvest Sunday is last Sunday Mon–Sat. Parishes sometimes post next
# Sunday's file on Thursday/Friday (milfordrathmullanparishes 2026-08-21:
# the listing only had Parish-Newsletter-Sunday-23rd-August.pdf). A +3
# cutoff rejected that as "too new" and reported a false miss.
_HTTP_SCRAPE_AHEAD_DAYS = 7


_NEWSLETTER_MDY_RE = re.compile(
    r"Newsletter-(\d{1,2})-(\d{1,2})-(\d{4})",
    re.IGNORECASE,
)


_MONTH_WORD_RE = re.compile(
    r"(?<![a-z])(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*(?![a-z])", re.I
)


def _liturgical_year_hint(blob: str, default_year: int) -> int:
    """A year written in the file name ("2nd-sunday-advent-b-2026.pdf") beats the /uploads/YYYY/ folder."""
    name = unquote(urlparse(blob).path.rsplit("/", 1)[-1]) if "/" in blob else blob
    m = re.search(r"(?<!\d)(20\d\d)(?!\d)", name)
    if m:
        return int(m.group(1))
    return year_hint_from_upload_url(blob, default_year)


def _http_scrape_item_date(text: str, target_date: date) -> date | None:
    """Date from a URL or listing-page label. Empty text is a miss."""
    from .bulletin_freshness import extract_bulletin_date

    blob = (text or "").strip()
    if not blob:
        return None
    # Enniskeane Newsletter-10-25-2026.pdf is US MM-DD-YYYY (25/10/2026).
    # Plain UK DD-MM-YYYY would reject 10-25 (month 25) and misread 10-04 as
    # 10 April. Prefer the DD/MM vs MM/DD reading nearer the harvest Sunday.
    m = _NEWSLETTER_MDY_RE.search(blob)
    if m:
        a, b, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
        candidates: list[date] = []
        for day, month in ((a, b), (b, a)):
            try:
                candidates.append(date(year, month, day))
            except ValueError:
                continue
        if candidates:
            return min(candidates, key=lambda d: abs((d - target_date).days))
    # Balally (05/12/2026) uploads every newsletter into an old /2020/06/
    # folder: "Newsletter-28th-29th-November.pdf" was dated 28/06/2020. A day
    # and month written in the file name beat the folder; a name with no
    # year takes the year nearest the harvest Sunday.
    if "/" in blob:
        fname = unquote(urlparse(blob).path.rsplit("/", 1)[-1])
        if _MONTH_WORD_RE.search(fname):
            # Weekend names ("Nov-28th-29th") mean the Sunday: the yearless
            # reader picks it, so it goes first.
            named = yearless_slug_date(
                fname, target_date.year, near=target_date
            ) or extract_date_from_string(fname)
            folder = re.search(r"/(20\d\d)/(\d\d)/", urlparse(blob).path)
            # Only overrule a folder that disagrees with the name's month
            # (Bree "Nov-28th-29th" in /2026/11/ keeps the old reading, 29/11).
            if named and folder and int(folder.group(2)) != named.month:
                return named
    # Prefer the filename's own date over WordPress /uploads/YYYY/MM/
    # folder dates — Malin uploads March bulletins into /2026/04/, and
    # extract_bulletin_date then treats "29th-March" as 29/04.
    found = (
        extract_date_from_string(blob)
        or liturgical_date_from_text(
            blob, _liturgical_year_hint(blob, target_date.year)
        )
        or extract_bulletin_date(blob)
        or yearless_slug_date(blob, target_date.year, near=target_date)
    )
    if found:
        return found
    # Sacred Heart Belfast names files ParishBulletin29thNovember2026-<hash>.pdf
    # (02/12/2026). Only the filename, split at camelCase joins, is re-read.
    name = unquote(urlparse(blob).path.rsplit("/", 1)[-1]) if "/" in blob else blob
    split = re.sub(r"(?<=[a-z])(?=[A-Z0-9])|(?<=[0-9])(?=[A-Z])", " ", name)
    if split != name:
        return extract_date_from_string(split)
    return None


def _date_in_explicit_bulletin_range(label: str, target_date: date) -> bool:
    """Recognise a *labelled* Saturday–Sunday/week range covering target.

    Kincasslagh lists '14th-21st November' for the Sunday 15 Nov issue.
    A month folder or old-looking filename must not override the explicitly
    stated issue span. Never interpret arbitrary numbers in PDF bytes or a
    filename as a range. Require a named month and a bounded 1–8 day span;
    the downloaded PDF is still subject to the printed-date freshness gate.
    """
    text = re.sub(r"\s+", " ", (label or "").strip())
    match = re.search(
        r"(?<!\d)(\d{1,2})(?:st|nd|rd|th)?\s*[-–—]\s*"
        r"(\d{1,2})(?:st|nd|rd|th)?\s+"
        r"(January|February|March|April|May|June|July|August|"
        r"September|October|November|December)\b"
        r"(?:\s+(20\d{2}))?",
        text,
        re.IGNORECASE,
    )
    if not match:
        return False
    start_day, end_day = int(match.group(1)), int(match.group(2))
    month = (
        "january february march april may june july august september "
        "october november december"
    ).split().index(match.group(3).lower()) + 1
    year = int(match.group(4)) if match.group(4) else target_date.year
    try:
        start = date(year, month, start_day)
        end = date(year, month, end_day)
    except ValueError:
        return False
    return 0 <= (end - start).days <= 8 and start <= target_date <= end


_CURRENT_ISSUE_LABEL_RE = re.compile(
    r"^\s*(?:this\s+week'?s|current|latest)\s+(?:parish\s+|weekly\s+)?(?:newsletter|bulletin)\s*$",
    re.IGNORECASE,
)


def _is_current_issue_label(text: str) -> bool:
    """Link text that names the live issue, e.g. 'Current Newsletter'."""
    return bool(_CURRENT_ISSUE_LABEL_RE.match(str(text or "")))


def _score_http_scrape_pdf_hrefs(
    hrefs: list[str],
    target_date: date,
    labels: dict[str, str] | None = None,
    previous_url: str | None = None,
) -> list[tuple[date, str]]:
    """Rank listing-page PDF hrefs by extracted bulletin date.

    Drops non-bulletin URLs (Order of Mass, GDPR, …) and anything dated
    more than a week after the harvest Sunday. Yearless slugs such as
    Parish-Newsletter-Sunday-9th-August.pdf are dated with the harvest year.
    When the URL has no date (hashed ``S25C-*.pdf``, ``Aug 16  2026.pdf``),
    score the listing link text if one was passed.
    An undated href whose URL changed vs last harvest is scored as the
    harvest Sunday for ranking only — that does not stamp bulletin_date.
    """
    from .bulletin_freshness import range_covering_target

    scored: list[tuple[date, str]] = []
    ahead = target_date + timedelta(days=_HTTP_SCRAPE_AHEAD_DAYS)
    for href in hrefs:
        if _is_non_bulletin_url(href):
            continue
        path = urlparse(href).path.lower()
        # Logos, favicons and WordPress thumbnails (-32x32.jpg) are never the
        # bulletin; Balally's cropped site icons scored as dated files.
        if _is_site_furniture(href) or re.search(r"-\d{2,4}x\d{2,4}\.(?:jpe?g|png|webp)$", path):
            continue
        # Cappagh /b/13 is a PDF with no .pdf suffix (GET application/pdf).
        # Joomla download_gallery dlc.php (Tourlestrane / Kilmactigue) also
        # returns application/pdf with no .pdf in the path (found 28/09/2026).
        extensionless_ok = bool(
            re.search(r"/b/\d+/?$", path)
            or path.endswith("dlc.php")
            # Download Monitor (Holy Trinity / Donaghmede) serves the PDF from
            # /download/8th-november-2026/ with no .pdf in the address.
            or "/download/" in path
            # Joomla /news/routedownload/*.html is a redirect/thank-you page
            # whose matching /news/download/*.html serves real PDF bytes.
            or ("/routedownload/" in path and path.endswith(".html"))
            # Limerick Cathedral (Murasaki CMS) "Current Newsletter" link:
            # /index.cfm/_api/render/file/?fileID=... serves the PDF and the
            # fileID changes weekly (found 07/12/2026).
            or "/_api/render/file" in path
        )
        # Mayo.ie sometimes posts this Sunday as .jpg while older weeks stay .pdf
        # (Balla-Belcarra 25-10-2026.jpg vs 18-10-2026.pdf — proved 29/10/2026).
        # Our Lady of Victories posts the week as a .webp.
        if (
            not path.endswith((".pdf", ".docx", ".doc", ".rtf", ".jpg", ".jpeg", ".png", ".webp"))
            and not extensionless_ok
        ):
            continue
        # Prefer an explicit current-week range on the listing link over
        # the upload filename: an archive may title a 14–21 November issue
        # while storing the PDF under an opaque or misleading name.
        if labels and _date_in_explicit_bulletin_range(labels.get(href, ""), target_date):
            found = target_date
        elif range_covering_target(href.rsplit("/", 1)[-1], target_date):
            # Clondalkin "Sunday-20th-and-27th-December-2026.pdf" is this Sunday's too, not only the 27th's.
            found = target_date
        else:
            found = _http_scrape_item_date(href, target_date)
            if not found and labels:
                found = _http_scrape_item_date(labels.get(href, ""), target_date)
            # Limerick Cathedral header link "Current Newsletter" (07/12/2026):
            # the site itself says this undated file is the live issue. Only
            # for undated hrefs: a dated filename still wins (Kilbroney).
            if not found and labels and _is_current_issue_label(labels.get(href, "")):
                found = target_date
        # A changed *undated* address only stands in for this Sunday when it is
        # a document. Templeogue / Mullagh (04/12/2026): favicon.webp and
        # favicon.jpg differed from last week's diocese-page URL, scored as
        # "this Sunday", and were wrapped into 3–5 KB PDFs instead of the
        # dated newsletter.
        if (
            not found
            and not _is_site_furniture(href)
            and not path.endswith((".jpg", ".jpeg", ".png", ".webp"))
            and bulletin_url_changed(previous_url, href)
        ):
            found = target_date
        if found and found <= ahead:
            scored.append((found, href))
    return scored


def _newest_dated_post_url_from_listing(
    html: str,
    base_url: str,
    post_slug_patterns: list[str],
    target_date: date,
) -> str | None:
    """Pick the newest dated HTML post from a category/listing page.

    Used when the listing itself has no PDF hrefs (Muckno weekly-bulletin
    archive: this week's file is only on the post page).
    """
    if not html or not post_slug_patterns:
        return None
    hrefs = _extract_matching_hrefs(html, base_url, post_slug_patterns)
    scored = list(_score_wordpress_post_hrefs(hrefs, target_date))
    # Link-text dates too, not only when slugs give none (Dungannon 06/12/2026: one old
    # slug 'pentecost-sunday' (June) was dated, so 'Parish Bulletin ^ & 13 December 2026'
    # was never read). The newest wins.
    scored += _score_post_link_texts(html, base_url, post_slug_patterns, target_date)
    if not scored:
        return None
    return max(scored)[1]


def _same_week_numbered_post(
    html: str, base: str, slug_prefix: str, target: date,
) -> str | None:
    """Same-origin WP permalinks with a publication date and numbered slug."""
    listing = urlparse(base)
    if listing.scheme != "https":
        return None
    candidates: dict[date, set[str]] = {}
    pattern = re.compile(rf"/(20\d\d)/(\d{{2}})/(\d{{2}})/{re.escape(slug_prefix)}\d+/?")
    for href in _extract_matching_hrefs(html, base, [slug_prefix]):
        url = urlparse(href)
        if url.scheme != "https" or url.netloc.casefold() != listing.netloc.casefold():
            continue
        match = pattern.fullmatch(url.path)
        if not match:
            continue
        try:
            posted = date(*map(int, match.groups()))
        except ValueError:
            continue
        if target - timedelta(days=6) <= posted <= target:
            candidates.setdefault(posted, set()).add(url._replace(query="", fragment="").geturl())
    newest = candidates[max(candidates)] if candidates else set()
    return next(iter(newest)) if len(newest) == 1 else None


def _same_week_post_from_title(
    html: str, base_url: str, path_patterns: list[str], title_prefixes: list[str],
    target_date: date,
) -> str | None:
    """Opt-in for trusted archives with opaque, undated article URLs."""
    listing = urlparse(base_url)
    listing_origin = (listing.scheme, listing.netloc.casefold())
    matches: set[str] = set()
    for href, text in _extract_matching_href_texts(html, base_url, path_patterns):
        url = urlparse(href)
        if listing.scheme not in {"https", "http"} or not listing.netloc or (
            url.scheme, url.netloc.casefold()
        ) != listing_origin:
            continue
        if _is_non_bulletin_url(href):
            continue
        title = html_lib.unescape(text).strip()
        for prefix in title_prefixes:
            if not title.casefold().startswith(prefix.casefold()):
                continue
            suffix = title[len(prefix):]
            if not suffix or suffix[0] not in " :–—-":
                continue
            date_text = suffix.lstrip(" :–—-")
            # An undated tag link or a future/old issue is not the requested article.
            if re.search(r"\b20\d{2}\b", date_text) and extract_date_from_string(date_text) == target_date:
                matches.add(href)
    # Avoid guessing if the publisher has issued two conflicting titles.
    return next(iter(matches)) if len(matches) == 1 else None


_TWO_SUNDAY_LABEL_RE = re.compile(
    r"&\s*(\d{1,2})(?:st|nd|rd|th)?\s+(January|February|March|April|May|June|July|August|"
    r"September|October|November|December)\s+(20\d\d)",
    re.I,
)


def _score_post_link_texts(
    html: str, base_url: str, post_slug_patterns: list[str], target_date: date
) -> list[tuple[date, str]]:
    """Dates from the link text when post URLs carry none.

    Dungannon (05/12/2026): parish-bulletin----december-.html?a_id=905, text
    'Parish Bulletin 22 & 29 November 2026'. A two-Sunday paper counts from
    its first Sunday (the later date less 7 days), so 'X & 13 December'
    covers 6 December even when X is garbled.
    """
    scored: list[tuple[date, str]] = []
    for href, text in _extract_matching_href_texts(html, base_url, post_slug_patterns):
        # '&amp;' in the raw anchor text hid the '&' (Dungannon 06/12/2026).
        text = html_lib.unescape(text or "")
        found = None
        two = _TWO_SUNDAY_LABEL_RE.search(text)
        if two:
            try:
                later = datetime.strptime(" ".join(two.groups()), "%d %B %Y").date()
                found = later - timedelta(days=7)
            except ValueError:
                found = None
        if found is None:
            dates = _WPDM_TITLE_DATE_RE.findall(text)
            if dates:
                found = extract_date_from_string(dates[-1])
        if found and found <= target_date + timedelta(days=3):
            scored.append((found, href))
    return scored


_JUNK_BULLETIN_RE = re.compile(
    r"screenshot|mail\.google|80x80|150x150|287x250|495x400",
    re.I,
)


def _brain_this_weekend(verdict, target_date: date) -> bool:
    """High bar: this Sunday, or the Saturday dated with it. Not last Sunday."""
    extracted = getattr(verdict, "extracted_date", None)
    if extracted is None:
        return False
    return target_date - timedelta(days=1) <= extracted <= target_date


def _brain_url_kind(url: str) -> str:
    path = urlparse(url or "").path.lower()
    if path.endswith((".docx", ".doc", ".rtf")):
        return "docx"
    if path.endswith(".pdf"):
        return "pdf"
    if path.endswith((".jpg", ".jpeg", ".png")):
        return "image"
    return "html"


async def _brain_fetch_html(url: str) -> str:
    result = await asyncio.to_thread(
        _fetch_bytes_with_retries,
        url,
        max_attempts=2,
        per_attempt_timeout_s=12.0,
        total_budget_s=18.0,
    )
    if not result:
        return ""
    body, headers = result
    ctype = (headers.get("content-type") or "").lower()
    if "html" not in ctype and not body.lstrip().startswith(b"<"):
        return ""
    return body.decode("utf-8", errors="ignore")


async def _save_brain_file(url: str, dest: Path) -> tuple[str, str] | None:
    if _JUNK_BULLETIN_RE.search(url):
        return None
    result = await asyncio.to_thread(
        _fetch_bytes_with_retries,
        quote_http_url(url),
        max_attempts=_DROPFILES_HTTP_ATTEMPTS,
        per_attempt_timeout_s=_DROPFILES_HTTP_PER_ATTEMPT_TIMEOUT_S,
        total_budget_s=_DROPFILES_HTTP_FILE_BUDGET_S,
        want_file=True,
    )
    if not result:
        return None
    body, _headers = result
    kind = _brain_url_kind(url)
    if kind == "docx" or _office_bytes_look_like_rtf(body) or (
        body[:2] == b"PK" and not _is_pdf_content(body)
    ):
        dest.write_bytes(await _convert_docx_to_pdf_bytes(body))
        return url, "docx_to_pdf"
    if _is_pdf_content(body):
        dest.write_bytes(body)
        return url, "pdf"
    if kind == "image" or looks_like_image_bytes(body):
        write_image_bytes_as_pdf(dest, body)
        return url, "image_to_pdf"
    return None


def _with_base_href(html: str, url: str) -> str:
    """Make relative links and images in fetched HTML resolve against *url*."""
    if re.search(r"<base\s", html[:5000], re.I):
        return html
    tag = f'<base href="{url}">'
    m = re.search(r"<head[^>]*>", html, re.I)
    return html[: m.end()] + tag + html[m.end():] if m else tag + html


def _http_html_for_print(url: str) -> str:
    """Plain-HTTP copy of a post page for printing when the browser is refused."""
    fetched = _fetch_bytes_with_retries(
        url, max_attempts=3, per_attempt_timeout_s=15.0, total_budget_s=40.0
    )
    if not fetched:
        return ""
    body, headers = fetched
    if "text/html" not in (headers.get("content-type") or "").lower():
        return ""
    return _with_base_href(body.decode("utf-8", errors="replace"), url)


async def _print_brain_html(
    url: str,
    dest: Path,
    browser: Browser,
    target_date: date,
    *,
    max_pages: int | None = None,
) -> tuple[str, str] | None:
    context = await browser.new_context(accept_downloads=True)
    page = await context.new_page()
    try:
        try:
            await _navigate_page(page, url, 30_000, wait_until="domcontentloaded")
        except Exception as exc:
            # Stamullen sjparish.ie (04/12/2026): the harvest browser gets
            # ERR_HTTP2_PROTOCOL_ERROR while plain HTTP serves the post.
            html = await asyncio.to_thread(_http_html_for_print, url)
            if not html:
                raise
            print(f"   ↪ browser could not open {url} ({str(exc)[:120]}); printing the HTTP copy", flush=True)
            await page.set_content(html, wait_until="domcontentloaded", timeout=30_000)
        await _smart_print_page_to_pdf(
            page,
            dest,
            target_date,
            skip_listing_nav=True,
            max_pages=max_pages,
        )
        return url, "print_to_pdf"
    finally:
        await context.close()


async def _try_newsletter_brain(
    listing_url: str,
    dest: Path,
    target_date: date,
    browser: Browser,
) -> tuple[str, str] | None:
    """Last resort: read the page with the newsletter brain.

    A Word file is saved as a PDF. A page image is saved as a PDF.
    A dated bulletin post is opened once, then printed if the post itself
    is the bulletin.
    """
    from .newsletter_brain import (
        candidate_verdict,
        choose,
        invent_candidates,
        section_links,
        weekend_files,
    )

    async def _save_first_weekend_file(page_html: str, page_url: str):
        for item in weekend_files(
            invent_candidates(page_html, page_url, target_date),
            target_date,
        )[:8]:
            saved = await _save_brain_file(item.url, dest)
            if saved:
                return saved
        return None

    try:
        html = await _brain_fetch_html(listing_url)
        # A challenge page, or no page at all, must not stop the Sunday
        # filename guesses. Cloyne's PDF is not linked on the homepage.
        saved = await _save_first_weekend_file(html or "", listing_url)
        if saved:
            return saved
        picked = choose(invent_candidates(html, listing_url, target_date), target_date)
        verdict = candidate_verdict(picked, target_date) if picked is not None else None
        if picked is None or not _brain_this_weekend(verdict, target_date):
            for section in section_links(html, listing_url)[:2]:
                section_html = await _brain_fetch_html(section)
                if not section_html:
                    continue
                inner = choose(
                    invent_candidates(section_html, section, target_date), target_date
                )
                if inner is None or _brain_url_kind(inner.url) == "html":
                    continue
                inner_verdict = candidate_verdict(inner, target_date)
                if not _brain_this_weekend(inner_verdict, target_date):
                    continue
                saved = await _save_brain_file(inner.url, dest)
                if saved:
                    return saved
            return None
        url = picked.url
        if picked.strategy_id == "dated_bulletin_post" or _brain_url_kind(url) == "html":
            post_html = await _brain_fetch_html(url)
            if post_html:
                inner = choose(invent_candidates(post_html, url, target_date), target_date)
                if inner is not None and _brain_url_kind(inner.url) != "html":
                    inner_verdict = candidate_verdict(inner, target_date)
                    if _brain_this_weekend(inner_verdict, target_date):
                        saved = await _save_brain_file(inner.url, dest)
                        if saved:
                            return saved
            return await _print_brain_html(url, dest, browser, target_date)
        return await _save_brain_file(url, dest)
    except Exception:
        return None


_SITE_FURNITURE_RE = re.compile(
    r"(?:^|[/_.-])(?:favicon|apple-touch-icon|site-?icon|logo|cropped-[^/]*|avatar|placeholder|spinner|loader)[^/]*$",
    re.IGNORECASE,
)


def _is_site_furniture(href: str) -> bool:
    """Favicons, logos and theme images that sit on every page of a site."""
    return bool(_SITE_FURNITURE_RE.search(urlparse(href).path or ""))


_WRAPPER_TITLE_LINK_RE = re.compile(
    r"<(?:div|span|section|figure)\b[^>]*?\btitle=\"(?P<title>[^\"]*)\"[^>]*>\s*"
    r"<a\b[^>]*?\bhref=\"(?P<href>[^\"]+)\"",
    re.IGNORECASE | re.DOTALL,
)


def wrapper_title_links(html_text: str, base_url: str) -> list[tuple[str, str]]:
    """(href, wrapper title) for each link whose *wrapping element* carries a title attribute.

    Wix tiles look like ``<div id=comp-x title="Bulletin Website.jpg"><a href=.../_files/ugd/e92d66_<hash>.pdf>``:
    the label is on the wrapper div, not on the link (St Mary's on the Hill, 08/12/2026).
    """
    out: list[tuple[str, str]] = []
    for m in _WRAPPER_TITLE_LINK_RE.finditer(html_text or ""):
        href = urljoin(base_url, html_lib.unescape(m.group("href")).strip())
        out.append((href, html_lib.unescape(m.group("title")).strip()))
    return out


async def _try_http_wrapper_title_pdf(
    start_url: str,
    dest: Path,
    *,
    title_patterns: list[str],
    href_patterns: list[str],
    title_skip_patterns: list[str] | None = None,
) -> tuple[str, str] | None:
    """Plain-HTTP: the first link on the page whose wrapper title matches and href is a document.

    No browser, no pinned hash: the hash changes each time the parish re-uploads, but the tile
    keeps its title. The caller's freshness gate still reads the printed date.
    """
    got = await asyncio.to_thread(
        _fetch_bytes_with_retries,
        start_url,
        max_attempts=_DROPFILES_HTTP_ATTEMPTS,
        per_attempt_timeout_s=_DROPFILES_HTTP_PER_ATTEMPT_TIMEOUT_S,
        total_budget_s=_DROPFILES_HTTP_LISTING_BUDGET_S,
    )
    if not got:
        return None
    page = got[0].decode("utf-8", errors="ignore")
    wanted = [p.lower() for p in title_patterns if p]
    skip = [p.lower() for p in (title_skip_patterns or []) if p]
    hpats = [p.lower() for p in href_patterns if p]
    for href, title in wrapper_title_links(page, start_url):
        low_title, low_href = title.lower(), href.lower()
        if wanted and not any(p in low_title for p in wanted):
            continue
        if any(p in low_title for p in skip):
            continue
        if hpats and not any(p in low_href for p in hpats):
            continue
        file_url = quote_http_url(href)
        file_result = await asyncio.to_thread(
            _fetch_bytes_with_retries,
            file_url,
            max_attempts=_DROPFILES_HTTP_ATTEMPTS,
            per_attempt_timeout_s=_DROPFILES_HTTP_PER_ATTEMPT_TIMEOUT_S,
            total_budget_s=_DROPFILES_HTTP_FILE_BUDGET_S,
        )
        if not file_result:
            continue
        body, headers = file_result
        if _is_pdf_content(body):
            dest.write_bytes(body)
            print(f"   📄 wrapper-title picked {file_url} (title {title!r}, {len(body):,} bytes)", flush=True)
            return file_url, "pdf"
    return None


def _publisher_parish_document(
    page: str, source_url: str, parish_key: str, target_date: date,
) -> str | None:
    """Select a current document from an explicit church key, never its neighbors.

    Some shared pastoral-area sites supply a public latest-bulletin map behind
    a church picker. Treat it as JSON, not JavaScript, and do not guess from
    a generic filename, the next church in the list, or an old issue.
    """
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", parish_key):
        return None
    matches = list(re.finditer(r"^\s*window\.LATEST_BULLETINS\s*=\s*", page, re.M))
    if len(matches) != 1:
        return None
    try:
        remainder = page[matches[0].end():]
        mapping, end = json.JSONDecoder().raw_decode(remainder)
        if not remainder[end:].lstrip().startswith(";") or not isinstance(mapping, dict):
            return None
        entry = mapping.get(parish_key)
        if not isinstance(entry, dict):
            return None
        file, label = entry.get("file"), entry.get("date")
        if not isinstance(file, str) or not isinstance(label, str):
            return None
        if datetime.strptime(label.strip(), "%d %B %Y").date() != target_date:
            return None
        url = urljoin(source_url, file)
        source, document = urlparse(source_url), urlparse(url)
        if (
            source.scheme != "https" or document.scheme != "https"
            or not source.hostname or document.netloc != source.netloc
            or document.username is not None or document.password is not None
            or not document.path.lower().endswith((".pdf", ".docx"))
        ):
            return None
        file_date = extract_bulletin_date(url)
        if file_date is not None and file_date != target_date:
            return None
        return quote_http_url(url)
    except (ValueError, TypeError, RecursionError):
        return None


async def _try_publisher_parish_document(
    start_url: str, dest: Path, *, parish_key: str, target_date: date,
) -> tuple[str, str] | None:
    # On a verified shared site this is at most one listing and one file.
    page = await asyncio.to_thread(_http_html_for_print, start_url)
    if not page:
        return None
    url = _publisher_parish_document(page, start_url, parish_key, target_date)
    if not url:
        return None
    result = await asyncio.to_thread(
        _fetch_bytes_with_retries,
        url,
        max_attempts=_DROPFILES_HTTP_ATTEMPTS,
        per_attempt_timeout_s=_DROPFILES_HTTP_PER_ATTEMPT_TIMEOUT_S,
        total_budget_s=_DROPFILES_HTTP_FILE_BUDGET_S,
    )
    if not result:
        return None
    body, _headers = result
    if _is_pdf_content(body):
        dest.write_bytes(body)
        method = "pdf"
    elif urlparse(url).path.lower().endswith(".docx") and body.startswith(b"PK"):
        dest.write_bytes(await _convert_docx_to_pdf_bytes(body))
        method = "docx_to_pdf"
    else:
        return None
    # A generic filename need not carry a date; retain the publisher's stated
    # issue day as a hint. The normal printed-date/identity checks still run.
    report_url = url if extract_bulletin_date(url) else url_with_stated_issue_date(url, target_date)
    return report_url, method


async def _try_http_scrape_newest_pdf(
    listing_url: str,
    dest: Path,
    *,
    href_patterns: list[str],
    target_date: date,
    post_slug_patterns: list[str] | None = None,
) -> tuple[str, str] | None:
    """Fetch a listing page via plain HTTP and download the newest matching PDF.

    Built for Extra/Divi toggle pages (milfordrathmullanparishes.ie) where the
    Parish-Newsletter PDF is in the HTML but hidden inside a closed accordion,
    so Playwright ``visible`` waits time out. The listing itself is not WAF
    blocked — we just must not click.

    If the listing has no matching PDF hrefs and *post_slug_patterns* is set
    (Castleblayney / Muckno), follow the newest dated post and scrape that
    page for the PDF instead of pinning a filename.
    """
    listing_html = ""
    listing_fetched_from = listing_url
    for candidate in _mdocs_listing_url_candidates(listing_url):
        listing_result = await asyncio.to_thread(
            _fetch_bytes_with_retries,
            candidate,
            max_attempts=_DROPFILES_HTTP_ATTEMPTS,
            per_attempt_timeout_s=_DROPFILES_HTTP_PER_ATTEMPT_TIMEOUT_S,
            total_budget_s=_DROPFILES_HTTP_LISTING_BUDGET_S,
        )
        if not listing_result:
            continue
        listing_body, listing_headers = listing_result
        if "text/html" not in (listing_headers.get("content-type") or "").lower():
            continue
        listing_html = listing_body.decode("utf-8", errors="ignore")
        listing_fetched_from = candidate
        break
    if not listing_html:
        return None
    previous_url = previous_harvest_url(dest.stem)
    listing_pairs = _extract_matching_href_texts(
        listing_html, listing_fetched_from, href_patterns
    )
    hrefs = [href for href, _text in listing_pairs]
    labels = {href: text for href, text in listing_pairs if text}
    scored = _score_http_scrape_pdf_hrefs(
        hrefs, target_date, labels=labels, previous_url=previous_url
    )
    if not scored:
        post_url = _newest_dated_post_url_from_listing(
            listing_html,
            listing_fetched_from,
            [str(p).strip() for p in (post_slug_patterns or []) if str(p).strip()],
            target_date,
        )
        if not post_url:
            return None
        post_html = ""
        post_fetched_from = post_url
        for post_candidate in _mdocs_listing_url_candidates(post_url):
            post_result = await asyncio.to_thread(
                _fetch_bytes_with_retries,
                post_candidate,
                max_attempts=_DROPFILES_HTTP_ATTEMPTS,
                per_attempt_timeout_s=_DROPFILES_HTTP_PER_ATTEMPT_TIMEOUT_S,
                total_budget_s=_DROPFILES_HTTP_FILE_BUDGET_S,
            )
            if not post_result:
                continue
            post_body, post_headers = post_result
            if "text/html" not in (post_headers.get("content-type") or "").lower():
                continue
            post_html = post_body.decode("utf-8", errors="ignore")
            post_fetched_from = post_candidate
            break
        if not post_html:
            return None
        post_pairs = _extract_matching_href_texts(
            post_html, post_fetched_from, href_patterns
        )
        hrefs = [href for href, _text in post_pairs]
        labels = {href: text for href, text in post_pairs if text}
        scored = _score_http_scrape_pdf_hrefs(
            hrefs, target_date, labels=labels, previous_url=previous_url
        )
    if not scored:
        return None
    from .newsletter_brain import pick_same_day_file, same_sunday_urls

    same_day = same_sunday_urls(scored, target_date)
    if not same_day:
        return None
    changed = [item for item in same_day if bulletin_url_changed(previous_url, item)]
    pool = changed or same_day
    current = [item for item in pool if _is_current_issue_label(labels.get(item, ""))]
    pool = current or pool
    pdf_url = pick_same_day_file(pool, href_patterns) or pool[0]
    scored_date = {u: d for d, u in scored}.get(pdf_url)
    label = labels.get(pdf_url, "")
    # A changed address or a generic “latest” label helps rank candidates.
    # Reconstruct only an actual date before forwarding it to freshness.
    explicit_date = (
        target_date if _date_in_explicit_bulletin_range(label, target_date) else
        _http_scrape_item_date(pdf_url, target_date) or _http_scrape_item_date(label, target_date)
    )
    proved_date = explicit_date if explicit_date == scored_date else None
    # Joomla route-download links are an HTML thank-you landing page. The
    # corresponding /download/ path returns PDF bytes despite the .html suffix
    # (Ballybrack-Killiney, 14–15 November 2026). Resolve only this named
    # route segment; never infer PDF from arbitrary .html pages.
    if "/routedownload/" in urlparse(pdf_url).path.lower():
        pdf_url = pdf_url.replace("/routedownload/", "/download/", 1)
    pdf_url = quote_http_url(pdf_url)
    file_result = await asyncio.to_thread(
        _fetch_bytes_with_retries,
        pdf_url,
        max_attempts=_DROPFILES_HTTP_ATTEMPTS,
        per_attempt_timeout_s=_DROPFILES_HTTP_PER_ATTEMPT_TIMEOUT_S,
        total_budget_s=_DROPFILES_HTTP_FILE_BUDGET_S,
    )
    if not file_result:
        return None
    file_body, file_headers = file_result
    # Balally (05/12/2026): a yearless name in an old /2020/06/ folder is
    # this week's; stamp the scorer's date so the freshness check that runs
    # later does not re-read the folder as the issue date.
    report_url = pdf_url
    if proved_date is not None and extract_bulletin_date(pdf_url) != proved_date:
        report_url = url_with_stated_issue_date(pdf_url, proved_date)
    print(
        f"   📄 http-scrape picked {pdf_url} "
        f"({len(file_body):,} bytes, {(file_headers.get('content-type') or '?')[:40]})",
        flush=True,
    )
    path_lower = urlparse(pdf_url).path.lower()
    is_rtf = _office_bytes_look_like_rtf(file_body) or path_lower.endswith(".rtf")
    is_image = (
        file_body[:3] == b"\xff\xd8\xff"
        or file_body[:8] == b"\x89PNG\r\n\x1a\n"
        or (len(file_body) > 12 and file_body[:4] == b"RIFF" and file_body[8:12] == b"WEBP")
        or path_lower.endswith((".jpg", ".jpeg", ".png", ".webp"))
    )
    # Old Word .doc (OLE, D0 CF 11 E0): Charleville's WPDM newsletters, 05/12/2026.
    is_ole_doc = file_body[:4] == b"\xd0\xcf\x11\xe0"
    if not (
        _dropfiles_body_looks_like_file(file_headers, file_body)
        and (
            _is_pdf_content(file_body)
            or file_body[:2] == b"PK"
            or is_rtf
            or is_ole_doc
            or is_image
        )
    ):
        return None
    if is_image and not _is_pdf_content(file_body):
        await _images_bytes_to_pdf(dest, [file_body])
        return report_url, "image_to_pdf"
    if is_rtf or is_ole_doc or (file_body[:2] == b"PK" and not _is_pdf_content(file_body)):
        pdf_bytes = await _convert_docx_to_pdf_bytes(file_body)
        dest.write_bytes(pdf_bytes)
        return report_url, "docx_to_pdf"
    dest.write_bytes(file_body)
    return report_url, "pdf"


def _listed_issue_image_label_date(label: str, target: date) -> date | None:
    """The actual newsletter link can name the issue when the image does not."""
    if not re.search(r"\b(?:newsletter|bulletin|nuachtlitir)\b", label, re.I):
        return None
    label = re.sub(r"\bdecemeber\b", "December", label, flags=re.I)
    return _http_scrape_item_date(label, target)


_BULLETIN_TEXT_SIGNALS = (
    r"\bmass\s+times\b|\bweekday\s+mass\b",
    r"\banniversar(?:y|ies)\b|\bmass\s+intentions\b",
    r"\bconfessions?\b|\beucharistic\s+adoration\b",
    r"\bparish\s+(?:office|notices|collection)\b|\boffertory\b|\badvent\s+collection\b",
)


def _looks_like_weekly_bulletin_text(text: str) -> bool:
    lines = [line.strip().lower() for line in text.splitlines() if line.strip()]
    title = " ".join(lines[:10])
    if re.search(r"\b(?:(?:media\s+)?permission|consent|registration|application)\s+form\b", title):
        return False
    body = " ".join(lines)
    return len(body.split()) >= 55 and sum(bool(re.search(pat, body)) for pat in _BULLETIN_TEXT_SIGNALS) >= 2


def _listed_pdf_has_bulletin_evidence(body: bytes, target: date, parish_name: str) -> bool:
    if not _has_nearby_pdf_issue_proof(body, target, parish_name):
        return False
    from .bulletin_freshness import _pdf_page_texts
    try:
        pages = _pdf_page_texts(PdfReader(io.BytesIO(body)), 1, body)
    except Exception:
        return False
    return bool(pages and _looks_like_weekly_bulletin_text(pages[0]))


def _issue_image_has_bulletin_evidence(body: bytes, target: date, parish_name: str, deadline: float) -> bool:
    """A publisher label alone cannot turn a footer image into a newsletter."""
    from calendar import month_name, month_abbr
    from difflib import SequenceMatcher
    from PIL import Image, ImageOps

    if time.monotonic() >= deadline or not looks_like_image_bytes(body) or len(body) > 8 * 1024 * 1024:
        return False

    def ocr(image, mode: int) -> str:
        data = io.BytesIO()
        image.save(data, format="PNG")
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired("tesseract", 0)
        return subprocess.run(
            ["tesseract", "stdin", "stdout", "-l", "eng", "--psm", str(mode)],
            input=data.getvalue(), capture_output=True, check=True,
            timeout=min(9, remaining),
            env={**os.environ, "OMP_THREAD_LIMIT": "1"},
        ).stdout.decode("utf-8", "replace")

    try:
        with Image.open(io.BytesIO(body)) as decoded:
            w, h = decoded.size
            if min(w, h) < 400 or w * h > 10_000_000 or not 1.15 <= h / w <= 2.0:
                return False
            scan = ImageOps.grayscale(decoded)
        # Keep the upper masthead band independent of the dates in the notices.
        # Also try a tighter band: some volunteer PDFs overlap the title with
        # nearby column headers, as the real Edenderry scan does.
        bands = ((.0, .0, 1., .16), (.151, .031, .923, .082))
        name_words = [w for w in re.findall(r"[a-z]+", parish_name.lower()) if len(w) >= 6]
        if not name_words:
            return False
        month = rf"(?:{month_name[target.month]}|{month_abbr[target.month]})\b"
        weekend = (target - timedelta(days=1)).day
        date_pattern = re.compile(
            rf"(?<!\d)(?:(?:{weekend})\s*[/&–-]\s*)?{target.day}(?:st|nd|rd|th)?"
            rf"[\s.'\"]+{month}(?:\s+(20\d{{2}}))?", re.I,
        )
        verified_heading = False
        verified_date = False
        for coords in bands:
            crop = scan.crop(tuple(round(v * d) for v, d in zip(coords, (w, h, w, h))))
            if crop.width < 1400:
                scale = 3 if coords[0] else 2
                crop = crop.resize((crop.width * scale, crop.height * scale))
            printed = ocr(crop, 7 if coords[0] else 11)
            date_match = date_pattern.search(printed)
            if not date_match or (date_match[1] and int(date_match[1]) != target.year):
                continue
            verified_date = True
            words = re.findall(r"[a-z]{6,}", printed.lower())
            if any(
                word[:4] == name[:4]
                and SequenceMatcher(None, word[:len(name)], name).ratio() >= .80
                for word in words for name in name_words
            ):
                verified_heading = True
                break
        if not verified_date:
            return False
        scan.thumbnail((1700, 2100))
        text = ocr(scan, 3).lower()
        # A dense overprinted masthead may break the parish name into OCR
        # fragments; accept the exact distinctive name printed elsewhere on
        # the same image only alongside the independently read headline date.
        if not verified_heading and not any(
            re.search(rf"\b{re.escape(name)}(?:parish|newsletter)?\b", text) for name in name_words
        ):
            return False
    except (OSError, ValueError, subprocess.SubprocessError, Image.DecompressionBombError):
        return False
    return _looks_like_weekly_bulletin_text(text)


_VERIFIED_LISTING_PROFILES = {
    "edenderry": "https://www.edenderryparish.ie/newsletter/",
    "kilmoreandkillyleagh": "https://www.kilmoreandkillyleagh.com/latest-notices--downloads.html",
}


async def _try_verified_listing_document(profile: str, dest: Path, target: date):
    from .publisher_scoped_bulletin import fetch_document
    from urllib.parse import urlsplit
    start = _VERIFIED_LISTING_PROFILES[profile]
    deadline = time.monotonic() + 40
    listing = await asyncio.to_thread(fetch_document, profile, start, listing=True, deadline=deadline)
    if not listing:
        return None
    image = profile == "edenderry"
    exts = [".jpg", ".jpeg", ".png"] if image else [".pdf"]
    candidates = []
    for url, label in _extract_matching_href_texts(listing.decode("utf-8", "replace"), start, exts):
        try:
            p = urlsplit(url)
        except ValueError:
            continue
        leaf = unquote(p.path.rsplit("/", 1)[-1])
        if (p.scheme != "https" or p.netloc != urlsplit(start).netloc or p.query or p.fragment
                or re.search(r"(?i)(?:permission|consent|registration)[\s_-]+form|(?:^|[-_])logo(?:[-_.]|$)", leaf)):
            continue
        if image:
            if not re.fullmatch(rf"/wp-content/uploads/{target.year}/{target.month:02}/[A-Za-z0-9._-]+\.(?:jpe?g|png)", p.path, re.I):
                continue
            if _listed_issue_image_label_date(label, target) != target:
                continue
        else:
            if not re.fullmatch(r"/uploads/8/7/4/5/8745725/[A-Za-z0-9._-]+\.pdf", p.path, re.I):
                continue
            if _http_scrape_item_date(leaf, target) != target:
                continue
        if url not in candidates:
            candidates.append(url)
    for url in candidates[:3]:
        if time.monotonic() >= deadline:
            break
        body = await asyncio.to_thread(fetch_document, profile, url, listing=False, deadline=deadline)
        if not body:
            continue
        if image:
            if not await asyncio.to_thread(_issue_image_has_bulletin_evidence, body, target, "Edenderry", deadline):
                continue
            if time.monotonic() >= deadline:
                break
            await _images_bytes_to_pdf(dest, [body])
            return dest, "image_to_pdf", url_with_stated_issue_date(url, target)
        if (await asyncio.to_thread(_verified_kilmore_pdf, body, target)
                and time.monotonic() < deadline):
            dest.write_bytes(body)
            return dest, "pdf", url
    return None


def _verified_kilmore_pdf(body: bytes, target: date) -> bool:
    if not body.startswith(b"%PDF-"):
        return False
    try:
        if not 1 <= len(PdfReader(io.BytesIO(body)).pages) <= 10:
            return False
    except Exception:
        return False
    return _listed_pdf_has_bulletin_evidence(body, target, "Kilmore and Killyleagh")


async def _try_archive_pdf_with_printed_date(
    listing_url: str,
    dest: Path,
    *,
    target_date: date,
    href_patterns: list[str],
    allowed_pdf_hosts: frozenset[str] = frozenset(),
) -> tuple[str, str] | None:
    """Fetch archive PDF links with no .pdf suffix; require printed issue date.

    Loughshore /sunday-bulletin/ links are actual PDF responses under a
    WordPress permalink, not PDF paths. Never pick a 2025 liturgical twin,
    a stale issue or a future Sunday merely because its permalink changed.
    """
    result = await asyncio.to_thread(
        _fetch_bytes_with_retries,
        listing_url,
        max_attempts=3,
        per_attempt_timeout_s=10.0,
        total_budget_s=20.0,
    )
    if not result:
        return None
    listing_body, headers = result
    if "text/html" not in (headers.get("content-type") or "").lower():
        return None
    html = listing_body.decode("utf-8", "replace")
    links = _extract_matching_href_texts(html, listing_url, href_patterns)
    listing_path = urlparse(listing_url).path.rstrip("/")
    host = urlparse(listing_url).hostname
    candidates = []
    for link, label in links:
        parsed = urlparse(link)
        if parsed.username or parsed.password:
            continue
        if parsed.hostname == host:
            if parsed.scheme not in {"http", "https"} or parsed.path.rstrip("/") == listing_path:
                continue
        elif parsed.scheme != "https" or parsed.hostname not in allowed_pdf_hosts:
            continue  # an off-site archive CDN must be explicitly named by the recipe
        candidates.append((link, _http_scrape_item_date(label, target_date) == target_date))
    # An archive can be unordered. Prefer the labelled target before the
    # bounded scan, but accept only a PDF whose own printed heading agrees.
    candidates.sort(key=lambda pair: not pair[1])
    for link, _ in candidates[:10]:
        response = await asyncio.to_thread(
            _fetch_bytes_with_retries,
            link,
            max_attempts=3,
            per_attempt_timeout_s=10.0,
            total_budget_s=20.0,
            want_file=True,
        )
        if not response:
            continue
        body, file_headers = response
        if not body.startswith(b"%PDF") or not _dropfiles_body_looks_like_file(file_headers, body):
            continue
        from .bulletin_freshness import heading_date_in_pdf_bytes
        printed = heading_date_in_pdf_bytes(body, target=target_date)
        if printed != target_date:
            continue
        dest.write_bytes(body)
        # This permalink contains no issue date. A date positively read
        # from the PDF's heading is safe to preserve in the harvest report.
        return url_with_stated_issue_date(link, printed), "pdf"
    return None


def _nearby_pdf_filename_urls(example_url: str, target: date) -> list[str]:
    """A small extra probe set based on the parish's own observed filename."""
    observed = urlparse(example_url)
    if observed.scheme not in {"http", "https"} or not observed.netloc:
        return []
    if observed.query or observed.fragment or not observed.path.lower().endswith(".pdf"):
        return []
    sunday = rewrite_date_url(example_url, target)
    saturday = rewrite_date_url(example_url, target - timedelta(days=1))
    monday = rewrite_date_url(example_url, target + timedelta(days=1))
    out = [v for v in (saturday, monday) if v not in {example_url, sunday}]
    # Vary separators only inside one complete date, not elsewhere in a slug,
    # upload folder, query string, or WordPress attachment ID.
    date_part = re.compile(r"(?<![\d,.])\d{1,2}([.,-])\d{1,2}\1(?:20\d{2}|\d{2})(?!\d)")
    for url in (sunday, *out):
        u = urlparse(url)
        folder, _, leaf = unquote(u.path).rpartition("/")
        matches = list(date_part.finditer(leaf))
        if len(matches) != 1:
            continue
        m = matches[0]
        for sep in (",", ".", "-"):
            if sep == m[1]:
                continue
            variant = leaf[:m.start()] + m[0].replace(m[1], sep) + leaf[m.end():]
            out.append(u._replace(path=f"{folder}/{variant}").geturl())
    return list(dict.fromkeys(v for v in out if v not in {example_url, sunday}))[:6]


def _has_nearby_pdf_issue_proof(body: bytes, target: date, parish_name: str) -> bool:
    """A guessed filename is a lead: require a date and parish inside the PDF."""
    from .bulletin_freshness import _MONTH_WORDS, _line_issue_date, _nonempty_text_lines, _pdf_page_texts
    from .parish_identity import is_distinctive, masthead, name_variants

    try:
        pages = _pdf_page_texts(PdfReader(io.BytesIO(body)), 1, body)
    except Exception:
        return False
    if not pages:
        return False
    name_terms = {term for term in name_variants(parish_name) if is_distinctive(term)}
    head = masthead(pages[0])
    if not any(f" {term} " in f" {head} " for term in name_terms):
        return False
    lines = _nonempty_text_lines(pages[0])[:10]
    # Refuse a contradiction in the opening lines; dates after the masthead
    # (including next week’s Mass intentions) aren't evidence of this issue.
    dates = {d for line in lines if (d := _line_issue_date(line)) is not None}
    if dates != {target}:
        return False
    heading = re.compile(
        rf"^(?:(?:Sunday|Parish Newsletter|Parish Bulletin|Newsletter|Bulletin)[\s,:–—-]+)?"
        rf"(?:\d{{1,2}}(?:st|nd|rd|th|h)?[.,]?\s+(?:{_MONTH_WORDS})[.,]?\s+20\d{{2}}"
        rf"|\d{{1,2}}[.,/\-]\d{{1,2}}[.,/\-]20\d{{2}})(?:[. ]|[–—:])?.*$",
        re.I,
    )
    return any(_line_issue_date(line) == target and heading.match(line) for line in lines)


async def _try_nearby_pdf_filename(
    example_url: str, dest: Path, target: date, parish_name: str, tried: set[str],
) -> tuple[str, str] | None:
    if not parish_name:
        return None
    deadline = time.monotonic() + 18
    for url in _nearby_pdf_filename_urls(example_url, target):
        url = quote_http_url(url)
        remaining = deadline - time.monotonic()
        if remaining < 1:
            break
        if url in tried:
            continue
        tried.add(url)
        wait = min(4.0, remaining)
        response = await asyncio.to_thread(
            _fetch_bytes_with_retries, url, max_attempts=1,
            per_attempt_timeout_s=wait, total_budget_s=wait, want_file=True,
        )
        if not response or not _is_pdf_content(response[0]):
            continue
        body, headers = response
        if _dropfiles_body_looks_like_file(headers, body) and _has_nearby_pdf_issue_proof(body, target, parish_name):
            dest.write_bytes(body)
            return url_with_stated_issue_date(url, target), "pdf"
    return None


async def _try_predicted_dated_pdf(
    example_url: str,
    dest: Path,
    target_date: date,
    *,
    weeks_back: int = 8,
    weeks_ahead: int = 0,
    parish_name: str = "",
    rewrite_yyyymmdd_prefix: bool = False,
) -> tuple[str, str] | None:
    """Try rewrite_date_url guesses for *target_date* and nearby Sundays.

    Skips any listing page entirely — used when the HTML index is
    Cloudflare-challenged but ``wp-content/uploads`` dated files are not
    (newtownkilleaparish.ie). *weeks_ahead* (recipe key ``weeks_ahead``)
    tries next Sunday first when this week's file is already the next one.
    """
    current = predicted_dated_upload_urls(
        example_url, target_date, weeks_back=0, weeks_ahead=weeks_ahead,
        rewrite_yyyymmdd_prefix=rewrite_yyyymmdd_prefix,
    )
    candidates = predicted_dated_upload_urls(
        example_url, target_date, weeks_back=weeks_back, weeks_ahead=weeks_ahead,
        rewrite_yyyymmdd_prefix=rewrite_yyyymmdd_prefix,
    )
    tried = {quote_http_url(u) for u in current}
    # Test this week's filename variations before stepping back to old issues.
    for url in [*current, None, *candidates[len(current):]]:
        if url is None:
            if nearby := await _try_nearby_pdf_filename(example_url, dest, target_date, parish_name, tried):
                return nearby
            continue
        file_result = await asyncio.to_thread(
            _fetch_bytes_with_retries,
            url,
            max_attempts=3,
            per_attempt_timeout_s=8.0,
            total_budget_s=12.0,
        )
        if not file_result:
            continue
        file_body, file_headers = file_result
        if _dropfiles_body_looks_like_file(file_headers, file_body):
            if _is_pdf_content(file_body):
                dest.write_bytes(file_body)
                return url, "pdf"
            if file_body[:2] == b"PK":
                pdf_bytes = await _convert_docx_to_pdf_bytes(file_body)
                dest.write_bytes(pdf_bytes)
                return url, "docx_to_pdf"
            # Killenaule 08/11/2026: the weekly file is Newsletter-8th-November.jpg.
            # Only when the recipe example is itself an image. A PDF recipe's
            # .jpg sibling guess must stay a miss.
            example_is_image = urlparse(example_url).path.lower().endswith(
                (".jpg", ".jpeg", ".png")
            )
            path_lower = urlparse(url).path.lower()
            if (
                example_is_image
                and path_lower.endswith((".jpg", ".jpeg", ".png"))
                and looks_like_image_bytes(file_body)
            ):
                write_image_bytes_as_pdf(dest, file_body)
                return url, "image_to_pdf"
            continue
        # Dated notice pages (Holywood): HTML with a PDF Embedder iframe,
        # not a direct upload. 404s are already a hard miss above.
        if _body_looks_like_html(file_headers, file_body):
            found = await _download_pdfembed_from_html(
                file_body.decode("utf-8", errors="ignore"),
                url,
                dest,
                max_attempts=3,
                per_attempt_timeout_s=8.0,
                total_budget_s=12.0,
            )
            if found:
                return found
    return None


async def _challenge_pin_against_listing(
    pin_url: str,
    pin_kind: str,
    dest: Path,
    *,
    listing_url: str,
    target_date: date,
    href_patterns: list[str] | None = None,
) -> tuple[str, str]:
    """Referee Brain 1b: if listing has a newer dated PDF than *pin_url*, re-pick it.

    Pin bytes are already on *dest*. On challenge success, *dest* is overwritten
    with the listing winner. Listing fetch failures keep the pin (Cloudflare /
    dead listing must not break predicted_dated_pdf).
    """
    listing = (listing_url or "").strip()
    if not listing or not pin_url:
        return pin_url, pin_kind

    patterns = [
        str(p).strip().lower()
        for p in (href_patterns or [])
        if str(p).strip()
    ] or ["bulletin", "newsletter", ".pdf"]

    listing_html = ""
    listing_fetched_from = listing
    for candidate in _mdocs_listing_url_candidates(listing):
        listing_result = await asyncio.to_thread(
            _fetch_bytes_with_retries,
            candidate,
            max_attempts=2,
            per_attempt_timeout_s=8.0,
            total_budget_s=12.0,
        )
        if not listing_result:
            continue
        listing_body, listing_headers = listing_result
        if "text/html" not in (listing_headers.get("content-type") or "").lower():
            continue
        listing_html = listing_body.decode("utf-8", errors="ignore")
        listing_fetched_from = candidate
        break
    if not listing_html:
        return pin_url, pin_kind

    listing_pairs = _extract_matching_href_texts(
        listing_html, listing_fetched_from, patterns
    )
    hrefs = [href for href, _text in listing_pairs]
    labels = {href: text for href, text in listing_pairs if text}
    scored = _score_http_scrape_pdf_hrefs(hrefs, target_date, labels=labels)

    from .picker_challenge import challenge_pin_against_listing

    verdict = challenge_pin_against_listing(pin_url, scored, target_date)
    if not verdict.challenged:
        return pin_url, pin_kind

    print(f"  ⚖️  {verdict.reason}")
    replaced = await _try_http_document_url(verdict.chosen_url, dest)
    if not replaced:
        # Listing pointed at a newer URL we could not download — keep pin.
        print(
            f"  ↩️  picker_wrong download failed for {verdict.chosen_url}; "
            "keeping recipe pin"
        )
        return pin_url, pin_kind
    return replaced


async def _try_http_recipe_document_fallbacks(
    recipe: dict,
    dest: Path,
    target_date: date | None,
) -> tuple[str, str] | None:
    """After a listing/wp-json/predict strategy fails, still try the recipe PDF.

    Harvest 07/09/2026 raised on Tawnawilly wp-json and never fetched
    Sunday-Sept-06-26.pdf which was already on the recipe.

    Referee Brain 1b: before accepting a pin, challenge the listing for a
    newer dated PDF (do not quietly harvest last month's pin into mega/OCR).
    """
    listing_url = _recipe_start_url(recipe)
    href_patterns = [
        str(p).strip().lower()
        for p in (recipe.get("href_patterns") or [])
        if str(p).strip()
    ]

    async def _accept_pin(found: tuple[str, str]) -> tuple[str, str]:
        pin_url, pin_kind = found
        if target_date is None or not listing_url:
            return found
        # Do not challenge a pin against itself when start_url *is* the PDF.
        if _looks_like_direct_document_url(listing_url):
            return found
        return await _challenge_pin_against_listing(
            pin_url,
            pin_kind,
            dest,
            listing_url=listing_url,
            target_date=target_date,
            href_patterns=href_patterns or None,
        )

    if target_date is not None:
        example_url = _recipe_example_document_url(recipe)
        if example_url:
            weeks_back, weeks_ahead = _recipe_week_span(recipe)
            predicted = await _try_predicted_dated_pdf(
                example_url,
                dest,
                target_date,
                weeks_back=weeks_back,
                weeks_ahead=weeks_ahead,
                rewrite_yyyymmdd_prefix=bool(recipe.get("date_prefix_yyyymmdd")),
            )
            if predicted:
                return await _accept_pin(predicted)
    for url in _recipe_fresh_recorded_file_urls(recipe, target_date):
        found = await _try_http_document_url(url, dest)
        if found:
            return await _accept_pin(found)
    return None


_SKIP_IMAGE_NAME_RE = re.compile(
    r"screenshot|logo|icon|favicon|crest|cropped-|banner|avatar",
    re.IGNORECASE,
)


def _href_matches_patterns(url: str, patterns: list[str]) -> bool:
    if not patterns:
        return True
    blob = _href_match_blob(url)
    return any(pat.lower().replace(" ", "-") in blob for pat in patterns)


# Parish IDs from the Kerry diocese's public WordPress parish records.
# A parish page is on a shared CMS; its media library is not a parish feed.
_KERRY_PARISH_MEDIA_PARENTS = {
    "adrigole": 259, "ballylongford": 811, "ballymacelligott": 275,
    "brosna": 271, "eyeries": 265, "glengarriff": 309, "knocknagoshel": 273,
    "listowel": 795, "sneem": 311, "kilgarvan": 307,
}


def _kerry_shared_parish_page(url: str) -> bool:
    parsed = urlparse(url)
    return (
        (parsed.hostname or "").lower() in {"dioceseofkerry.ie", "www.dioceseofkerry.ie"}
        and parsed.path.lower().startswith("/parish/")
    )


def reconcile_filename_date(
    file_date: date | None,
    upload_date: date | None,
    *,
    max_gap_days: int = 20,
) -> date | None:
    """Trust the upload date over a file-name date that is clearly a typo.

    Donnycarney ``Newsletter-1-online-6.9.2026pub.pdf`` (really 6 Dec) and Palmerstown
    ``01-Dec-No.-1-05-06-Nov-2026.pdf`` (Nov for Dec) were uploaded the week they were
    printed. When the name says an earlier date than the upload by more than
    ``max_gap_days`` in the same year, use the upload date. Older-year names are left alone
    (bulk back-fills), and a name that is later than the upload keeps its date.
    """
    if file_date is None:
        return upload_date
    if upload_date is None:
        return file_date
    gap = (upload_date - file_date).days
    if gap > max_gap_days and file_date.year == upload_date.year:
        return upload_date
    return file_date


async def _try_wp_json_newest_media(
    start_url: str,
    dest: Path,
    *,
    href_patterns: list[str],
    target_date: date,
    href_skip_patterns: list[str] | None = None,
    weeks_ahead: int = 1,
    media_parent: int | None = None,
) -> tuple[str, str] | None:
    """Download the newest dated media PDF from /wp-json/wp/v2/media.

    Built for All Saints Ballymena: the public bulletin page still links a
    2025 Wedding-Parish.pdf, but the media library has this week's
    16.8.26-20th-Sunday.pdf (confirmed 2026-08-18). Never opens Playwright.
    """
    parsed = urlparse(start_url)
    if not parsed.scheme or not parsed.netloc:
        return None
    scope = f"&parent={media_parent}" if media_parent is not None else ""
    api = (
        f"{parsed.scheme}://{parsed.netloc}/wp-json/wp/v2/media"
        f"?per_page=100&media_type=application&orderby=date&order=desc{scope}"
    )
    result = await asyncio.to_thread(
        _fetch_bytes_with_retries,
        api,
        max_attempts=6,
        per_attempt_timeout_s=10.0,
        total_budget_s=25.0,
    )
    if not result:
        return None
    body, headers = result
    ct = (headers.get("content-type") or "").lower()
    if "json" not in ct and not body[:1] == b"[":
        return None
    try:
        items = json.loads(body.decode("utf-8", errors="replace"))
    except json.JSONDecodeError:
        return None
    if not isinstance(items, list):
        return None
    image_api = (
        f"{parsed.scheme}://{parsed.netloc}/wp-json/wp/v2/media"
        f"?per_page=10&media_type=image&orderby=date&order=desc{scope}"
    )
    image_result = await asyncio.to_thread(
        _fetch_bytes_with_retries,
        image_api,
        max_attempts=4,
        per_attempt_timeout_s=10.0,
        total_budget_s=20.0,
    )
    if image_result:
        try:
            extra = json.loads(image_result[0].decode("utf-8", errors="replace"))
        except json.JSONDecodeError:
            extra = None
        if isinstance(extra, list):
            items.extend(extra)
    # Prefer a date parsed from the filename/title; when the weekly file is
    # named like Athlone I-Sept2726.pdf (no parseable day), fall back to the
    # WP media `date` field — never the /uploads/2024/11/ folder year, which
    # would lose to an older PalmSunday-29th-March-2026.pdf (proved 01/10/2026).
    scored: list[tuple[date, str]] = []
    image_scored: list[tuple[date, str]] = []
    ahead = target_date + timedelta(weeks=weeks_ahead)
    for item in items:
        if not isinstance(item, dict):
            continue
        if media_parent is not None and item.get("post") != media_parent:
            continue
        src = str(item.get("source_url") or "").strip()
        slug = str(item.get("slug") or "")
        title = ""
        raw_title = item.get("title")
        if isinstance(raw_title, dict):
            title = str(raw_title.get("rendered") or "")
        blob = f"{src} {slug} {title}"
        if not src or _is_non_bulletin_url(src):
            continue
        if _href_is_skipped(blob, href_skip_patterns or []):
            continue
        if href_patterns and not _href_matches_patterns(blob, href_patterns):
            continue
        path = urlparse(src).path.lower()
        is_image = path.endswith((".jpg", ".jpeg", ".png"))
        is_doc = path.endswith((".pdf", ".docx", ".doc", ".rtf"))
        if not is_image and not is_doc:
            continue
        filename = src.rsplit("/", 1)[-1]
        found = (
            extract_date_from_string(src)
            or extract_date_from_slug(filename)
            or extract_date_from_string(filename)
            or extract_date_from_string(title)
            or liturgical_date_from_text(filename, target_date.year)
            or liturgical_date_from_text(title, target_date.year)
        )
        raw_media = str(item.get("date") or "")[:10]
        try:
            upload_day: date | None = date.fromisoformat(raw_media)
        except ValueError:
            upload_day = None
        found = reconcile_filename_date(found, upload_day)
        if is_image:
            if found and found <= target_date:
                image_scored.append((found, src))
            continue
        if found and found <= ahead:
            scored.append((found, src))
    best_pdf = max(scored) if scored else None
    best_image = max(image_scored) if image_scored else None
    use_image = image_newsletter_is_newer(
        best_image[0] if best_image else None,
        best_pdf[0] if best_pdf else None,
        target_date,
    )
    if use_image and best_image is not None:
        page_urls = sorted(
            src for found, src in image_scored if found == best_image[0]
        )
        images: list[bytes] = []
        first = ""
        for page_url in page_urls:
            page_url = quote_http_url(page_url)
            file_result = await asyncio.to_thread(
                _fetch_bytes_with_retries,
                page_url,
                max_attempts=4,
                per_attempt_timeout_s=15.0,
                total_budget_s=30.0,
                want_file=True,
            )
            if not file_result or not looks_like_image_bytes(file_result[0]):
                continue
            images.append(file_result[0])
            if not first:
                first = page_url
        if not images or not first:
            return None
        await _images_bytes_to_pdf(dest, images)
        return first, "image_to_pdf"
    if not scored or best_pdf is None:
        return None
    _best_date, pdf_url = best_pdf
    pdf_url = quote_http_url(pdf_url)
    file_result = await asyncio.to_thread(
        _fetch_bytes_with_retries,
        pdf_url,
        max_attempts=4,
        per_attempt_timeout_s=10.0,
        total_budget_s=20.0,
    )
    if not file_result:
        return None
    file_body, file_headers = file_result
    if not (
        _dropfiles_body_looks_like_file(file_headers, file_body)
        and (_is_pdf_content(file_body) or file_body[:2] == b"PK")
    ):
        return None
    if file_body[:2] == b"PK" and not _is_pdf_content(file_body):
        pdf_bytes = await _convert_docx_to_pdf_bytes(file_body)
        dest.write_bytes(pdf_bytes)
        return pdf_url, "docx_to_pdf"
    dest.write_bytes(file_body)
    return pdf_url, "pdf"


def _patterns_want_scan(href_patterns: list[str]) -> bool:
    """True when the recipe is asking for a scanner photo, not a PDF."""
    return any("skm_" in p for p in href_patterns)


async def _try_wp_json_scan_on_or_before_sunday(
    start_url: str,
    dest: Path,
    *,
    href_patterns: list[str],
    target_date: date,
    href_skip_patterns: list[str] | None = None,
) -> tuple[str, str] | None:
    """Newest library scan dated on or before the harvest Sunday.

    The homepage image can already be next Sunday. The scan filename is the
    day it was scanned, so a file after this Sunday is left for next week.
    """
    parsed = urlparse(start_url)
    if not parsed.scheme or not parsed.netloc:
        return None
    api = (
        f"{parsed.scheme}://{parsed.netloc}/wp-json/wp/v2/media"
        "?per_page=20&media_type=image&orderby=date&order=desc"
    )
    result = await asyncio.to_thread(
        _fetch_bytes_with_retries,
        api,
        max_attempts=6,
        per_attempt_timeout_s=10.0,
        total_budget_s=25.0,
    )
    if not result:
        return None
    body, _headers = result
    try:
        items = json.loads(body.decode("utf-8", errors="replace"))
    except json.JSONDecodeError:
        return None
    if not isinstance(items, list):
        return None
    urls: list[str] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        src = str(item.get("source_url") or "").strip()
        if not src or _is_non_bulletin_url(src):
            continue
        if _href_is_skipped(src, href_skip_patterns or []):
            continue
        if href_patterns and not _href_matches_patterns(src, href_patterns):
            continue
        urls.append(src)
    image_url = newest_dated_url_on_or_before(urls, target_date)
    if not image_url:
        return None
    image_url = quote_http_url(image_url)
    file_result = await asyncio.to_thread(
        _fetch_bytes_with_retries,
        image_url,
        max_attempts=4,
        per_attempt_timeout_s=15.0,
        total_budget_s=30.0,
        want_file=True,
    )
    if not file_result:
        return None
    file_body, file_headers = file_result
    if not looks_like_image_bytes(file_body):
        return None
    kind = await _save_dropfiles_bytes_to_pdf(file_body, file_headers, image_url, dest)
    return image_url, kind


_RSS_ITEM_RE = re.compile(r"<item\b.*?</item>", re.IGNORECASE | re.DOTALL)
_RSS_LINK_RE = re.compile(r"<link>\s*(https?://[^<\s]+)\s*</link>", re.IGNORECASE)


def _normalize_wp_post_url(url: str) -> str:
    parsed = urlparse((url or "").strip())
    if not parsed.scheme or not parsed.netloc:
        return ""
    path = parsed.path or "/"
    if not path.endswith("/"):
        path += "/"
    return parsed._replace(path=path, query="", fragment="").geturl()


def _score_wordpress_post_hrefs(
    hrefs: list[str],
    target_date: date,
) -> list[tuple[date, str]]:
    scored: list[tuple[date, str]] = []
    for href in hrefs:
        slug = urlparse(href).path.rstrip("/").rsplit("/", 1)[-1]
        found = (
            extract_date_from_slug(slug)
            or extract_date_from_string(slug)
            or liturgical_date_from_text(slug, target_date.year)
        )
        if not found and re.search(r"-of-", slug, re.I):
            # Magherafelt (05/12/2026): bulletin-29th-of-november-2026.
            plain = re.sub(r"-of-", "-", slug, flags=re.I)
            found = extract_date_from_slug(plain) or extract_date_from_string(plain)
        if found and found <= target_date + timedelta(days=3):
            scored.append((found, href))
    return scored


def _pick_newest_dated_post_url(
    hrefs: list[str],
    target_date: date,
) -> str | None:
    scored = _score_wordpress_post_hrefs(hrefs, target_date)
    if scored:
        return max(scored)[1]
    return hrefs[0] if hrefs else None


def _wordpress_post_records(payload: object) -> list[dict]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        posts = payload.get("posts")
        if isinstance(posts, list):
            return [item for item in posts if isinstance(item, dict)]
    return []


def _wordpress_post_links_from_payload(
    payload: object,
    slug_patterns: list[str],
) -> list[str]:
    """Collect public permalinks from wp-json / WP.com public-api JSON."""
    out: list[str] = []
    seen: set[str] = set()
    for item in _wordpress_post_records(payload):
        link = str(item.get("link") or item.get("URL") or "").strip()
        slug = str(item.get("slug") or "")
        raw_title = item.get("title")
        if isinstance(raw_title, dict):
            title = str(raw_title.get("rendered") or "")
        else:
            title = str(raw_title or "")
        blob = f"{link} {slug} {title}".lower()
        if not link or not _href_matches_patterns(blob, slug_patterns):
            continue
        norm = _normalize_wp_post_url(link)
        if norm and norm not in seen:
            seen.add(norm)
            out.append(norm)
    return out


def _wordpress_feed_post_links(xml: str, slug_patterns: list[str]) -> list[str]:
    """Item permalinks from a WordPress RSS feed."""
    out: list[str] = []
    seen: set[str] = set()
    for item in _RSS_ITEM_RE.findall(xml or ""):
        match = _RSS_LINK_RE.search(item)
        if not match:
            continue
        link = match.group(1).strip()
        if not _href_matches_patterns(link, slug_patterns):
            continue
        norm = _normalize_wp_post_url(link)
        if norm and norm not in seen:
            seen.add(norm)
            out.append(norm)
    return out


def _wordpress_posts_api_urls(start_url: str) -> list[str]:
    parsed = urlparse(start_url)
    if not parsed.scheme or not parsed.netloc:
        return []
    origin = f"{parsed.scheme}://{parsed.netloc}"
    host = parsed.netloc
    query = "per_page=10&orderby=date&order=desc"
    return [
        f"{origin}/wp-json/wp/v2/posts?{query}",
        f"https://public-api.wordpress.com/wp/v2/sites/{host}/posts?{query}",
        f"{origin}/?rest_route=/wp/v2/posts&{query}",
    ]


def _listing_wordpress_post_links(
    html: str,
    base_url: str,
    slug_patterns: list[str],
) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    base_host = urlparse(base_url).netloc.lower()
    for href in _extract_matching_hrefs(html, base_url, slug_patterns):
        parsed = urlparse(href)
        if parsed.netloc.lower() != base_host:
            continue
        if parsed.query or "/feed/" in parsed.path.lower():
            continue
        norm = _normalize_wp_post_url(href)
        if norm and norm not in seen:
            seen.add(norm)
            out.append(norm)
    return out


def _extract_post_page_images(html: str, base_url: str) -> list[str]:
    """Full-size upload images on one post page, any upload month.

    Skip logos and WordPress resized variants. A July-posted August bulletin
    can live under /uploads/2026/07/ while the slug Sunday is in August.
    """
    out: list[str] = []
    seen: set[str] = set()
    for match in _WP_UPLOAD_IMAGE_RE.finditer(html or ""):
        name = match.group("name")
        if _SKIP_IMAGE_NAME_RE.search(name) or _RESIZED_IMAGE_SUFFIX_RE.search(name):
            continue
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(_wp_upload_abs_url(match, base_url))
    return out


async def _try_wp_json_newest_post_images(
    start_url: str,
    dest: Path,
    *,
    slug_patterns: list[str],
    target_date: date,
    example_post_url: str | None = None,
    weeks_back: int = 3,
    image_count: int = 2,
    href_patterns: list[str] | None = None,
    featured_image_fallback: bool = False,
    require_target_post_week: bool = False,
) -> tuple[str, str] | None:
    """Find the newest Sunday bulletin post, then stack its page images.

    Built for stteresasparish.church: WordPress.com hides on-site /wp-json/
    (HTML 404) but public-api.wordpress.com and /feed/ list real posts.
    The permalink folder is the *post* date, a few days before the Sunday
    in the slug — prefer JSON/RSS/listing over guessing that folder.

    If this Sunday's post is missing, returns the newest older Sunday
    (freshness then stale-rejects or grace-accepts it). Never invents a
    16 Aug URL when only 9 Aug exists.
    """
    wanted = max(1, image_count)
    candidates: list[str] = []

    def _remember(url: str) -> None:
        norm = _normalize_wp_post_url(url)
        if norm and norm not in candidates:
            candidates.append(norm)

    for api in _wordpress_posts_api_urls(start_url):
        result = await asyncio.to_thread(
            _fetch_bytes_with_retries,
            api,
            max_attempts=4,
            per_attempt_timeout_s=10.0,
            total_budget_s=18.0,
        )
        if not result:
            continue
        body, headers = result
        ct = (headers.get("content-type") or "").lower()
        if "json" not in ct and body[:1] not in {b"[", b"{"}:
            continue
        try:
            payload = json.loads(body.decode("utf-8", errors="replace"))
        except json.JSONDecodeError:
            continue
        for link in _wordpress_post_links_from_payload(payload, slug_patterns):
            _remember(link)
        if candidates:
            break

    if not candidates:
        parsed = urlparse(start_url)
        feed_url = f"{parsed.scheme}://{parsed.netloc}/feed/"
        feed_result = await asyncio.to_thread(
            _fetch_bytes_with_retries,
            feed_url,
            max_attempts=4,
            per_attempt_timeout_s=10.0,
            total_budget_s=15.0,
        )
        if feed_result:
            feed_body, feed_headers = feed_result
            feed_ct = (feed_headers.get("content-type") or "").lower()
            if (
                "xml" in feed_ct
                or "rss" in feed_ct
                or feed_body.lstrip()[:5] in {b"<?xml", b"<rss ", b"<feed"}
            ):
                xml = feed_body.decode("utf-8", errors="ignore")
                for link in _wordpress_feed_post_links(xml, slug_patterns):
                    _remember(link)

    if not candidates:
        listing_result = await asyncio.to_thread(
            _fetch_bytes_with_retries,
            start_url,
            max_attempts=4,
            per_attempt_timeout_s=10.0,
            total_budget_s=15.0,
        )
        if listing_result:
            listing_body, listing_headers = listing_result
            if "html" in (listing_headers.get("content-type") or "").lower():
                listing_html = listing_body.decode("utf-8", errors="ignore")
                for link in _listing_wordpress_post_links(
                    listing_html, start_url, slug_patterns
                ):
                    _remember(link)

    picked = _pick_newest_dated_post_url(candidates, target_date)
    probe_urls: list[str] = []
    if picked:
        probe_urls.append(picked)
    if example_post_url:
        for url in predicted_wordpress_dated_post_urls(
            example_post_url, target_date, weeks_back=weeks_back
        ):
            if url not in probe_urls:
                probe_urls.append(url)
    if not probe_urls:
        return None

    for post_url in probe_urls:
        if require_target_post_week:
            # Killenaule: the prior week's featured image is NOT the current
            # bulletin, even when the category is lagging this Sunday.
            dated_post = _score_wordpress_post_hrefs([post_url], target_date)
            if not dated_post or dated_post[0][0] != target_date:
                continue
        post_result = await asyncio.to_thread(
            _fetch_bytes_with_retries,
            post_url,
            max_attempts=3,
            per_attempt_timeout_s=10.0,
            total_budget_s=14.0,
        )
        if not post_result:
            continue
        post_body, post_headers = post_result
        if "html" not in (post_headers.get("content-type") or "").lower():
            continue
        post_html = post_body.decode("utf-8", errors="ignore")
        image_urls = _extract_post_page_images(post_html, post_url)
        # The post's FEATURED image may appear only as a resized WordPress
        # thumbnail, e.g. Newsletter-Sunday-15th-November-1140x641.jpg.
        # Treat the resize as a fallback for the *same* media file, not as
        # a second newsletter page. Killenaule's article-body images are
        # unrelated posters and must be rejected by filename filters.
        image_groups: list[list[str]] = []
        seen_origins: set[str] = set()
        for url in image_urls:
            if href_patterns and not _href_matches_patterns(url, href_patterns):
                continue
            if url in seen_origins:
                continue
            image_groups.append([url])
            seen_origins.add(url)
        if featured_image_fallback:
            for match in _WP_UPLOAD_IMAGE_RE.finditer(post_html):
                name = match.group("name")
                if _SKIP_IMAGE_NAME_RE.search(name):
                    continue
                resize = _RESIZED_IMAGE_SUFFIX_RE.search(name)
                if not resize:
                    continue
                thumb_url = _wp_upload_abs_url(match, post_url)
                # Retain the original file's extension and remove only
                # WordPress's trailing pixel dimensions.
                stem = name[:resize.start()]
                extension = name[resize.end()-4:] if name.lower().endswith((".jpg", ".png")) else name[-5:]
                original_url = thumb_url[:-(len(name))] + stem + extension
                if href_patterns and not _href_matches_patterns(original_url, href_patterns):
                    continue
                if original_url in seen_origins:
                    group = next(g for g in image_groups if g[0] == original_url)
                    if thumb_url not in group:
                        group.append(thumb_url)
                else:
                    image_groups.append([original_url, thumb_url])
                    seen_origins.add(original_url)
        image_groups = image_groups[:wanted]
        if len(image_groups) < wanted:
            continue
        image_bytes: list[bytes] = []
        for candidates in image_groups:
            for image_url in candidates:
                image_result = await asyncio.to_thread(
                    _fetch_bytes_with_retries,
                    image_url,
                    max_attempts=3,
                    per_attempt_timeout_s=10.0,
                    total_budget_s=14.0,
                )
                if not image_result:
                    continue
                image_body, image_headers = image_result
                if (_dropfiles_body_looks_like_file(image_headers, image_body)
                        and looks_like_image_bytes(image_body)):
                    image_bytes.append(image_body)
                    break
        if len(image_bytes) < wanted:
            continue
        await _images_bytes_to_pdf(dest, image_bytes[:wanted])
        return post_url, "image_to_pdf"
    return None


def _extract_scored_upload_images(
    html: str,
    base_url: str,
    *,
    href_patterns: list[str],
    target_date: date,
) -> list[tuple[date, str]]:
    """Newest-first bulletin page images from raw HTML/JSON text (no Playwright)."""
    from .bulletin_freshness import extract_bulletin_date, wrong_year_slip

    scored: list[tuple[date, str]] = []
    seen: set[str] = set()
    for match in _WP_UPLOAD_IMAGE_RE.finditer(html):
        year, month, name = int(match.group("year")), int(match.group("month")), match.group("name")
        if _RESIZED_IMAGE_SUFFIX_RE.search(name) or _SKIP_IMAGE_NAME_RE.search(name):
            continue
        url = _wp_upload_abs_url(match, base_url)
        if url in seen:
            continue
        seen.add(url)
        if href_patterns and not _href_matches_patterns(url, href_patterns):
            continue
        if _is_non_bulletin_url(url):
            continue
        found = (
            extract_date_from_string(name)
            or liturgical_date_from_text(name, year)
            or extract_bulletin_date(url)
            or date(year, month, 1)
        )
        if found <= target_date + timedelta(days=3):
            scored.append((found, url))
    # Flat uploads (Rathdrum): /wp-content/uploads/Newsletter-Sunday-25-Oct-2026-Page-1.jpg
    for match in _WP_FLAT_UPLOAD_IMAGE_RE.finditer(html or ""):
        name = match.group("name")
        if _RESIZED_IMAGE_SUFFIX_RE.search(name) or _SKIP_IMAGE_NAME_RE.search(name):
            continue
        url = _wp_flat_upload_abs_url(match, base_url)
        if url in seen:
            continue
        seen.add(url)
        if href_patterns and not _href_matches_patterns(url, href_patterns):
            continue
        if _is_non_bulletin_url(url):
            continue
        found = extract_date_from_string(name) or extract_bulletin_date(url)
        if found is None:
            continue
        if wrong_year_slip(name, target_date):
            found = target_date
        if found <= target_date + timedelta(days=3):
            scored.append((found, url))
    # Squarespace ?format=json / HTML embeds Newsletter_YYYYMMDD.png on CDN.
    for match in _SQUARESPACE_DATED_NEWSLETTER_IMAGE_RE.finditer(html or ""):
        url = match.group("url")
        name = match.group("name")
        if url in seen:
            continue
        seen.add(url)
        if href_patterns and not _href_matches_patterns(url, href_patterns):
            continue
        if _is_non_bulletin_url(url):
            continue
        found = extract_date_from_string(name) or extract_bulletin_date(url)
        if found is None:
            continue
        if found <= target_date + timedelta(days=3):
            scored.append((found, url))
    for match in _RESOURCE_DATED_IMAGE_RE.finditer(html or ""):
        raw = unescape(match.group(1)).strip()
        url = urljoin(base_url, raw)
        # St John Vianney / Ardlea (05/12/2026): from mid-November the page
        # links only the CMS's optimised copy '…page one.jpg.opt798x1127…jpg'.
        # Use the original '…page one.jpg' it was made from.
        opt = re.search(r"\.(jpe?g|png)\.opt", url, re.I)
        if opt:
            url = url[: opt.start() + 1 + len(opt.group(1))]
        if url in seen:
            continue
        seen.add(url)
        name = unquote(urlparse(url).path).rsplit("/", 1)[-1]
        if _RESIZED_IMAGE_SUFFIX_RE.search(name) or _SKIP_IMAGE_NAME_RE.search(name):
            continue
        if href_patterns and not _href_matches_patterns(url, href_patterns):
            continue
        if _is_non_bulletin_url(url):
            continue
        found = (
            extract_date_from_string(name)
            or extract_bulletin_date(url)
            # '6 Dec, page one.jpg' has no year.
            or yearless_slug_date(re.sub(r"[,_]+", " ", name), target_date.year, near=target_date)
        )
        if found is None:
            continue
        if found <= target_date + timedelta(days=3):
            scored.append((found, url))
    return scored


async def _try_http_scrape_newest_images(
    listing_url: str,
    dest: Path,
    *,
    href_patterns: list[str],
    target_date: date,
    count: int = 1,
) -> tuple[str, str] | None:
    """Fetch listing HTML/JSON and stack the newest week's page images into a PDF.

    Built for Derriaghy (Playwright navigation times out), Iskaheen
    (stacked August scans on /bulletin), and Squarespace Church Newsletter
    image posts (Newtowncashel ``?format=json``). Never opens a browser.
    """
    from .bulletin_freshness import wrong_year_slip

    listing_result = await asyncio.to_thread(
        _fetch_bytes_with_retries,
        listing_url,
        max_attempts=_DROPFILES_HTTP_ATTEMPTS,
        per_attempt_timeout_s=_DROPFILES_HTTP_PER_ATTEMPT_TIMEOUT_S,
        total_budget_s=_DROPFILES_HTTP_LISTING_BUDGET_S,
    )
    if not listing_result:
        return None
    listing_body, listing_headers = listing_result
    content_type = (listing_headers.get("content-type") or "").lower()
    head = listing_body.lstrip()[:64]
    looks_text = (
        "text/html" in content_type
        or "json" in content_type
        or "text/plain" in content_type
        or head[:1] in {b"{", b"["}
        or head.lower().startswith(b"<!doctype html")
        or head.lower().startswith(b"<html")
    )
    if not looks_text:
        return None
    listing_html = listing_body.decode("utf-8", errors="ignore")
    scored = _extract_scored_upload_images(
        listing_html,
        listing_url,
        href_patterns=href_patterns,
        target_date=target_date,
    )
    if not scored:
        return None
    best_date = max(item[0] for item in scored)
    # Keep document order so stacked pages stay page-1, page-2.
    week_urls = [url for found, url in scored if found == best_date]
    week_urls = week_urls[: max(1, count)]
    image_bytes: list[bytes] = []
    source_url = week_urls[0]
    for image_url in week_urls:
        image_result = await asyncio.to_thread(
            _fetch_bytes_with_retries,
            image_url,
            max_attempts=4,
            per_attempt_timeout_s=10.0,
            total_budget_s=20.0,
        )
        if not image_result:
            continue
        image_body, image_headers = image_result
        if _dropfiles_body_looks_like_file(image_headers, image_body):
            image_bytes.append(image_body)
            source_url = image_url
    if not image_bytes:
        return None
    await _images_bytes_to_pdf(dest, image_bytes)
    if wrong_year_slip(urlparse(source_url).path.rsplit("/", 1)[-1], target_date):
        source_url = url_with_stated_issue_date(source_url, target_date)
    return source_url, "image_to_pdf"


def _body_looks_like_html(headers: dict[str, str], body: bytes) -> bool:
    """True when a 200 response is an HTML page rather than a file download."""
    if not body:
        return False
    content_type = (headers.get("content-type") or "").lower()
    if "html" in content_type:
        return True
    head = body.lstrip()[:64].lower()
    return head.startswith(b"<!doctype html") or head.startswith(b"<html")


def _decode_pdfemb_data_url(raw: str) -> str | None:
    """Decode PDF Embedder Premium ``pdfemb-data`` (base64 JSON ``{url:...}``)."""
    text = unquote((raw or "").strip()).replace(" ", "+")
    if not text:
        return None
    pad = "=" * ((4 - len(text) % 4) % 4)
    payload = None
    for decoder in (base64.b64decode, base64.urlsafe_b64decode):
        try:
            payload = json.loads(decoder(text + pad))
            break
        except Exception:
            continue
    if not isinstance(payload, dict):
        return None
    url = payload.get("url")
    if isinstance(url, str) and url.strip():
        return url.strip()
    return None


def _extract_pdfembed_target_url(html: str) -> str | None:
    """PDF Embedder plugin iframe target PDF.

    Older builds: ``src="...?url=<urlencoded pdf url>&title=..."``.
    Premium builds (Holywood): ``src="...?pdfemb-data=<base64 json {url:...}>"``.
    Same plugin/markup as PDFEMB_SELECTOR (a.pdfemb-viewer) used elsewhere,
    just accessed via raw HTML regex instead of a Playwright locator.
    """
    m = _PDFEMB_IFRAME_SRC_RE.search(html or "")
    if not m:
        return None
    src = (m.group(1) or m.group(2) or "").replace("&amp;", "&").strip()
    if not src:
        return None
    query = parse_qs(urlparse(unquote(src)).query)
    urls = query.get("url")
    if urls and urls[0]:
        return urls[0]
    for raw in query.get("pdfemb-data") or []:
        decoded = _decode_pdfemb_data_url(raw)
        if decoded:
            return decoded
    return None


async def _download_pdfembed_from_html(
    html: str,
    page_url: str,
    dest: Path,
    *,
    max_attempts: int,
    per_attempt_timeout_s: float,
    total_budget_s: float,
) -> tuple[str, str] | None:
    """Download the PDF Embedder iframe target from an already-fetched post."""
    pdf_url = _extract_pdfembed_target_url(html)
    if not pdf_url:
        return None
    pdf_url = urljoin(page_url, pdf_url)
    file_result = await asyncio.to_thread(
        _fetch_bytes_with_retries,
        pdf_url,
        max_attempts=max_attempts,
        per_attempt_timeout_s=per_attempt_timeout_s,
        total_budget_s=total_budget_s,
    )
    if not file_result:
        return None
    file_body, file_headers = file_result
    if _dropfiles_body_looks_like_file(file_headers, file_body) and _is_pdf_content(
        file_body
    ):
        dest.write_bytes(file_body)
        return pdf_url, "pdf"
    return None


def _extract_wp_upload_images(html: str, year: int, month: int, base_url: str) -> list[str]:
    """Full-size (non-thumbnail) image URLs under a specific wp-content/uploads
    /YYYY/MM/ folder, in first-seen order. Skips WordPress's auto-generated
    resized variants (e.g. "9th_1-1024x724.png") to avoid downloading the same
    page multiple times at different resolutions."""
    out: list[str] = []
    seen: set[str] = set()
    for match in _WP_UPLOAD_IMAGE_RE.finditer(html):
        y, mo, name = int(match.group("year")), int(match.group("month")), match.group("name")
        if y != year or mo != month or _RESIZED_IMAGE_SUFFIX_RE.search(name):
            continue
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(_wp_upload_abs_url(match, base_url))
    return out


async def _try_sunday_month_images(
    example_url: str,
    dest: Path,
    target_date: date,
    *,
    count: int,
) -> tuple[str, str] | None:
    """Download Sunday-October-18th-1-scaled.jpg and the following pages."""
    from .utils import sunday_month_day_image_urls

    urls = sunday_month_day_image_urls(example_url, target_date, count=count)
    if not urls:
        return None
    images: list[bytes] = []
    first = ""
    for url in urls:
        result = await asyncio.to_thread(
            _fetch_bytes_with_retries,
            url,
            max_attempts=_DROPFILES_HTTP_ATTEMPTS,
            per_attempt_timeout_s=_DROPFILES_HTTP_PER_ATTEMPT_TIMEOUT_S,
            total_budget_s=_DROPFILES_HTTP_FILE_BUDGET_S,
            want_file=True,
        )
        if not result:
            break
        body, headers = result
        if not looks_like_image_bytes(body):
            break
        images.append(body)
        if not first:
            first = url
    if not images:
        return None
    await _images_bytes_to_pdf(dest, images)
    return first, "image_to_pdf"


async def _images_bytes_to_pdf(dest: Path, image_bytes_list: list[bytes]) -> None:
    from PIL import Image as PILImage

    pages = [PILImage.open(io.BytesIO(b)).convert("RGB") for b in image_bytes_list]
    if not pages:
        raise RecipeReplayError("No bulletin page images to convert")
    pages[0].save(str(dest), "PDF", save_all=True, append_images=pages[1:])


async def _try_waf_retry_wordpress_bulletin(
    listing_url: str,
    dest: Path,
    *,
    post_slug_patterns: list[str],
    target_date: date,
    example_post_url: str | None = None,
    weeks_back: int = 8,
) -> tuple[str, str] | None:
    """Discover + download a WordPress bulletin post on a WAF-flaky host by
    scraping raw HTML fetched via plain-HTTP retries — never via Playwright
    navigation. Built for stgerardsparish.org (single embedded page image per
    post) and stpatricksbelfast.org (PDF Embedder plugin iframe per post),
    both on the same SiteGround-hosted infra as threepatrons.org /
    stmarysportglenone.org (see _DROPFILES_HTTP_* comment) — a probabilistic
    'sg-captcha' challenge that plain HTTP retries get through in a handful
    of attempts far more reliably than a full browser navigation.

    1. Fetch the listing page (homepage or category archive).
    2. Find post links matching *post_slug_patterns*, score by date extracted
       from the URL, and pick the newest (this is a genuine scrape of the
       site's real current post, not a guess — some of these parishes don't
       post every single week, so guessing a slug/number would be wrong as
       often as it's right).
    3. If the listing is empty or WAF-blocked, optionally predict dated post
       URLs from *example_post_url* (Holywood
       ``/bulletins/bulletin-notice-sunday-{Dth}-{month}-{YYYY}/``). 404s
       are a hard miss — never invent a Sunday that does not exist.
    4. Fetch that post page and pull out either a PDF Embedder iframe's
       target PDF, or the post's own (non-thumbnail) uploaded page image(s).
    5. Fetch the actual file(s) and save/convert to *dest* as a PDF.

    Every stage runs off a single shared time budget (_WAF_RETRY_OVERALL_BUDGET_S)
    rather than a fixed budget per stage — a multi-page image bulletin can need
    several separate file fetches after the listing+post fetches already ran,
    and each stage must shrink to fit whatever's left so the whole function
    still finishes comfortably inside a recipe's total_timeout_s.
    """
    started = time.monotonic()

    def _remaining_budget(safety_margin_s: float = 5.0) -> float:
        return _WAF_RETRY_OVERALL_BUDGET_S - (time.monotonic() - started) - safety_margin_s

    def _stage_budget(preferred_s: float) -> float:
        return max(1.0, min(preferred_s, _remaining_budget()))

    listing_html = ""
    if _remaining_budget() > 0:
        listing_result = await asyncio.to_thread(
            _fetch_bytes_with_retries,
            listing_url,
            max_attempts=_DROPFILES_HTTP_ATTEMPTS,
            per_attempt_timeout_s=_DROPFILES_HTTP_PER_ATTEMPT_TIMEOUT_S,
            total_budget_s=_stage_budget(_DROPFILES_HTTP_LISTING_BUDGET_S),
        )
        if listing_result:
            listing_body, listing_headers = listing_result
            if "text/html" in (listing_headers.get("content-type") or "").lower():
                listing_html = listing_body.decode("utf-8", errors="ignore")

    post_urls: list[str] = []

    def _remember_post(url: str) -> None:
        url = (url or "").strip()
        if url and url not in post_urls:
            post_urls.append(url)

    candidates = _extract_matching_hrefs(listing_html, listing_url, post_slug_patterns)
    scored = _score_wordpress_post_hrefs(candidates, target_date)
    if scored:
        _remember_post(max(scored)[1])
    # Holywood (and similar): listing can be stale or WAF-empty. Predict
    # /bulletin-notice-sunday-{Dth}-{month}-{YYYY}/ and skip 404s — never
    # invent a Sunday that does not exist.
    if example_post_url:
        for url in predicted_dated_upload_urls(
            example_post_url, target_date, weeks_back=weeks_back
        ):
            _remember_post(url)
    if not post_urls:
        return None

    for post_url in post_urls:
        if _remaining_budget() <= 0:
            break
        post_result = await asyncio.to_thread(
            _fetch_bytes_with_retries,
            post_url,
            max_attempts=_DROPFILES_HTTP_ATTEMPTS,
            per_attempt_timeout_s=_DROPFILES_HTTP_PER_ATTEMPT_TIMEOUT_S,
            total_budget_s=_stage_budget(_DROPFILES_HTTP_FILE_BUDGET_S),
        )
        if not post_result:
            continue
        post_body, post_headers = post_result
        post_ct = (post_headers.get("content-type") or "").lower()
        # Loughshore (and similar) 302 the Sunday post straight to the PDF.
        if _is_pdf_content(post_body) or (
            _dropfiles_body_looks_like_file(post_headers, post_body)
            and _is_pdf_content(post_body)
        ):
            dest.write_bytes(post_body)
            return post_url, "pdf"
        if "text/html" not in post_ct:
            continue
        post_html = post_body.decode("utf-8", errors="ignore")

        if _remaining_budget() > 0:
            found = await _download_pdfembed_from_html(
                post_html,
                post_url,
                dest,
                max_attempts=_DROPFILES_HTTP_ATTEMPTS,
                per_attempt_timeout_s=_DROPFILES_HTTP_PER_ATTEMPT_TIMEOUT_S,
                total_budget_s=_stage_budget(_DROPFILES_HTTP_FILE_BUDGET_S),
            )
            if found:
                return found

        post_date = extract_date_from_slug(post_url) or extract_date_from_string(post_url)
        if post_date is None and scored:
            post_date = max(scored)[0]
        if post_date is None:
            continue
        image_urls = _extract_wp_upload_images(
            post_html, post_date.year, post_date.month, post_url
        )
        if not image_urls:
            continue
        image_bytes: list[bytes] = []
        for image_url in image_urls[:6]:
            if _remaining_budget() <= 0:
                break
            image_result = await asyncio.to_thread(
                _fetch_bytes_with_retries,
                image_url,
                max_attempts=_DROPFILES_HTTP_ATTEMPTS,
                per_attempt_timeout_s=_DROPFILES_HTTP_PER_ATTEMPT_TIMEOUT_S,
                total_budget_s=_stage_budget(_DROPFILES_HTTP_FILE_BUDGET_S),
            )
            if not image_result:
                continue
            image_body, image_headers = image_result
            if _dropfiles_body_looks_like_file(image_headers, image_body):
                image_bytes.append(image_body)
        if image_bytes:
            await _images_bytes_to_pdf(dest, image_bytes)
            return post_url, "image_to_pdf"

    return None


# naomhfionan.com (Falcarragh, Raphoe): the HTML listing page (/nuachtlitir/)
# sits behind a genuine Cloudflare Managed Challenge that blocks every browser
# attempt (headless AND headful) — but the actual bulletin PDFs live on the
# site's wp-content/uploads asset path, which is NOT challenged at all (plain
# HTTP GETs to a known filename return 200 immediately, confirmed 2026-08-10).
# The filename itself follows a predictable, non-date-only pattern
# (Parish-Newsletter-{N}-for-Sun-{A/B/C}-{DDMMYYYY}.pdf) reverse-engineered
# from ~50 real historical filenames pulled from the Wayback Machine CDX
# index — see naomhfionan_bulletin_url()/naomhfionan_newsletter_number() in
# utils.py and liturgical_cycle_letter() in liturgical.py for the derivation
# and its 2024-2026 verification. A small handful of HTTP retries plus a
# +-1 number fallback (for the rare skipped-week numbering seen in older
# filenames) is enough — no browser, no challenge to solve.
_NAOMHFIONAN_HTTP_ATTEMPTS = 8
_NAOMHFIONAN_HTTP_PER_ATTEMPT_TIMEOUT_S = 10.0
_NAOMHFIONAN_HTTP_BUDGET_PER_CANDIDATE_S = 25.0


async def _try_naomhfionan_predicted_pdf(
    dest: Path,
    target_date: date,
) -> tuple[str, str] | None:
    """Predict + fetch naomhfionan.com's bulletin PDF straight from its
    unprotected wp-content/uploads path, skipping the Cloudflare-challenged
    listing page entirely. See module comment above for why this is safe."""
    from .utils import naomhfionan_bulletin_urls

    for offset in (0, -1, 1):
        for url in naomhfionan_bulletin_urls(target_date, number_offset=offset):
            result = await asyncio.to_thread(
                _fetch_bytes_with_retries,
                url,
                max_attempts=_NAOMHFIONAN_HTTP_ATTEMPTS,
                per_attempt_timeout_s=_NAOMHFIONAN_HTTP_PER_ATTEMPT_TIMEOUT_S,
                total_budget_s=_NAOMHFIONAN_HTTP_BUDGET_PER_CANDIDATE_S,
            )
            if not result:
                continue
            body, _headers = result
            if _is_pdf_content(body):
                dest.write_bytes(body)
                return url, "pdf"
    return None


async def _try_joomla_dropfiles_click_download(
    page: Page,
    dest: Path,
    timeout_ms: int,
    *,
    target_date: date | None = None,
    example_href: str | None = None,
    allow_prediction: bool = True,
) -> tuple[str, str] | None:
    """
    Resilient Joomla Dropfiles discovery chain:

    1. Primary — ``.mod_dropfiles_latest`` first bulletin link
    2. Fallback 1 — highest visible ``/Bulletins|Newsletters|Weekly-Bulletins/NNN/`` file ID
    3. Fallback 2 — newest by date/keyword scoring among visible download links
    4. Fallback 3 — liturgical-title + sequential ID URL prediction
    """
    # Primary: latest module, first link (newest appears first).
    primary = page.locator(".mod_dropfiles_latest a.mod_downloadlink[href]").first
    picked = await _click_dropfiles_locator_download(page, primary, dest, timeout_ms)
    if picked:
        return picked

    # Collect all visible Dropfiles download anchors once.
    entries = await _collect_anchor_entries(page, "a.mod_downloadlink[href]")
    if entries:
        # Fallback 1: highest sequential file ID.
        id_ranks: list[tuple[int, int, int]] = []
        for ent in entries:
            resolved = urljoin(page.url, ent["href"])
            if resolved and _is_non_bulletin_url(resolved):
                continue
            m = _DROPFILES_FILE_ID_RE.search(resolved)
            if not m:
                continue
            file_id = int(m.group(1))
            id_ranks.append((file_id, -ent["idx"], ent["idx"]))
        if id_ranks:
            best_idx = max(id_ranks)[2]
            picked = await _click_dropfiles_locator_download(
                page, page.locator("a.mod_downloadlink[href]").nth(best_idx), dest, timeout_ms
            )
            if picked:
                return picked

        # Fallback 2: date / keyword scoring.
        scored_idx = _best_scored_link_index(entries, page.url, position="top")
        if scored_idx is not None:
            picked = await _click_dropfiles_locator_download(
                page,
                page.locator("a.mod_downloadlink[href]").nth(scored_idx),
                dest,
                timeout_ms,
            )
            if picked:
                return picked

        # Last visible-link attempt: selector order (list module, then any).
        for selector in DROPFILES_DOWNLOAD_SELECTORS[1:]:
            picked = await _click_dropfiles_locator_download(
                page, page.locator(selector).first, dest, timeout_ms
            )
            if picked:
                return picked

    if not allow_prediction:
        return None

    # Fallback 3: predict URL when listing is missing/blocked.
    return await _try_dropfiles_predicted_downloads(
        page,
        dest,
        example_href or "",
        timeout_ms,
        target_date=target_date,
    )


async def _try_browser_nav_download(
    page: Page,
    dest: Path,
    raw_url: str,
    timeout_ms: int,
) -> tuple[str, str] | None:
    """Navigate in a real browser tab — required when bare HTTP gets 403."""
    url = (raw_url or "").strip()
    if not url:
        return None

    try:
        async with page.expect_download(timeout=timeout_ms) as dl_info:
            response = await page.goto(url, timeout=timeout_ms, wait_until="commit")
        download = await dl_info.value
        file_type = await _save_download_to_pdf(download, dest)
        return url, file_type
    except Exception:
        pass

    response = None
    try:
        response = await page.goto(url, timeout=timeout_ms, wait_until="domcontentloaded")
    except Exception:
        return None

    if response is not None:
        try:
            body = await response.body()
            if _is_pdf_content(body):
                dest.write_bytes(body)
                return url, "pdf"
        except Exception:
            pass

    picked = await _try_joomla_dropfiles_click_download(
        page, dest, timeout_ms, allow_prediction=False
    )
    if picked:
        return picked

    if _is_document_url(page.url):
        try:
            return await _download_document_url(page, page.url, dest)
        except RecipeReplayError:
            pass

    return None


def _resolve_download_candidates(
    step_url: str,
    *,
    target_date: date | None,
    use_captured_url: bool = False,
    use_target_url: bool = False,
) -> list[str]:
    step_url = (step_url or "").strip()
    if not step_url:
        return []
    # Parish Press Uploader parishes serve a single current file named
    # exactly "bulletin.<ext>" — the parish might upload a PDF one week and a
    # Word doc or a bare photo the next (see harvester.utils for details), so
    # always try every supported extension regardless of use_captured_url.
    uploader_candidates = parish_uploader_bulletin_candidates(step_url)
    if uploader_candidates:
        return uploader_candidates
    # Permanent / ParishPress paths must not be date-rewritten into 404 guesses.
    if use_captured_url or use_target_url or looks_like_permanent_bulletin_url(step_url) or not target_date:
        return [step_url]
    if "newsletter" in step_url.lower() and "onewebmedia" in step_url.lower():
        return oneweb_newsletter_download_urls(step_url, target_date)
    if re.search(r"/(?:Newsletters|Weekly-Bulletins|Bulletins)/\d+/", step_url, re.I):
        predicted = predict_dropfiles_bulletin_urls(step_url, target_date)
        rewritten = rewrite_newsletter_number_for_target(step_url, target_date)
        out: list[str] = []
        for url in [*predicted, rewritten, step_url]:
            if url and url not in out:
                out.append(url)
        return out
    return [rewrite_date_url(step_url, target_date)]


async def _try_download_page_url(
    page: Page,
    dest: Path,
    raw_url: str | None = None,
    timeout_ms: int = PAGE_LOAD_TIMEOUT_MS,
) -> tuple[str, str] | None:
    """Download a URL that serves PDF bytes without a .pdf suffix (e.g. cappaghparish.com/b/2)."""
    url = (raw_url or page.url or "").strip()
    if not url or url.startswith(("about:", "chrome:", "blob:", "data:")):
        return None
    if is_cloud_folder_url(url):
        return None
    try:
        return await _download_document_url(page, url, dest, timeout_ms=timeout_ms)
    except RecipeReplayError:
        pass
    if _is_gdrive_usercontent_url(url):
        return None
    return await _try_browser_nav_download(page, dest, url, timeout_ms)


def _fit_image_to_a4_page(image):
    from PIL import Image  # type: ignore[import]

    page_width = 1240
    page_height = 1754
    source = image.convert("RGB")
    scale = min(page_width / source.width, page_height / source.height)
    scaled = source.resize(
        (
            max(1, int(round(source.width * scale))),
            max(1, int(round(source.height * scale))),
        ),
        Image.Resampling.LANCZOS,
    )
    canvas = Image.new("RGB", (page_width, page_height), (255, 255, 255))
    offset = ((page_width - scaled.width) // 2, (page_height - scaled.height) // 2)
    canvas.paste(scaled, offset)
    return canvas


async def _download_image_bytes(
    page: Page, raw_url: str, timeout_ms: int = PAGE_LOAD_TIMEOUT_MS
) -> bytes:
    response = await page.request.get(raw_url, timeout=timeout_ms)
    if not response.ok:
        raise RecipeReplayError(f"HTTP {response.status} for {raw_url}")
    return await response.body()


async def _download_image_url_as_pdf(page: Page, raw_url: str, dest: Path) -> tuple[str, str]:
    try:
        from PIL import Image  # type: ignore[import]
    except ImportError as exc:
        raise RecipeReplayError(
            "Pillow is required for image bulletin conversion. Install with: pip install Pillow"
        ) from exc
    try:
        body = await _download_image_bytes(page, raw_url)
        img = Image.open(io.BytesIO(body)).convert("RGB")
        img.save(str(dest), "PDF")
    except RecipeReplayError:
        raise
    except Exception as exc:
        raise RecipeReplayError(f"Invalid image content for bulletin conversion: {raw_url}") from exc
    return raw_url, "image_to_pdf"


async def _download_image_urls_as_pdf(
    page: Page,
    image_urls: list[str],
    dest: Path,
    timeout_ms: int = PAGE_LOAD_TIMEOUT_MS,
) -> tuple[str, str]:
    if not image_urls:
        raise RecipeReplayError("Recipe image_stack step found no bulletin image URLs")
    try:
        from PIL import Image  # type: ignore[import]
    except ImportError as exc:
        raise RecipeReplayError(
            "Pillow is required for image bulletin conversion. Install with: pip install Pillow"
        ) from exc

    pages = []
    for raw_url in image_urls:
        try:
            body = await _download_image_bytes(page, raw_url, timeout_ms=timeout_ms)
            with Image.open(io.BytesIO(body)) as img:
                pages.append(_fit_image_to_a4_page(img))
        except RecipeReplayError:
            raise
        except Exception as exc:
            raise RecipeReplayError(
                f"Invalid image content for bulletin conversion: {raw_url}"
            ) from exc

    if not pages:
        raise RecipeReplayError("Recipe image_stack step found no usable bulletin images")

    pages[0].save(
        str(dest),
        save_all=True,
        append_images=pages[1:],
        format="PDF",
        resolution=150,
    )
    return image_urls[0], "image_to_pdf"


async def _find_stacked_bulletin_image_urls(
    page: Page,
    count: int,
    *,
    selector: str = "",
    min_long_side: int = 550,
    min_short_side: int = 500,
    position: str = "first",
    prefer: str = "",
) -> list[str]:
    """Return *count* large bulletin images on the page in DOM order.

    Defaults accept A4-ish page scans (~595×841) while still excluding small
    logos/icons. position: "first" (default) or "last" — Wix homepages often
    archive old bulletin JPEGs above the current week; use "last" to grab the
    newest pair. prefer: "largest" picks by pixel area (Canva sites put the
    weekly sheet beside other large photos — never pin ``_assets/media`` hashes).
    """
    if count < 1:
        return []

    eval_selector = selector.strip() or "img"
    raw_images = await page.eval_on_selector_all(
        eval_selector,
        """
        (els) => els.map((el, index) => {
            // Prefer durable http(s) src over Canva blob: currentSrc — blob
            // URLs cannot be re-fetched next week.
            const attrs = [
              el.getAttribute('src'),
              el.getAttribute('data-src'),
              el.getAttribute('data-lazy-src'),
              el.getAttribute('data-original'),
              el.currentSrc,
            ];
            let src = '';
            for (const candidate of attrs) {
              const value = String(candidate || '').trim();
              if (!value) continue;
              if (value.startsWith('blob:') || value.startsWith('data:')) continue;
              src = value;
              break;
            }
            if (!src) {
              src = String(el.currentSrc || el.getAttribute('src') || '').trim();
            }
            // Lazy-loaded images report naturalWidth/Height as 0 until the
            // browser has decoded them. Fall back to the rendered box size or
            // explicit width/height attributes so a not-yet-loaded bulletin
            // image isn't dropped as "too small".
            let width = Number(el.naturalWidth || 0);
            let height = Number(el.naturalHeight || 0);
            if (!width || !height) {
              width = width || el.offsetWidth || Number(el.getAttribute('width') || 0);
              height = height || el.offsetHeight || Number(el.getAttribute('height') || 0);
            }
            return {
              index,
              src,
              naturalWidth: width,
              naturalHeight: height,
            };
        })
        """,
    )

    candidates: list[tuple[int, int, str]] = []
    seen: set[str] = set()
    for item in raw_images:
        if not isinstance(item, dict):
            continue
        src = str(item.get("src", "")).strip()
        if not src or src.startswith(("data:", "blob:")):
            continue
        resolved = urljoin(page.url, src)
        lower = resolved.lower()
        if lower in seen or lower.endswith(".svg") or "image/svg+xml" in lower:
            continue
        width = int(item.get("naturalWidth") or 0)
        height = int(item.get("naturalHeight") or 0)
        long_side = max(width, height)
        short_side = min(width, height)
        if long_side < min_long_side or short_side < min_short_side:
            continue
        seen.add(lower)
        area = max(width, 0) * max(height, 0)
        candidates.append((int(item.get("index") or 0), area, resolved))

    pick_prefer = str(prefer or "").strip().lower()
    if pick_prefer == "largest_portrait":
        # Ardboe (ardboeparish.com, Canva, 07/12/2026): the weekly sheet is a tall photo
        # (1801×2399) beside wide church photos (4001×3429) — keep only portrait images.
        dims = {}
        for item in raw_images:
            if isinstance(item, dict) and item.get("src"):
                dims[urljoin(page.url, str(item["src"]).strip()).lower()] = (
                    int(item.get("naturalWidth") or 0), int(item.get("naturalHeight") or 0))
        candidates = [c for c in candidates if dims.get(c[2].lower(), (1, 0))[1] > dims.get(c[2].lower(), (1, 0))[0] * 1.15]
        pick_prefer = "largest"
    if pick_prefer == "largest":
        candidates.sort(key=lambda item: (-item[1], item[0]))
        return [url for _idx, _area, url in candidates[:count]]

    candidates.sort(key=lambda item: item[0])
    pick = str(position or "first").strip().lower()
    if pick == "last":
        return [url for _idx, _area, url in candidates[-count:]]
    return [url for _idx, _area, url in candidates[:count]]


async def _print_page_to_pdf(page: Page, dest: Path) -> None:
    pdf_bytes = await page.pdf(
        format="A4",
        print_background=True,
        margin={"top": "10mm", "bottom": "10mm", "left": "10mm", "right": "10mm"},
    )
    dest.write_bytes(pdf_bytes)


def _verify_bulletin_pdf(
    dest: Path,
    max_pages: int | None = None,
    *,
    target: date | None = None,
) -> None:
    """Reject oversized HTML captures unless their printed issue date is current.

    The normal page cap protects against accidentally printing an entire site.
    A genuinely long weekly newsletter must not be deleted just for having
    more pages: the same current-heading-date exception as direct downloads
    applies, but only when the target Sunday is known and verifiable.
    Undated, stale, or ad-hoc captures retain the strict page-count limit.
    """
    limit = MAX_BULLETIN_PAGES if max_pages is None else int(max_pages)
    try:
        reader = PdfReader(str(dest))
        page_count = len(reader.pages)
    except Exception:
        return  # unreadable — leave it to the caller's PDF checks
    if page_count > limit:
        if target is not None:
            # The fetcher already implements the shared printed-date policy.
            # Avoid maintaining a second, divergent freshness rule for HTML.
            from .fetcher import _fresh_five_page_heading_date

            if _fresh_five_page_heading_date(dest, target) is not None:
                return
        dest.unlink(missing_ok=True)
        raise ValueError(
            f"❌ Too many pages: {page_count} pages (max {limit})"
        )


async def _smart_print_page_to_pdf(
    page: Page,
    dest: Path,
    target: date,
    *,
    wait_ms: int = 2500,
    skip_listing_nav: bool = False,
    max_pages: int | None = None,
) -> None:
    """Print HTML bulletins using Parish Messenger / content-region detection when possible."""
    from .html_capture import capture_html_page_as_pdf

    def _verify(d: Path) -> None:
        _verify_bulletin_pdf(d, max_pages, target=target)

    ok, _mode = await capture_html_page_as_pdf(
        page,
        dest,
        target,
        print_pdf=_print_page_to_pdf,
        verify_pdf=_verify,
        wait_ms=wait_ms,
        skip_listing_nav=skip_listing_nav,
    )
    if not ok:
        await _print_page_to_pdf(page, dest)
        _verify_bulletin_pdf(dest, max_pages, target=target)


def _recipe_uses_parish_messenger(recipe: dict) -> bool:
    site = str(recipe.get("site_type") or recipe.get("playbook_type") or "").lower()
    return "parish_messenger" in site or site == "parish_messenger"


async def _prepare_page_for_html_print(
    page: Page, recipe: dict, step_timeout_ms: int
) -> None:
    """Wait for bulletin HTML before print_to_pdf — messenger widgets never reach networkidle."""
    from .html_capture import wait_for_dynamic_bulletin

    if _recipe_uses_parish_messenger(recipe):
        await wait_for_dynamic_bulletin(
            page, timeout_ms=min(max(step_timeout_ms, 20_000), 90_000)
        )
        await asyncio.sleep(2.0)
        return
    playbook = str(recipe.get("playbook_type") or recipe.get("site_type") or "").lower()
    if "wix" in playbook:
        try:
            await page.wait_for_selector(
                'article[data-hook="post"], [data-hook="post-title"], article',
                timeout=min(max(step_timeout_ms, 20_000), 60_000),
            )
        except PlaywrightTimeoutError:
            pass
        await asyncio.sleep(1.5)
        return
    try:
        await page.wait_for_load_state(
            "networkidle", timeout=min(step_timeout_ms, 15_000)
        )
    except PlaywrightTimeoutError:
        pass
    await asyncio.sleep(2.5)


async def _find_pdfemb_url(page: Page, target_date: date | None = None) -> str | None:
    """Best PDF Embedder bulletin URL on the page.

    Newer PDF Embedder builds render canvases without ``a.pdfemb-viewer[href]``.
    Fall back to network-loaded ``*.pdf`` resources (and any leftover hrefs).
    """
    # Give lazy network PDF fetches a moment to appear in performance entries.
    for _ in range(10):
        links = await page.eval_on_selector_all(PDFEMB_SELECTOR, PDFEMB_HREF_EXTRACT_JS)
        try:
            network_pdfs = await page.evaluate(
                """() => performance.getEntriesByType('resource')
                    .map(r => r.name)
                    .filter(n => /\\.pdf($|\\?)/i.test(n))"""
            )
        except Exception:
            network_pdfs = []
        if not isinstance(network_pdfs, list):
            network_pdfs = []

        candidates: list[str] = []
        for href in [*links, *network_pdfs]:
            if not isinstance(href, str) or not href.strip():
                continue
            resolved = urljoin(page.url, href.strip())
            lower = resolved.lower()
            if not (lower.endswith(".pdf") or ".pdf" in lower):
                continue
            if _is_non_bulletin_url(resolved):
                continue
            candidates.append(resolved)
        if candidates:
            week_start = (target_date - timedelta(days=6)) if target_date else None

            def _rank(item: tuple[int, str]) -> tuple:
                idx, url = item
                date_score, keyword_bonus = _score_bulletin_url(url)
                freshness = 0
                if target_date is not None:
                    extracted = extract_date_from_string(unquote(url))
                    if extracted and week_start is not None and week_start <= extracted <= target_date:
                        freshness = 2
                    elif extracted and extracted > target_date:
                        freshness = 1
                return (freshness, date_score, keyword_bonus, -idx)

            ranked = sorted(enumerate(candidates), key=_rank, reverse=True)
            return ranked[0][1]
        await asyncio.sleep(0.5)
    return None


async def _find_iframe_pdf_url(page: Page) -> str | None:
    """Return the best embedded PDF URL (iframe, object, or embed)."""
    srcs = await page.eval_on_selector_all(
        "iframe[src], object[data], embed[src]",
        "(els) => els.map(el => el.getAttribute('src') || el.getAttribute('data') || '').filter(Boolean)",
    )
    candidates: list[str] = []
    for src in srcs:
        if not isinstance(src, str) or not src.strip():
            continue
        resolved = urljoin(page.url, src.strip())
        unwrapped = unwrap_docs_viewer_url(resolved)
        pick = unwrapped if unwrapped != resolved else resolved
        lower = pick.lower()
        if ".pdf" not in lower:
            continue
        if _is_non_bulletin_url(pick):
            continue
        candidates.append(pick)
    if not candidates:
        return None
    candidates.sort(
        key=lambda u: (_score_bulletin_url(u)[0], _score_bulletin_url(u)[1]),
        reverse=True,
    )
    return candidates[0]


async def _click_locator_match(
    page: Page,
    locator,
    step_timeout_ms: int,
) -> None:
    href = ((await locator.get_attribute("href")) or "").strip()
    resolved = urljoin(page.url, href) if href else ""
    before = page.url
    try:
        await locator.wait_for(state="visible", timeout=step_timeout_ms)
        await locator.click(timeout=step_timeout_ms)
    except PlaywrightTimeoutError:
        if resolved and _looks_like_http_url(resolved):
            try:
                await _navigate_page(page, resolved, step_timeout_ms, wait_until="commit")
            except PlaywrightError as exc:
                if "ERR_ABORTED" not in str(exc):
                    raise
                # Chromium aborts goto() when the target is a direct file
                # download (e.g. a bulletin PDF the browser hands off to a
                # download instead of rendering) — this is expected, not a
                # broken selector. Without this, every parish whose newest
                # bulletin link happens to be a direct PDF (not a listing
                # page) was misreported as "recipe outdated" here even
                # though the correct link was found (see annagryparish).
                return
        else:
            raise
    try:
        await page.wait_for_load_state("domcontentloaded", timeout=POST_CLICK_WAIT_TIMEOUT_MS)
    except PlaywrightTimeoutError:
        pass

    # Some WP themes "accept" the click without leaving the listing page.
    # If we have a real article href and the URL did not change, navigate directly.
    if resolved and _looks_like_http_url(resolved):
        before_path = urlparse(before).path.rstrip("/")
        after_path = urlparse(page.url).path.rstrip("/")
        target_path = urlparse(resolved).path.rstrip("/")
        if after_path == before_path and target_path and target_path != before_path:
            try:
                await _navigate_page(page, resolved, step_timeout_ms, wait_until="commit")
            except PlaywrightError as exc:
                if "ERR_ABORTED" not in str(exc):
                    raise
                # Chromium aborts goto() when the target is a file download —
                # the original click already triggered it (see page.on("download")
                # listener in replay_recipe); nothing to navigate to, so stop here
                # instead of surfacing this as "Recipe outdated".
                return
            try:
                await page.wait_for_load_state(
                    "domcontentloaded", timeout=POST_CLICK_WAIT_TIMEOUT_MS
                )
            except PlaywrightTimeoutError:
                pass


def _peek_next_download_step(steps: list, index: int) -> dict | None:
    """Return the next download step if click steps can be skipped."""
    for step in steps[index + 1 :]:
        if not isinstance(step, dict):
            continue
        action = str(step.get("action") or "").strip().lower()
        if action == "download":
            return step
        if action != "click":
            break
    return None


_NO_PDF_PROBE_ACTIONS = {
    "image",
    "image_stack",
    "print_to_pdf",
    "html",
    "crop_screenshot",
}


_PDF_LIKE_SELECTOR_RE = re.compile(
    r"pdfemb|mdocs|dropfile|wp-block-file|href\s*[*$^]?=[^)]*pdf", re.IGNORECASE
)


def _next_step_skips_pdf_probe(steps: list, index: int, recipe: dict | None = None) -> bool:
    """True when the step right after this ``goto`` doesn't need a PDF link.

    ``_wait_for_bulletin_content`` only ever waits for PDF-shaped selectors
    (mdocs tables, pdfemb viewers, ``a[href$='.pdf']``, ...). Recipes whose
    next step is ``image``/``image_stack`` (a bare full-page scan ``<img>``,
    no PDF link at all — e.g. derriaghycatholicparish) or
    ``print_to_pdf``/``html``/``crop_screenshot`` (which print the page's own
    HTML and run their own dedicated wait via ``_prepare_page_for_html_print``,
    including parish_messenger-specific handling) never satisfy any of those
    probes, so this wait always burns its full budget (up to 240s) doing
    nothing useful before the real step's own wait logic runs anyway (found
    2026-08-09: derriaghycatholicparish and parishofardstraweast both timed
    out here despite their actual capture step succeeding in seconds once
    reached).

    Also skip when the next step is a ``click`` on a selector that plainly
    isn't PDF-shaped (e.g. picking a dated "...Newsletter" link by text) and
    the recipe hasn't opted into one of the PDF-widget playbooks that the
    probe's non-default selector lists target — same wasted-budget issue,
    just one step later (found 2026-08-09, parishofardstraweast: the click
    target is a plain dated link, not a PDF, so the probe list is
    irrelevant, yet it still burned the full timeout before the click ran).
    """
    for step in steps[index + 1 :]:
        if not isinstance(step, dict):
            continue
        action = str(step.get("action") or "").strip().lower()
        if action in _NO_PDF_PROBE_ACTIONS:
            return True
        if action == "click":
            if is_cloud_folder_click_step(step):
                return True
            playbook = str((recipe or {}).get("playbook_type") or (recipe or {}).get("site_type") or "")
            if any(tag in playbook.lower() for tag in ("pdfemb", "mdocs", "wp_block", "permanent_bulletin", "mcn_live", "mcn_pdf", "churchmedia")):
                return False
            selector = str(step.get("selector") or "")
            return not _PDF_LIKE_SELECTOR_RE.search(selector)
        return False
    return False


_ANCHOR_BATCH_JS = """
(els) => els.map((el, idx) => ({
  href: el.href || el.getAttribute('href') || '',
  text: ((el.innerText || el.textContent || '') + '').trim().slice(0, 300),
  idx: idx
})).filter(x => x.href)
"""


async def _collect_anchor_entries(page: Page, selector: str) -> list[dict]:
    """Read href + label for all matching anchors in one browser round-trip."""
    try:
        raw = await page.eval_on_selector_all(selector, _ANCHOR_BATCH_JS)
    except Exception:
        return []
    entries: list[dict] = []
    for item in raw or []:
        if not isinstance(item, dict):
            continue
        href = str(item.get("href") or "").strip()
        if not href:
            continue
        entries.append(
            {
                "href": href,
                "text": str(item.get("text") or ""),
                "idx": int(item.get("idx") or 0),
            }
        )
    return entries


def _best_newsletter_link_index(
    entries: list[dict],
    page_url: str,
    *,
    position: str = "top",
    href_patterns: list[str] | None = None,
    href_skip: list[str] | None = None,
) -> int | None:
    """Pattern H: pick highest /Newsletters/NNN/, /Weekly-Bulletins/NNN/, or /Bulletins/NNN/ number."""
    ranks: list[tuple[int, int, int]] = []
    for ent in entries:
        resolved = urljoin(page_url, ent["href"])
        if not _href_allowed_for_click(resolved, href_patterns, href_skip):
            continue
        num = extract_newsletter_number(resolved)
        if num is None:
            continue
        tiebreak = ent["idx"] if position == "bottom" else -ent["idx"]
        ranks.append((num, tiebreak, ent["idx"]))
    if not ranks:
        return None
    return max(ranks)[2]


def _best_scored_link_index(
    entries: list[dict],
    page_url: str,
    *,
    position: str = "top",
    href_patterns: list[str] | None = None,
    href_skip: list[str] | None = None,
) -> int | None:
    best_idx: int | None = None
    best_rank: tuple[int, int] = (-1, -1)
    for ent in entries:
        resolved = urljoin(page_url, ent["href"])
        if not _href_allowed_for_click(resolved, href_patterns, href_skip):
            continue
        total, _date_score, _keyword = _score_bulletin_link(resolved, ent["text"])
        tiebreak = ent["idx"] if position == "bottom" else -ent["idx"]
        rank = (total, tiebreak)
        if rank > best_rank:
            best_rank = rank
            best_idx = ent["idx"]
    return best_idx


async def _replay_click_by_strategy(
    page: Page,
    step: dict,
    selectors: list[str],
    step_timeout_ms: int,
    *,
    href_patterns: list[str] | None = None,
    href_skip: list[str] | None = None,
) -> bool:
    """Click the best bulletin link when pick_strategy is set. Returns True on success."""
    strategy = (step.get("pick_strategy") or "").strip().lower()
    if strategy not in {"newest_dated", "first_match", "last_match"}:
        return False

    position = (step.get("bulletin_position") or "top").strip().lower()
    errors: list[str] = []

    for sel in selectors:
        try:
            entries = await _collect_anchor_entries(page, sel)
            if not entries:
                continue

            locator = page.locator(sel)
            safe_entries = [
                ent
                for ent in entries
                if _href_allowed_for_click(
                    urljoin(page.url, ent["href"]), href_patterns, href_skip
                )
            ]
            if not safe_entries:
                errors.append(
                    f"{sel}: only non-bulletin links matched (GDPR/Safeguarding/"
                    "Privacy/DataEntry/New Parishioner etc.) — no genuine bulletin link found"
                )
                continue

            if strategy == "first_match":
                await _click_locator_match(
                    page, locator.nth(safe_entries[0]["idx"]), step_timeout_ms
                )
                return True
            if strategy == "last_match":
                await _click_locator_match(
                    page, locator.nth(safe_entries[-1]["idx"]), step_timeout_ms
                )
                return True

            newsletter_idx = _best_newsletter_link_index(
                entries,
                page.url,
                position=position,
                href_patterns=href_patterns,
                href_skip=href_skip,
            )
            if newsletter_idx is not None:
                await _click_locator_match(page, locator.nth(newsletter_idx), step_timeout_ms)
                return True

            best_idx = _best_scored_link_index(
                entries,
                page.url,
                position=position,
                href_patterns=href_patterns,
                href_skip=href_skip,
            )
            if best_idx is not None:
                await _click_locator_match(page, locator.nth(best_idx), step_timeout_ms)
                return True

            fallback_idx = safe_entries[-1]["idx"] if position == "bottom" else safe_entries[0]["idx"]
            await _click_locator_match(page, locator.nth(fallback_idx), step_timeout_ms)
            return True
        except Exception as exc:
            errors.append(f"{sel}: {exc}")

    if errors:
        raise RecipeReplayError("; ".join(errors[:MAX_SELECTOR_ERRORS]))
    return False


async def _drive_folder_rows(page: Page) -> list[dict]:
    try:
        rows = await page.evaluate(
            """() => Array.from(document.querySelectorAll('[role="row"], [data-id]')).map((row) => {
              const text = ((row.innerText || row.textContent || '') + '').replace(/\\s+/g, ' ').trim().slice(0, 300);
              let id = (row.getAttribute('data-id') || '').trim();
              if (!id) {
                const child = row.querySelector('[data-id]');
                if (child) id = (child.getAttribute('data-id') || '').trim();
              }
              if (!id) {
                const link = row.querySelector('a[href*="/folders/"], a[href*="/file/d/"]');
                const href = link ? (link.getAttribute('href') || link.href || '') : '';
                const match = href.match(/\\/(?:folders|file\\/d)\\/([^/?#]+)/);
                if (match) id = match[1];
              }
              return { text, id };
            })"""
        )
    except Exception:
        return []
    if not isinstance(rows, list):
        return []
    out: list[dict] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        out.append(
            {
                "text": str(row.get("text") or ""),
                "id": str(row.get("id") or "").strip(),
            }
        )
    return out


async def _open_drive_year_folder(page: Page, year: int, timeout_ms: int) -> None:
    """Open the year-named subfolder by Drive data-id (no brittle UI clicks)."""
    year_label = str(year)
    folder_id = None
    # Drive folder listings hydrate after first paint — retry briefly.
    deadline = asyncio.get_event_loop().time() + min(max(timeout_ms / 1000, 5), 45)
    while folder_id is None and asyncio.get_event_loop().time() < deadline:
        for row in await _drive_folder_rows(page):
            text = (row.get("text") or "").strip()
            if not text.startswith(year_label):
                continue
            # Accept "2026 …"; reject longer numeric tokens like "20260".
            if len(text) > len(year_label) and text[len(year_label)].isdigit():
                continue
            folder_id = row.get("id") or None
            if folder_id:
                break
        if folder_id:
            break
        await page.wait_for_timeout(500)
    if not folder_id:
        before = page.url or ""
        try:
            locator = page.locator(f'[role="row"]:has-text("{year_label}")').first
            await locator.wait_for(state="visible", timeout=min(timeout_ms, 8_000))
            await locator.dblclick(timeout=min(timeout_ms, 8_000))
            await page.wait_for_timeout(1500)
            if "/folders/" in (page.url or "") and (page.url or "") != before:
                return
        except Exception:
            pass
        raise RecipeReplayError(
            f"Cloud year folder {year_label} not found on Drive listing — "
            "check the parent folder URL / sharing"
        )
    await page.goto(
        f"https://drive.google.com/drive/folders/{folder_id}",
        timeout=min(timeout_ms, 60_000),
        wait_until="domcontentloaded",
    )
    try:
        await page.wait_for_load_state("networkidle", timeout=min(timeout_ms, 8_000))
    except Exception:
        pass
    await page.wait_for_timeout(1500)
    if f"/folders/{folder_id}" not in (page.url or ""):
        raise RecipeReplayError(
            f"Failed to open Drive year folder {year_label} ({folder_id})"
        )


async def _selected_drive_row_id(page: Page) -> str | None:
    try:
        file_id = await page.evaluate(
            "() => { const row = document.querySelector('[role=\"row\"][aria-selected=\"true\"]'); "
            "return row ? row.getAttribute('data-id') : null; }"
        )
    except Exception:
        return None
    token = str(file_id or "").strip()
    return token or None


async def _open_selected_drive_row(page: Page, timeout_ms: int) -> None:
    """Open the Drive *file* row just clicked.

    A single click on a Drive folder row only selects/highlights it (sets
    ``aria-selected="true"`` on the ``<tr>``) — it does not navigate
    anywhere and no download fires. Pressing Enter/double-clicking to "open"
    the file inside Drive's own viewer is slow and flaky to automate, but
    the row's ``<tr data-id="...">`` attribute already exposes the file's
    Drive ID directly in the DOM — construct the direct-download URL from it
    and navigate straight there. That either fires a native browser
    "download" event (picked up by the following ``download`` step's
    ``downloads.pop(0)``) or gets abandoned as ERR_ABORTED once Chromium
    hands the response to its download manager, which is expected and
    ignored (see Bruckless: previously the click step "succeeded" but the
    following download step had nothing to find, "did not find a matching
    document URL").
    """
    file_id = await _selected_drive_row_id(page)
    if file_id:
        download_url = f"https://drive.google.com/uc?export=download&id={file_id}"
        try:
            await page.goto(download_url, timeout=min(timeout_ms, 30_000))
        except Exception:
            pass
        return
    try:
        await page.keyboard.press("Enter")
        await page.wait_for_load_state("domcontentloaded", timeout=min(timeout_ms, 15_000))
    except Exception:
        pass


async def _click_newest_cloud_pdf_row(page: Page, timeout_ms: int) -> bool:
    """Download the Drive row with the newest YY.MM.DD.pdf filename via data-id."""
    rows = await _drive_folder_rows(page)
    if not rows:
        return False
    if listing_looks_like_year_folders([row.get("text") or "" for row in rows]):
        return False
    label = newest_yy_mm_dd_label([row.get("text") or "" for row in rows])
    if not label:
        return False
    named = parse_yy_mm_dd(label)
    _remember_page_issue_date(page, named)
    file_id = None
    for row in rows:
        if label in (row.get("text") or ""):
            file_id = row.get("id") or None
            if file_id:
                break
    if file_id:
        download_url = url_with_stated_issue_date(
            f"https://drive.google.com/uc?export=download&id={file_id}",
            named,
        )
        try:
            await page.goto(download_url, timeout=min(timeout_ms, 30_000))
        except Exception:
            pass
        return True
    try:
        escaped = label.replace("'", "\\'")
        locator = page.locator(f'[role="row"]:has-text("{escaped}")').first
        await _click_locator_match(page, locator, timeout_ms)
        await _open_selected_drive_row(page, timeout_ms)
        return True
    except Exception:
        return False


async def _replay_click(
    page: Page,
    step: dict,
    step_timeout_ms: int,
    *,
    target_date: date | None = None,
    recipe: dict | None = None,
) -> None:
    is_year_folder = is_year_folder_click_step(step)
    is_cloud_folder = is_cloud_folder_click_step(step)
    pick_strategy = (step.get("pick_strategy") or "").strip().lower()
    prefer_newest_cloud = is_cloud_folder and pick_strategy == "newest_dated"

    if target_date:
        if is_year_folder:
            step = rewrite_year_folder_click_step(step, target_date)
        elif is_cloud_folder and not prefer_newest_cloud:
            step = rewrite_cloud_folder_click_step(step, target_date)
            is_cloud_folder = True
        elif is_cloud_folder:
            is_cloud_folder = True

    # Year folders: resolve data-id from the listing and navigate directly.
    # A lone click only highlights the row; Enter/open is flaky in headless Drive.
    if is_year_folder:
        year = target_date.year if target_date else int(str(step.get("text") or "0") or 0)
        if year < 2000:
            raise RecipeReplayError("Cloud year folder click missing target year")
        await _open_drive_year_folder(page, year, step_timeout_ms)
        return

    selectors: list[str] = []
    selector = (step.get("selector") or "").strip()
    if selector:
        selectors.append(selector)
    selectors.extend(
        s.strip() for s in step.get("fallback_selectors", []) if isinstance(s, str) and s.strip()
    )

    if not selectors:
        raise RecipeReplayError("Recipe click step missing selector")

    # Drive folder listings are role=row grids, not <a href> lists — the
    # generic newest_dated anchor scorer cannot see them.
    if prefer_newest_cloud:
        if await _click_newest_cloud_pdf_row(page, step_timeout_ms):
            return
        if target_date:
            step = rewrite_cloud_folder_click_step(step, target_date)
            selectors = [(step.get("selector") or "").strip()]
            selectors.extend(
                s.strip()
                for s in step.get("fallback_selectors", [])
                if isinstance(s, str) and s.strip()
            )
            selectors = [s for s in selectors if s]

    href_patterns, href_skip = _click_href_filters(step, recipe)

    if step.get("pick_strategy") and not is_cloud_folder and not is_year_folder:
        if await _replay_click_by_strategy(
            page,
            step,
            selectors,
            step_timeout_ms,
            href_patterns=href_patterns,
            href_skip=href_skip,
        ):
            return

    errors: list[str] = []
    for sel in selectors:
        try:
            if href_patterns or href_skip:
                entries = await _collect_anchor_entries(page, sel)
                allowed = [
                    ent
                    for ent in entries
                    if _href_allowed_for_click(
                        urljoin(page.url, ent["href"]), href_patterns, href_skip
                    )
                ]
                if not allowed:
                    errors.append(
                        f"{sel}: no href matched recipe href_patterns / skip list"
                    )
                    continue
                await _click_locator_match(
                    page, page.locator(sel).nth(allowed[0]["idx"]), step_timeout_ms
                )
            else:
                await _click_locator_match(page, page.locator(sel).first, step_timeout_ms)
            if is_cloud_folder:
                await _open_selected_drive_row(page, step_timeout_ms)
            return
        except Exception as exc:
            errors.append(f"{sel}: {exc}")

    detail = "; ".join(errors[:MAX_SELECTOR_ERRORS]) if errors else "no selector details available"
    raise RecipeReplayError(
        f"Recipe outdated — re-train with --train (all selectors failed: {detail})"
    )


async def replay_recipe(
    recipe_path: Path,
    dest: Path,
    browser: Browser,
    *,
    target_url: str | None = None,
    target_date: date | None = None,
) -> tuple[Path, str, str]:
    recipe = load_recipe(recipe_path)
    step_timeout_ms = _recipe_step_timeout_ms(recipe)
    nav_wait_until = _recipe_navigation_wait_until(recipe)
    steps = recipe["steps"]

    start_url = (recipe.get("start_url") or "").strip()
    if not start_url:
        start_url = (target_url or "").strip()
    # Recipes carry ignore_https_errors (expired / wrong-host certs). host_profiles.json
    # is sparse — without this merge Clonmany stayed on ERR_CERT_COMMON_NAME_INVALID.
    host_profile = _apply_recipe_host_overrides(
        _host_profile_for_start_url(start_url), recipe
    )
    site_type = str(recipe.get("site_type") or "").strip().lower()
    dropfiles_example = _dropfiles_example_href_from_recipe(recipe)

    # Permanent ParishPress path (Newtown Killea): /bulletin/raphoe/slug/
    # is the public weekly link. Harvest often gets Cloudflare 403 on that
    # HTML path; the same file is .../parish-bulletins/unassigned/.../bulletin.pdf.
    # Never open listing /bulletin/.
    if site_type == "permanent_redirect_document" or looks_like_permanent_bulletin_url(start_url):
        download_url = start_url
        for step in steps:
            if isinstance(step, dict) and str(step.get("url") or "").strip():
                download_url = str(step.get("url") or "").strip()
                break
        candidates: list[str] = []
        for raw in (download_url, start_url):
            url = (raw or "").strip()
            if url and url not in candidates:
                candidates.append(url)
            mapped = parishpress_weekly_upload_url(url)
            if mapped and mapped not in candidates:
                candidates.append(mapped)
        for extra in recipe.get("fallback_document_urls") or []:
            url = str(extra or "").strip()
            if url and url not in candidates:
                candidates.append(url)
        # Permanent URLs may be served through stale CDN or WordPress
        # upload caches. A successful HTTP/PDF response alone says nothing
        # about the issue week; check the printed heading before returning,
        # otherwise the first cached October PDF masks the newer fallback.
        from .bulletin_freshness import (
            greater_finglas_issue_date, pdf_date_before_harvest_week, read_pdf_page_texts,
        )

        rejected_candidates: list[str] = []
        finglas_proof_failed = False

        def _reject_unproved_finglas_candidate() -> bool:
            nonlocal finglas_proof_failed
            if recipe.get("printed_issue_profile") != "greater_finglas":
                return False
            pages = read_pdf_page_texts(dest, max_pages=1)
            printed = greater_finglas_issue_date(pages[0]) if pages else None
            if printed is not None and (target_date is None or printed == target_date):
                return False
            finglas_proof_failed = True
            dest.unlink(missing_ok=True)
            return True

        def _reject_old_candidate(candidate_url: str) -> bool:
            if target_date is None or not dest.exists():
                return False
            stale_date = pdf_date_before_harvest_week(dest, target_date)
            if stale_date is None:
                return False
            rejected_candidates.append(
                f"{candidate_url} (printed issue {stale_date.isoformat()})"
            )
            dest.unlink(missing_ok=True)
            return True

        for url in candidates:
            found = await _try_http_document_url(url, dest)
            if found:
                if _reject_unproved_finglas_candidate() or _reject_old_candidate(found[0]):
                    continue
                return dest, found[1], found[0]
        if site_type == "permanent_redirect_document":
            fallback = await _try_http_recipe_document_fallbacks(
                recipe, dest, target_date
            )
            if fallback:
                if not _reject_unproved_finglas_candidate() and not _reject_old_candidate(fallback[0]):
                    return dest, fallback[1], fallback[0]
            if finglas_proof_failed:
                raise RecipeReplayError("Greater Finglas PDF did not prove the target Sunday in its own masthead")
            if rejected_candidates:
                raise RecipeReplayError(
                    "All returned permanent-bulletin PDFs proved stale; "
                    + "; ".join(rejected_candidates)
                )
            raise RecipeReplayError(
                f"Permanent bulletin URL {download_url} did not return a PDF/DOCX "
                "(listing page was not opened)"
            )

    # Drive year folders (Bruckless): parent folder, then the folder named
    # for this harvest year, then the newest YY.MM.DD.pdf. Next year is a
    # new folder. Do not open the download link in the browser.
    if target_date is not None and (
        site_type == "cloud_folder"
        or str(recipe.get("playbook_type") or "").strip().lower() == "cloud_folder"
    ):
        found = await _try_drive_year_folder_pdf(start_url, dest, target_date)
        if found:
            return dest, found[1], found[0]

    # MCN.live camera pages expose the weekly newsletter via JSON, not the
    # webcam. HTTP-first so Send & test does not need Playwright for Glenfin.
    if site_type == "mcn_live_parish_page" or (
        "/camera/" in start_url.lower() and "mcn.live" in start_url.lower()
    ):
        raw_mcn_id = recipe.get("mcn_church_id")
        church_id_hint = None
        try:
            if raw_mcn_id is not None:
                church_id_hint = int(raw_mcn_id)
        except (ValueError, TypeError):
            pass
        if church_id_hint is None:
            found = await _try_mcn_live_newsletter(start_url, dest)
        else:
            found = await _try_mcn_live_newsletter(
                start_url, dest, church_id_hint=church_id_hint
            )
        if found:
            return dest, found[1], found[0]

    # A parish may publish both an HTML accordion newsletter and an MCN
    # PDF. For Glencolmcille the MCN church ID is 661, and the HTML page
    # contains *several* previous issues. Take the PDF only with current
    # issue-date evidence; otherwise let the fail-closed HTML step try.
    # Never pin a CloudFront UUID or promote an undated old PDF.
    alternative_mcn = str(recipe.get("alternative_mcn_camera_url") or "").strip()
    if site_type == "html_current_accordion" and alternative_mcn and target_date is not None:
        if (
            urlparse(alternative_mcn).hostname in {"mcn.live", "www.mcn.live"}
            and urlparse(alternative_mcn).path.lower().startswith("/camera/")
        ):
            raw_alt_id = recipe.get("mcn_church_id")
            alt_id = int(raw_alt_id) if str(raw_alt_id or "").isdigit() else None
            if alt_id is None:
                mcn_hit = await _try_mcn_live_newsletter(alternative_mcn, dest)
            else:
                mcn_hit = await _try_mcn_live_newsletter(
                    alternative_mcn, dest, church_id_hint=alt_id
                )
            if mcn_hit:
                candidate_url, candidate_kind = mcn_hit
                from .bulletin_freshness import pdf_body_heading_verdict

                card = check_bulletin_freshness(candidate_url, target_date)
                body = pdf_body_heading_verdict(dest, target_date)
                # A previous-Sunday MCN issue can still be current if this exact
                # PDF prints the target Sunday's schedule. Use its printed issue
                # date when available, otherwise the date embedded in the MCN URL;
                # never accept an undated card or a schedule with no matching day.
                schedule_issue_date = (
                    body.extracted_date
                    if body is not None and body.extracted_date is not None
                    else card.extracted_date
                )
                weekly_schedule_covers_target = (
                    schedule_issue_date is not None
                    and _issue_schedule_covers_target_sunday(
                        dest, target_date, schedule_issue_date
                    )
                )
                dated_current = (
                    card.status == "fresh"
                    and not (body and body.status == "stale")
                ) or (
                    card.status == "unknown"
                    and body is not None
                    and body.status == "fresh"
                )
                # 08/12/2026: last Sunday's MCN issue whose schedule runs into
                # this week must NOT beat the website's own panel for this
                # Sunday (MCN lags by days). The HTML step below accepts the
                # previous-Sunday panel itself if this week's is absent.
                if dated_current:
                    return dest, candidate_kind, candidate_url
                # An older MCN newsletter does not prevent the independent
                # current-week HTML issue from being tried.
                dest.unlink(missing_ok=True)

    # churchmedia.tv livestream pages expose "View Our Latest Newsletter"
    # only after Angular hydrates. GET /api/getChannelAbout?slug=… returns
    # the current PDF; the path token and ?cb= change every upload.
    if site_type == "churchmedia_newsletter" or (
        "churchmedia.tv" in start_url.lower()
        and "/newsletter/" not in start_url.lower()
    ):
        found = await _try_churchmedia_newsletter(start_url, dest, recipe)
        if found:
            return dest, found[1], found[0]

    # mDocs tables (Portstewart): listing HTML is server-rendered with
    # ?mdocs-file=NNNN download links. HTTP-scrape the newest dated row so
    # we never pin "23rd August 2026" or click the title dropdown (href="#").
    playbook = str(recipe.get("playbook_type") or "").strip().lower()
    if target_date is not None and ("mdocs" in site_type or "mdocs" in playbook):
        found = await _try_http_scrape_mdocs(start_url, dest, target_date)
        if found:
            return dest, found[1], found[0]

    # WAF-flaky WordPress sites (stgerardsparish.org, stpatricksbelfast.org —
    # same SiteGround sg-captcha challenge as the joomla_dropfiles sites
    # below): skip Playwright/the browser entirely and go straight to the
    # plain-HTTP-retry scrape, since a full browser was observed to fail far
    # more often against this specific WAF than a bare urllib request (see
    # _DROPFILES_HTTP_* comment) — no point paying for a browser context here.
    if site_type == "waf_retry_wordpress" and target_date is not None:
        post_slug_patterns = [
            str(p).strip().lower()
            for p in (recipe.get("post_slug_patterns") or [])
            if str(p).strip()
        ] or ["bulletin"]
        example_post_url = str(recipe.get("example_post_url") or "").strip()
        if not example_post_url:
            for step in steps:
                if not isinstance(step, dict):
                    continue
                step_url = str(step.get("url") or "").strip()
                if step_url and not _looks_like_direct_document_url(step_url):
                    example_post_url = step_url
                    break
        found = await _try_waf_retry_wordpress_bulletin(
            start_url,
            dest,
            post_slug_patterns=post_slug_patterns,
            target_date=target_date,
            example_post_url=example_post_url or None,
            weeks_back=_recipe_week_span(recipe)[0],
        )
        if found:
            return dest, found[1], found[0]
        fallback = await _try_http_recipe_document_fallbacks(recipe, dest, target_date)
        if fallback:
            return dest, fallback[1], fallback[0]
        raise RecipeReplayError(
            f"WAF-flaky site {start_url} — could not fetch listing/post via "
            "plain-HTTP retries within budget (not a permanent block; retry later)"
        )

    # naomhfionan.com (Falcarragh): the listing page is a genuine Cloudflare
    # Managed Challenge (confirmed blocked in both headless AND headful
    # Playwright), but the bulletin PDF itself lives on an unchallenged
    # wp-content/uploads asset path with a predictable filename — skip the
    # browser and the challenged page entirely. See _try_naomhfionan_predicted_pdf.
    if site_type == "naomhfionan_numbered_pdf" and target_date is not None:
        found = await _try_naomhfionan_predicted_pdf(dest, target_date)
        if found:
            return dest, found[1], found[0]
        fallback = await _try_http_recipe_document_fallbacks(recipe, dest, target_date)
        if fallback:
            return dest, fallback[1], fallback[0]
        brain = await _try_newsletter_brain(start_url, dest, target_date, browser)
        if brain:
            return dest, brain[1], brain[0]
        raise RecipeReplayError(
            f"naomhfionan.com predicted PDF URL(s) for {target_date} did not "
            "resolve to a real PDF (not the listing-page block; retry later "
            "or re-check the number/letter prediction)"
        )

    # Listing page is reachable via plain HTTP but the current PDF lives
    # inside a closed accordion (Playwright visible-wait times out). Scrape
    # the raw HTML for matching PDF hrefs and download the newest dated one.
    if site_type == "archive_pdf_with_printed_date" and target_date is not None:
        patterns = [str(p).strip() for p in (recipe.get("href_patterns") or []) if str(p).strip()]
        archive_hosts = recipe.get("archive_pdf_hosts")
        allowed = frozenset(
            h.strip().lower() for h in archive_hosts
            if isinstance(h, str) and re.fullmatch(r"[a-z0-9.-]+", h.strip().lower())
        ) if isinstance(archive_hosts, list) else frozenset()
        found = await _try_archive_pdf_with_printed_date(
            start_url, dest, target_date=target_date, href_patterns=patterns, allowed_pdf_hosts=allowed
        )
        if found:
            return dest, found[1], found[0]
        if recipe.get("parish_scoped_only") is True:
            raise UnverifiedParishMediaError("No current bulletin from the verified parish archive")
        raise RecipeReplayError(
            f"Archive at {start_url} has no verified PDF headed {target_date}"
        )

    if site_type == "http_wrapper_title_pdf" and target_date is not None:
        found = await _try_http_wrapper_title_pdf(
            start_url,
            dest,
            title_patterns=[str(p) for p in (recipe.get("wrapper_title_patterns") or [])],
            href_patterns=[str(p) for p in (recipe.get("href_patterns") or [])],
            title_skip_patterns=[str(p) for p in (recipe.get("wrapper_title_skip_patterns") or [])],
        )
        if found:
            return dest, found[1], found[0]
        raise RecipeReplayError(
            f"No link wrapped in an element titled {recipe.get('wrapper_title_patterns')} on {start_url}"
        )

    if site_type in {"verified_listing_image", "verified_listing_pdf"}:
        profile = {"verified_listing_image": "edenderry",
                   "verified_listing_pdf": "kilmoreandkillyleagh"}[site_type]
        if (recipe.get("parish_key") == profile
                and start_url == _VERIFIED_LISTING_PROFILES[profile] and target_date is not None):
            if answer := await _try_verified_listing_document(profile, dest, target_date):
                return answer
        raise UnverifiedParishMediaError("No current bulletin from the verified parish publisher")

    if site_type == "publisher_scoped_bulletin":
        from .publisher_scoped_bulletin import PROFILES, candidate_url, fetch_document, proved_bulletin

        profile = recipe.get("parish_key")
        if isinstance(profile, str) and profile in PROFILES and start_url == PROFILES[profile] and target_date is not None:
            listing = await asyncio.to_thread(fetch_document, profile, start_url, listing=True)
            links = _extract_matching_href_texts(
                listing.decode("utf-8", "replace"), start_url, [".pdf"]
            ) if listing else []
            if url := candidate_url(profile, links, target_date):
                body = await asyncio.to_thread(fetch_document, profile, url, listing=False)
                if body and await asyncio.to_thread(proved_bulletin, profile, body, target_date):
                    dest.write_bytes(body)
                    # Proven from its own text just now; its last printed date is 3 January.
                    return dest, "pdf", url_with_stated_issue_date(url, target_date) if profile == "youghal" else url
        raise UnverifiedParishMediaError("No current bulletin from the verified parish publisher")

    if site_type == "publisher_parish_document":
        parish_key = recipe.get("publisher_parish_key")
        if isinstance(parish_key, str) and target_date is not None:
            found = await _try_publisher_parish_document(
                start_url, dest, parish_key=parish_key, target_date=target_date,
            )
            if found:
                return dest, found[1], found[0]
        raise UnverifiedParishMediaError("No current document for the exact church on the shared parish site")

    if site_type == "http_scrape_newest_pdf" and target_date is not None:
        href_patterns = [
            str(p).strip().lower()
            for p in (recipe.get("href_patterns") or [])
            if str(p).strip()
        ] or ["parish-newsletter", ".pdf"]
        post_slug_patterns = [
            str(p).strip().lower()
            for p in (recipe.get("post_slug_patterns") or [])
            if str(p).strip()
        ]
        found = await _try_http_scrape_newest_pdf(
            start_url,
            dest,
            href_patterns=href_patterns,
            target_date=target_date,
            post_slug_patterns=post_slug_patterns or None,
        )
        if found:
            return dest, found[1], found[0]
        if recipe.get("parish_scoped_only") is True:
            raise UnverifiedParishMediaError("No current bulletin from the verified parish listing")
        fallback = await _try_http_recipe_document_fallbacks(recipe, dest, target_date)
        if fallback:
            return dest, fallback[1], fallback[0]
        brain = await _try_newsletter_brain(start_url, dest, target_date, browser)
        if brain:
            return dest, brain[1], brain[0]
        raise RecipeReplayError(
            f"HTTP-scrape listing {start_url} — no dated bulletin PDF matching "
            f"{href_patterns} (not a selector problem; parish may not have posted)"
        )

    # WordPress HTML newsletter pages (Mohill): listing order is not newest-first
    # and Playwright click selectors time out on the archive. Fetch listing HTML
    # over plain HTTP, score newsletter-* slugs by date, then print_to_pdf.
    if site_type == "http_scrape_newest_html" and target_date is not None:
        post_slug_patterns = [
            str(p).strip().lower()
            for p in (recipe.get("post_slug_patterns") or [])
            if str(p).strip()
        ] or ["newsletter-"]
        listing_html = ""
        listing_fetched_from = start_url
        title_prefixes = _normalized_href_patterns(recipe.get("post_title_prefixes"))
        numbered_prefix = recipe.get("week_numbered_post_prefix")
        # Verified archive modes do not retry an HTTPS listing on plain HTTP.
        listing_urls = [start_url] if title_prefixes or numbered_prefix else _mdocs_listing_url_candidates(start_url)
        for candidate in listing_urls:
            listing_result = await asyncio.to_thread(
                _fetch_bytes_with_retries,
                candidate,
                max_attempts=_DROPFILES_HTTP_ATTEMPTS,
                per_attempt_timeout_s=_DROPFILES_HTTP_PER_ATTEMPT_TIMEOUT_S,
                total_budget_s=_DROPFILES_HTTP_LISTING_BUDGET_S,
            )
            if not listing_result:
                continue
            listing_body, listing_headers = listing_result
            content_type = (listing_headers.get("content-type") or "").lower()
            # Mohill 02/11/2026: /newsletter/ HTML archive lags; wp-json/pages
            # already has newsletter-1st-november-2026. Accept JSON listings.
            if (
                "text/html" not in content_type
                and "json" not in content_type
                and "javascript" not in content_type
            ):
                continue
            listing_html = listing_body.decode("utf-8", errors="ignore")
            listing_fetched_from = candidate
            break
        post_url = None
        if listing_html and numbered_prefix:
            post_url = _same_week_numbered_post(listing_html, listing_fetched_from, numbered_prefix, target_date)
        elif listing_html and title_prefixes:
            post_url = _same_week_post_from_title(
                listing_html, listing_fetched_from, post_slug_patterns, title_prefixes, target_date
            )
        elif listing_html:
            post_url = _newest_dated_post_url_from_listing(
                listing_html, listing_fetched_from, post_slug_patterns, target_date,
            )
        max_pages = recipe.get("max_bulletin_pages")
        try:
            max_pages_i = int(max_pages) if max_pages is not None else None
        except (TypeError, ValueError):
            max_pages_i = None
        if post_url:
            if _recipe_http_first_html(recipe):
                printed = await _try_http_first_html_print(post_url, dest, browser, target_date, recipe)
            else:
                printed = await _print_brain_html(
                    post_url, dest, browser, target_date, max_pages=max_pages_i,
                )
            if printed:
                return dest, printed[1], printed[0]
        if title_prefixes or numbered_prefix or recipe.get("parish_scoped_only") is True:
            raise UnverifiedParishMediaError("No current newsletter article from the verified parish archive")
        brain = await _try_newsletter_brain(start_url, dest, target_date, browser)
        if brain:
            return dest, brain[1], brain[0]
        raise RecipeReplayError(
            f"HTTP-scrape HTML listing {start_url} — no dated newsletter page "
            f"matching {post_slug_patterns}"
        )

    # Listing/index is Cloudflare-challenged; dated wp-content/uploads files
    # are not. Predict this Sunday and a few previous Sundays and fetch
    # directly. Never navigate to the challenged HTML page.
    # Referee Brain 1b: when start_url is a *listing* (not the PDF itself),
    # challenge the pin against whatever the listing currently shows.
    if (
        site_type in {"predicted_dated_pdf", "dated_pdf_path"}
        and target_date is not None
    ):
        example_url = _recipe_example_document_url(recipe) or start_url
        weeks_back, weeks_ahead = _recipe_week_span(recipe)
        found = await _try_predicted_dated_pdf(
            example_url,
            dest,
            target_date,
            weeks_back=weeks_back,
            weeks_ahead=weeks_ahead,
            parish_name=str(recipe.get("display_name") or ""),
            rewrite_yyyymmdd_prefix=bool(recipe.get("date_prefix_yyyymmdd")),
        )
        if found:
            pin_url, pin_kind = found
            href_patterns = [
                str(p).strip().lower()
                for p in (recipe.get("href_patterns") or [])
                if str(p).strip()
            ]
            listing_for_challenge = start_url
            if (
                listing_for_challenge
                and not _looks_like_direct_document_url(listing_for_challenge)
            ):
                pin_url, pin_kind = await _challenge_pin_against_listing(
                    pin_url,
                    pin_kind,
                    dest,
                    listing_url=listing_for_challenge,
                    target_date=target_date,
                    href_patterns=href_patterns or None,
                )
            return dest, pin_kind, pin_url
        fallback = await _try_http_recipe_document_fallbacks(recipe, dest, target_date)
        if fallback:
            return dest, fallback[1], fallback[0]
        raise RecipeReplayError(
            f"Predicted dated PDF URL(s) from {example_url} for {target_date} "
            "did not resolve to a real file (listing page was not opened)"
        )

    if site_type == "wp_json_newest_media" and target_date is not None:
        if _kerry_shared_parish_page(start_url):
            slug = urlparse(start_url).path.rstrip("/").rsplit("/", 1)[-1].lower()
            parent = _KERRY_PARISH_MEDIA_PARENTS.get(slug)
            if parent:
                scoped = await _try_wp_json_newest_media(
                    start_url, dest,
                    href_patterns=_normalized_href_patterns(recipe.get("href_patterns")),
                    target_date=target_date,
                    href_skip_patterns=_normalized_href_patterns(recipe.get("href_skip_patterns")),
                    weeks_ahead=0,
                    media_parent=parent,
                )
                if scoped:
                    return dest, scoped[1], scoped[0]
            # Do not try a host-wide scan, predicted generic filename or
            # newsletter-brain fallback when the parish attachment is absent.
            raise UnverifiedParishMediaError("No parish-scoped newsletter in the Kerry diocese media library")
        sunday_pdf = await _try_sunday_upload_pdf(
            start_url, dest, target_date, browser
        )
        if sunday_pdf:
            return dest, sunday_pdf[1], sunday_pdf[0]
        href_patterns = [
            str(p).strip().lower()
            for p in (recipe.get("href_patterns") or [])
            if str(p).strip()
        ] or ["sunday", "bulletin", "newsletter"]
        href_skip_patterns = [
            str(p).strip().lower()
            for p in (recipe.get("href_skip_patterns") or [])
            if str(p).strip()
        ]
        if _patterns_want_scan(href_patterns):
            scan = await _try_wp_json_scan_on_or_before_sunday(
                start_url,
                dest,
                href_patterns=href_patterns,
                target_date=target_date,
                href_skip_patterns=href_skip_patterns or None,
            )
            if scan:
                return dest, scan[1], scan[0]
            raise RecipeReplayError(
                "No scanner photo on or before "
                f"{target_date.isoformat()} in the media library"
            )
        _, media_weeks_ahead = _recipe_week_span(recipe, ahead_default=1)
        found = await _try_wp_json_newest_media(
            start_url,
            dest,
            href_patterns=href_patterns,
            target_date=target_date,
            href_skip_patterns=href_skip_patterns or None,
            weeks_ahead=media_weeks_ahead,
        )
        if found:
            return dest, found[1], found[0]
        example_url = _recipe_example_document_url(recipe)
        if example_url:
            weeks_back, weeks_ahead = _recipe_week_span(recipe)
            predicted = await _try_predicted_dated_pdf(
                example_url,
                dest,
                target_date,
                weeks_back=weeks_back,
                weeks_ahead=weeks_ahead,
                parish_name=str(recipe.get("display_name") or ""),
                rewrite_yyyymmdd_prefix=bool(recipe.get("date_prefix_yyyymmdd")),
            )
            if predicted:
                return dest, predicted[1], predicted[0]
        fallback = await _try_http_recipe_document_fallbacks(recipe, dest, target_date)
        if fallback:
            return dest, fallback[1], fallback[0]
        brain = await _try_newsletter_brain(start_url, dest, target_date, browser)
        if brain:
            return dest, brain[1], brain[0]
        raise RecipeReplayError(
            f"wp-json media at {start_url} — no dated bulletin PDF matching "
            f"{href_patterns} (listing page was not opened)"
        )

    if site_type == "wp_json_newest_post_images" and target_date is not None:
        slug_patterns = [
            str(p).strip().lower()
            for p in (recipe.get("post_slug_patterns") or [])
            if str(p).strip()
        ] or ["bulletin-for-sunday"]
        image_count = int(recipe.get("image_count") or 2)
        for step in steps:
            if isinstance(step, dict) and step.get("action") == "image_stack":
                try:
                    image_count = int(step.get("count") or image_count)
                except (TypeError, ValueError):
                    pass
                break
        image_href_patterns = [
            str(p).strip().lower()
            for p in (recipe.get("href_patterns") or [])
            if str(p).strip()
        ]
        found = await _try_wp_json_newest_post_images(
            start_url,
            dest,
            slug_patterns=slug_patterns,
            target_date=target_date,
            example_post_url=str(recipe.get("example_post_url") or "").strip() or None,
            weeks_back=_recipe_week_span(recipe, back_default=3)[0],
            image_count=image_count,
            href_patterns=image_href_patterns or None,
            featured_image_fallback=bool(recipe.get("featured_image_fallback")),
            require_target_post_week=bool(recipe.get("require_target_post_week")),
        )
        if found:
            return dest, found[1], found[0]
        fallback = await _try_http_recipe_document_fallbacks(recipe, dest, target_date)
        if fallback:
            return dest, fallback[1], fallback[0]
        brain = await _try_newsletter_brain(start_url, dest, target_date, browser)
        if brain:
            return dest, brain[1], brain[0]
        raise RecipeReplayError(
            f"wp-json/RSS/predicted post images at {start_url} — no Sunday "
            "bulletin post with enough page images (browser was not opened)"
        )

    if site_type == "http_scrape_newest_images" and target_date is not None:
        href_patterns = [
            str(p).strip().lower()
            for p in (recipe.get("href_patterns") or [])
            if str(p).strip()
        ]
        image_count = int(recipe.get("image_count") or 1)
        for step in steps:
            if isinstance(step, dict) and step.get("action") == "image_stack":
                try:
                    image_count = int(step.get("count") or image_count)
                except (TypeError, ValueError):
                    pass
                break
        found = await _try_http_scrape_newest_images(
            start_url,
            dest,
            href_patterns=href_patterns,
            target_date=target_date,
            count=image_count,
        )
        if found:
            return dest, found[1], found[0]
        example_url = str(recipe.get("example_url") or "").strip()
        if example_url:
            shifted = await _try_sunday_month_images(
                example_url, dest, target_date, count=image_count
            )
            if shifted:
                return dest, shifted[1], shifted[0]
        fallback = await _try_http_recipe_document_fallbacks(recipe, dest, target_date)
        if fallback:
            return dest, fallback[1], fallback[0]
        brain = await _try_newsletter_brain(start_url, dest, target_date, browser)
        if brain:
            return dest, brain[1], brain[0]
        raise RecipeReplayError(
            f"HTTP-scrape images {start_url} — no bulletin page images matching "
            f"{href_patterns or ['wp-content/uploads']} (browser was not opened)"
        )

    # Recorded PDF/DOCX (Tawnawilly Sunday-Sept-06-26.pdf): fetch over HTTP
    # before opening /bulletin/. That listing is fine in Chrome; harvest gets
    # Cloudflare 403 and used to report "site blocking" even though the file
    # itself is open. Skip last-month pins (Annagry 260726.pdf).
    # Two page scans with the same date (Claregalway 08/11/2026) stack.
    fresh_files = _recipe_fresh_recorded_file_urls(recipe, target_date)
    stacked_images = _same_dated_image_group(fresh_files)
    if stacked_images:
        page_bytes: list[bytes] = []
        for image_url in stacked_images:
            image_hit = await asyncio.to_thread(
                _fetch_bytes_with_retries,
                image_url,
                max_attempts=3,
                per_attempt_timeout_s=20,
                total_budget_s=40,
                want_file=True,
            )
            if not image_hit or not looks_like_image_bytes(image_hit[0]):
                page_bytes = []
                break
            page_bytes.append(image_hit[0])
        if len(page_bytes) == len(stacked_images):
            await _images_bytes_to_pdf(dest, page_bytes)
            return dest, "image_to_pdf", stacked_images[0]
    for url in fresh_files:
        found = await _try_http_document_url(url, dest)
        if found:
            return dest, found[1], found[0]

    # Pinned PDF/image (Churchtown / Termon): HTTP already tried the file.
    # Playwright goto of the same URL hangs GitHub on WAF 403 then chrome-error.
    playbook = str(recipe.get("playbook_type") or "").strip().lower()
    if playbook == "direct_download" and _looks_like_direct_document_url(start_url):
        # Last-week filename (Foxrock Newsletter-November-1st-2026.pdf vs
        # harvest Sunday 08/11) is stale, so it is not in fresh_files.
        # Still GET it so parish_status can be stale, not failed.
        if start_url not in fresh_files:
            found = await _try_http_document_url(start_url, dest)
            if found:
                return dest, found[1], found[0]
        raise RecipeReplayError(
            f"HTTP download failed for {start_url} (browser was not opened)"
        )

    # Magherafelt 13/11/2026: Chromium goto hits ERR_HTTP2_PROTOCOL_ERROR on
    # the pinned HTML post. GET that same URL over HTTP/1.1 (Mozilla/5.0 then
    # curl/8.5.0) and print_to_pdf from the fetched HTML. Fail-fast — do not
    # Playwright goto the live URL.
    if _recipe_http_first_html(recipe) and start_url:
        found = await _try_http_first_html_print(
            start_url, dest, browser, target_date, recipe
        )
        if found:
            return dest, found[1], found[0]
        raise RecipeReplayError(
            f"HTTP HTML failed for {start_url} (browser was not opened)"
        )

    context_opts: dict = {"accept_downloads": True}
    if host_profile.get("ignore_https_errors"):
        context_opts["ignore_https_errors"] = True
    context = await browser.new_context(**context_opts)
    page = await context.new_page()
    downloads: list = []
    page.on("download", lambda d: downloads.append(d))

    first_action = (steps[0].get("action") if steps else "") or ""

    # Google Drive static bulletins: download via HTTP only — never page.goto usercontent URL.
    if _recipe_is_gdrive_static(recipe):
        drive_url = _gdrive_download_url_from_recipe(recipe)
        if drive_url:
            try:
                source_url, file_type = await _download_document_url(
                    page, drive_url, dest, timeout_ms=step_timeout_ms
                )
                return dest, file_type, source_url
            except RecipeReplayError as exc:
                raise RecipeReplayError(str(exc)) from exc

    if start_url and first_action != "goto":
        if _looks_like_direct_document_url(start_url):
            captured = await _goto_or_download(
                page, dest, start_url, downloads, step_timeout_ms,
                wait_until=nav_wait_until,
            )
            if captured:
                return captured
        elif not _recipe_is_gdrive_static(recipe):
            try:
                await _navigate_page(page, start_url, step_timeout_ms, wait_until=nav_wait_until)
            except RecipeReplayError as exc:
                # Dropfiles sites may block the listing page but still serve predicted downloads.
                if (
                    site_type == "joomla_dropfiles"
                    and "blocking automated access" in str(exc).lower()
                ):
                    predicted = await _try_dropfiles_predicted_downloads(
                        page,
                        dest,
                        dropfiles_example,
                        step_timeout_ms,
                        target_date=target_date,
                    )
                    if predicted:
                        return dest, predicted[1], predicted[0]
                raise
            if _looks_like_http_url(start_url):
                last_http_url = start_url

    try:
        last_http_url = start_url if _looks_like_http_url(start_url) else ""
        for step_index, step in enumerate(steps):
            action = step.get("action")
            if action == "goto":
                url = (step.get("url") or "").strip()
                if step.get("use_target_url") and target_url:
                    url = target_url.strip()
                playbook = str(
                    recipe.get("playbook_type") or recipe.get("site_type") or ""
                ).strip().lower()
                if playbook == "wix_dated_slug" and target_date is not None:
                    resolved = await _try_resolve_wix_dated_slug(
                        [url, str(step.get("url") or ""), start_url],
                        target_date,
                        weeks_back=_recipe_week_span(recipe, back_default=3)[0],
                    )
                    if resolved:
                        url = resolved
                if not url:
                    raise RecipeReplayError("Recipe goto step missing URL")
                captured = await _goto_or_download(
                    page, dest, url, downloads, step_timeout_ms,
                    wait_until=nav_wait_until,
                )
                if captured:
                    return captured
                if _looks_like_http_url(url):
                    last_http_url = url
                if not _next_step_skips_pdf_probe(steps, step_index, recipe):
                    await _wait_for_bulletin_content(page, recipe, step_timeout_ms)
                continue

            if action == "click":
                upcoming_download = _peek_next_download_step(steps, step_index)
                if upcoming_download and upcoming_download.get("use_captured_url"):
                    step_url = (upcoming_download.get("url") or "").strip()
                    if step_url:
                        for candidate in _resolve_download_candidates(
                            step_url,
                            target_date=target_date,
                            use_captured_url=True,
                        ):
                            tried = await _try_download_page_url(
                                page, dest, candidate, timeout_ms=step_timeout_ms
                            )
                            if tried:
                                return dest, tried[1], tried[0]
                try:
                    await _replay_click(
                        page,
                        step,
                        step_timeout_ms,
                        target_date=target_date,
                        recipe=recipe,
                    )
                except RecipeReplayError:
                    # joomla_dropfiles sites (threepatrons.org,
                    # stmarysportglenone.org) sit behind a PROBABILISTIC WAF
                    # that sometimes lets the initial goto through with a 200
                    # but serves a challenge page with none of the real
                    # .mod_downloadlink anchors — _replay_click then fails to
                    # find the selector at all and raises before we ever
                    # reach the plain-HTTP-retry fallback below. Swallow that
                    # one specific failure mode here (not for other site
                    # types) and fall through to the same
                    # _try_joomla_dropfiles_click_download fallback chain
                    # used when the click "succeeds" but produces no
                    # download — it already ends in
                    # _try_dropfiles_predicted_downloads, which is far more
                    # reliable against this WAF than repeating the browser
                    # click would be.
                    if site_type != "joomla_dropfiles":
                        raise
                if not downloads:
                    try:
                        await page.wait_for_event(
                            "download", timeout=min(DELAYED_DOWNLOAD_WAIT_MS, step_timeout_ms)
                        )
                    except Exception:
                        pass
                if downloads:
                    download = downloads.pop(0)
                    source_url = _download_source_url(download, page)
                    _skip = _normalized_href_patterns(recipe.get("href_skip_patterns"))
                    if _is_non_bulletin_url(source_url) or _href_is_skipped(
                        source_url, _skip
                    ):
                        downloads.clear()
                    else:
                        file_type = await _save_download_to_pdf(download, dest)
                        return dest, file_type, source_url
                picked = await _try_joomla_dropfiles_click_download(
                    page,
                    dest,
                    step_timeout_ms,
                    target_date=target_date,
                    example_href=dropfiles_example or (step.get("href") or "").strip(),
                )
                if picked:
                    return dest, picked[1], picked[0]
                if _is_document_url(page.url):
                    source_url, file_type = await _download_document_url(
                        page, page.url, dest, timeout_ms=step_timeout_ms
                    )
                    return dest, file_type, source_url
                click_href = (step.get("href") or "").strip()
                if click_href:
                    resolved_href = urljoin(page.url, click_href)
                    href_candidates = _resolve_download_candidates(
                        resolved_href,
                        target_date=target_date,
                        use_captured_url=bool(step.get("use_captured_url")),
                    )
                    for candidate in href_candidates:
                        tried = await _try_download_page_url(
                            page, dest, candidate, timeout_ms=step_timeout_ms
                        )
                        if tried:
                            return dest, tried[1], tried[0]
                # Skip the blind "maybe page.url is secretly a document" probe
                # when more steps still follow this click. It duplicates the
                # _is_document_url(page.url) check just above (already False
                # here) with a real network round-trip, and _try_browser_nav_
                # download's fallback chain inside it can take ~200s on a
                # plain HTML listing page — for a click that only navigated
                # to an intermediate listing/category page (a later click or
                # a "download" step still to come), that time is wasted
                # since the next step handles the actual capture (found
                # 2026-08-09, parishoflisburn: click #1 navigated NEWS ->
                # /category/news/, this probe alone burned most of a 3-attempt
                # harvest budget before the real "Download" click on the next
                # step — which succeeds in under a second — ever ran).
                is_last_step = step_index == len(steps) - 1
                if is_last_step:
                    tried = await _try_download_page_url(page, dest, timeout_ms=step_timeout_ms)
                    if tried:
                        return dest, tried[1], tried[0]
                continue

            if action == "download":
                if downloads:
                    download = downloads.pop(0)
                    file_type = await _save_download_to_pdf(download, dest)
                    source_url = _download_source_url(download, page)
                    return dest, file_type, source_url

                pattern = (step.get("url_pattern") or "*.pdf").strip() or "*.pdf"
                step_url = (step.get("url") or "").strip()
                use_captured = bool(step.get("use_captured_url"))
                site_type = str(recipe.get("site_type") or "").lower()
                playbook = str(recipe.get("playbook_type") or "").lower()
                pdfemb_site = "pdfemb" in site_type or "wp_pdfemb" in site_type or playbook == "pdfemb"
                last_err = ""

                # PDF Embedder parishes: read live hrefs from the page — never rewrite a stale captured URL.
                if pdfemb_site and not _pattern_prefers_docx(pattern):
                    pdfemb_url = await _find_pdfemb_url(page, target_date=target_date)
                    if pdfemb_url:
                        try:
                            source_url, file_type = await _download_document_url(
                                page, pdfemb_url, dest, timeout_ms=step_timeout_ms
                            )
                            return dest, file_type, source_url
                        except RecipeReplayError as exc:
                            last_err = str(exc)

                if step.get("use_page_url"):
                    step_url = (page.url or "").strip()
                    if not _looks_like_http_url(step_url):
                        step_url = (last_http_url or start_url or "").strip()
                    use_captured = True
                download_candidates: list[str] = []
                if step_url and not pdfemb_site:
                    download_candidates = _resolve_download_candidates(
                        step_url,
                        target_date=target_date,
                        use_captured_url=use_captured,
                        use_target_url=bool(step.get("use_target_url")),
                    )
                for candidate in download_candidates:
                    tried = await _try_download_page_url(
                        page, dest, candidate, timeout_ms=step_timeout_ms
                    )
                    if tried:
                        return dest, tried[1], tried[0]

                if recipe_uses_cloud_folder(steps) and is_cloud_folder_url(page.url or ""):
                    raise RecipeReplayError(
                        "Still on a Drive folder listing — open the year folder "
                        "and the dated PDF before download"
                    )

                if _is_document_url(page.url):
                    source_url, file_type = await _download_document_url(
                        page, page.url, dest, timeout_ms=step_timeout_ms
                    )
                    return dest, file_type, source_url

                tried = await _try_download_page_url(page, dest, timeout_ms=step_timeout_ms)
                if tried:
                    return dest, tried[1], tried[0]

                pdfemb_url = await _find_pdfemb_url(page, target_date=target_date)
                if pdfemb_url and not _pattern_prefers_docx(pattern):
                    source_url, file_type = await _download_document_url(page, pdfemb_url, dest)
                    return dest, file_type, source_url

                # PDF iframe shortcut — skip when recipe asks for Word newsletters
                if not _pattern_prefers_docx(pattern):
                    iframe_pdf_url = await _find_iframe_pdf_url(page)
                    if iframe_pdf_url:
                        source_url, file_type = await _download_document_url(page, iframe_pdf_url, dest)
                        return dest, file_type, source_url

                mdocs_urls = await _find_mdocs_pdf_urls(page)
                for mdocs_url in mdocs_urls:
                    try:
                        source_url, file_type = await _download_document_url(
                            page, mdocs_url, dest, timeout_ms=step_timeout_ms
                        )
                        return dest, file_type, source_url
                    except RecipeReplayError as exc:
                        last_err = str(exc)
                        continue

                last_err = ""
                candidates = await _collect_document_candidates(page, pattern)
                per_candidate_ms = min(max(step_timeout_ms // max(len(candidates), 1), 8_000), 30_000)
                for resolved in candidates[:8]:
                    try:
                        source_url, file_type = await _download_document_url(
                            page, resolved, dest, timeout_ms=per_candidate_ms
                        )
                        return dest, file_type, source_url
                    except RecipeReplayError as exc:
                        last_err = str(exc)
                        continue

                if last_err:
                    raise RecipeReplayError(last_err)
                raise RecipeReplayError("Recipe download step did not find a matching document URL")

            if action == "image":
                raw_url = (step.get("url") or "").strip()
                if not raw_url:
                    raise RecipeReplayError("Recipe image step missing URL")
                source_url, file_type = await _download_image_url_as_pdf(page, raw_url, dest)
                return dest, file_type, source_url

            if action == "image_stack":
                try:
                    count = int(step.get("count") or 2)
                except (TypeError, ValueError) as exc:
                    raise RecipeReplayError("Recipe image_stack step has invalid count") from exc
                if count < 1:
                    raise RecipeReplayError("Recipe image_stack step count must be at least 1")

                try:
                    await page.wait_for_load_state("networkidle", timeout=min(step_timeout_ms, 30_000))
                except PlaywrightTimeoutError:
                    pass
                if step.get("scroll_bottom"):
                    try:
                        # Step down the page: Canva only loads images that come into view.
                        await page.evaluate(
                            """async () => {
                                const h = document.body.scrollHeight;
                                for (let y = 0; y < h; y += 600) {
                                    window.scrollTo(0, y);
                                    await new Promise(r => setTimeout(r, 150));
                                }
                                window.scrollTo(0, document.body.scrollHeight);
                            }"""
                        )
                        await asyncio.sleep(1.5)
                    except Exception:
                        pass
                await asyncio.sleep(2.0)

                selector = (step.get("selector") or "").strip()
                position = str(step.get("position") or "first").strip().lower()
                if position not in {"first", "last"}:
                    raise RecipeReplayError(
                        'Recipe image_stack position must be "first" or "last"'
                    )
                prefer = str(step.get("prefer") or "").strip().lower()
                if prefer and prefer not in {"largest", "largest_portrait"}:
                    raise RecipeReplayError(
                        'Recipe image_stack prefer must be "largest" or "largest_portrait" when set'
                    )
                try:
                    min_long_side = int(step.get("min_long_side") or 550)
                    min_short_side = int(step.get("min_short_side") or 500)
                except (TypeError, ValueError) as exc:
                    raise RecipeReplayError("Recipe image_stack step has invalid size filter") from exc

                image_urls = await _find_stacked_bulletin_image_urls(
                    page,
                    count,
                    selector=selector,
                    min_long_side=min_long_side,
                    min_short_side=min_short_side,
                    position=position,
                    prefer=prefer,
                )
                if len(image_urls) < count:
                    raise RecipeReplayError(
                        f"Recipe image_stack found {len(image_urls)} bulletin image(s) but expected {count}"
                    )

                source_url, file_type = await _download_image_urls_as_pdf(
                    page, image_urls, dest, timeout_ms=step_timeout_ms
                )
                return dest, file_type, source_url

            if action == "html":
                html_url = (step.get("url") or "").strip() or page.url
                if not html_url:
                    raise RecipeReplayError("Recipe html step missing URL")
                if (step.get("url") or "").strip():
                    await page.goto(html_url, timeout=step_timeout_ms, wait_until="domcontentloaded")
                await _prepare_page_for_html_print(page, recipe, step_timeout_ms)
                if step.get("only_current_accordion"):
                    # HTML archive pages can contain many older issues.
                    # The normal print fallback would quietly concatenate all
                    # of them. This opt-in path must identify exactly the
                    # harvest Sunday's panel or fail without publishing.
                    from .html_accordion import isolate_current_accordion_bulletin

                    try:
                        await isolate_current_accordion_bulletin(
                            page, target_date,
                            allow_previous_sunday_issue=bool(step.get("allow_previous_sunday_issue")),
                        )
                    except ValueError as exc:
                        raise RecipeReplayError(f"Current accordion bulletin not verified: {exc}") from exc
                    await _print_page_to_pdf(page, dest)
                    _verify_bulletin_pdf(
                        dest, target=target_date,
                        max_pages=recipe.get("max_bulletin_pages"),
                    )
                    return dest, "print_to_pdf", html_url

                print_wait_ms = 25_000 if _recipe_uses_parish_messenger(recipe) else 2500
                skip_nav = bool(step.get("skip_listing_nav", False))
                await _smart_print_page_to_pdf(
                    page, dest, target_date, wait_ms=print_wait_ms, skip_listing_nav=skip_nav,
                    max_pages=recipe.get("max_bulletin_pages"),
                )
                return dest, "print_to_pdf", html_url

            if action == "print_to_pdf":
                raw_pdf_url = (step.get("url") or "").strip()
                pdf_url = raw_pdf_url or page.url
                if not pdf_url:
                    raise RecipeReplayError("Recipe print_to_pdf step missing URL")
                _skip = _normalized_href_patterns(recipe.get("href_skip_patterns"))
                if _is_non_bulletin_url(pdf_url) or _href_is_skipped(pdf_url, _skip):
                    raise RecipeReplayError(
                        f"Refusing non-bulletin print_to_pdf URL: {pdf_url}"
                    )
                if raw_pdf_url:
                    await page.goto(pdf_url, timeout=step_timeout_ms, wait_until="domcontentloaded")
                await _prepare_page_for_html_print(page, recipe, step_timeout_ms)
                print_wait_ms = 25_000 if _recipe_uses_parish_messenger(recipe) else 2500
                skip_nav = bool(step.get("skip_listing_nav", False))
                await _smart_print_page_to_pdf(
                    page, dest, target_date, wait_ms=print_wait_ms, skip_listing_nav=skip_nav,
                    max_pages=recipe.get("max_bulletin_pages"),
                )
                return dest, "print_to_pdf", pdf_url

            if action == "crop_screenshot":
                sections = step.get("sections")
                if isinstance(sections, list) and sections:
                    # Multi-section crop: capture each section and stack vertically.
                    try:
                        from PIL import Image as PILImage
                    except ImportError as exc:
                        raise RecipeReplayError(
                            "Pillow is required for crop-screenshot bulletin conversion. Install with: pip install Pillow"
                        ) from exc

                    # Take one full-page screenshot shared across all sections.
                    screenshot_bytes = await page.screenshot(full_page=True)

                    try:
                        full_img = PILImage.open(io.BytesIO(screenshot_bytes))
                        cropped_parts: list = []
                        for sec in sections:
                            sx = int(sec.get("page_x", sec.get("x", 0)) or 0)
                            sy = int(sec.get("page_y", sec.get("y", 0)) or 0)
                            sw = int(sec.get("width", 0) or 0)
                            sh = int(sec.get("height", 0) or 0)
                            if sw <= 0 or sh <= 0:
                                continue
                            part = full_img.crop((sx, sy, sx + sw, sy + sh)).convert("RGB")
                            cropped_parts.append(part)

                        if not cropped_parts:
                            raise RecipeReplayError("No valid sections found in multi-section crop")

                        total_width = max(p.width for p in cropped_parts)
                        total_height = sum(p.height for p in cropped_parts)
                        combined = PILImage.new("RGB", (total_width, total_height), (255, 255, 255))
                        y_offset = 0
                        for part in cropped_parts:
                            combined.paste(part, (0, y_offset))
                            y_offset += part.height

                        combined.save(str(dest), "PDF", resolution=150)
                    except RecipeReplayError:
                        raise
                    except Exception as exc:
                        raise RecipeReplayError(f"Multi-section crop screenshot failed: {exc}") from exc

                    return dest, "crop_screenshot_to_pdf", page.url

                x = int(step.get("x", 0) or 0)
                y = int(step.get("y", 0) or 0)
                page_x = int(step.get("page_x", x) or x)
                page_y = int(step.get("page_y", y) or y)
                width = int(step.get("width", 0) or 0)
                height = int(step.get("height", 0) or 0)
                element_selector = str(step.get("element_selector", "") or "").strip()

                if width <= 0 or height <= 0:
                    raise RecipeReplayError("Recipe crop_screenshot step requires positive width/height")

                if element_selector:
                    try:
                        await page.locator(element_selector).first.scroll_into_view_if_needed(timeout=5000)
                    except Exception:
                        pass

                use_page_coords = "page_x" in step or "page_y" in step
                # page_x/page_y are absolute document coordinates, so capture the full page
                # before cropping. Otherwise viewport-only screenshots can crop the wrong area.
                screenshot_bytes = await page.screenshot(full_page=use_page_coords)

                try:
                    from PIL import Image as PILImage

                    img = PILImage.open(io.BytesIO(screenshot_bytes))
                    left = page_x if use_page_coords else x
                    top = page_y if use_page_coords else y
                    right = left + width
                    bottom = top + height
                    cropped = img.crop((left, top, right, bottom)).convert("RGB")
                    cropped.save(str(dest), "PDF", resolution=150)
                except ImportError as exc:
                    raise RecipeReplayError(
                        "Pillow is required for crop-screenshot bulletin conversion. Install with: pip install Pillow"
                    ) from exc
                except Exception as exc:
                    raise RecipeReplayError(f"Crop screenshot failed: {exc}") from exc

                return dest, "crop_screenshot_to_pdf", page.url

            raise RecipeReplayError(f"Unsupported recipe action: {action}")

        if downloads:
            download = downloads.pop(0)
            source_url = _download_source_url(download, page)
            _skip = _normalized_href_patterns(recipe.get("href_skip_patterns"))
            if _is_non_bulletin_url(source_url) or _href_is_skipped(source_url, _skip):
                downloads.clear()
            else:
                file_type = await _save_download_to_pdf(download, dest)
                return dest, file_type, source_url
        if _is_document_url(page.url):
            source_url, file_type = await _download_document_url(page, page.url, dest)
            return dest, file_type, source_url

        raise RecipeReplayError("Recipe finished without downloading a document")
    finally:
        try:
            await context.close()
        except Exception:
            pass
