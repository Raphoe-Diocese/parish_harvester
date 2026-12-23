"""
fetcher.py — Evidence-driven bulletin downloader for the Parish Bulletin Harvester.

Reads parishes/{diocese}_bulletin_urls.txt, calculates this week's URL using
date math, and downloads each bulletin directly.  No crawling, no guessing.
"""
from __future__ import annotations

import asyncio
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Optional
from urllib.parse import parse_qs, unquote, urljoin, urlparse
from urllib.request import Request, url2pathname, urlopen

from playwright.async_api import (
    Browser,
    Error as PlaywrightError,
    Page,
    TimeoutError as PlaywrightTimeoutError,
    async_playwright,
)
try:
    from playwright._impl._errors import TargetClosedError as _TargetClosedError
except Exception:
    _TargetClosedError = Exception  # type: ignore[assignment,misc]

from pypdf import PdfReader

from .config import (
    CONCURRENCY,
    HARVEST_TIMEOUT_BUFFER_MS,
    HARVEST_TIMEOUT_BUFFER_S,
    MAX_BULLETIN_PAGES,
    MAX_BULLETIN_SIZE_MB,
    MAX_NAVIGATION_TIMEOUT_MS,
    MAX_TOTAL_TIMEOUT_S,
    MIN_PARISH_TIMEOUT_S,
    MIN_PDF_BYTES,
    OUR_NAME,
    PAGE_LOAD_TIMEOUT_MS,
    PARISHES_DIR,
    TOTAL_TIMEOUT_S,
)
from .browser_launch import (
    headful_fallback_enabled,
    launch_harvester_browser,
    looks_like_bot_block,
    new_harvester_context,
)
from .bulletin_freshness import (
    FreshnessVerdict,
    _issue_schedule_covers_target_sunday,
    check_bulletin_freshness,
    extract_bulletin_date_from_text,
    mark_result_stale,
    suggest_retry_strategy,
    verdict_for_extracted_date,
)
from .cloud_urls import normalize_document_url
from .cloud_folders import (
    cloud_folder_date_tokens,
    cloud_folder_selector_candidates,
    format_cloud_folder_label,
    is_cloud_folder_url,
    listing_looks_like_year_folders,
    newest_yy_mm_dd_label,
    recipe_uses_cloud_folder,
)
from .html_capture import capture_html_page_as_pdf
from .replay import (
    RecipeReplayError,
    UnverifiedParishMediaError,
    _drive_folder_rows,
    _fetch_bytes_with_retries,
    _find_iframe_pdf_url,
    _is_non_bulletin_url,
    _open_drive_year_folder,
    _print_page_to_pdf,
    _try_joomla_dropfiles_click_download,
    recipe_path_for,
    replay_recipe,
)
from .pattern_detector import detect_pattern, save_pattern_change
from . import site_discovery as _site_discovery
from .utils import (
    extract_date_from_slug,
    extract_date_from_string,
    extract_newsletter_number,
    is_valid_pdf,
    wrap_image_file_as_pdf,
    oneweb_newsletter_download_urls,
    clonleigh_candidate_urls,
    rewrite_clonleigh_url,
    rewrite_date_url,
    rewrite_greenlough_url,
    rewrite_newsletter_number_for_target,
    rewrite_newsletter_number_url,
    safe_filename,
)

# Seconds to wait after all tasks finish before closing the browser
_PLAYWRIGHT_SHUTDOWN_DELAY_S: float = 0.5
# Number of attempts (1 original + 2 retries)
_MAX_ATTEMPTS: int = 3
# Seconds to wait between retry attempts
_RETRY_DELAY_S: float = 3.0
HTML_RENDER_MIN_BYTES = 4096
_HOST_PROFILES_CACHE: dict | None = None
_HEADER_DASH_CLASS = r"[-\u2013\u2014]"


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class ParishEntry:
    """One parish extracted from the evidence file."""
    key: str            # e.g. "ardmoreparish"
    display_name: str   # e.g. "Ardmore Parish"
    pattern: str        # "A"-"H", "greenlough", "clonleigh", "html_link", "F"
    content_type: str   # "pdf" | "docx" | "image" | "html_link"
    example_url: str    # Most recent confirmed URL (used for date math)
    bulletin_page: str = ""  # URL of bulletin listing page (for training)
    all_urls: list[str] = field(default_factory=list)


@dataclass
class FetchResult:
    """Result of fetching one parish bulletin."""
    key: str
    display_name: str
    status: str             # "ok" | "error" | "html_link" | "skipped"
    url: str = ""           # URL fetched (or html link URL)
    file_path: Optional[Path] = None
    file_type: str = ""     # "pdf" | "docx_to_pdf" | "image_to_pdf" | "html_link"
    error: str = ""
    is_fallback: bool = False  # Backward-compatible flag used only to skip stale historical results
    is_stale: bool = False  # Reject from mega PDF — bulletin date outside harvest week
    stale_reason: str = ""
    retry_strategy: str = ""  # Hint for next harvest: rescrape, retrain, etc.
    diagnosis: dict = field(default_factory=dict)  # timeout budget, recipe hints for failures
    refused_path: Optional[Path] = None  # the old paper that was refused, kept aside while the harvest looks further

    # Legacy compat — old code used .parish
    @property
    def parish(self) -> str:
        return self.key


# ---------------------------------------------------------------------------
# Evidence file parser
# ---------------------------------------------------------------------------

def _url_to_key(url: str, header_name: str = "") -> str:
    """Derive a stable parish key from a URL (domain-based)."""
    parsed = urlparse(url)
    hostname = re.sub(r"^www\d*\.", "", parsed.netloc.lower())

    # WordPress CDN (i0.wp.com, i1.wp.com, …): real domain is first path segment
    if re.search(r"\bi\d+\.wp\.com\b", hostname):
        path_parts = parsed.path.strip("/").split("/")
        if path_parts:
            real_domain = re.sub(r"^www\d*\.", "", path_parts[0].lower())
            parts = real_domain.split(".")
            if len(parts) >= 2:
                return parts[0]

    # Other CDN / Google Drive: use header name
    if any(cdn in hostname for cdn in ("filesafe.space", "google.com")):
        if header_name:
            return re.sub(r"[^a-z0-9]", "", header_name.lower().split("(")[0].strip())
        return re.sub(r"[^a-z0-9]", "", hostname.split(".")[0])

    parts = hostname.split(".")
    return parts[0] if parts else hostname


def parse_evidence_file(diocese: str, parishes_dir: Path | None = None) -> list[ParishEntry]:
    """
    Parse parishes/{diocese}_bulletin_urls.txt into a list of ParishEntry objects.

    The file groups entries by parish with ``# --- Name ---`` headers.
    Pattern comments (``# Pattern A:``, ``# html_link:``, etc.) drive the
    URL rewrite strategy.  The first non-comment URL is used as example_url.
    """
    if parishes_dir is None:
        parishes_dir = PARISHES_DIR
    path = parishes_dir / f"{diocese}_bulletin_urls.txt"
    if not path.exists():
        raise FileNotFoundError(f"Evidence file not found: {path}")

    entries: list[ParishEntry] = []

    # Current parish state
    cur_name: Optional[str] = None
    cur_key_override: Optional[str] = None
    cur_pattern: Optional[str] = None
    cur_is_html_link: bool = False
    cur_is_image: bool = False
    cur_is_docx: bool = False
    cur_bulletin_page: Optional[str] = None
    cur_urls: list[str] = []

    def _flush() -> None:
        nonlocal cur_name, cur_key_override, cur_pattern, cur_is_html_link
        nonlocal cur_is_image, cur_is_docx, cur_bulletin_page, cur_urls

        if not cur_urls:
            cur_name = cur_key_override = cur_pattern = None
            cur_is_html_link = cur_is_image = cur_is_docx = False
            cur_bulletin_page = None
            return

        example_url = cur_urls[0]

        # Key derivation
        key = cur_key_override or _url_to_key(example_url, cur_name or "")

        # Determine content type
        url_lower = example_url.lower().split("?")[0]
        if cur_pattern == "clonleigh":
            # Clonleigh: calculate URL via clonleigh pattern but treat as html_link
            # (the HTML bulletin page URL is returned as a clickable link)
            content_type = "html_link"
            pattern = "clonleigh"
        elif cur_is_html_link or cur_pattern == "html_link":
            content_type = "html_link"
            # Preserve any explicitly-set date pattern (e.g. Pattern D, clonleigh) so
            # date math can still be applied when building the html_link URL.
            pattern = cur_pattern or "html_link"
        elif cur_is_image or url_lower.endswith((".jpg", ".jpeg", ".png", ".webp", ".gif")):
            content_type = "image"
            pattern = cur_pattern or "F"
        elif cur_is_docx or url_lower.endswith(".docx"):
            content_type = "docx"
            pattern = cur_pattern or "B"
        else:
            content_type = "pdf"
            pattern = cur_pattern or "A"

        entries.append(ParishEntry(
            key=key,
            display_name=cur_name or key,
            pattern=pattern,
            content_type=content_type,
            example_url=example_url,
            bulletin_page=cur_bulletin_page or "",
            all_urls=cur_urls[:],
        ))

        cur_name = cur_key_override = cur_pattern = None
        cur_is_html_link = cur_is_image = cur_is_docx = False
        cur_bulletin_page = None
        cur_urls = []

    for raw_line in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line:
            continue

        header_match = re.match(
            rf"#\s*{_HEADER_DASH_CLASS}{{2,}}\s*(.+?)\s*{_HEADER_DASH_CLASS}{{2,}}\s*$",
            line,
        )
        if header_match:
            _flush()
            cur_name = header_match.group(1).strip()
            continue

        if line.startswith("#"):
            ll = line.lower()
            if ll.startswith("# key:"):
                cur_key_override = line.split(":", 1)[1].strip()
            elif ll.startswith("# page:"):
                # The address only. Raphoe's line read "https://parishofraphoe.ie/ (official
                # Bulletin link)", and the note became part of the address (20/12/2026).
                cur_bulletin_page = (line.split(":", 1)[1].split() or [""])[0]
            # Check multi-word patterns BEFORE single-letter patterns to avoid
            # substring collisions (e.g. "pattern clonleigh" contains "pattern c")
            elif "pattern greenlough" in ll:
                cur_pattern = "greenlough"
            elif "pattern clonleigh" in ll:
                cur_pattern = "clonleigh"
            elif re.search(r"pattern\s+a\b", ll):
                cur_pattern = "A"
            elif re.search(r"pattern\s+b\b", ll):
                cur_pattern = "B"
            elif re.search(r"pattern\s+c\b", ll):
                cur_pattern = "C"
            elif re.search(r"pattern\s+d\b", ll):
                cur_pattern = "D"
            elif re.search(r"pattern\s+e\b", ll):
                cur_pattern = "E"
            elif re.search(r"pattern\s+f\b", ll) or ("static" in ll and "pattern" in ll):
                cur_pattern = "F"
            elif re.search(r"pattern\s+h\b", ll):
                cur_pattern = "H"
            elif "html_link" in ll or ("html only" in ll and "pattern" not in ll):
                cur_is_html_link = True
                if cur_pattern is None:
                    cur_pattern = "html_link"
            elif "jpeg" in ll or ("image" in ll and "bulletin" in ll):
                cur_is_image = True
            elif "docx" in ll or "word document" in ll:
                cur_is_docx = True
            continue

        normalized_line = re.sub(r"^[\-\*\u2022]\s+", "", line)
        if normalized_line.startswith("http"):
            cur_urls.append(normalized_line)

    _flush()
    return entries


def load_manual_overrides(parishes_dir: Path | None = None) -> dict[str, dict[str, str]]:
    """Load operator-saved bulletin URL overrides from parishes/manual_overrides.json."""
    if parishes_dir is None:
        parishes_dir = PARISHES_DIR
    path = parishes_dir / "manual_overrides.json"
    if not path.exists():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"  ⚠️  Warning: failed to parse {path}: {exc}")
        return {}
    if not isinstance(raw, dict):
        return {}
    valid_types = {"download", "html", "html_link", "image", "docx"}
    overrides: dict[str, dict[str, str]] = {}
    for key, payload in raw.items():
        if not isinstance(key, str) or not isinstance(payload, dict):
            continue
        key = key.strip()
        if not key:
            print("  ⚠️ Skipping manual override entry with empty parish key.")
            continue
        url = str(payload.get("url", "")).strip()
        if not url.startswith(("http://", "https://")):
            continue
        override_type = str(payload.get("type", "")).strip().lower() or "download"
        if override_type not in valid_types:
            lowered = url.lower()
            path_part = lowered.split("?", 1)[0]
            if path_part.endswith(".docx"):
                override_type = "docx"
            elif path_part.endswith((".jpg", ".jpeg", ".png", ".webp")):
                override_type = "image"
            elif path_part.endswith(".pdf"):
                override_type = "download"
            else:
                override_type = "html"
        overrides[key] = {"url": url, "type": override_type}
    return overrides


# ---------------------------------------------------------------------------
# URL calculation
# ---------------------------------------------------------------------------

def calculate_url(entry: ParishEntry, target: date) -> str:
    """Calculate this week's bulletin URL for the given parish entry."""
    url = entry.example_url
    pattern = entry.pattern

    if pattern == "html_link":
        return url
    if pattern == "F":
        # Static URL — download as-is each week
        return url
    if pattern == "greenlough":
        result = rewrite_greenlough_url(url, target)
        return result if result else url
    if pattern == "clonleigh":
        # Saturday folder first (legacy), then Sunday — 25/10/2026 published on Sunday.
        candidates = clonleigh_candidate_urls(target)
        return candidates[0] if candidates else rewrite_clonleigh_url(target)
    if pattern == "H":
        return rewrite_newsletter_number_for_target(url, target)
    # Patterns A, B, C, D, E (and G) — generic date rewrite
    return rewrite_date_url(url, target)


# ---------------------------------------------------------------------------
# Download helpers
# ---------------------------------------------------------------------------

HARD_MAX_BULLETIN_PAGES = 100


def recipe_max_bulletin_pages(recipe_meta: dict | None) -> int:
    """Return the page-count ceiling for a parish recipe.

    Recipes may set ``max_bulletin_pages`` when a parish normally publishes a
    longer weekly bulletin (e.g. Ardmore's 9-page PDFs). Without that field
    the global ``MAX_BULLETIN_PAGES`` default applies.
    """
    default = MAX_BULLETIN_PAGES
    if not isinstance(recipe_meta, dict):
        return default
    raw = recipe_meta.get("max_bulletin_pages", recipe_meta.get("max_pages"))
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return default
    if value < 1:
        return default
    # Hard ceiling so a typo cannot accept a full parish magazine or a whole
    # diocese. 100 (was 50): Portlaoise's Christmas-week 20/12/2026 weekly
    # was 80 pages (its normal one is about 24-27), so 50 could never accept
    # it. The default stays 4; only a recipe that names its own limit gets more.
    return min(value, HARD_MAX_BULLETIN_PAGES)


def _is_real_pdf(
    path: Path,
    tag: str = "",
    *,
    min_bytes: int = MIN_PDF_BYTES,
    max_pages: int | None = None,
) -> bool:
    """Return True only if path is a valid PDF of at least *min_bytes* and at
    most *max_pages* pages (default: MAX_BULLETIN_PAGES).

    The page-count check used to only run on some capture paths (via
    ``_verify_bulletin_pdf``); folding it in here means every caller of this
    shared "is this a real bulletin" check gets it, so a full magazine/archive
    accidentally captured instead of the weekly bulletin can't be reported as
    a success just because one particular code path forgot to verify it.
    """
    if wrap_image_file_as_pdf(path):
        print(f"  Wrapped image bulletin as PDF{(' for ' + tag) if tag else ''}")
    if not is_valid_pdf(path):
        return False
    try:
        size = path.stat().st_size
    except OSError:
        return False
    if size < min_bytes:
        print(
            f"  🗑️  Discarding tiny PDF{(' for ' + tag) if tag else ''}: "
            f"{size:,} bytes < {min_bytes // 1000} KB"
        )
        return False
    page_limit = MAX_BULLETIN_PAGES if max_pages is None else int(max_pages)
    try:
        page_count = len(PdfReader(str(path)).pages)
    except Exception:
        page_count = None  # unreadable page structure — leave to other checks
    if page_count is not None and page_count > page_limit:
        print(
            f"  🗑️  Discarding oversized PDF{(' for ' + tag) if tag else ''}: "
            f"{page_count} pages > {page_limit} "
            "(looks like a full document, not the weekly bulletin)"
        )
        return False
    return True


def extract_pdf_bulletin_date(path: Path) -> date | None:
    """Read a bulletin heading date from the first pages of a PDF."""
    from .bulletin_freshness import read_pdf_text_head
    return extract_bulletin_date_from_text(read_pdf_text_head(path))



# Global MAX_BULLETIN_PAGES stays 4 for undated or unproved files. A heading
# date that is fresh for the harvest Sunday is this week's bulletin at any
# length (Frank, 10/11/2026): 5, 6, 13, 24, whatever. No heading date, over
# the cap, stays "Too many pages". A stale heading date stays stale.


def _fresh_five_page_heading_date(path: Path, target: date) -> date | None:
    """Return the heading date when it is fresh for *target*.

    The name is from the old 5-page exception. Page count is not checked.
    The date is ``extract_pdf_bulletin_date`` checked with
    ``verdict_for_extracted_date``. None means no heading date, or the
    heading date is not fresh. This does not invent a date, and a stale
    date is not returned.
    """
    if not path.exists() or not is_valid_pdf(path):
        return None
    try:
        if path.stat().st_size < MIN_PDF_BYTES:
            return None
    except OSError:
        return None
    body_date = extract_pdf_bulletin_date(path)
    if body_date is None:
        return None
    verdict = verdict_for_extracted_date(body_date, target)
    if verdict.status != "fresh" and not _issue_schedule_covers_target_sunday(
        path, target, body_date
    ):
        return None
    return body_date


def _unlink_rejected_download(
    dest: Path,
    key: str,
    *,
    max_pages: int,
    target: date,
) -> None:
    """Delete a replay download that failed the bulletin checks.

    ``_fetch_entry`` calls this from ``finally``, which also runs after an
    early return. A file with a fresh heading date fails ``_is_real_pdf``
    when it is over the global cap of 4, so this must leave that file in
    place. A stale or undated over-cap file is still deleted.
    """
    if not dest.exists():
        return
    if _fresh_five_page_heading_date(dest, target) is not None:
        return
    if not _is_real_pdf(dest, key, max_pages=max_pages):
        dest.unlink(missing_ok=True)


def classify_page_capped_pdf(
    dest: Path,
    *,
    key: str,
    display_name: str,
    url: str,
    target: date,
    entry: ParishEntry,
    max_pages: int,
) -> FetchResult | None:
    """If *dest* is over the page cap, return ok, stale, or an honest fail.

    Any page count whose heading date is fresh for *target* is ok. The date
    comes from ``extract_pdf_bulletin_date``; a missing date is not treated
    as fresh. A stale heading date stays stale, including a long file such
    as Saint Malachy's February 2025 bulletin or a July body under an August
    filename. Over the cap with no heading date is "Too many pages".

    Holy Cross Belfast (and similar) serve a genuine PDF that is still last
    month's bulletin padded to 13 pages. ``_is_real_pdf`` then returns False
    and harvest used to report the default "No valid content found" — which
    looks like an empty download. A dated filename such as ``160826.pdf``
    would also pass URL freshness, so we must not raise the page cap for an
    undated or stale file.
    """
    if not dest.exists() or not is_valid_pdf(dest):
        return None
    try:
        size = dest.stat().st_size
    except OSError:
        return None
    if size < MIN_PDF_BYTES:
        return None
    try:
        page_count = len(PdfReader(str(dest)).pages)
    except Exception:
        return None
    if page_count <= max_pages:
        return None

    body_date = extract_pdf_bulletin_date(dest)
    if body_date is not None:
        verdict = verdict_for_extracted_date(body_date, target)
        if verdict.status == "stale" and not _issue_schedule_covers_target_sunday(
            dest, target, body_date
        ):
            print(
                f"  {key}: downloaded PDF body date is still "
                f"{body_date.isoformat()}, not this week"
            )
            result = FetchResult(
                key=key,
                display_name=display_name,
                status="ok",
                url=url,
                file_path=dest,
                file_type="pdf",
            )
            return mark_result_stale(result, verdict, entry=entry)

    kept_date = _fresh_five_page_heading_date(dest, target)
    if kept_date is not None:
        print(
            f"  {key}: keeping {page_count}-page bulletin — heading date "
            f"{kept_date.isoformat()} is fresh for {target.isoformat()}"
        )
        return FetchResult(
            key=key,
            display_name=display_name,
            status="ok",
            url=url,
            file_path=dest,
            file_type="pdf",
        )

    return FetchResult(
        key=key,
        display_name=display_name,
        status="error",
        url=url,
        error=f"Too many pages: {page_count} pages (max {max_pages})",
    )


def _rewrite_gdrive_url(url: str) -> str:
    """Convert cloud viewer/share URLs to direct-download when possible."""
    return normalize_document_url(url)


_DRIVE_ATTACHMENT_PATHS = {
    "drive.usercontent.google.com": "/download",
    "drive.google.com": "/uc",
}


def _is_drive_attachment(url: str) -> bool:
    """An actual download endpoint, not a Drive folder or a string in a URL."""
    try:
        parts = urlparse(url)
        path = _DRIVE_ATTACHMENT_PATHS.get(parts.hostname or "")
    except ValueError:
        return False
    return (parts.scheme in {"http", "https"} and path is not None
            and parts.path.rstrip("/") == path
            and bool(parse_qs(parts.query).get("id")))


def _is_pdf_content(data: bytes) -> bool:
    """Return True if *data* starts with the PDF magic bytes ``%PDF``."""
    return data[:4] == b"%PDF"


def _is_docx_url(url: str) -> bool:
    """Return True if URL path indicates a DOCX file."""
    path = urlparse(url).path.lower()
    return path.endswith(".docx")


def _looks_like_document_link(url: str) -> bool:
    """Return True if *url* looks like a bulletin document link."""
    lower = url.lower()
    path = urlparse(lower).path
    if path.endswith(".pdf") or path.endswith(".docx"):
        return True
    patterns = (
        "drive.google.com/file/d/",
        "docs.google.com/viewer",
        "1drv.ms/",
        "onedrive.live.com/",
        "sharepoint.com/",
        "officeapps.live.com/",
        "dropbox.com/",
        "/wp-content/uploads/",
        "filesafe.space/",
        "storage.googleapis.com/",
        "amazonaws.com/",
        "blob.core.windows.net/",
    )
    return any(p in lower for p in patterns)


def _load_host_profiles() -> dict:
    global _HOST_PROFILES_CACHE
    if _HOST_PROFILES_CACHE is not None:
        return _HOST_PROFILES_CACHE

    fallback = {
        "_default": {
            "navigation_timeout_ms": PAGE_LOAD_TIMEOUT_MS,
            "wait_after_load_ms": 1500,
            "max_retries": _MAX_ATTEMPTS - 1,
            "retry_backoff_ms": int(_RETRY_DELAY_S * 1000),
        },
        "hosts": {},
    }
    path = PARISHES_DIR / "host_profiles.json"
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            fallback["_default"].update(
                loaded.get("_default", {}) if isinstance(loaded.get("_default"), dict) else {}
            )
            hosts = loaded.get("hosts")
            if isinstance(hosts, dict):
                fallback["hosts"] = hosts
    except Exception:
        pass
    _HOST_PROFILES_CACHE = fallback
    return fallback


def _get_host_profile(start_url: str) -> dict:
    """Returns merged profile (defaults + host-specific overrides)."""
    profiles = _load_host_profiles()
    merged = dict(profiles.get("_default", {}))
    host = urlparse(start_url).netloc.lower().split(":", 1)[0]
    candidates = [host]
    if host.startswith("www."):
        candidates.append(host[4:])
    elif host:
        candidates.append(f"www.{host}")
    host_overrides = profiles.get("hosts", {})
    if isinstance(host_overrides, dict):
        for candidate in candidates:
            override = host_overrides.get(candidate)
            if isinstance(override, dict):
                merged.update(override)
                break
    return {
        "navigation_timeout_ms": int(merged.get("navigation_timeout_ms", PAGE_LOAD_TIMEOUT_MS)),
        "wait_after_load_ms": int(merged.get("wait_after_load_ms", 1500)),
        "max_retries": int(merged.get("max_retries", _MAX_ATTEMPTS - 1)),
        "retry_backoff_ms": int(merged.get("retry_backoff_ms", int(_RETRY_DELAY_S * 1000))),
        "prefer_headful": bool(merged.get("prefer_headful", False)),
        "total_timeout_s": int(merged.get("total_timeout_s", TOTAL_TIMEOUT_S)),
        "navigation_wait_until": str(merged.get("navigation_wait_until") or "").strip().lower() or None,
        "ignore_https_errors": bool(merged.get("ignore_https_errors", False)),
        "slow_site_note": str(merged.get("notes") or merged.get("slow_site_note") or "").strip() or None,
    }


def _apply_timeout_buffer_ms(nav_ms: int) -> int:
    return min(int(nav_ms) + HARVEST_TIMEOUT_BUFFER_MS, MAX_NAVIGATION_TIMEOUT_MS)


def _apply_timeout_buffer_s(total_s: int) -> int:
    return min(int(total_s) + HARVEST_TIMEOUT_BUFFER_S, MAX_TOTAL_TIMEOUT_S)


def _apply_recipe_timeouts(host_profile: dict, recipe_meta: dict | None) -> dict:
    """Merge trainer-recorded load times into harvest timeouts."""
    merged = dict(host_profile)
    if not isinstance(recipe_meta, dict):
        return merged

    steps = recipe_meta.get("steps")
    step_count = len(steps) if isinstance(steps, list) and steps else 3

    nav_ms = int(merged.get("navigation_timeout_ms", PAGE_LOAD_TIMEOUT_MS))
    total_s = int(merged.get("total_timeout_s", TOTAL_TIMEOUT_S))

    raw_step = recipe_meta.get("timeout_ms", recipe_meta.get("timeout"))
    if raw_step is not None:
        try:
            step_ms = min(max(int(raw_step), 1_000), MAX_NAVIGATION_TIMEOUT_MS)
            nav_ms = max(nav_ms, step_ms)
        except (TypeError, ValueError):
            pass

    try:
        load_ms = int(recipe_meta.get("observed_load_ms") or 0)
    except (TypeError, ValueError):
        load_ms = 0
    if load_ms >= 1000:
        nav_ms = max(nav_ms, min(load_ms * 2, MAX_NAVIGATION_TIMEOUT_MS))
        total_s = max(total_s, int(load_ms / 1000) * step_count * 2 + 45)

    raw_total = recipe_meta.get("total_timeout_s")
    if raw_total is not None:
        try:
            total_s = max(total_s, min(max(int(raw_total), 60), MAX_TOTAL_TIMEOUT_S))
        except (TypeError, ValueError):
            pass

    # Recipe timeout/timeout_ms sets per-step wait but historically did not set
    # total_timeout_s — harvest then still used the 60s global cap and timed out
    # on slow click→download chains even after "1m 30s saved to recipe" in the UI.
    derived_total = int(nav_ms / 1000) * max(step_count, 1) * 2 + 60
    multistep_floor = step_count * 120
    total_s = max(total_s, derived_total, MIN_PARISH_TIMEOUT_S, multistep_floor)
    total_s = min(total_s, MAX_TOTAL_TIMEOUT_S)

    merged["navigation_timeout_ms"] = _apply_timeout_buffer_ms(nav_ms)
    merged["total_timeout_s"] = _apply_timeout_buffer_s(total_s)
    site = str(recipe_meta.get("site_type") or recipe_meta.get("playbook_type") or "").lower()
    if "parish_messenger" in site:
        merged["prefer_headful"] = True
    # Recipe-level TLS bypass (expired / wrong-host certs). host_profiles.json
    # is sparse; Newry and Clonmany set ignore_https_errors on the recipe.
    if "ignore_https_errors" in recipe_meta:
        merged["ignore_https_errors"] = bool(recipe_meta.get("ignore_https_errors"))
    return merged


def _timeout_diagnosis(recipe_meta: dict | None, host_profile: dict) -> dict:
    """Human-readable timeout budget for logs and report.json failures."""
    recipe_meta = recipe_meta if isinstance(recipe_meta, dict) else {}
    steps = recipe_meta.get("steps")
    step_count = len(steps) if isinstance(steps, list) and steps else 0
    return {
        "total_timeout_s": int(host_profile.get("total_timeout_s", TOTAL_TIMEOUT_S)),
        "navigation_timeout_ms": int(
            host_profile.get("navigation_timeout_ms", PAGE_LOAD_TIMEOUT_MS)
        ),
        "observed_load_ms": recipe_meta.get("observed_load_ms"),
        "recipe_timeout_ms": recipe_meta.get("timeout_ms", recipe_meta.get("timeout")),
        "recipe_total_timeout_s": recipe_meta.get("total_timeout_s"),
        "step_count": step_count,
    }


def _harvest_diagnosis(
    recipe_path: Path | None,
    recipe_meta: dict | None,
    host_profile: dict,
    **extra: object,
) -> dict:
    """Report.json diagnosis: timeouts plus which recipe file harvest actually used."""
    diag = _timeout_diagnosis(recipe_meta, host_profile)
    meta = recipe_meta if isinstance(recipe_meta, dict) else {}
    if recipe_path and recipe_path.exists():
        try:
            diag["recipe_path"] = str(recipe_path.relative_to(PARISHES_DIR.parent))
        except ValueError:
            diag["recipe_path"] = str(recipe_path)
    elif recipe_path:
        diag["recipe_path"] = str(recipe_path)
    if meta.get("recorded_date"):
        diag["recipe_recorded_date"] = str(meta["recorded_date"])
    nav_wait = str(meta.get("navigation_wait_until") or host_profile.get("navigation_wait_until") or "").strip()
    if nav_wait:
        diag["navigation_wait_until"] = nav_wait
    slow_note = str(host_profile.get("slow_site_note") or "").strip()
    if slow_note:
        diag["slow_site_note"] = slow_note
    steps = meta.get("steps")
    if isinstance(steps, list) and steps:
        last = steps[-1]
        if isinstance(last, dict):
            diag["last_step_action"] = str(last.get("action") or "").strip()
    diag.update(extra)
    return diag


def _recipe_uses_trained_click_download(recipe_meta: dict | None) -> bool:
    """True when a parish should be harvested via trained click steps, not URL guessing."""
    if not isinstance(recipe_meta, dict):
        return False
    if str(recipe_meta.get("playbook_type") or "").strip() == "weekly_bulletin_download":
        return True
    steps = recipe_meta.get("steps")
    if not isinstance(steps, list):
        return False
    return any(
        isinstance(step, dict) and str(step.get("action") or "").strip() == "click"
        for step in steps
    )


def _failure_report_url(
    entry: ParishEntry,
    recipe_meta: dict | None,
    target: date,
) -> str:
    """URL to record on failure — avoid Pattern H guesses for click-trained parishes."""
    if _recipe_uses_trained_click_download(recipe_meta):
        start_url = _recipe_start_url(
            entry,
            recipe_meta or {},
            entry.bulletin_page or entry.example_url,
        )
        if start_url:
            return start_url
    return calculate_url(entry, target)


def _rendered_pdf_looks_usable(path: Path) -> bool:
    try:
        size = path.stat().st_size
    except OSError:
        return False
    if size < HTML_RENDER_MIN_BYTES:
        return False
    try:
        return path.read_bytes()[:5] == b"%PDF-"
    except OSError:
        return False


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


async def _page_wait(page: Page, delay_ms: int) -> None:
    if delay_ms <= 0:
        return
    wait_for_timeout = getattr(page, "wait_for_timeout", None)
    if callable(wait_for_timeout):
        await wait_for_timeout(delay_ms)
    else:
        await asyncio.sleep(delay_ms / 1000)


def _recipe_start_url(entry: ParishEntry, recipe_meta: dict, fallback_url: str) -> str:
    return str(
        recipe_meta.get("start_url")
        or entry.bulletin_page
        or entry.example_url
        or fallback_url
    ).strip()


def recipe_isolates_one_accordion_issue(recipe_meta: dict | None) -> bool:
    """An archive page whose recipe prints one isolated issue only.

    07/12/2026 Glencolmcille: the generic stale rescrape printed
    carrickonline's whole accordion (panel titles only) and called it this
    week's bulletin. Such pages may only be captured by their isolating step.
    """
    for step in (recipe_meta or {}).get("steps") or []:
        if isinstance(step, dict) and step.get("only_current_accordion"):
            return True
    return False


def _is_recipe_fallback_enabled(recipe_meta: dict, flag_name: str) -> bool:
    return not bool(recipe_meta.get(flag_name))


async def _try_force_html_to_pdf(
    entry: ParishEntry,
    url: str,
    dest: Path,
    browser: Browser,
    target: date,
    host_profile: dict,
) -> FetchResult | None:
    """
    Capture an HTML bulletin URL as PDF — never return a bare link if print works.
    Uses archive-aware navigation + content-region print.
    """
    key = entry.key
    from .report_quality import is_directory_html_result

    # An address/card page on a diocese site is not a parish newsletter.
    # Repeatedly printing these pages produced 140 false "downloads" in the
    # 15 November report. Block before launching Chromium.
    if is_directory_html_result({"url": url, "file_type": "html_render"}):
        print(f"  ⛔ {key}: refusing to print diocesan directory as newsletter: {url}")
        return None
    navigation_timeout_ms = int(host_profile.get("navigation_timeout_ms", PAGE_LOAD_TIMEOUT_MS))
    wait_after_load_ms = int(host_profile.get("wait_after_load_ms", 3000))
    context = await new_harvester_context(browser)
    page = await context.new_page()
    try:
        encoded = url.replace(" ", "%20")
        await page.goto(encoded, timeout=navigation_timeout_ms, wait_until="domcontentloaded")
        try:
            await page.wait_for_load_state("networkidle", timeout=min(navigation_timeout_ms, 12_000))
        except PlaywrightTimeoutError:
            pass
        if is_directory_html_result({"url": page.url, "file_type": "html_render"}):
            print(f"  ⛔ {key}: navigation reached diocesan directory, not a bulletin")
            return None

        async def _do_print(p: Page, d: Path) -> None:
            await _print_page_to_pdf(p, d)

        ok, mode = await capture_html_page_as_pdf(
            page,
            dest,
            target,
            print_pdf=_do_print,
            verify_pdf=_verify_bulletin_pdf,
            wait_ms=wait_after_load_ms,
        )
        if ok and _rendered_pdf_looks_usable(dest) and _is_real_pdf(dest, key, min_bytes=HTML_RENDER_MIN_BYTES):
            print(f"  📰 {key}: HTML captured as PDF ({mode})")
            return FetchResult(
                key=key,
                display_name=entry.display_name,
                status="ok",
                url=page.url or url,
                file_path=dest,
                file_type="html_render",
            )
    except ValueError as exc:
        # >4 pages — archive page without click step
        print(f"  ⚠️  {key}: HTML capture rejected — {exc}")
    except Exception as exc:
        print(f"  ↩️  {key}: HTML capture failed: {exc}")
    finally:
        if dest.exists() and not _is_real_pdf(dest, key, min_bytes=HTML_RENDER_MIN_BYTES):
            dest.unlink(missing_ok=True)
        try:
            await context.close()
        except Exception:
            pass
    return None


async def _try_direct_html_print(
    entry: "ParishEntry",
    target_url: str,
    dest: Path,
    browser: Browser,
    host_profile: dict,
    target: date,
) -> FetchResult | None:
    """Open a predicted HTML bulletin URL and print it to PDF for the mega bulletin."""
    return await _try_force_html_to_pdf(entry, target_url, dest, browser, target, host_profile)


async def _try_html_link_captures(
    entry: "ParishEntry",
    target_url: str,
    dest: Path,
    browser: Browser,
    host_profile: dict,
    target: date,
) -> FetchResult | None:
    """Capture HTML bulletin pages — never scrape sidebar PDFs on html_link parishes."""
    folder_url = entry.example_url or target_url
    if is_cloud_folder_url(folder_url):
        return FetchResult(
            key=entry.key,
            display_name=entry.display_name,
            status="error",
            url=folder_url,
            error=(
                "Cloud folder bulletin not found for this Sunday — open the folder in "
                "Parish Trainer, pick the dated PDF row (YY.MM.DD), Save PDF, and push recipe"
            ),
        )

    for capture_url in _scrape_seed_urls(entry, target_url):
        forced = await _try_force_html_to_pdf(
            entry, capture_url, dest, browser, target, host_profile
        )
        if forced is not None:
            return forced
    return FetchResult(
        key=entry.key,
        display_name=entry.display_name,
        status="error",
        url=entry.example_url or target_url,
        file_type="html_render",
        error="HTML bulletin could not be captured as PDF — re-train with print_to_pdf or crop",
    )


async def _render_page_to_pdf(page: Page, dest_path: str) -> bool:
    """Render the currently-loaded Playwright page to a PDF on disk."""
    try:
        await _print_page_to_pdf(page, Path(dest_path))
        return True
    except Exception as exc:
        print(f"  ⚠️  Warning: HTML render fallback failed: {exc}")
        return False


async def _download_image_bytes(url: str, page: Page | None = None) -> bytes:
    if page is not None:
        response = await page.request.get(url, timeout=PAGE_LOAD_TIMEOUT_MS)
        if not response.ok:
            raise RuntimeError(f"HTTP {response.status} downloading image from {url}")
        return await response.body()

    def _fetch() -> bytes:
        parsed = urlparse(url)
        scheme = (parsed.scheme or "").lower()
        # Local JPEGs (image-stack unit test) are file:// or a bare path.
        # The shared HTTP helper does IPv4 DNS/connect and is http/https only.
        if scheme == "file":
            # Windows file:///C:/… needs url2pathname (bare Path keeps a leading /).
            return Path(url2pathname(unquote(parsed.path))).read_bytes()
        if not scheme:
            return Path(url).read_bytes()
        if scheme in {"http", "https"}:
            timeout_s = PAGE_LOAD_TIMEOUT_MS / 1000
            hit = _fetch_bytes_with_retries(
                url,
                max_attempts=2,
                per_attempt_timeout_s=timeout_s,
                total_budget_s=timeout_s,
            )
            if not hit:
                raise RuntimeError(f"HTTP download failed for image {url}")
            return hit[0]
        request = Request(url, headers={"User-Agent": OUR_NAME})
        with urlopen(request, timeout=PAGE_LOAD_TIMEOUT_MS / 1000) as response:
            return response.read()

    return await asyncio.to_thread(_fetch)


async def _download_images_as_single_pdf(
    image_urls: list[str], dest_path: str, page: Page | None = None
) -> bool:
    """Download each image URL, decode with Pillow, assemble into a single
    multi-page PDF (one image per page, fit to A4). Returns True on success.
    If `page` is provided (Playwright page), use it to fetch images so cookies/
    referer/JS-set headers carry over. Falls back to plain requests otherwise.
    """
    try:
        from PIL import Image  # type: ignore[import]
    except ImportError:
        return False

    pages = []
    try:
        for url in image_urls:
            body = await _download_image_bytes(url, page=page)
            with Image.open(io.BytesIO(body)) as img:
                pages.append(_fit_image_to_a4_page(img))
        if not pages:
            return False
        pages[0].save(
            dest_path,
            save_all=True,
            append_images=pages[1:],
            format="PDF",
            resolution=150,
        )
        return True
    except Exception as exc:
        print(f"  ⚠️  Warning: multi-image PDF fallback failed: {exc}")
        return False


async def _find_bulletin_image_urls(page: Page) -> list[str]:
    raw_images = await page.eval_on_selector_all(
        "img",
        """
        (els) => els.map((el, index) => {
            const nearestMain = el.closest('article,main,[role="main"]');
            const src =
              el.currentSrc ||
              el.getAttribute('src') ||
              el.getAttribute('data-src') ||
              el.getAttribute('data-lazy-src') ||
              el.getAttribute('data-original') ||
              '';
            // Lazy-loaded images report naturalWidth/Height as 0 until
            // decoded — fall back to rendered box size / attributes so a
            // not-yet-loaded bulletin scan isn't dropped as "too small".
            let width = Number(el.naturalWidth || 0);
            let height = Number(el.naturalHeight || 0);
            if (!width || !height) {
              width = width || el.offsetWidth || Number(el.getAttribute('width') || 0);
              height = height || el.offsetHeight || Number(el.getAttribute('height') || 0);
            }
            return {
              index,
              src,
              alt: el.getAttribute('alt') || '',
              className: el.className || '',
              parentClass: el.parentElement ? (el.parentElement.className || '') : '',
              naturalWidth: width,
              naturalHeight: height,
              inMain: Boolean(nearestMain),
            };
        })
        """,
    )
    candidates: list[tuple[int, int, str]] = []
    seen: set[str] = set()
    preferred_tokens = ("bulletin", "newsletter", "page", "notice")
    for item in raw_images:
        if not isinstance(item, dict):
            continue
        src = str(item.get("src", "")).strip()
        if not src or src.startswith("data:"):
            continue
        resolved = urljoin(page.url, src)
        lower = resolved.lower()
        if lower in seen or lower.endswith(".svg") or "image/svg+xml" in lower:
            continue
        width = int(item.get("naturalWidth") or 0)
        height = int(item.get("naturalHeight") or 0)
        long_side = max(width, height)
        short_side = min(width, height)
        # A4 scans are ~595x841 — matches the threshold already used by
        # replay._find_stacked_bulletin_image_urls (550/500). The old 800/600
        # cutoff excluded genuine A4 bulletin scans (595 < 600).
        if long_side < 550 or short_side < 500:
            continue
        score = 0
        haystack = " ".join(
            str(item.get(field, "")).lower() for field in ("src", "alt", "className", "parentClass")
        )
        if any(token in haystack for token in preferred_tokens):
            score += 2
        if bool(item.get("inMain")):
            score += 1
        seen.add(lower)
        candidates.append((score, int(item.get("index") or 0), resolved))
    candidates.sort(key=lambda item: (-item[0], item[1]))
    return [url for _score, _idx, url in candidates[:30]]


async def _find_pdfemb_url(page: Page) -> str | None:
    links = await page.eval_on_selector_all(
        "a.pdfemb-viewer[href]",
        "(els) => els.map(el => el.getAttribute('href')).filter(Boolean)",
    )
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
        resolved = _unwrap_docs_viewer_url(urljoin(page.url, href.strip()))
        lower = resolved.lower()
        if not (lower.endswith(".pdf") or ".pdf" in lower):
            continue
        if _is_non_bulletin_url(resolved):
            continue
        candidates.append(resolved)
    if not candidates:
        return None
    from harvester.replay import _score_bulletin_url
    ranked = sorted(
        enumerate(candidates),
        key=lambda item: (_score_bulletin_url(item[1]), -item[0]),
        reverse=True,
    )
    return ranked[0][1]


def _disallow_non_bulletin_url(url: str) -> str | None:
    """Return an error message when *url* is clearly not a parish bulletin."""
    if not url or not _is_non_bulletin_url(url):
        return None
    return f"Downloaded admin/non-bulletin document — not a weekly bulletin: {url}"


def _unwrap_docs_viewer_url(url: str) -> str:
    """Extract the real file URL from a Google Docs viewer URL when present."""
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    if "docs.google.com" not in host:
        return url
    if "viewer" not in parsed.path and "viewerng" not in parsed.path:
        return url
    raw = parse_qs(parsed.query).get("url", [""])[0].strip()
    return unquote(raw) if raw else url


def _target_date_tokens(target: date) -> list[str]:
    """Return date tokens that commonly appear in bulletin URLs/titles."""
    month = target.strftime("%B")
    mon_abbr = target.strftime("%b")
    dd = f"{target.day:02d}"
    mm = f"{target.month:02d}"
    yy = f"{target.year % 100:02d}"
    yyyy = f"{target.year}"
    return [
        f"{dd}{mm}{yy}",
        f"{dd}{mm}{yyyy}",
        f"{yyyy}-{mm}-{dd}",
        f"{yyyy}{mm}{dd}",
        f"{target.day}-{target.month}-{yy}",
        f"{target.day}-{target.month:02d}-{yy}",
        f"{target.day}-{month.lower()}-{yyyy}",
        f"{target.day}{month.lower()}{yyyy}",
        f"{target.day}{mon_abbr.lower()}{yyyy}",
        format_cloud_folder_label(target, with_pdf=True),
        format_cloud_folder_label(target, with_pdf=False),
    ]


def _extract_candidate_date(text: str) -> date | None:
    """Extract a plausible date from bulletin link text/URL."""
    parsed = extract_date_from_string(text)
    if parsed:
        return parsed
    return extract_date_from_slug(text)


def _candidate_score(
    target: date,
    url: str,
    label: str,
    idx: int,
) -> tuple[int, int, int, int, int]:
    """Ranking key: this-week match > recency > top-of-page."""
    raw = f"{unquote(url)} {label}".lower()
    tokens = _target_date_tokens(target)
    has_target_token = any(tok in raw for tok in tokens)

    candidate_date = _extract_candidate_date(raw)
    week_start = target - timedelta(days=6)
    in_current_week = (
        candidate_date is not None and week_start <= candidate_date <= target
    )
    not_known_stale = 1 if (candidate_date is None or in_current_week) else 0
    recency = candidate_date.toordinal() if candidate_date else -1
    return (
        1 if has_target_token else 0,
        1 if in_current_week else 0,
        not_known_stale,
        recency,
        -idx,
    )


async def _download_candidate(
    url: str,
    dest: Path,
    browser: Browser,
    navigation_timeout_ms: int = PAGE_LOAD_TIMEOUT_MS,
) -> str:
    """Download a scraped candidate URL and return the output file type."""
    encoded = url.replace(" ", "%20")
    if _is_docx_url(url):
        await _download_docx_as_pdf(encoded, dest, browser, timeout_ms=navigation_timeout_ms)
        file_type = "docx_to_pdf"
    else:
        await _download_pdf(encoded, dest, browser, timeout_ms=navigation_timeout_ms)
        file_type = "pdf"
    if dest.exists():
        _verify_bulletin_pdf(dest)
    return file_type


async def _try_cloud_folder_pick(
    page: Page,
    target: date,
    dest: Path,
    browser: Browser,
    navigation_timeout_ms: int,
) -> tuple[str, str] | None:
    """Click the dated YY.MM.DD row on a Drive/OneDrive folder listing."""
    if not is_cloud_folder_url(page.url):
        return None
    try:
        row_texts = [str(row.get("text") or "") for row in await _drive_folder_rows(page)]
        if listing_looks_like_year_folders(row_texts):
            await _open_drive_year_folder(page, target.year, navigation_timeout_ms)
    except Exception as exc:
        print(f"  ↩️  Cloud year folder {target.year} not opened: {exc}")
        return None
    label = format_cloud_folder_label(target, with_pdf=True)
    last_err = ""
    pick_labels = [label]
    newest = newest_yy_mm_dd_label(
        [str(row.get("text") or "") for row in await _drive_folder_rows(page)]
    )
    if newest and newest not in pick_labels:
        pick_labels.append(newest)
    for pick_label in pick_labels:
        selectors = (
            cloud_folder_selector_candidates(target)
            if pick_label == label
            else [
                f'[role="row"]:has-text("{pick_label}")',
                f'[role="gridcell"]:has-text("{pick_label}")',
            ]
        )
        for sel in selectors:
            try:
                locator = page.locator(sel).first
                await locator.wait_for(state="visible", timeout=min(navigation_timeout_ms, 12_000))
                await locator.click(timeout=navigation_timeout_ms)
                try:
                    await page.wait_for_load_state("domcontentloaded", timeout=3_000)
                except PlaywrightTimeoutError:
                    pass
                await _page_wait(page, 1500)
                file_type = await _download_candidate(
                    page.url,
                    dest,
                    browser,
                    navigation_timeout_ms=navigation_timeout_ms,
                )
                if dest.exists() and _is_real_pdf(dest, ""):
                    return page.url, file_type
            except Exception as exc:
                last_err = str(exc)
                continue
    if last_err:
        print(f"  ↩️  Cloud folder pick failed for {label}: {last_err}")
    return None


def _scrape_seed_urls(
    entry: ParishEntry, target_url: str, *, with_generic_flag: bool = False
) -> "list[str] | list[tuple[str, bool]]":
    """Generate candidate pages to scrape for bulletin links.

    When *with_generic_flag* is set, returns ``(url, is_generic)`` pairs —
    "generic" seeds are the domain root and the guessed URL's parent
    directory, blind last-resort fallbacks with no reason to believe they
    contain the bulletin itself (unlike bulletin_page/target_url/example_url,
    which a human or the date-pattern guess specifically pointed at). Callers
    that render a page as a last-resort PDF (html_render fallback) should
    skip that render for generic seeds — see the has_dated/is_bare_homepage
    guards in ``_scrape_and_download``, which cover bulletin_page and the
    domain root but not other generic fallbacks like the parent directory.
    """
    seeds: list[tuple[str, bool]] = []
    # The trained "# page:" bulletin listing (entry.bulletin_page) is the most
    # authoritative seed when set — it's the page a human pointed the fetcher
    # at specifically to find the current bulletin link, as opposed to the
    # date-guessed target_url (which 404s whenever the parish skips a week or
    # changes naming) or the original training-time example_url (which is
    # itself just one specific past week's URL, not a listing). Without this,
    # a parish whose predicted URL 404s falls back to only the guessed URL,
    # the stale training-time URL, the domain root, and the guessed URL's
    # parent directory — never the actual bulletin listing page — so a
    # genuinely still-working site can silently serve months-old cached
    # content or fail outright instead of finding the real newest bulletin
    # (found 2026-08-10, sacredheartparishbelfast: bulletin_page was set to
    # .../Parish-Bulletins/, which lists newsletters up to 26th July, but was
    # never tried).
    if entry.bulletin_page:
        seeds.append((entry.bulletin_page, False))
    if entry.content_type == "html_link":
        seeds.append((entry.example_url, False))
    else:
        seeds.append((target_url, False))
        seeds.append((entry.example_url, False))

    for src in [target_url, entry.example_url]:
        parsed = urlparse(src)
        if not parsed.scheme or not parsed.netloc:
            continue
        root = f"{parsed.scheme}://{parsed.netloc}/"
        seeds.append((root, True))
        path = parsed.path or "/"
        if "/" in path.strip("/"):
            parent = path.rsplit("/", 1)[0] + "/"
            seeds.append((f"{parsed.scheme}://{parsed.netloc}{parent}", True))

    deduped: list[tuple[str, bool]] = []
    seen: set[str] = set()
    for url, is_generic in seeds:
        k = url.strip()
        if not k or k in seen:
            continue
        seen.add(k)
        deduped.append((k, is_generic))
    if with_generic_flag:
        return deduped
    return [url for url, _is_generic in deduped]


async def _scrape_and_download(
    entry: ParishEntry,
    target: date,
    scrape_url: str,
    dest: Path,
    browser: Browser,
    recipe_meta: dict | None = None,
    host_profile: dict | None = None,
    allow_html_render: bool = True,
) -> FetchResult:
    """Scrape a page for bulletin document links and download the best match."""
    context = await new_harvester_context(browser)
    page = await context.new_page()
    key = entry.key
    last_err = "No downloadable bulletin links found"
    recipe_meta = recipe_meta or {}
    host_profile = host_profile or _get_host_profile(scrape_url)
    navigation_timeout_ms = int(host_profile.get("navigation_timeout_ms", PAGE_LOAD_TIMEOUT_MS))
    wait_after_load_ms = int(host_profile.get("wait_after_load_ms", 1500))
    try:
        await page.goto(
            scrape_url.replace(" ", "%20"),
            timeout=navigation_timeout_ms,
            wait_until="domcontentloaded",
        )
        try:
            await page.wait_for_load_state("networkidle", timeout=min(navigation_timeout_ms, 5_000))
        except PlaywrightTimeoutError:
            pass
        await _page_wait(page, wait_after_load_ms)

        dropfiles_pick = await _try_joomla_dropfiles_click_download(
            page, dest, navigation_timeout_ms
        )
        if dropfiles_pick and _is_real_pdf(dest, key):
            source_url, file_type = dropfiles_pick
            return FetchResult(
                key=key,
                display_name=entry.display_name,
                status="ok",
                url=source_url,
                file_path=dest,
                file_type=file_type,
            )
        if dest.exists() and not _is_real_pdf(dest, key):
            dest.unlink(missing_ok=True)

        if is_cloud_folder_url(page.url):
            picked = await _try_cloud_folder_pick(
                page, target, dest, browser, navigation_timeout_ms
            )
            if picked:
                source_url, file_type = picked
                return FetchResult(
                    key=key,
                    display_name=entry.display_name,
                    status="ok",
                    url=source_url,
                    file_path=dest,
                    file_type=file_type,
                )

        preferred_pdfemb = await _find_pdfemb_url(page)
        if preferred_pdfemb:
            try:
                file_type = await _download_candidate(
                    preferred_pdfemb,
                    dest,
                    browser,
                    navigation_timeout_ms=navigation_timeout_ms,
                )
                if _is_real_pdf(dest, key):
                    return FetchResult(
                        key=key,
                        display_name=entry.display_name,
                        status="ok",
                        url=preferred_pdfemb,
                        file_path=dest,
                        file_type=file_type,
                    )
            except Exception as exc:
                last_err = str(exc)
                print(f"  ↩️  {key}: pdfemb candidate failed {preferred_pdfemb}: {last_err}")
            finally:
                if dest.exists() and not _is_real_pdf(dest, key):
                    dest.unlink(missing_ok=True)

        # Check iframes for direct PDF sources before generic link scanning.
        iframe_pdf_url = await _find_iframe_pdf_url(page)
        if iframe_pdf_url:
            try:
                file_type = await _download_candidate(
                    iframe_pdf_url,
                    dest,
                    browser,
                    navigation_timeout_ms=navigation_timeout_ms,
                )
                if _is_real_pdf(dest, key):
                    return FetchResult(
                        key=key,
                        display_name=entry.display_name,
                        status="ok",
                        url=iframe_pdf_url,
                        file_path=dest,
                        file_type=file_type,
                    )
            except Exception as exc:
                last_err = str(exc)
                print(f"  ↩️  {key}: iframe PDF candidate failed {iframe_pdf_url}: {last_err}")
            finally:
                if dest.exists() and not _is_real_pdf(dest, key):
                    dest.unlink(missing_ok=True)

        candidates: list[tuple[str, str, int]] = []
        seen_urls: set[str] = set()
        idx = 0

        async def _collect(selector: str, attr: str, include_text: bool = False) -> None:
            nonlocal idx
            elements = await page.query_selector_all(selector)
            for el in elements:
                raw = (await el.get_attribute(attr) or "").strip()
                if not raw:
                    continue
                resolved = _unwrap_docs_viewer_url(urljoin(page.url, raw))
                if not _looks_like_document_link(resolved):
                    continue
                norm = resolved.lower()
                if norm in seen_urls:
                    continue
                seen_urls.add(norm)
                label = ""
                if include_text:
                    try:
                        label = (await el.inner_text() or "").strip()
                    except PlaywrightError:
                        label = ""
                candidates.append((resolved, label, idx))
                idx += 1

        await _collect("a[href]", "href", include_text=True)
        await _collect("iframe[src]", "src")
        await _collect("embed[src]", "src")
        await _collect("object[data]", "data")

        page_url_unwrapped = _unwrap_docs_viewer_url(page.url)
        if _looks_like_document_link(page_url_unwrapped):
            candidates.insert(0, (page_url_unwrapped, "", -1))

        # Prevent stale downloads: if dated links exist and none match this week, fail.
        week_start = target - timedelta(days=6)
        dated = [
            _extract_candidate_date(f"{unquote(u)} {t}".lower())
            for u, t, _ in candidates
        ]
        has_dated = any(d is not None for d in dated)
        has_current_week = any(d is not None and week_start <= d <= target for d in dated)
        has_undated = any(d is None for d in dated)
        has_target_token = any(
            _candidate_score(target, u, t, i)[0] == 1 for u, t, i in candidates
        )
        if has_dated and not has_undated and not (has_current_week or has_target_token):
            return FetchResult(
                key=key,
                display_name=entry.display_name,
                status="error",
                url=scrape_url,
                error="Only stale dated bulletin links found on page",
            )

        ranked = sorted(
            candidates,
            key=lambda c: _candidate_score(target, c[0], c[1], c[2]),
            reverse=True,
        )

        for candidate_url, _label, _i in ranked:
            try:
                file_type = await _download_candidate(
                    candidate_url,
                    dest,
                    browser,
                    navigation_timeout_ms=navigation_timeout_ms,
                )
                if _is_real_pdf(dest, key):
                    return FetchResult(
                        key=key,
                        display_name=entry.display_name,
                        status="ok",
                        url=candidate_url,
                        file_path=dest,
                        file_type=file_type,
                    )
            except Exception as exc:
                last_err = str(exc)
                print(f"  ↩️  {key}: scraped candidate failed {candidate_url}: {last_err}")
            finally:
                if dest.exists() and not _is_real_pdf(dest, key):
                    dest.unlink(missing_ok=True)

        # If this page listed dated bulletin links but none of them could
        # actually be downloaded as a real PDF, it's a listing/archive index
        # page, not the bulletin itself — grabbing a generic image/render
        # fallback from it would silently report success with the wrong
        # document (found 2026-08-10, sacredheartparishbelfast: bulletin_page
        # listed 30 dated links, none downloadable that week, and the
        # html_render fallback happily "captured" the archive listing page
        # itself, cookie banner and all, as if it were that week's bulletin).
        is_bare_homepage = urlparse(page.url).path in ("", "/")
        skip_generic_fallbacks = (
            has_dated or is_bare_homepage
        ) and _is_recipe_fallback_enabled(recipe_meta, "disable_html_render_fallback")

        if not skip_generic_fallbacks and _is_recipe_fallback_enabled(
            recipe_meta, "disable_image_pdf_fallback"
        ):
            image_urls = await _find_bulletin_image_urls(page)
            if image_urls and await _download_images_as_single_pdf(image_urls, str(dest), page=page):
                if _is_real_pdf(dest, key):
                    try:
                        _verify_bulletin_pdf(dest)
                        return FetchResult(
                            key=key,
                            display_name=entry.display_name,
                            status="ok",
                            url=image_urls[0],
                            file_path=dest,
                            file_type="image_to_pdf",
                        )
                    except Exception as exc:
                        last_err = str(exc)
                dest.unlink(missing_ok=True)

        if skip_generic_fallbacks:
            return FetchResult(
                key=key,
                display_name=entry.display_name,
                status="error",
                url=scrape_url,
                error=(
                    "Dated bulletin links found but none downloaded — refusing to "
                    "treat the listing page itself as the bulletin"
                    if has_dated
                    else "Only the bare homepage was reachable — refusing to treat it as the bulletin"
                ),
            )

        if is_cloud_folder_url(page.url or scrape_url):
            return FetchResult(
                key=key,
                display_name=entry.display_name,
                status="error",
                url=page.url or scrape_url,
                error=(
                    "Cloud folder listing is not a bulletin — open the year "
                    "folder and download the dated PDF"
                ),
            )

        # Generic last-resort seeds (domain root / parent directory — see
        # _scrape_seed_urls) are blind guesses with no reason to be the
        # bulletin itself; only render-as-fallback for seeds a human or the
        # date-pattern guess specifically pointed at (bulletin_page,
        # target_url, example_url).
        if allow_html_render and _is_recipe_fallback_enabled(recipe_meta, "disable_html_render_fallback"):
            if await _render_page_to_pdf(page, str(dest)) and _rendered_pdf_looks_usable(dest):
                try:
                    _verify_bulletin_pdf(dest)
                    return FetchResult(
                        key=key,
                        display_name=entry.display_name,
                        status="ok",
                        url=page.url or scrape_url,
                        file_path=dest,
                        file_type="html_render",
                    )
                except Exception as exc:
                    last_err = str(exc)
            dest.unlink(missing_ok=True)

        return FetchResult(
            key=key,
            display_name=entry.display_name,
            status="error",
            url=scrape_url,
            error=last_err,
        )
    finally:
        try:
            await context.close()
        except Exception:
            pass


def _verify_bulletin_pdf(dest: Path, *, max_pages: int | None = None) -> None:
    """Check that a downloaded PDF does not exceed the page ceiling.

    Deletes *dest* and raises ``ValueError`` when the page count is too high so
    that the caller's normal cleanup/retry logic treats the file as a failure.
    Silently returns when the PDF cannot be opened — ``_is_real_pdf`` will
    catch corrupt files separately.
    """
    page_limit = MAX_BULLETIN_PAGES if max_pages is None else int(max_pages)
    try:
        reader = PdfReader(str(dest))
        page_count = len(reader.pages)
    except Exception:
        return  # unreadable — let _is_real_pdf handle it

    if page_count > page_limit:
        dest.unlink(missing_ok=True)
        raise ValueError(
            f"❌ Too many pages: {page_count} pages (max {page_limit})"
        )
    print(f"  Verifying pages... {page_count} pages ✓")


def _reject_if_oversized(dest: Path) -> None:
    """Guard against files that slipped past the pre-download HEAD size check
    (e.g. the server didn't send a Content-Length header) — deletes and
    raises so the caller's normal failure handling takes over."""
    try:
        size_bytes = dest.stat().st_size
    except OSError:
        return
    if size_bytes > MAX_BULLETIN_SIZE_MB * 1_000_000:
        dest.unlink(missing_ok=True)
        raise ValueError(
            f"❌ File too large: {size_bytes / 1_000_000:.1f} MB (max {MAX_BULLETIN_SIZE_MB} MB)"
        )


async def _download_pdf(
    url: str,
    dest: Path,
    browser: Browser,
    timeout_ms: int = PAGE_LOAD_TIMEOUT_MS,
) -> None:
    """Download a PDF via a headless page."""
    # Convert Google Drive viewer links to direct-download URLs
    url = _rewrite_gdrive_url(url)

    context = await new_harvester_context(browser)
    try:
        # Pre-download size check via HEAD request
        try:
            size_page = await context.new_page()
            head_resp = await size_page.request.head(url, timeout=timeout_ms)
            content_length = head_resp.headers.get("content-length")
            if content_length:
                size_bytes = int(content_length)
                size_mb = size_bytes / 1_000_000
                if size_bytes > MAX_BULLETIN_SIZE_MB * 1_000_000:
                    raise ValueError(
                        f"❌ File too large: {size_mb:.1f} MB (max {MAX_BULLETIN_SIZE_MB} MB)"
                    )
                print(f"  Checking file size... {size_mb:.1f} MB ✓")
            await size_page.close()
        except ValueError:
            raise
        except Exception:
            pass  # HEAD not supported or other error — proceed with download

        # Attempt 1: navigate and expect a file download (Content-Disposition: attachment)
        _nav_response = None
        try:
            async with context.expect_download(timeout=timeout_ms) as dl_info:
                page = await context.new_page()
                _nav_response = await page.goto(
                    url, timeout=timeout_ms, wait_until="commit"
                )
            download = await dl_info.value
            await download.save_as(dest)
            _reject_if_oversized(dest)
            return
        except ValueError:
            raise
        except Exception:
            pass

        # Attempt 2: capture PDF bytes from the navigation response body.
        # Handles servers (e.g. Three Patrons) that serve the PDF inline
        # rather than as an attachment download.
        if _nav_response is not None:
            try:
                body = await _nav_response.body()
                if _is_pdf_content(body):
                    dest.write_bytes(body)
                    _reject_if_oversized(dest)
                    return
            except ValueError:
                raise
            except Exception:
                pass

        # Attempt 3: direct HTTP request fallback
        page = await context.new_page()
        response = await page.request.get(url, timeout=timeout_ms)
        if response.ok:
            body = await response.body()
            # Accept the body if it is a valid PDF regardless of reported content-type
            if _is_pdf_content(body):
                dest.write_bytes(body)
                _reject_if_oversized(dest)
                return
            content_type = response.headers.get("content-type", "")
            if "text/html" in content_type:
                raise RuntimeError(
                    f"Server returned HTML instead of a PDF for {url}"
                )
            dest.write_bytes(body)
            _reject_if_oversized(dest)
        else:
            raise RuntimeError(f"HTTP {response.status} for {url}")
    except _TargetClosedError:
        raise
    finally:
        try:
            await context.close()
        except Exception:
            pass


async def _download_docx_as_pdf(
    url: str,
    dest: Path,
    browser: Browser,
    timeout_ms: int = PAGE_LOAD_TIMEOUT_MS,
) -> None:
    """Download a .docx file and convert it to PDF via LibreOffice or python-docx."""
    context = await new_harvester_context(browser)
    try:
        page = await context.new_page()
        response = await page.request.get(url, timeout=timeout_ms)
        if not response.ok:
            raise RuntimeError(f"HTTP {response.status} downloading DOCX from {url}")
        docx_bytes = await response.body()
    finally:
        try:
            await context.close()
        except Exception:
            pass

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        docx_file = tmp_path / "bulletin.docx"
        docx_file.write_bytes(docx_bytes)

        # Try LibreOffice conversion first
        try:
            result = subprocess.run(
                ["libreoffice", "--headless", "--convert-to", "pdf",
                 "--outdir", str(tmp_path), str(docx_file)],
                capture_output=True, timeout=60,
            )
            pdf_out = tmp_path / "bulletin.pdf"
            if result.returncode == 0 and pdf_out.exists():
                dest.write_bytes(pdf_out.read_bytes())
                return
        except (FileNotFoundError, subprocess.TimeoutExpired):
            print("  ℹ️  LibreOffice not available or timed out; falling back to python-docx converter")

        # Fallback: python-docx + reportlab
        try:
            import docx as _docx  # type: ignore[import]
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.lib.units import cm
            from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

            doc = _docx.Document(str(docx_file))
            text_lines = [p.text for p in doc.paragraphs if p.text.strip()]
            text = "\n".join(text_lines)
            if not text.strip():
                raise RuntimeError("DOCX has no text content")

            styles = getSampleStyleSheet()
            pdf_doc = SimpleDocTemplate(
                str(dest), pagesize=A4,
                topMargin=2 * cm, bottomMargin=2 * cm,
                leftMargin=2.5 * cm, rightMargin=2.5 * cm,
            )
            story = []
            for line in text.split("\n"):
                line = line.strip()
                if not line:
                    story.append(Spacer(1, 0.2 * cm))
                    continue
                safe = line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                try:
                    story.append(Paragraph(safe, styles["Normal"]))
                except Exception:
                    pass
            pdf_doc.build(story)
            return
        except ImportError:
            pass

        raise RuntimeError(
            f"Could not convert DOCX to PDF for {url} — "
            "LibreOffice not installed and python-docx fallback failed"
        )


async def _download_image_as_pdf(
    url: str,
    dest: Path,
    browser: Browser,
    timeout_ms: int = PAGE_LOAD_TIMEOUT_MS,
) -> None:
    """Download a JPEG/PNG image and convert it to a single-page PDF."""
    from PIL import Image  # type: ignore[import]

    context = await new_harvester_context(browser)
    try:
        page = await context.new_page()
        response = await page.request.get(url, timeout=timeout_ms)
        if not response.ok:
            raise RuntimeError(f"HTTP {response.status} downloading image from {url}")
        img_bytes = await response.body()
    finally:
        try:
            await context.close()
        except Exception:
            pass

    img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    img.save(str(dest), "PDF", resolution=150)


async def _fetch_from_manual_override(
    entry: ParishEntry,
    override: dict[str, str],
    dest: Path,
    browser: Browser,
    target: date,
    host_profile: dict,
) -> FetchResult:
    """Fetch a bulletin using an explicit operator override URL."""
    url = override.get("url", "").strip()
    override_type = override.get("type", "download").strip().lower()
    encoded_url = normalize_document_url(url.replace(" ", "%20"))

    if override_type in {"html", "html_link"}:
        printed = await _try_force_html_to_pdf(
            entry, url, dest, browser, target, host_profile
        )
        if printed is not None:
            return printed
        raise RuntimeError("Manual HTML override could not be printed to PDF")

    if override_type == "docx" or encoded_url.lower().endswith(".docx"):
        await _download_docx_as_pdf(encoded_url, dest, browser)
        file_type = "docx_to_pdf"
    elif override_type == "image" or encoded_url.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
        await _download_image_as_pdf(encoded_url, dest, browser)
        file_type = "image_to_pdf"
    else:
        await _download_pdf(encoded_url, dest, browser)
        file_type = "pdf"

    if not _is_real_pdf(dest, entry.key):
        raise RuntimeError("Manual override download did not produce a valid PDF")

    return FetchResult(
        key=entry.key,
        display_name=entry.display_name,
        status="ok",
        url=url,
        file_path=dest,
        file_type=file_type,
    )


_RECIPE_TERMINAL_ACTIONS = frozenset(
    {"download", "image_stack", "print_to_pdf", "crop_screenshot", "image"}
)


def _is_placeholder_recipe(recipe_meta: dict | None) -> bool:
    """True for auto-seeded or stub recipes that must not block URL prediction."""
    if not isinstance(recipe_meta, dict):
        return True
    if recipe_meta.get("placeholder") or recipe_meta.get("auto_generated"):
        return True
    # Some site_types are a fully trained, working recipe even though they
    # only need a single "goto <listing/asset url>" step — the real
    # discovery/download logic lives entirely in replay.py, dispatched
    # purely off site_type, never off step count/shape:
    #   - waf_retry_wordpress: plain-HTTP-retry scrape past a probabilistic
    #     WAF (_try_waf_retry_wordpress_bulletin).
    #   - naomhfionan_numbered_pdf: predicted-URL fetch of an unchallenged
    #     asset path past a Cloudflare-challenged listing page
    #     (_try_naomhfionan_predicted_pdf).
    #   - wp_json_newest_post_images: WP.com public-api / RSS / predicted
    #     Sunday post, then stack page images (St Teresa's Glen Road).
    # Without this exemption a transient failure on either path would
    # incorrectly fall through to legacy scrape/URL-guess fallbacks (which
    # face the exact same block, just less reliably) instead of surfacing a
    # clean "genuinely down right now" error.
    if str(recipe_meta.get("site_type") or "").strip().lower() in {
        "waf_retry_wordpress",
        "naomhfionan_numbered_pdf",
        "http_scrape_newest_pdf",
        "http_scrape_newest_html",
        "predicted_dated_pdf",
        "wp_json_newest_media",
        "wp_json_newest_post_images",
        "http_scrape_newest_images",
        "archive_pdf_with_printed_date",
        "verified_listing_image",
        "verified_listing_pdf",
        "http_wrapper_title_pdf",
    }:
        return False
    steps = recipe_meta.get("steps")
    if not isinstance(steps, list) or not steps:
        return True
    for step in steps:
        if not isinstance(step, dict):
            continue
        if step.get("captured_url") == "no_bulletin":
            return True
    actions = [
        str(step.get("action") or "").strip().lower()
        for step in steps
        if isinstance(step, dict)
    ]
    if any(action in _RECIPE_TERMINAL_ACTIONS for action in actions):
        return False
    if any(
        str(step.get("action") or "").strip().lower() == "click"
        and str(step.get("selector") or "").strip()
        for step in steps
        if isinstance(step, dict)
    ):
        # A real click step with a real selector is a trained interaction
        # (e.g. a Joomla Dropfiles cloud-icon click that triggers a file
        # download directly) — not an auto-seeded/stub placeholder.
        return False
    if len(actions) == 1 and actions[0] == "goto":
        url = (
            str(steps[0].get("url") or recipe_meta.get("start_url") or "")
            .strip()
            .lower()
        )
        if url.split("?")[0].endswith(".pdf"):
            return False
        if "drive.usercontent.google.com/download" in url:
            return False
    return True


def _trained_recipe_exists(recipe_path: Path, recipe_meta: dict) -> bool:
    if not recipe_path.exists():
        return False
    if _is_placeholder_recipe(recipe_meta):
        return False
    steps = recipe_meta.get("steps") if isinstance(recipe_meta, dict) else None
    return isinstance(steps, list) and len(steps) > 0


def _legacy_fallbacks_enabled(recipe_path: Path, recipe_meta: dict) -> bool:
    """Pattern H and scrape fallbacks — only when no trained recipe."""
    return not _trained_recipe_exists(recipe_path, recipe_meta)


def _load_recipe_metadata(recipe_path: Path) -> dict:
    try:
        data = json.loads(recipe_path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def freshness_after_unknown_url(url: str, dest: Path, target: date) -> FreshnessVerdict:
    """URL date, unless the PDF heading is this week or older than the link.

    An older date inside the PDF must not replace a newer date in the link.
    Undated URLs stay unknown unless the body heading is stale or the text
    only mentions ancient years. The server's upload clock is not the
    printed Sunday. Raphoe parish was left out because the Drive file was
    uploaded on a Monday.
    """
    from .bulletin_freshness import (
        _palmerstown_weekend_issue,
        issue_date_verdict,
        pdf_body_heading_verdict,
        read_pdf_page_texts,
        saved_bulletin_issue_date,
        verdict_for_extracted_date,
    )
    from urllib.parse import unquote, urlparse
    import re

    verdict = check_bulletin_freshness(url, target) if (url or "").strip() else FreshnessVerdict(
        status="unknown", reason="no_date_in_url"
    )
    if not dest.exists():
        return verdict
    # The recurring St Philomena layout proves its own issue week, even
    # when the WordPress filename has the wrong month. No forward grace:
    # a proved next-Sunday issue must wait for that Sunday.
    if urlparse(url or "").hostname in {"palmerstownparish.com", "www.palmerstownparish.com"}:
        printed = _palmerstown_weekend_issue(read_pdf_page_texts(dest, max_pages=2))
        if printed is not None:
            if printed == target:
                return verdict_for_extracted_date(printed, target)
            return FreshnessVerdict(
                status="stale",
                extracted_date=printed,
                reason="date_ahead_of_target" if printed > target else "date_behind_of_target",
                days_from_target=(printed - target).days,
            )
    body_verdict = pdf_body_heading_verdict(dest, target, url=url or None)
    # Image-only newsletters named page-0-1.jpg have no issue date in the
    # filename. The upload folder's first-of-month fallback is NOT the printed
    # Sunday (Ballymote 15 Nov was incorrectly rejected as 1 Nov). Only an
    # actual first-page OCR issue stamp may override that stale URL date.
    # No guess and no blanket first-of-month freshness exception.
    basename = unquote(urlparse(url or "").path).rsplit("/", 1)[-1]
    page_scan = bool(re.fullmatch(r"page[-_]?[0-9]+(?:[-_][0-9]+)*\.(?:jpe?g|png|webp)", basename, re.I))
    if page_scan and verdict.reason == "upload_folder_matches_target_month":
        # The global URL heuristic permits undated monthly uploads, but for
        # numbered scans we have an OCR-able first page: never invent a
        # Sunday date from the month alone.
        from .bulletin_freshness import extract_bulletin_date
        folder_date = extract_bulletin_date(url)
        if folder_date is not None:
            verdict = verdict_for_extracted_date(folder_date, target)
    if body_verdict is None and verdict.status == "stale" and page_scan:
        printed_date, date_method = saved_bulletin_issue_date(dest, target=target, url=None)
        if printed_date is not None and date_method == "ocr":
            body_verdict = verdict_for_extracted_date(printed_date, target)

    # Some parishes issue a weekly bulletin on the previous Sunday but include
    # this target Sunday's Mass schedule. Keep that issue only when its printed
    # date is within seven days and the saved PDF proves the target Sunday and
    # a Mass time. Applying this here matters because the in-fetch stale retry
    # runs before the later safety-net gate.
    if (
        body_verdict is not None
        and body_verdict.status == "stale"
        and body_verdict.extracted_date is not None
        and _issue_schedule_covers_target_sunday(
            dest, target, body_verdict.extracted_date
        )
    ):
        issue_date = body_verdict.extracted_date
        return FreshnessVerdict(
            status="fresh",
            extracted_date=issue_date,
            reason="previous_sunday_issue_contains_target_schedule",
            days_from_target=(issue_date - target).days,
        )

    return issue_date_verdict(verdict, body_verdict)


def _retry_pdf_still_stale(url: str, dest: Path, target: date) -> bool:
    """True when a stale-recovery candidate is still not this week's PDF.

    URL-only checks are not enough: Ardara's Oct slug with a Sept print was
    accepted on retry (08/10/2026) because ``check_bulletin_freshness`` saw
    fresh while the body was still 13/09.
    """
    pdf_path = dest
    if not pdf_path.exists():
        return True
    return freshness_after_unknown_url(url, pdf_path, target).status == "stale"


async def _stale_rescue_from_discovery(
    result: FetchResult,
    entry: ParishEntry,
    target: date,
    dest: Path,
    recipe_meta: dict,
) -> FetchResult | None:
    from .discovery_fallback import fetch_verified_discovery_pdf

    alt = dest.with_name(dest.stem + ".discovery.pdf")
    try:
        found_url = await asyncio.to_thread(
            fetch_verified_discovery_pdf,
            entry.key,
            target,
            [
                str(recipe_meta.get("start_url") or ""),
                str(result.url or ""),
                str(getattr(entry, "bulletin_page", "") or ""),
                str(getattr(entry, "website", "") or ""),
            ],
            alt,
        )
        if (
            found_url
            and alt.exists()
            and _is_real_pdf(alt, entry.key, max_pages=recipe_max_bulletin_pages(recipe_meta))
            and not _retry_pdf_still_stale(found_url, alt, target)
        ):
            os.replace(alt, dest)
            print(f"  ✅ {entry.key}: batch discovery replaced the stale file with this week's")
            return FetchResult(
                key=entry.key,
                display_name=entry.display_name,
                status="ok",
                url=found_url,
                file_path=dest,
                file_type="pdf",
                diagnosis={
                    "recovery": "batch_discovery_after_stale",
                    "stale_url": result.url or "",
                },
            )
    except Exception as exc:  # best effort; never lose the stale verdict
        print(f"  ↩️  {entry.key}: discovery rescue skipped ({type(exc).__name__})")
    finally:
        alt.unlink(missing_ok=True)
    return None


async def _recover_stale_bulletin(
    result: FetchResult,
    entry: ParishEntry,
    target: date,
    dest: Path,
    browser: Browser,
    recipe_meta: dict | None,
    host_profile: dict | None,
) -> FetchResult:
    """Reject stale PDFs and attempt one alternate download strategy."""
    if result.status != "ok" or not result.url:
        return result

    blocked = _disallow_non_bulletin_url(result.url)
    if blocked:
        print(f"  ⚠️  {entry.key}: {blocked}")
        return FetchResult(
            key=entry.key,
            display_name=entry.display_name,
            status="error",
            url=result.url,
            error=blocked,
        )

    # Prefer the on-disk PDF path that actually has bytes (recipe may leave
    # file_path set while dest was cleared mid-retry).
    check_dest = dest
    if not check_dest.exists() and result.file_path and Path(result.file_path).exists():
        check_dest = Path(result.file_path)

    verdict = freshness_after_unknown_url(result.url, check_dest, target)
    if verdict.status != "stale":
        return result

    # Looking further below replaces the file. Which one it was matters in the Christmas break, when the paper of last
    # Sunday may be for this one too (harvester/keep_this_week.py).
    if check_dest.exists():
        try:
            result.refused_path = Path(shutil.copy(check_dest, tempfile.mkdtemp(prefix="refused-")))
        except OSError as exc:
            print(f"  ⚠️  {entry.key}: the refused paper was not kept aside: {exc}")

    recipe_meta = recipe_meta or {}
    if recipe_meta.get("parish_scoped_only") is True:
        return mark_result_stale(result, verdict, entry=entry)
    strategy = suggest_retry_strategy(result, entry)
    # Permanent redirect recipes already have the canonical file. Homepage
    # rescrape pulls admin PDFs (Bellaghy pope-francis jpeg, 28/10/2026).
    site_type = str(recipe_meta.get("site_type") or "").lower()
    if site_type == "permanent_redirect_document":
        strategy = "manual_review"
    print(
        f"  ⚠️  {entry.key}: stale bulletin ({verdict.extracted_date}) "
        f"— retry via {strategy}"
    )

    # A recipe that "works" but returns an old file never reached the batch
    # discovery fallback, which only ran on recipe failure. 02/12/2026:
    # Monkstown, Newmarket, Cloyne, Donaghmore-Knockea stayed stale although
    # the scanner had this Sunday's file. Same rule as on failure: same host,
    # this week, re-downloaded, printed heading must be this Sunday, and the
    # ordinary staleness check must pass too.
    rescued = await _stale_rescue_from_discovery(result, entry, target, dest, recipe_meta)
    if rescued is not None:
        return rescued

    host_profile = host_profile or {}
    navigation_timeout_ms = int(
        host_profile.get("navigation_timeout_ms", PAGE_LOAD_TIMEOUT_MS)
    )

    if strategy == "rescrape_bulletin_page" and _is_recipe_fallback_enabled(
        recipe_meta, "disable_stale_rescrape_fallback"
    ) and not recipe_isolates_one_accordion_issue(recipe_meta):
        for scrape_url, is_generic in _scrape_seed_urls(
            entry, result.url, with_generic_flag=True
        ):
            # A binary reply belongs to the download path, never browser
            # navigation. Keep trying known parish pages/Drive folders.
            if _is_drive_attachment(scrape_url):
                continue
            if (is_generic and any(_is_drive_attachment(url) for url in (result.url, entry.example_url)) and
                    urlparse(scrape_url).hostname in _DRIVE_ATTACHMENT_PATHS):
                continue
            if dest.exists():
                dest.unlink(missing_ok=True)
            if entry.content_type == "html_link":
                refreshed = await _try_force_html_to_pdf(
                    entry,
                    scrape_url,
                    dest,
                    browser,
                    target,
                    host_profile,
                )
                if refreshed is not None and refreshed.status == "ok":
                    retry_url = refreshed.url or scrape_url
                    retry_pdf = (
                        Path(refreshed.file_path)
                        if refreshed.file_path and Path(refreshed.file_path).exists()
                        else dest
                    )
                    if not _retry_pdf_still_stale(retry_url, retry_pdf, target):
                        print(f"  ✅ {entry.key}: HTML recapture found current-week bulletin")
                        return refreshed
                continue
            try:
                scraped = await _scrape_and_download(
                    entry,
                    target,
                    scrape_url,
                    dest,
                    browser,
                    recipe_meta=recipe_meta,
                    host_profile=host_profile,
                    allow_html_render=not is_generic,
                )
            except Exception as exc:
                print(f"  ↩️  {entry.key}: rescrape failed: {exc}")
                continue
            if scraped.status != "ok" or not scraped.url:
                continue
            retry_pdf = (
                Path(scraped.file_path)
                if scraped.file_path and Path(scraped.file_path).exists()
                else dest
            )
            if not _retry_pdf_still_stale(scraped.url, retry_pdf, target):
                print(f"  ✅ {entry.key}: rescrape found current-week bulletin")
                return scraped

    elif strategy == "try_date_patterns" and entry.content_type == "pdf":
        if dest.exists():
            dest.unlink(missing_ok=True)
        new_url = await detect_pattern(entry.key, result.url, target, browser)
        if new_url and new_url != result.url:
            try:
                await _download_pdf(
                    new_url.replace(" ", "%20"),
                    dest,
                    browser,
                    timeout_ms=navigation_timeout_ms,
                )
                if _is_real_pdf(dest, entry.key, max_pages=recipe_max_bulletin_pages(recipe_meta)):
                    if not _retry_pdf_still_stale(new_url, dest, target):
                        print(f"  ✅ {entry.key}: pattern detect found current-week URL")
                        return FetchResult(
                            key=entry.key,
                            display_name=entry.display_name,
                            status="ok",
                            url=new_url,
                            file_path=dest,
                            file_type="pdf",
                        )
            except Exception as exc:
                print(f"  ↩️  {entry.key}: date-pattern retry failed: {exc}")
            finally:
                if dest.exists() and not _is_real_pdf(
                    dest, entry.key, max_pages=recipe_max_bulletin_pages(recipe_meta)
                ):
                    dest.unlink(missing_ok=True)

    return mark_result_stale(result, verdict, entry=entry)


# ---------------------------------------------------------------------------
# Core fetch logic
# ---------------------------------------------------------------------------

async def _site_discovery_result(
    entry: ParishEntry,
    recipe_meta: dict,
    target: date,
    dest: Path,
    browser: Browser,
    host_profile: dict,
) -> FetchResult | None:
    """Search the parish's own website for this Sunday's file (no recipe needed).

    Returns an ``ok`` FetchResult that has already passed the normal
    non-bulletin URL check and freshness gate, or None.
    """
    if (recipe_meta or {}).get("parish_scoped_only") is True:
        return None
    if os.environ.get("HARVEST_SITE_DISCOVERY", "1") == "0":
        return None
    key = entry.key
    # GAMEPLAN F1: the recipe only knows the diocese's card for this parish;
    # search the parish's own site found from that card instead.
    own_site = _site_discovery.found_website_for(key)
    if own_site and not (recipe_meta or {}).get("alias_of") and not (recipe_meta or {}).get("shared_with") \
            and not (recipe_meta or {}).get("duplicate_of"):
        recipe_meta = {**(recipe_meta or {}), "start_url": own_site, "reason": "", "dead_reason": "",
                       "status": "active"}
    if not _site_discovery.recipe_allows_discovery(recipe_meta or {}):
        return None
    start = str((recipe_meta or {}).get("start_url") or "")
    remembered = _site_discovery.remembered_page_for(key, PARISHES_DIR / "discovery_memory.json")
    try:
        proved = await asyncio.wait_for(
            asyncio.to_thread(
                _site_discovery.discover_this_week_file,
                start,
                target,
                dest,
                log=lambda msg: print(f"  🔎 {key}: {msg}"),
                remembered_page=remembered,
            ),
            timeout=150,
        )
    except Exception as exc:
        print(f"  ↩️  {key}: site discovery unavailable ({type(exc).__name__})")
        dest.unlink(missing_ok=True)
        return None
    if not proved or not dest.exists():
        return None
    if not _is_real_pdf(dest, key, max_pages=recipe_max_bulletin_pages(recipe_meta)):
        dest.unlink(missing_ok=True)
        return None
    found = FetchResult(
        key=key,
        display_name=entry.display_name,
        status="ok",
        url=str(proved.get("url") or start),
        file_path=dest,
        file_type="pdf",
        diagnosis={
            "recovery": "site_discovery",
            "discovery_source": proved.get("source") or "",
            "discovery_date": proved.get("date") or "",
            "discovery_page": proved.get("page") or "",
            "discovery_kind": proved.get("kind") or "",
        },
    )
    checked = await _guard_and_recover_ok_result(
        found, entry, target, dest, browser, recipe_meta or {}, host_profile or {}
    )
    if checked.status == "ok":
        print(f"  ✅ {key}: site discovery found this Sunday's bulletin ({proved.get('date')})")
    return checked


async def _fetch_entry(
    entry: ParishEntry,
    output_dir: Path,
    target: date,
    browser: Browser,
    manual_overrides: dict[str, dict[str, str]] | None = None,
) -> FetchResult:
    """Fetch one parish bulletin — no retries, called by fetch_parish."""
    output_dir.mkdir(parents=True, exist_ok=True)
    key = entry.key

    # Calculate the predicted URL for this week
    target_url = calculate_url(entry, target)

    dest = output_dir / safe_filename(key, ".pdf")
    last_err = "No valid content found"
    recipe_error = ""

    recipe_path = recipe_path_for(key, PARISHES_DIR)
    recipe_meta = _load_recipe_metadata(recipe_path) if recipe_path.exists() else {}
    host_profile = _apply_recipe_timeouts(
        _get_host_profile(_recipe_start_url(entry, recipe_meta, target_url)),
        recipe_meta,
    )
    timeout_diag = _timeout_diagnosis(recipe_meta, host_profile)
    print(
        f"  ⏱  {key}: harvest budget {timeout_diag['total_timeout_s']}s total, "
        f"{timeout_diag['navigation_timeout_ms']}ms per step "
        f"({timeout_diag['step_count']} steps)"
    )

    if recipe_path.exists():
        recipe_status = str(recipe_meta.get("status", "")).strip().lower()
        should_skip = bool(recipe_meta.get("skip")) or recipe_status in {"dead_url", "inactive"}
        needs_retraining = bool(recipe_meta.get("needs_retraining")) or recipe_status == "needs_retraining"
        if should_skip and not needs_retraining and target is not None:
            # 30/11/2026: look on the parish's own website for this Sunday's
            # file before skipping. 117 real parish sites were skipped every
            # week because a one-off check once found nothing.
            discovered = await _site_discovery_result(
                entry, recipe_meta, target, dest, browser, host_profile
            )
            if discovered is not None and discovered.status == "ok":
                return discovered
            if _site_discovery.recipe_is_placeholder(recipe_meta):
                # A placeholder only opens a page. Running it produced 98 false
                # "wrong file scraped" failures on 29/11/2026. Stay skipped,
                # with an honest reason.
                checked = (
                    "Parish website checked this Sunday: no file dated this week found"
                    if _site_discovery.recipe_allows_discovery(recipe_meta)
                    else ""
                )
                if checked:
                    recipe_meta = dict(recipe_meta)
                    recipe_meta["reason"] = checked
                needs_retraining = False
        if should_skip and not needs_retraining:
            # The cheap HTTP "missed week" probe also covers diocesan hubs
            # (dioceseofmeath.ie: 37 Meath parishes on 29/11/2026), so it runs
            # for placeholders too. Only the *saved placeholder recipe* is
            # never replayed — it can only open a page.
            from .recipe_brain import (
                accepted_hunt_dates,
                download_missed_week,
                missed_week_should_retry,
            )

            if recipe_meta.get("parish_scoped_only") is not True and missed_week_should_retry(recipe_meta):
                start = str(recipe_meta.get("start_url") or target_url or "")
                proved = await asyncio.to_thread(
                    download_missed_week,
                    start,
                    dest,
                    accepted_hunt_dates(target),
                )
                if proved and dest.exists():
                    print(
                        f"  {key}: found this Sunday after a missed week "
                        f"({proved.get('date')})"
                    )
                    return FetchResult(
                        key=key,
                        display_name=entry.display_name,
                        status="ok",
                        url=str(proved.get("url") or start),
                        file_path=dest,
                        file_type="pdf",
                    )
                # Volunteers go on holiday. Keep the parish in the weekly
                # run. HTML and images still become PDFs. A stale file
                # stays off the public website.
                if _site_discovery.recipe_is_placeholder(recipe_meta):
                    print(f"  {key}: no cheap HTTP file this Sunday (placeholder recipe not replayed).")
                else:
                    print(
                        f"  {key}: no cheap HTTP file this Sunday. "
                        "Running the saved recipe anyway."
                    )
                    should_skip = False
        if should_skip or needs_retraining:
            reason = (
                str(
                    recipe_meta.get("reason")
                    or recipe_meta.get("dead_reason")
                    or recipe_meta.get("retraining_reason")
                    or (
                        "Recipe marked inactive"
                        if should_skip
                        else "Recipe marked for manual retraining"
                    )
                ).strip()
            )
            print(f"  ⏭️  {key}: skipping — {reason}")
            return FetchResult(
                key=key,
                display_name=entry.display_name,
                status="skipped",
                url=str(recipe_meta.get("start_url") or recipe_meta.get("url") or target_url),
                file_type="skipped",
                error=reason,
                diagnosis=_harvest_diagnosis(
                    recipe_path,
                    recipe_meta,
                    host_profile,
                    failure_stage="recipe_blocked",
                ),
            )

    manual_override = (manual_overrides or {}).get(key)
    if manual_override:
        print(f"  📌 {key}: using manual override URL first")
        try:
            return await _fetch_from_manual_override(
                entry, manual_override, dest, browser, target, host_profile
            )
        except Exception as exc:
            last_err = f"Manual override failed: {exc}"
            print(f"  ↩️  {key}: {last_err}")
        finally:
            if dest.exists() and not _is_real_pdf(dest, key):
                dest.unlink(missing_ok=True)

    trained_recipe = _trained_recipe_exists(recipe_path, recipe_meta)
    scoped_only = recipe_meta.get("parish_scoped_only") is True
    legacy_fallbacks = not scoped_only and _legacy_fallbacks_enabled(recipe_path, recipe_meta)
    navigation_timeout_ms = int(host_profile.get("navigation_timeout_ms", PAGE_LOAD_TIMEOUT_MS))
    recipe_page_limit = recipe_max_bulletin_pages(recipe_meta)
    # A trained recipe can be WAF-blocked even though the independent
    # 120-source scanner has already verified the exact Sunday PDF.
    # Only use same-host, current-week, readable-masthead PDF bytes.
    # The discovery file is never trusted without re-downloading and
    # passing this harvest's ordinary PDF/staleness referee.
    if target is not None and not scoped_only:
        try:
            from .discovery_fallback import fetch_verified_discovery_pdf

            discovered_url = await asyncio.to_thread(
                fetch_verified_discovery_pdf,
                key,
                target,
                [
                    str(recipe_meta.get("start_url") or ""),
                    str(target_url or ""),
                    str(getattr(entry, "website", "") or ""),
                ],
                dest,
            )
            if discovered_url:
                if _is_real_pdf(dest, key, max_pages=recipe_page_limit):
                    print(
                        f"  ✅ {key}: batch discovery independently "
                        "re-verified the current-week PDF"
                    )
                    verified_result = FetchResult(
                        key=key,
                        display_name=entry.display_name,
                        status="ok",
                        url=discovered_url,
                        file_path=dest,
                        file_type="pdf",
                        diagnosis={
                            "recovery": "batch_discovery_masthead_verified",
                            "recipe_error": recipe_error or "",
                        },
                    )
                    return await _guard_and_recover_ok_result(
                        verified_result,
                        entry,
                        target,
                        dest,
                        browser,
                        recipe_meta,
                        host_profile,
                    )
                capped = classify_page_capped_pdf(
                    dest,
                    key=key,
                    display_name=entry.display_name,
                    url=discovered_url,
                    target=target,
                    entry=entry,
                    max_pages=recipe_page_limit,
                )
                if capped is not None:
                    return capped
                dest.unlink(missing_ok=True)
        except Exception as exc:
            # Source lookup is best-effort; its failure must not turn
            # a reproducible recipe failure into an unhandled exception.
            print(f"  ↩️  {key}: batch PDF rescue unavailable: {type(exc).__name__}")

    if recipe_path.exists():
        try:
            replayed_path, replay_file_type, replay_url = await replay_recipe(
                recipe_path=recipe_path,
                dest=dest,
                browser=browser,
                target_url=target_url,
                target_date=target,
            )
            if replay_file_type == "html_link":
                forced = await _try_force_html_to_pdf(
                    entry, replay_url, dest, browser, target, host_profile
                )
                if forced is not None:
                    return forced
                recipe_error = "Recipe returned HTML page but PDF capture failed"
            elif _is_real_pdf(replayed_path, key, max_pages=recipe_page_limit):
                blocked = _disallow_non_bulletin_url(replay_url)
                if blocked:
                    recipe_error = blocked
                    print(f"  ↩️  {key}: recipe replay rejected: {blocked}")
                else:
                    # Must run stale recovery — a this-week slug with an old
                    # printed body (Ardara) or undated /latest/ with ancient
                    # years (Attymass) used to return ok here and skip the gate.
                    ok = FetchResult(
                        key=key,
                        display_name=entry.display_name,
                        status="ok",
                        url=replay_url,
                        file_path=replayed_path,
                        file_type=replay_file_type,
                    )
                    guard_dest = dest if dest.exists() else Path(replayed_path)
                    return await _guard_and_recover_ok_result(
                        ok,
                        entry,
                        target,
                        guard_dest,
                        browser,
                        recipe_meta,
                        host_profile,
                    )
            else:
                classified = classify_page_capped_pdf(
                    dest if dest.exists() else replayed_path,
                    key=key,
                    display_name=entry.display_name,
                    url=replay_url or _failure_report_url(entry, recipe_meta, target),
                    target=target,
                    entry=entry,
                    max_pages=recipe_page_limit,
                )
                if classified is not None:
                    return classified
        except RecipeReplayError as exc:
            if isinstance(exc, UnverifiedParishMediaError):
                return FetchResult(
                    key=key, display_name=entry.display_name, status="error",
                    url=_failure_report_url(entry, recipe_meta, target), error=str(exc),
                    diagnosis=_harvest_diagnosis(
                        recipe_path, recipe_meta, host_profile,
                        failure_stage="unverified_parish_media",
                        legacy_fallbacks_blocked=True,
                    ),
                )
            msg = str(exc)
            if "Recipe outdated" in msg:
                recipe_error = (
                    f"Recipe for {entry.display_name} is outdated — the website may "
                    f"have changed. Re-train with: python main.py --train \"{entry.display_name}\" "
                    f"(detail: {msg})"
                )
            else:
                recipe_error = f"Recipe replay failed: {msg}"
            print(f"  ↩️  {key}: recipe replay failed: {recipe_error}")
        except Exception as exc:
            recipe_error = f"Recipe replay failed: {exc}"
            print(f"  ↩️  {key}: recipe replay failed: {exc}")
        finally:
            # A fresh heading date is this week's bulletin even over the global
            # cap, so _is_real_pdf is false. classify_page_capped_pdf may
            # already have returned ok. This finally still runs on that
            # return — do not delete the file.
            _unlink_rejected_download(
                dest,
                key,
                max_pages=recipe_page_limit,
                target=target,
            )


        if trained_recipe and target is not None:
            rescued = await _site_discovery_result(
                entry, recipe_meta, target, dest, browser, host_profile
            )
            if rescued is not None and rescued.status == "ok":
                return rescued

        if trained_recipe:
            print(f"  ⛔ {key}: trained recipe failed — skipping legacy fallbacks")
            replay_stage = (
                "recipe_outdated"
                if recipe_error and "outdated" in recipe_error.lower()
                else "recipe_replay"
            )
            return FetchResult(
                key=key,
                display_name=entry.display_name,
                status="error",
                url=_failure_report_url(entry, recipe_meta, target),
                error=recipe_error or last_err,
                diagnosis=_harvest_diagnosis(
                    recipe_path,
                    recipe_meta,
                    host_profile,
                    failure_stage=replay_stage,
                    recipe_error=recipe_error or last_err,
                    legacy_fallbacks_blocked=True,
                ),
            )

        elif entry.content_type != "html_link":
            if _recipe_uses_trained_click_download(recipe_meta):
                print(f"  ↪️  {key}: trained click recipe failed — skipping Pattern H URL guess")
            else:
                print(f"  ↪️  {key}: recipe failed — trying direct URL download")
            if dest.exists() and not _is_real_pdf(dest, key):
                dest.unlink(missing_ok=True)
        else:
            print(f"  ↪️  {key}: recipe failed — trying direct HTML print")

    if not legacy_fallbacks:
        return FetchResult(
            key=key,
            display_name=entry.display_name,
            status="error",
            url=_failure_report_url(entry, recipe_meta, target),
            error=recipe_error or last_err,
            diagnosis=_harvest_diagnosis(
                recipe_path,
                recipe_meta,
                host_profile,
                failure_stage="recipe_replay" if recipe_error else "error",
                recipe_error=recipe_error or None,
            ),
        )

    if entry.content_type == "html_link":
        printed = await _try_html_link_captures(
            entry, target_url, dest, browser, host_profile, target
        )
        if printed is not None:
            return printed

    # PDF parishes: direct URL download, then page scrape for bulletin links.
    if entry.content_type != "html_link" and not _recipe_uses_trained_click_download(recipe_meta):
        primary_is_404 = False
        docx_candidates = [target_url]
        if entry.content_type == "docx" and "newsletter" in entry.example_url.lower():
            docx_candidates = oneweb_newsletter_download_urls(entry.example_url, target)
        download_urls = docx_candidates if entry.content_type == "docx" else [target_url]
        for candidate_url in download_urls:
            try:
                candidate_encoded = candidate_url.replace(" ", "%20")
                if entry.content_type == "image":
                    await _download_image_as_pdf(
                        candidate_encoded,
                        dest,
                        browser,
                        timeout_ms=navigation_timeout_ms,
                    )
                    if _is_real_pdf(dest, key):
                        return FetchResult(
                            key=key, display_name=entry.display_name,
                            status="ok", url=candidate_url,
                            file_path=dest, file_type="image_to_pdf",
                        )
                elif entry.content_type == "docx":
                    await _download_docx_as_pdf(
                        candidate_encoded,
                        dest,
                        browser,
                        timeout_ms=navigation_timeout_ms,
                    )
                    if _is_real_pdf(dest, key):
                        return FetchResult(
                            key=key, display_name=entry.display_name,
                            status="ok", url=candidate_url,
                            file_path=dest, file_type="docx_to_pdf",
                        )
                else:
                    await _download_pdf(
                        candidate_encoded,
                        dest,
                        browser,
                        timeout_ms=navigation_timeout_ms,
                    )
                    if _is_real_pdf(dest, key):
                        return FetchResult(
                            key=key, display_name=entry.display_name,
                            status="ok", url=candidate_url,
                            file_path=dest, file_type="pdf",
                        )
            except Exception as exc:
                last_err = str(exc)
                primary_is_404 = primary_is_404 or "HTTP 404" in last_err
                print(f"  ↩️  {key}: {candidate_url} failed: {last_err}")
            finally:
                if dest.exists() and not _is_real_pdf(dest, key):
                    dest.unlink(missing_ok=True)

        # Pattern detection: when primary URL returns HTTP 404, try alternative
        # date-format variants before falling back to scraping.
        if primary_is_404 and entry.content_type == "pdf":
            print(f"  Primary pattern failed (HTTP 404)")
            new_url = await detect_pattern(key, target_url, target, browser)
            if new_url:
                print(f"  ✨ New pattern detected! Downloading from new URL...")
                try:
                    await _download_pdf(
                        new_url.replace(" ", "%20"),
                        dest,
                        browser,
                        timeout_ms=navigation_timeout_ms,
                    )
                    if _is_real_pdf(dest, key):
                        save_pattern_change(key, target_url, new_url, target)
                        return FetchResult(
                            key=key, display_name=entry.display_name,
                            status="ok", url=new_url,
                            file_path=dest, file_type="pdf",
                        )
                except Exception as exc:
                    last_err = str(exc)
                    print(f"  ↩️  {key}: new pattern URL failed: {last_err}")
                finally:
                    if dest.exists() and not _is_real_pdf(dest, key):
                        dest.unlink(missing_ok=True)

    # Prediction failed: scrape bulletin pages (PDF parishes only — not html_link).
    if entry.content_type != "html_link":
        for scrape_url, is_generic in _scrape_seed_urls(
            entry, target_url, with_generic_flag=True
        ):
            scraped = await _scrape_and_download(
                entry,
                target,
                scrape_url,
                dest,
                browser,
                recipe_meta=recipe_meta,
                host_profile=host_profile,
                allow_html_render=not is_generic,
            )
            if scraped.status == "ok":
                return scraped
            last_err = scraped.error or last_err

    if recipe_error:
        last_err = f"{recipe_error}; {last_err}"

    if entry.content_type == "html_link":
        return FetchResult(
            key=key,
            display_name=entry.display_name,
            status="error",
            url=entry.example_url or target_url,
            file_type="html_render",
            error=last_err or "HTML bulletin could not be captured as PDF — re-train with print_to_pdf or crop",
        )

    return FetchResult(
        key=key, display_name=entry.display_name,
        status="error", url=target_url, error=last_err,
    )


async def _guard_and_recover_ok_result(
    result: FetchResult,
    entry: ParishEntry,
    target: date,
    dest: Path,
    browser: Browser,
    recipe_meta: dict,
    host_profile: dict,
) -> FetchResult:
    """Reject admin/non-bulletin URLs before stale recovery."""
    blocked = _disallow_non_bulletin_url(result.url or "")
    if blocked:
        print(f"  ⚠️  {entry.key}: {blocked}")
        return FetchResult(
            key=entry.key,
            display_name=entry.display_name,
            status="error",
            url=result.url,
            error=blocked,
        )
    got = await _recover_stale_bulletin(
        result, entry, target, dest, browser, recipe_meta, host_profile
    )
    if got.refused_path is None:
        got.refused_path = result.refused_path  # another paper was found further on: which one was refused first still counts
    return got


async def _retry_entry_headful(
    entry: ParishEntry,
    output_dir: Path,
    target: date,
    manual_overrides: dict[str, dict[str, str]] | None,
) -> FetchResult:
    """One headful-browser attempt for hosts that block headless CI."""
    recipe_meta = _load_recipe_metadata(recipe_path_for(entry.key, PARISHES_DIR))
    host_profile = _apply_recipe_timeouts(
        _get_host_profile(
            _recipe_start_url(entry, recipe_meta, entry.bulletin_page or entry.example_url)
        ),
        recipe_meta,
    )
    parish_timeout_s = max(
        MIN_PARISH_TIMEOUT_S,
        int(host_profile.get("total_timeout_s", TOTAL_TIMEOUT_S)),
    )
    async with async_playwright() as pw:
        browser = await launch_harvester_browser(pw, headless=False)
        try:
            async with asyncio.timeout(parish_timeout_s):
                result = await _fetch_entry(
                    entry,
                    output_dir,
                    target,
                    browser,
                    manual_overrides=manual_overrides,
                )
            if result.status == "ok":
                dest = output_dir / safe_filename(entry.key, ".pdf")
                result = await _guard_and_recover_ok_result(
                    result,
                    entry,
                    target,
                    dest,
                    browser,
                    recipe_meta,
                    host_profile,
                )
            return result
        except TimeoutError:
            return FetchResult(
                key=entry.key,
                display_name=entry.display_name,
                status="error",
                url=_failure_report_url(entry, recipe_meta, target),
                error="Headful fallback timed out",
            )
        finally:
            try:
                await browser.close()
            except Exception:
                pass


async def fetch_parish(
    entry: ParishEntry,
    output_dir: Path,
    target: date,
    browser: Browser,
    manual_overrides: dict[str, dict[str, str]] | None = None,
) -> FetchResult:
    """Fetch one parish bulletin with retries and a total timeout."""
    last_error = ""
    recipe_path = recipe_path_for(entry.key, PARISHES_DIR)
    recipe_meta = _load_recipe_metadata(recipe_path)
    host_profile = _apply_recipe_timeouts(
        _get_host_profile(
            _recipe_start_url(entry, recipe_meta, entry.bulletin_page or entry.example_url)
        ),
        recipe_meta,
    )
    max_retries = max(0, int(host_profile.get("max_retries", _MAX_ATTEMPTS - 1)))
    retry_backoff_ms = max(0, int(host_profile.get("retry_backoff_ms", int(_RETRY_DELAY_S * 1000))))
    total_attempts = max_retries + 1
    parish_timeout_s = max(
        MIN_PARISH_TIMEOUT_S,
        int(host_profile.get("total_timeout_s", TOTAL_TIMEOUT_S)),
    )
    timeout_diag = _timeout_diagnosis(recipe_meta, host_profile)
    timeouts = 0
    for attempt in range(total_attempts):
        try:
            async with asyncio.timeout(parish_timeout_s):
                result = await _fetch_entry(
                    entry,
                    output_dir,
                    target,
                    browser,
                    manual_overrides=manual_overrides,
                )
            if result.status == "ok":
                dest = output_dir / safe_filename(entry.key, ".pdf")
                result = await _guard_and_recover_ok_result(
                    result,
                    entry,
                    target,
                    dest,
                    browser,
                    recipe_meta,
                    host_profile,
                )
            elif result.status == "html_link" and result.url:
                dest = output_dir / safe_filename(entry.key, ".pdf")
                forced = await _try_force_html_to_pdf(
                    entry, result.url, dest, browser, target, host_profile
                )
                if forced is not None:
                    result = forced
                else:
                    result = FetchResult(
                        key=entry.key,
                        display_name=entry.display_name,
                        status="error",
                        url=result.url,
                        error="HTML page could not be captured as PDF",
                    )
            if result.status in ("ok", "html_link") or result.is_stale:
                return result
            last_error = result.error
        except TimeoutError:
            last_error = "Total timeout exceeded"
            timeout_diag = _timeout_diagnosis(recipe_meta, host_profile)
            print(
                f"  ⏱  {entry.key}: exceeded {parish_timeout_s}s parish budget "
                f"(nav {timeout_diag['navigation_timeout_ms']}ms × "
                f"{timeout_diag['step_count']} steps)"
            )
        except Exception as exc:
            last_error = str(exc) or f"{type(exc).__name__} with no message"

        # A website that used up its whole time twice is not answering this machine. A third go
        # only holds up the rest: Dublin took over an hour and a half on 22/12/2026. A later run,
        # on another machine, is what brings it in.
        timeouts += last_error == "Total timeout exceeded"
        if timeouts >= 2:
            print(f"  ⏭️  {entry.key}: no answer in two full tries; left for the next run")
            break

        if attempt < total_attempts - 1:
            print(
                f"  ↩️  Retrying {entry.key} "
                f"(attempt {attempt + 2}/{total_attempts}): {last_error}"
            )
            await asyncio.to_thread(time.sleep, retry_backoff_ms / 1000)

    if headful_fallback_enabled() and (
        host_profile.get("prefer_headful") or looks_like_bot_block(last_error)
    ):
        print(f"  🖥️  {entry.key}: trying headful browser fallback")
        headful_result = await _retry_entry_headful(
            entry, output_dir, target, manual_overrides
        )
        if headful_result.status == "ok":
            return headful_result
        if headful_result.error:
            last_error = f"{last_error}; headful fallback: {headful_result.error}"

    return FetchResult(
        key=entry.key, display_name=entry.display_name,
        status="error",
        url=_failure_report_url(entry, recipe_meta, target),
        error=last_error,
        diagnosis=_harvest_diagnosis(
            recipe_path if recipe_path.exists() else None,
            recipe_meta,
            host_profile,
            failure_stage="timeout" if last_error == "Total timeout exceeded" else "error",
        ),
    )


async def fetch_all(
    entries: list[ParishEntry],
    output_dir: Path,
    target: date,
) -> list[FetchResult]:
    """Fetch all parishes concurrently, bounded by CONCURRENCY."""
    sem = asyncio.Semaphore(CONCURRENCY)
    manual_overrides = load_manual_overrides(PARISHES_DIR)

    async def _bounded(e: ParishEntry, browser: Browser) -> FetchResult:
        async with sem:
            return await fetch_parish(
                e,
                output_dir,
                target,
                browser,
                manual_overrides=manual_overrides,
            )

    async with async_playwright() as pw:
        browser = await launch_harvester_browser(pw, headless=True)
        tasks = [_bounded(e, browser) for e in entries]
        results = list(await asyncio.gather(*tasks, return_exceptions=True))

        await asyncio.sleep(_PLAYWRIGHT_SHUTDOWN_DELAY_S)
        try:
            await browser.close()
        except Exception:
            pass

    final: list[FetchResult] = []
    for entry, result in zip(entries, results):
        if isinstance(result, Exception):
            recipe_meta = _load_recipe_metadata(recipe_path_for(entry.key, PARISHES_DIR))
            final.append(FetchResult(
                key=entry.key, display_name=entry.display_name,
                status="error",
                url=_failure_report_url(entry, recipe_meta, target),
                error=str(result) or f"{type(result).__name__} with no message",
            ))
        else:
            if result.status == "ok" and not (result.file_path and Path(result.file_path).is_file()):
                # Kildare, 23/12/2026: "found", then thrown out as too small, and still called found with no file behind it.
                result.status, result.file_path = "error", None
                result.error = result.error or "Found, but there is no usable file"
            final.append(result)

    return final


async def print_newsletter_pages(jobs: list[tuple[ParishEntry, str, Path]], target: date) -> set[str]:
    """Print web pages that are newsletters (harvester/last_look.py found them). Returns the parishes whose file is usable."""
    good: set[str] = set()
    one_by_one = asyncio.Semaphore(CONCURRENCY)
    async with async_playwright() as pw:
        browser = await launch_harvester_browser(pw, headless=True)

        async def one(entry: ParishEntry, url: str, dest: Path) -> None:
            async with one_by_one:
                try:
                    if await asyncio.wait_for(_try_force_html_to_pdf(entry, url, dest, browser, target, {}), timeout=100) is not None:
                        good.add(entry.key)
                except Exception as exc:  # noqa: BLE001 - one page that cannot be printed
                    print(f"  ⚠️  {entry.key}: could not print {url}: {type(exc).__name__}")

        try:
            await asyncio.gather(*(one(*job) for job in jobs))
        finally:
            await browser.close()
    return good
