#!/usr/bin/env python3
"""Proof report: for every parish, show exactly what its website held this week.

READ-ONLY. This tool never writes to recipes, parish_status.json, the Brain's
memory files or Bulletins/. It only fetches pages (through one injectable
``fetch`` function) and writes evidence into the folder given by ``--out``.

For each parish it walks a ladder of methods (our own AND the repo's existing
ones), records every step, downloads every candidate dated in the harvest
window, and ends with one of three verdicts:

  PRESENT   a current bulletin was proved (link, date, where the date came
            from, sha256). ``missed`` is true when the harvest did not publish it.
  ABSENT    every method finished with no error and nothing current was found.
  UNPROVEN  at least one step errored, was blocked, or could not be run.
            This is NEVER counted as absence.

    python scripts/proof_report.py --target 2026-12-20 --keys borris howth --out proof-out
    python scripts/proof_report.py --target 2026-12-20 --keys all --out proof-out --workers 4
    python scripts/proof_report.py --target 2026-12-20 --from-report failed,stale_rejected,skipped
    python scripts/proof_report.py --target 2026-12-20 --parish dunfanaghy
"""
from __future__ import annotations

import argparse
import difflib
import gzip
import hashlib
import html as html_lib
import io
import json
import re
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta
from pathlib import Path
from typing import Callable
from urllib.parse import quote, urlparse

REPO = Path(__file__).resolve().parent.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from harvester import site_discovery as sd  # noqa: E402
from harvester.bulletin_freshness import (  # noqa: E402
    check_bulletin_freshness,
    extract_bulletin_date,
    heading_date_in_pdf_bytes,
    verdict_for_extracted_date,
)

MAX_PAGE_BYTES = 3_000_000
MAX_FILE_BYTES = sd.MAX_FILE_BYTES
MAX_BULLETIN_PAGES_FOLLOWED = 12
MAX_ARTICLES_FOLLOWED = 8
MAX_DOWNLOADS = 14
MAX_OUTSIDE_WINDOW_DOWNLOADS = 5
OUTSIDE_WINDOW_DAYS = 21   # labels this close before the window are 'recent' (a typo risk); older ones are only checked if there is room
MAX_SUBSITEMAPS = 5
MAX_PROBES_PER_FAMILY = 40
MAX_BRAIN_PROBES = 60
# Bulletin hosts that serve many parishes: a redirect INTO one is allowed only when it keeps the same
# church path / id (never from a parish's own site to some other church on the same host).
KNOWN_BULLETIN_HOSTS = {
    "mcn.live", "churchmedia.tv", "churchservices.tv", "churchtv.ie", "parishestogether.ie",
    "bantryfamilyofparishes.ie", "sma.ie", "dioceseofkerry.ie", "d3gxiup807zlof.cloudfront.net",
}
# File hosts: a redirect to one of these is a file location, not another parish.
FILE_HOSTS = {
    "drive.google.com", "docs.google.com", "drive.usercontent.google.com", "dropbox.com",
    "dl.dropboxusercontent.com", "onedrive.live.com", "1drv.ms",
}


def redirect_allowed(url: str, final: str) -> bool:
    h1, h2 = _host(url), _host(final)
    if not final or h1 == h2:
        return True
    if h2 in FILE_HOSTS or any(h2.endswith("." + f) for f in FILE_HOSTS):
        return True
    if h2 in KNOWN_BULLETIN_HOSTS:
        p1 = urlparse(url).path.rstrip("/").lower()
        p2 = urlparse(final).path.rstrip("/").lower()
        if p1 and p1 == p2:
            return True
        try:
            from harvester.utils import mcn_upload_church_id
            id1, id2 = mcn_upload_church_id(url), mcn_upload_church_id(final)
            if id1 and id1 == id2:
                return True
        except Exception:
            pass
    return False
MAX_ORIGINS = 3
DEFAULT_PAGE_LIMIT = 4  # harvester.config.MAX_BULLETIN_PAGES, re-read below when importable
FIRST_WEEK = date(2026, 11, 22)

LADDER_ORDER = [
    "R1_recipe_on_file", "R2_harvest_result", "R3_shared_bulletins",
    "M1_start_page", "M2_link_scan", "M3_bulletin_page", "M5_wordpress_media",
    "M6_sitemap_feed", "M4_dated_article", "R4_newsletter_brain", "R5_pattern_variants",
    "R6_recipe_brain", "R7_discovery_ledger", "R8_cloud_folder", "M7_playwright",
]

PLAIN = {
    "R1_recipe_on_file": "Looked at the saved click-path (recipe) for this parish",
    "R2_harvest_result": "Read what this week's harvest itself reported",
    "R3_shared_bulletins": "Checked whether this parish shares a bulletin with another",
    "R6_recipe_brain": "Brain: remembered tricks for this kind of website",
    "M1_start_page": "Opened a start page",
    "M2_link_scan": "Read every link on a page",
    "M3_bulletin_page": "Opened a newsletter/bulletin page one click away",
    "M4_dated_article": "Opened a dated article for this week",
    "M5_wordpress_media": "Asked the WordPress media library",
    "M6_sitemap_feed": "Read the sitemap / news feed",
    "M7_playwright": "Opened the page in a real browser and read the links",
    "unavailable": "Real-browser check (not possible on this machine)",
    "R4_newsletter_brain": "Newsletter Brain: this Sunday's usual file names",
    "R5_pattern_variants": "Pattern detector: other date formats of the last file name",
    "R7_discovery_ledger": "Saved batch-discovery ledger",
    "R8_cloud_folder": "Cloud (Drive) folder listing",
    "D_download": "Downloaded a candidate file to check it",
}

_CHALLENGE_TITLE_RE = re.compile(r"just a moment|attention required|access denied|are you a robot|you have been blocked", re.I)
_CHALLENGE_BODY_RE = re.compile(
    r"cf-chl|_cf_chl_opt|checking your browser|ddos protection by|enable javascript and cookies|"
    r"please verify you are a human", re.I)
_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------

def _iso(d: date | None) -> str | None:
    return d.isoformat() if d else None


def _uk(value: str | date | None) -> str:
    if not value:
        return "?"
    if isinstance(value, str):
        try:
            value = date.fromisoformat(value[:10])
        except ValueError:
            return value
    return value.strftime("%d/%m/%Y")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _origin(url: str) -> str:
    p = urlparse(url)
    return f"{p.scheme}://{p.netloc}" if p.scheme and p.netloc else ""


def _norm_url(url: str) -> str:
    return url.split("#", 1)[0].rstrip("/")


def _read_json(path: Path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return default


def classify_exception(exc: BaseException) -> str:
    text = f"{type(exc).__name__} {exc}".lower()
    if "timeout" in text or "timed out" in text:
        return "timeout"
    if any(w in text for w in ("resolve", "nodename", "name or service", "getaddrinfo", "nxdomain", "dns")):
        return "dns"
    if any(w in text for w in ("ssl", "certificate", "tls", "handshake")):
        return "tls"
    return "other"


_STRIP_BLOCKS_RE = re.compile(r"<(script|style|noscript|template)\b.*?</\1\s*>|<!--.*?-->", re.I | re.S)
_BLOCK_TEXT_RE = re.compile(
    r"access denied|you have been blocked|checking your browser|verify you are (?:a )?human|"
    r"are you a robot|request blocked|attention required|ddos protection|unusual traffic|"
    r"this site can.t be reached|has been suspended|domain (?:is )?for sale|buy this domain|"
    r"this domain (?:may be|is) for sale|parked (?:free|domain)|"
    r"access to this resource is restricted|restricted for your region|not available in your (?:region|country)|"
    r"blocked in your (?:region|country)|your (?:ip|request) has been (?:blocked|denied)", re.I)
_SHORT_PAGE_BLOCK_RE = re.compile(
    r"just a moment|security check|enable javascript|javascript is (?:required|disabled)|"
    r"enable cookies|cookies (?:are )?required|accept (?:all )?cookies to|you must accept", re.I)
_ROOT_DIV_RE = re.compile(r"<div[^>]+id=[\"'](?:root|app|__next|___gatsby|__nuxt)[\"'][^>]*>\s*</div>", re.I)


def visible_text(html_text: str) -> str:
    text = _TAG_RE_ALL.sub(" ", _STRIP_BLOCKS_RE.sub(" ", html_text))
    return re.sub(r"\s+", " ", html_lib.unescape(text)).strip()


_TAG_RE_ALL = re.compile(r"<[^>]+>")


def _anchor_count(raw: str) -> int:
    return len(re.findall(r"<a\b", raw, re.I))


def classify_html(body: bytes, *, page: bool) -> str | None:
    """Is this 200 web page a block page, a cookie wall or an empty JavaScript shell?

    A block phrase only counts when the page has few links for its amount of text
    (a real parish page that merely mentions a phrase has many links), at any size.
    """
    raw = body[:400_000].decode("utf-8", errors="ignore")
    head = raw[:40000]
    title = _TITLE_RE.search(head)
    if title and _CHALLENGE_TITLE_RE.search(title.group(1)):
        return "challenge"
    if len(body) < 30000 and _CHALLENGE_BODY_RE.search(head):
        return "challenge"
    text = visible_text(raw)
    anchors = _anchor_count(raw)
    sparse = anchors <= 3 or anchors / max(1.0, len(text) / 1000.0) < 1.0   # under one link per 1000 characters
    if _BLOCK_TEXT_RE.search(text) and sparse:
        return "challenge"
    if not page:
        return None
    if _SHORT_PAGE_BLOCK_RE.search(text) and sparse:
        return "challenge"
    if len(text) < 200 and anchors == 0:
        return "js_shell"
    if len(text) < 300 and _ROOT_DIV_RE.search(raw):
        return "js_shell"
    return None


def classify_status(status: int, body: bytes, ctype: str, *, page: bool = False) -> str | None:
    if status in (401, 403):
        return "403"
    if status == 429:
        return "429"
    if status in (404, 410):
        return "404"
    if status >= 500:
        return "5xx"
    if status >= 400:
        return "4xx"
    if 300 <= status < 400:
        return "redirect_unfollowed"
    if 200 < status < 300:
        return f"http_{status}"
    if status == 200 and body and ("html" in (ctype or "").lower() or body[:15].lower().startswith(b"<!doctype html")
                                   or body[:6].lower() == b"<html>"):
        return classify_html(body, page=page)
    return None


def _title(body: bytes, ctype: str) -> str | None:
    if "html" not in (ctype or "").lower() and not body[:15].lower().startswith((b"<!doctype", b"<html")):
        return None
    m = _TITLE_RE.search(body[:60000].decode("utf-8", errors="ignore"))
    return re.sub(r"\s+", " ", html_lib.unescape(m.group(1))).strip()[:200] if m else None


# --------------------------------------------------------------------------
# context: everything we read from the repo (read-only)
# --------------------------------------------------------------------------

class Context:
    def __init__(self, repo: Path, target: date, report_path: Path | None = None):
        self.repo = Path(repo)
        self.target = target
        parishes = self.repo / "parishes"
        raw_status = _read_json(parishes / "parish_status.json", {}) or {}
        self.status = raw_status.get("parishes", {}) or {}
        self.report = _read_json(report_path or self.repo / "Bulletins" / "report.json", {}) or {}
        self.notes: list[str] = []
        self.status_ok = str(raw_status.get("target_date") or "") == target.isoformat()
        self.report_ok = str(self.report.get("target_date") or "") == target.isoformat()
        if not self.status_ok:
            self.notes.append(f"parish_status.json is for week {_uk(raw_status.get('target_date'))}, not {_uk(target)}: "
                              "its outcomes/errors were NOT used for 'harvest said' or 'missed'.")
        if not self.report_ok:
            self.notes.append(f"Bulletins/report.json is for week {_uk(self.report.get('target_date'))}, not {_uk(target)}: "
                              "it was ignored for 'harvest said' and 'missed'.")
        self.arrival = _read_json(parishes / "arrival_log.json", {}) or {}
        self.found_path = parishes / "found_websites.json"
        self.memory_path = parishes / "discovery_memory.json"
        self.ledger_path = self.repo / "docs" / "discovery" / "batch-bulletin-probes.json"
        self.recipes: dict[str, Path] = {}
        for p in sorted((parishes / "recipes").glob("*/*.json")):
            self.recipes.setdefault(p.stem, p)
        self.report_rows: dict[str, list[dict]] = {}
        for section in ("downloaded", "html_links", "skipped", "failed", "stale_rejected"):
            for row in (self.report.get(section) or []) if self.report_ok else []:
                if isinstance(row, dict) and row.get("parish"):
                    self.report_rows.setdefault(str(row["parish"]), []).append({**row, "_section": section})
        self.status_sha: dict[str, list[str]] = {}
        for key, row in self.status.items():
            sha = (row or {}).get("last_pdf_sha256")
            if sha:
                self.status_sha.setdefault(sha, []).append(key)
        self._lock = threading.Lock()
        self.run_sha: dict[str, set[str]] = {}
        self.pw_checked = False

    def all_keys(self) -> list[str]:
        return sorted(set(self.status) | set(self.report_rows))

    def keys_from_report(self, sections: list[str]) -> list[str]:
        if "all" in sections:
            return self.all_keys()
        out = set()
        for key, rows in self.report_rows.items():
            if any(r["_section"] in sections for r in rows):
                out.add(key)
        return sorted(out)

    def recipe(self, key: str) -> dict:
        path = self.recipes.get(key)
        data = _read_json(path, {}) if path else {}
        return data if isinstance(data, dict) else {}

    def display_name(self, key: str) -> str:
        name = (self.status.get(key) or {}).get("display_name")
        if not name:
            for row in self.report_rows.get(key, []):
                name = row.get("display_name")
                if name:
                    break
        return name or self.recipe(key).get("display_name") or key

    def register_sha(self, key: str, sha: str) -> None:
        with self._lock:
            self.run_sha.setdefault(sha, set()).add(key)

    def others_with_sha(self, key: str, sha: str) -> list[str]:
        with self._lock:
            run = set(self.run_sha.get(sha, set()))
        return sorted((run | set(self.status_sha.get(sha, []))) - {key})


def find_parish(query: str, ctx: Context, limit: int = 5) -> list[tuple[float, str, str]]:
    """Fuzzy lookup by key, display name or alias. Returns (score, key, name)."""
    norm = lambda s: re.sub(r"[^a-z0-9]+", "", (s or "").lower())  # noqa: E731
    q = norm(query)
    names: dict[str, set[str]] = {}
    for key in ctx.all_keys():
        names.setdefault(key, set()).update({norm(key), norm(ctx.display_name(key))})
    try:
        from harvester.parish_aliases import ALIAS_TO_CANONICAL, HARVEST_INPUT_ALIASES
        for alias, canon in {**ALIAS_TO_CANONICAL, **HARVEST_INPUT_ALIASES}.items():
            if canon in names:
                names[canon].add(norm(alias))
    except Exception:
        pass
    scored = []
    for key, forms in names.items():
        best = 0.0
        for form in forms:
            if not form:
                continue
            if form == q:
                best = 1.0
            elif q and (q in form or form in q):
                best = max(best, 0.85)
            else:
                best = max(best, difflib.SequenceMatcher(None, q, form).ratio())
        scored.append((best, key, ctx.display_name(key)))
    scored.sort(key=lambda t: (-t[0], t[1]))
    return [s for s in scored[:limit] if s[0] >= 0.6]


# --------------------------------------------------------------------------
# playwright (optional)
# --------------------------------------------------------------------------

def playwright_importable() -> bool:
    import importlib.util
    try:
        return importlib.util.find_spec("playwright") is not None
    except Exception:
        return False


def default_render(url: str) -> dict:
    """Render *url* in Chromium. Returns {status, html, final_url, error}."""
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            try:
                page = browser.new_page()
                resp = page.goto(url, wait_until="domcontentloaded", timeout=45000)
                try:
                    page.wait_for_load_state("networkidle", timeout=8000)
                except Exception:
                    pass
                page.wait_for_timeout(1500)
                return {"status": resp.status if resp else 0, "html": page.content(),
                        "final_url": page.url, "error": None}
            finally:
                browser.close()
    except Exception as exc:  # noqa: BLE001
        return {"status": 0, "html": "", "final_url": url, "error": classify_exception(exc) + f": {str(exc)[:120]}"}


# --------------------------------------------------------------------------
# page limit mirror (read-only copy of what the harvest would do)
# --------------------------------------------------------------------------

def _harvest_page_rules():
    try:
        from harvester.config import MAX_BULLETIN_PAGES, MIN_PDF_BYTES
    except Exception:
        MAX_BULLETIN_PAGES, MIN_PDF_BYTES = DEFAULT_PAGE_LIMIT, 20_000
    try:
        from harvester.fetcher import recipe_max_bulletin_pages, _fresh_five_page_heading_date
    except Exception:
        recipe_max_bulletin_pages = None
        _fresh_five_page_heading_date = None
    return MAX_BULLETIN_PAGES, MIN_PDF_BYTES, recipe_max_bulletin_pages, _fresh_five_page_heading_date


def page_limit_check(blob: bytes, pages: int | None, recipe: dict, target: date, workdir: Path) -> dict:
    default_limit, min_bytes, limit_fn, fresh_fn = _harvest_page_rules()
    if limit_fn:
        limit = limit_fn(recipe)
    else:
        try:
            limit = min(max(int(recipe.get("max_bulletin_pages", recipe.get("max_pages"))), 1), 50)
        except (TypeError, ValueError):
            limit = default_limit
    out = {"limit": limit, "pages": pages, "would_reject": None, "plain": "", "too_small": len(blob) < min_bytes,
           "rule": "harvester.fetcher (recipe max_bulletin_pages, else config MAX_BULLETIN_PAGES); "
                   "over the limit is kept only if the printed heading date is fresh"}
    if pages is None:
        out["plain"] = "page count could not be read"
        return out
    if pages <= limit:
        out["would_reject"] = False
        out["plain"] = f"{pages} pages, within the harvest limit of {limit}"
        return out
    fresh = None
    try:
        if fresh_fn:
            workdir.mkdir(parents=True, exist_ok=True)
            tmp = workdir / "page_limit_probe.pdf"
            tmp.write_bytes(blob)
            try:
                fresh = fresh_fn(tmp, target)
            finally:
                tmp.unlink(missing_ok=True)
        else:
            printed = heading_date_in_pdf_bytes(blob, target=target)
            if printed and verdict_for_extracted_date(printed, target).status == "fresh":
                fresh = printed
    except Exception:
        fresh = None
    out["fresh_heading_date"] = _iso(fresh)
    if fresh is not None:
        out["would_reject"] = False
        out["plain"] = (f"{pages} pages is over the limit of {limit}, but the printed heading date "
                        f"{_uk(fresh)} is current, so the harvest would keep it")
    else:
        out["would_reject"] = True
        out["plain"] = (f"would be rejected by page limit {limit}: the file has {pages} pages and no current "
                        f"printed heading date could be read")
    return out


# --------------------------------------------------------------------------
# the ladder for one parish
# --------------------------------------------------------------------------

class Ladder:
    def __init__(self, key: str, ctx: Context, fetch: Callable, render, out_dir: Path):
        self.key, self.ctx, self.fetch, self.render = key, ctx, fetch, render
        self.target = ctx.target
        self.window = sd.accepted_dates(self.target)
        self.dir = Path(out_dir) / key
        self.pages_dir = self.dir / "pages"
        self.steps: list[dict] = []
        self.links: dict[str, dict] = {}
        self.cands: dict[str, dict] = {}
        self.bodies: dict[str, str] = {}      # page url -> decoded body (fetched OK)
        self.blobs: dict[str, tuple] = {}     # candidate url -> fetch result already downloaded
        self.link_total = 0
        self.seen_link_urls: set[str] = set()
        self.recipe = ctx.recipe(key)

    # ---- recording -------------------------------------------------------
    def note_step(self, method: str, url: str | None = None, **extra) -> dict:
        rec = {"step_no": len(self.steps) + 1, "method": method, "url": url, "http_status": None,
               "content_type": None, "bytes": None, "sha256": None, "final_url": None,
               "error": None, "title": None, "seconds": 0.0, "blocking": False, "note": None}
        rec.update(extra)
        self.steps.append(rec)
        return rec

    def get(self, method: str, url: str, max_bytes: int = MAX_PAGE_BYTES, *, na_404: bool = False,
            tolerate_404: bool = False, informational: bool = False, save: bool = True,
            allow_truncated: bool = False, page: bool = False, **extra) -> tuple[dict, bytes | None]:
        """One fetch, fully recorded. ``tolerate_404`` is accepted but ignored: a 404 on a
        page we meant to read is always blocking (the page was never read)."""
        rec = self.note_step(method, url, **extra)
        t0 = time.monotonic()
        body: bytes | None = None
        status = None
        try:
            status, ctype, body, final = self.fetch(url, max_bytes)
            status = int(status)
            body = body or b""
            rec.update(http_status=status, content_type=str(ctype or ""), bytes=len(body),
                       sha256=_sha(body), final_url=final or url, title=_title(body, str(ctype or "")))
            err = classify_status(status, body, str(ctype or ""), page=page)
        except Exception as exc:  # noqa: BLE001
            code = getattr(exc, "code", None)
            if isinstance(code, int):
                status, body = code, b""
                rec.update(http_status=code, bytes=0, sha256=_sha(b""), final_url=url)
                err = classify_status(code, b"", "")
            else:
                body = None
                err = classify_exception(exc)
                rec["note"] = f"{type(exc).__name__}: {str(exc)[:160]}"
        rec["seconds"] = round(time.monotonic() - t0, 2)
        ctype_l = (rec["content_type"] or "").lower()
        if err is None and status == 200 and not body:
            err = "empty_body"
        if body is not None and len(body) >= max_bytes:
            rec["truncated"] = True
            if err is None and not allow_truncated and "html" in ctype_l:
                err = "truncated"
                rec["note"] = f"page larger than {max_bytes} bytes; links past the cut-off were not seen"
        if err is None and page and rec["final_url"] and not redirect_allowed(url, rec["final_url"]):
            rec["redirected_to_other_host"] = True
            err = "redirect_other_host"
            rec["note"] = f"the address redirected to a different website ({_host(rec['final_url'])}); not treated as this parish's own page"
        if err == "404" and na_404:
            rec["note"] = "404: this method does not apply to this site (normal, not an error)"
            rec["applicable"] = False
            err = None
        elif err == "404":
            rec["note"] = "404: page not found, so it was never read"
        if err:
            rec["blocking"] = not informational
        rec["error"] = err
        if err == "js_shell":
            rec["note"] = "the page is an empty JavaScript shell (almost no text, no links): the real content was not seen"
        elif err == "challenge":
            rec["note"] = "the site answered with a block / cookie / checking-your-browser page, not its real content"
        if save and body and (err in (None, "404", "truncated", "redirect_other_host", "js_shell", "challenge")):
            self.save_page(body)
        ok = err in (None, "redirect_other_host") and status is not None and 200 <= status < 300
        return rec, (body if ok or (err == "truncated") else None)

    def save_page(self, body: bytes) -> str:
        sha = _sha(body)[:12]
        self.pages_dir.mkdir(parents=True, exist_ok=True)
        path = self.pages_dir / f"{sha}.html.gz"
        if not path.exists():
            with gzip.open(path, "wb") as fh:
                fh.write(body)
        return str(path.relative_to(self.dir))

    # ---- dates & candidates ---------------------------------------------
    def date_for(self, label: str, url: str) -> tuple[date | None, str]:
        name = urlparse(url).path.rsplit("/", 1)[-1]
        for text, src in ((label, "label"),):
            try:
                found = (extract_bulletin_date(text) if text else None) or (sd.date_from_label(text, self.target, url) if text else None)
            except Exception:
                found = None
            if found:
                return found, src
        try:
            found = extract_bulletin_date(url) or sd.date_from_label(name, self.target, url)
        except Exception:
            found = None
        return (found, "url") if found else (None, "none")

    def add_link(self, url: str, label: str, kind: str, page: str, found_by: str, step_no: int,
                 *, considered: bool, ignored_reason: str | None = None) -> dict:
        d, src = self.date_for(label, url)
        rec = self.links.get(url)
        if rec is None:
            rec = {"url": url, "label": label[:160], "kind": kind, "date": _iso(d), "date_source": src,
                   "in_window": d in self.window if d else False, "found_on": page,
                   "found_by": [found_by], "step_no": step_no, "considered": considered,
                   "ignored_reason": ignored_reason}
            self.links[url] = rec
        elif found_by not in rec["found_by"]:
            rec["found_by"].append(found_by)
        return rec

    def scan(self, body: str, page_url: str, found_by: str, step_no: int) -> dict:
        """Record every document / dated-article link on one page."""
        directory = sd.is_directory_url(page_url)
        anchors = sd._anchors(body, page_url)
        accepted = {c.url for c in sd.document_candidates(body, page_url, self.target)}
        docs = arts = 0
        for absolute, label in anchors:
            if absolute not in self.seen_link_urls:
                self.seen_link_urls.add(absolute)
                self.link_total += 1
            kind = sd._kind_for(absolute)
            if kind is not None and not sd.is_social_url(absolute):
                docs += 1
                norm = sd._normalise_document_url(absolute)
                ok = norm in accepted and not directory
                reason = None if ok else ("diocese directory page: files there are not this parish's" if directory
                                          else "harvest filter: not bulletin-shaped (policy/form/logo/undated image)")
                rec = self.add_link(norm, label, kind, page_url, found_by, step_no, considered=ok, ignored_reason=reason)
                if ok:
                    self.add_candidate(norm, label, kind, page_url, found_by, step_no, rec)
            elif kind is None and not sd.is_social_url(absolute) and not directory:
                text = f"{label} {urlparse(absolute).path}"
                d, _src = self.date_for(label, absolute)
                if d and (sd._BULLETIN_WORD_RE.search(text) or "bulletin" in text.lower()):
                    arts += 1
                    self.add_link(absolute.split("#", 1)[0], label, "article", page_url, found_by, step_no, considered=True)
        return {"anchors": len(anchors), "document_links": docs, "dated_articles": arts}

    def add_candidate(self, url: str, label: str, kind: str, page: str, found_by: str, step_no: int, link: dict | None = None):
        if url in self.cands:
            if found_by not in self.cands[url]["found_by"]:
                self.cands[url]["found_by"].append(found_by)
            return
        link = link or self.add_link(url, label, kind, page, found_by, step_no, considered=True)
        self.cands[url] = {"url": url, "label": label[:160], "kind": kind, "date": link["date"],
                           "date_source": link["date_source"], "found_on": page, "found_by": [found_by],
                           "found_step": step_no}

    def scan_step(self, body: bytes, page_url: str, found_by: str, parent_step: int) -> None:
        text = body.decode("utf-8", errors="ignore")
        self.bodies[page_url] = text
        stats = self.scan(text, page_url, found_by, parent_step)
        for u, link in self.links.items():   # a dated article page that loaded (however it was reached)
            if link["kind"] == "article" and _norm_url(u) == _norm_url(page_url):
                link["article_page_ok"] = True
                link["article_page_step"] = parent_step
                link["article_page_sha256"] = self.steps[parent_step - 1].get("sha256")
        rec = self.note_step("M2_link_scan", page_url, note=f"read page from step {parent_step}", **{"scan": stats})
        rec["scan"] = stats

    # ---- the ladder ------------------------------------------------------
    def start_pages(self) -> list[tuple[str, str]]:
        ctx, key = self.ctx, self.key
        status = ctx.status.get(key) or {}
        out: list[tuple[str, str]] = []
        seen: set[str] = set()

        def add(url, role):
            url = str(url or "").strip()
            if url.startswith(("http://", "https://")) and _norm_url(url) not in seen:
                seen.add(_norm_url(url))
                out.append((url, role))

        add(status.get("url"), "address the harvest used (parish_status)")
        add(self.recipe.get("start_url"), "recipe start page")
        for st in self.recipe.get("steps") or []:
            if isinstance(st, dict) and str(st.get("action") or "").lower() == "goto":
                add(st.get("url"), "recipe step")
        add(sd.found_website_for(key, ctx.found_path), "parish's own website (found_websites.json)")
        try:
            add(sd.remembered_page_for(key, ctx.memory_path), "page where it was found last time (discovery_memory.json)")
        except Exception:
            pass
        return out

    def run(self) -> None:
        ctx, key, target = self.ctx, self.key, self.target
        status = ctx.status.get(key) or {}

        # --- R1 recipe (no network) ---
        recipe = self.recipe
        steps = [{k: v for k, v in (s or {}).items() if k in ("action", "url", "selector", "text", "count")}
                 for s in (recipe.get("steps") or []) if isinstance(s, dict)]
        r1 = self.note_step("R1_recipe_on_file", recipe.get("start_url"),
                            note="recipe read from disk; NOT replayed here (the harvest's own replay result is in R2)")
        r1["recipe"] = {"file": str(ctx.recipes[key].relative_to(ctx.repo)) if key in ctx.recipes else None,
                        "site_type": recipe.get("site_type"), "steps": steps, "alias_of": recipe.get("alias_of"),
                        "skip": recipe.get("skip"), "status": recipe.get("status"),
                        "placeholder": sd.recipe_is_placeholder(recipe) if recipe else None,
                        "allows_discovery": sd.recipe_allows_discovery(recipe) if recipe else None}

        # --- R2 harvest result (no network) ---
        hs = harvest_said(ctx, key)
        r2 = self.note_step("R2_harvest_result", status.get("url"), note=hs["plain"])
        r2["harvest"] = hs

        # --- R3 shared bulletins (read-only) ---
        r3 = self.note_step("R3_shared_bulletins")
        try:
            from harvester.shared_bulletins import load_partners
            partners = sorted(load_partners(ctx.repo / "parishes").get(key, set()))
            r3["partners"] = partners
            r3["partners_current"] = [
                {"key": p, "last_pdf_week": (ctx.status.get(p) or {}).get("last_pdf_week"),
                 "sha256": (ctx.status.get(p) or {}).get("last_pdf_sha256")} for p in partners]
            r3["note"] = ("declared to share a bulletin with: " + ", ".join(partners)) if partners else "no declared shared bulletin"
        except Exception as exc:  # noqa: BLE001
            r3.update(error="not_run", blocking=True, note=f"shared_bulletins could not be read: {exc}")

        # --- M1 start pages ---
        starts = self.start_pages()
        primary_ok: list[tuple[str, bytes, str, int]] = []   # (final_url, body, role, step_no)
        for url, role in starts:
            eligible = sd.eligible_start_url(url)
            if sd.is_social_url(url):
                self.note_step("M1_start_page", url, role=role, note="social media page: cannot be read by the harvest; not scanned (informational)")
                continue
            rec, body = self.get("M1_start_page", url, informational=not eligible, page=True, role=role)
            if body is not None and not rec["error"] or (body is not None and rec["error"] == "redirect_other_host"):
                if eligible:
                    primary_ok.append((rec["final_url"] or url, body, role, rec["step_no"]))
                self.scan_step(body, rec["final_url"] or url, "M1", rec["step_no"])
            if not eligible:
                rec["note"] = (rec.get("note") or "") + " [diocese/social address, informational only]"
        eligible_starts = [u for u, _ in starts if sd.eligible_start_url(u)]
        self.problem_flags: list[str] = []
        if not eligible_starts:
            self.problem_flags.append("no_own_website_known")
        elif not any(not self.steps[n - 1]["error"] for (_u, _b, _r, n) in primary_ok):
            self.problem_flags.append("no_own_website_page_could_be_read")

        # --- M3 bulletin pages one click away ---
        followed: list[str] = []
        # (sd.bulletin_page_links keeps only 6 per page, the harvest's own cap; we read every such link)
        for final_url, body, _role, _no in list(primary_ok):
            for link in self.all_bulletin_page_links(body.decode("utf-8", errors="ignore"), final_url):
                if link not in followed and _norm_url(link) not in {_norm_url(u) for u, _ in starts}:
                    followed.append(link)
        bulletin_pages_ok: list[str] = []
        for link in followed[:MAX_BULLETIN_PAGES_FOLLOWED]:
            rec, body = self.get("M3_bulletin_page", link, page=True)
            if body is not None and not rec["error"]:
                bulletin_pages_ok.append(rec["final_url"] or link)
                self.scan_step(body, rec["final_url"] or link, "M3", rec["step_no"])
        self.cap_step("M3_bulletin_page", followed, MAX_BULLETIN_PAGES_FOLLOWED, "bulletin-looking pages")

        self.start_anchors = max([_anchor_count(b.decode("utf-8", errors="ignore")) for (_u, b, _r, _n) in primary_ok] or [0])
        # --- M5 / M6 per own origin ---
        origins: list[str] = []
        for u in eligible_starts + [f for f, *_ in primary_ok]:
            o = _origin(u)
            if o and o not in origins and sd.eligible_start_url(o + "/"):
                origins.append(o)
        self.cap_step("M5_wordpress_media", origins, MAX_ORIGINS, "website addresses (origins)")
        origins = origins[:MAX_ORIGINS]
        for o in origins:
            for word in ("newsletter", "bulletin"):
                url = sd.wordpress_media_url(o + "/", word)
                rec, body = self.get("M5_wordpress_media", url, 400_000, na_404=True, allow_truncated=True)
                if body is None:
                    continue
                if rec.get("truncated"):
                    rec.update(error="truncated", blocking=True, note="the media list was cut off at the download limit; items past it were not seen")
                    continue
                try:
                    items = json.loads(body.decode("utf-8", errors="ignore"))
                except ValueError:
                    items = None
                if not isinstance(items, list):
                    if "html" in (rec["content_type"] or "").lower() and self.real_page_like(body):
                        rec["note"] = "answered with the site's ordinary web page, not a media list: this site has no WordPress API (normal)"
                        rec["applicable"] = False
                    elif "html" in (rec["content_type"] or "").lower():
                        rec.update(error="unreadable", blocking=True,
                                   note="answered 200 with a page that does not look like the site's real page (no title/links, or a block or cookie page): cannot tell whether the API exists")
                    else:
                        rec.update(error="unreadable", blocking=True, note="answered 200 but the answer could not be read as a media list")
                    continue
                rec["items"] = len(items)
                for c in sd.wordpress_candidates(body, target):
                    link = self.add_link(c.url, c.label, c.kind, url, "M5", rec["step_no"], considered=True)
                    if c.date and link["date"] is None:
                        link.update(date=_iso(c.date), date_source="upload_date", in_window=c.date in self.window)
                    self.add_candidate(c.url, c.label, c.kind, url, "M5", rec["step_no"], link)
            for path in ("/sitemap.xml", "/wp-sitemap.xml", "/feed/"):
                self.read_feed(o + path)

        # --- M4 dated articles in window ---
        article_urls: list[str] = []
        for page, text in list(self.bodies.items()):
            if sd.is_directory_url(page):
                continue
            for link in sd.current_bulletin_article_links(text, page, target):
                if link not in article_urls:
                    article_urls.append(link)
        for rec in self.links.values():
            if rec["kind"] == "article" and rec["in_window"] and rec["url"] not in article_urls \
                    and _host(rec["url"]) in {_host(o) for o in origins}:
                article_urls.append(rec["url"])
        visited = {_norm_url(u) for u in self.bodies} | {_norm_url(u) for u, _ in starts}
        todo_articles = [a for a in article_urls if _norm_url(a) not in visited]
        articles_pages: list[str] = []
        for link in todo_articles[:MAX_ARTICLES_FOLLOWED]:
            rec, body = self.get("M4_dated_article", link, page=True)
            if body is not None and not rec["error"]:
                page = rec["final_url"] or link
                articles_pages.append(page)
                self.scan_step(body, page, "M4", rec["step_no"])
                art = self.links.get(link)
                if art is not None:
                    art["article_page_ok"] = True
                    art["article_page_step"] = rec["step_no"]
                    art["article_page_sha256"] = rec["sha256"]
        self.cap_step("M4_dated_article", todo_articles, MAX_ARTICLES_FOLLOWED, "dated articles")
        self.article_pages = articles_pages

        # --- R4 newsletter brain ---
        self.newsletter_brain(primary_ok, origins)
        # --- R5 pattern detector ---
        self.pattern_variants()
        # --- R6 recipe brain ---
        self.recipe_brain(starts)
        # --- R7 discovery ledger ---
        self.ledger(origins)
        # --- R8 cloud folders ---
        self.cloud(starts)
        # --- M7 browser ---
        self.browser(primary_ok, bulletin_pages_ok)

    def real_page_like(self, body: bytes) -> bool:
        """Does this HTML answer look like the site's own real page (so a 'no API here' soft-404 is believable)?"""
        raw = body[:400_000].decode("utf-8", errors="ignore")
        title = _TITLE_RE.search(raw[:60000])
        if not (title and title.group(1).strip()):
            return False
        if classify_html(body, page=True) is not None:
            return False
        return _anchor_count(raw) >= max(3, int(0.25 * getattr(self, "start_anchors", 0)))

    def cap_step(self, method: str, items: list, limit: int, what: str) -> None:
        """A silent cap is a hole in the proof: say so, and block an 'absent' verdict."""
        if len(items) > limit:
            skipped = items[limit:]
            self.note_step("cap_reached", error="cap_reached", blocking=True,
                           note=f"{method}: {len(skipped)} of {len(items)} {what} were NOT examined (limit {limit})",
                           skipped=[str(x)[:200] for x in skipped[:20]])

    def all_bulletin_page_links(self, body: str, page_url: str) -> list[str]:
        origin_host = _host(page_url)
        out: list[str] = []
        for absolute, label in sd._anchors(body, page_url):
            if sd._kind_for(absolute) is not None or _host(absolute) != origin_host:
                continue
            path = urlparse(absolute).path
            if not (sd._BULLETIN_WORD_RE.search(label) or sd._BULLETIN_WORD_RE.search(path)):
                continue
            clean = absolute.split("#", 1)[0]
            if clean not in out and clean.rstrip("/") != page_url.split("#", 1)[0].rstrip("/"):
                out.append(clean)
        return out

    def read_feed(self, url: str, depth: int = 0) -> None:
        rec, body = self.get("M6_sitemap_feed", url, 2_000_000, na_404=True, allow_truncated=True)
        if body is None:
            return
        if rec.get("truncated"):
            rec.update(error="truncated", blocking=True, note="cut off at the download limit; entries past it were not seen")
            return
        text = body.decode("utf-8", errors="ignore")
        if "html" in (rec["content_type"] or "").lower() and "<loc" not in text.lower() and "<item" not in text.lower() \
                and "<entry" not in text.lower():
            if self.real_page_like(body):
                rec["note"] = "answered with the site's ordinary web page, not a sitemap/feed: this site has none (normal)"
                rec["applicable"] = False
            else:
                rec.update(error="unreadable", blocking=True,
                           note="answered 200 with a page that does not look like the site's real page: cannot tell whether a sitemap/feed exists")
            return
        if re.search(r"<sitemapindex", text, re.I) and depth == 0:
            subs = [html_lib.unescape(m) for m in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", text, re.I)]
            useful = [u for u in subs if not re.search(r"taxonom|users?\b|categor|tags?\b|author", u, re.I)]
            rank = lambda u: (0 if re.search(r"post|news|attach|media|page", u, re.I) else 1)  # noqa: E731
            useful.sort(key=rank)
            rec["items"] = len(subs)
            rec["note"] = f"sitemap index with {len(subs)} sub-sitemaps ({len(subs) - len(useful)} about categories/users skipped as irrelevant)"
            for sub in useful[:MAX_SUBSITEMAPS]:
                self.read_feed(sub, depth=1)
            self.cap_step("M6_sitemap_feed", useful, MAX_SUBSITEMAPS, "sub-sitemaps")
            return
        synthetic = _synthetic_anchors(text)
        rec["items"] = len(synthetic.splitlines()) if synthetic else 0
        if not synthetic:
            if "<urlset" in text.lower() or "<rss" in text.lower() or "<feed" in text.lower():
                rec["note"] = "valid but empty sitemap/feed"
            else:
                rec.update(error="unreadable", blocking=True, note="answered 200 but could not be read as a sitemap or feed")
            return
        self.scan(synthetic, url, "M6", rec["step_no"])

    # ---- repo methods ----------------------------------------------------
    def probe(self, method: str, url: str, label: str, strategy: str, extra: dict | None = None) -> None:
        rec, body = self.get(method, url, MAX_FILE_BYTES, na_404=True, tolerate_404=False,
                             save=False, allow_truncated=True, strategy=strategy, **(extra or {}))
        if body is None or rec["error"]:
            return
        ctype = rec["content_type"].lower()
        is_pdf = body.startswith(b"%PDF")
        if is_pdf or ("image" in ctype and "html" not in ctype):
            kind = "pdf" if is_pdf else "image"
            rec["hit"] = f"a real {kind} file answered at this guessed address"
            self.blobs[url] = (rec["http_status"], rec["content_type"], body, rec["final_url"] or url, rec["step_no"])
            link = self.add_link(url, label, kind, "(guessed address)", method[:2], rec["step_no"], considered=True)
            self.add_candidate(url, label, kind, "(guessed address)", method, rec["step_no"], link)
        elif "html" in ctype or "json" in ctype:
            self.save_page(body)
            if "json" in ctype:
                for c in sd.wordpress_candidates(body, self.target):
                    link = self.add_link(c.url, c.label, c.kind, url, method, rec["step_no"], considered=True)
                    self.add_candidate(c.url, c.label, c.kind, url, method, rec["step_no"], link)
            else:
                rec["note"] = (rec.get("note") or "") + "answered with a web page (not a file); links on it read"
                self.scan_step(body, rec["final_url"] or url, method, rec["step_no"])

    def newsletter_brain(self, primary_ok, origins) -> None:
        try:
            from harvester import newsletter_brain as nb
        except Exception as exc:  # noqa: BLE001
            self.note_step("R4_newsletter_brain", error="not_run", blocking=True, note=f"could not load newsletter_brain: {exc}")
            return
        learned = [s.get("id") for s in nb.stored_steps()]
        self.note_step("R4_newsletter_brain", note="learned ways applied below: " + ", ".join(map(str, learned)))
        pages = [(u, b) for (u, b, _r, _n) in primary_ok][:2] or [(o + "/", b"") for o in origins[:1]]
        probed: set[str] = set()
        count = 0
        skipped_probes: list[str] = []
        for page_url, body in pages:
            try:
                cands = nb.invent_candidates(body.decode("utf-8", errors="ignore"), page_url, self.target)
            except Exception as exc:  # noqa: BLE001
                self.note_step("R4_newsletter_brain", page_url, error="not_run", blocking=True, note=f"invent_candidates failed: {exc}")
                continue
            extra = nb.extra_sunday_names(_host(page_url), self.target)
            summary = self.note_step("R4_newsletter_brain", page_url,
                                     note=f"{len(cands)} addresses: page links + invented Sunday names; host-specific names {extra or 'none'}")
            for c in cands:
                url = c.url
                if url in probed:
                    continue
                probed.add(url)
                if c.kind == "invented" and count >= MAX_BRAIN_PROBES:
                    skipped_probes.append(url)
                    continue
                if c.kind != "invented":
                    # a link already on the page: scanned, not guessed
                    kind = sd._kind_for(url)
                    if kind:
                        link = self.add_link(url, c.label or "", kind, page_url, "R4", summary["step_no"], considered=True)
                        self.add_candidate(url, c.label or "", kind, page_url, "R4_newsletter_brain.links_on_page", summary["step_no"], link)
                    continue
                count += 1
                self.probe("R4_newsletter_brain", url, c.why, c.strategy_id, {"why": c.why})
            for name in extra:
                url = f"{_origin(page_url)}/wp-content/uploads/{self.target.year}/{self.target.month:02d}/{name}"
                if url not in probed:
                    probed.add(url)
                    if count >= MAX_BRAIN_PROBES:
                        skipped_probes.append(url)
                        continue
                    count += 1
                    self.probe("R4_newsletter_brain", url, "host-specific Sunday name", "extra_sunday_names", {})
        if skipped_probes:
            self.note_step("cap_reached", error="cap_reached", blocking=True,
                           note=f"R4_newsletter_brain: {len(skipped_probes)} guessed addresses were NOT tried (limit {MAX_BRAIN_PROBES})",
                           skipped=skipped_probes[:20])

    def pattern_variants(self) -> None:
        try:
            from harvester.utils import generate_url_variants
        except Exception as exc:  # noqa: BLE001
            self.note_step("R5_pattern_variants", error="not_run", blocking=True, note=f"could not load: {exc}")
            return
        status = self.ctx.status.get(self.key) or {}
        bases = []
        for u in [status.get("url")] + [r.get("url") for r in self.ctx.report_rows.get(self.key, [])]:
            u = str(u or "")
            if sd.eligible_start_url(u) and sd._kind_for(u) and u not in bases:
                bases.append(u)
        if not bases:
            self.note_step("R5_pattern_variants", note="no earlier bulletin file address with a date in it, so no date formats to vary (not applicable)")
            return
        self.cap_step("R5_pattern_variants", bases, 2, "earlier file addresses")
        for base in bases[:2]:
            try:
                variants = generate_url_variants(base, self.target)
            except Exception as exc:  # noqa: BLE001
                self.note_step("R5_pattern_variants", base, error="not_run", blocking=True, note=str(exc))
                continue
            self.note_step("R5_pattern_variants", base, note=f"{len(variants)} other date formats (patterns A-E) of this file name")
            self.cap_step("R5_pattern_variants", variants, 10, "date-format variants")
            for v in variants[:10]:
                self.probe("R5_pattern_variants", v.replace(" ", "%20"), "date-format variant", "pattern_detector", {})

    def recipe_brain(self, starts) -> None:
        try:
            from harvester import recipe_brain as rb
        except Exception as exc:  # noqa: BLE001
            self.note_step("R6_recipe_brain", error="not_run", blocking=True, note=f"could not load recipe_brain: {exc}")
            return
        eligible = [u for u, _ in starts if sd.eligible_start_url(u)]
        if not eligible:
            self.note_step("R6_recipe_brain", note="no own website address, so no remembered tricks apply (not applicable)")
            return
        start = eligible[0]
        try:
            hint = rb.hint_for_url(start)
            probes = rb.candidate_probe_urls(start, self.target)
        except Exception as exc:  # noqa: BLE001
            self.note_step("R6_recipe_brain", start, error="not_run", blocking=True, note=f"recipe_brain failed: {exc}")
            return
        rec = self.note_step("R6_recipe_brain", start,
                             note=(f"remembered trick: {hint.label} ({hint.confidence})" if hint else "no remembered trick for this host")
                                  + f"; {len(probes)} probe addresses")
        rec["hint"] = {"key": hint.key, "site_type": hint.site_type, "label": hint.label} if hint else None
        seen_pages = {_norm_url(u) for u in self.bodies}
        todo = [(u, t) for u, t, _pk in probes if _norm_url(u) not in seen_pages]
        for url, site_type in todo[:MAX_PROBES_PER_FAMILY]:
            self.probe("R6_recipe_brain", url, site_type, site_type, {})
        self.cap_step("R6_recipe_brain", todo, MAX_PROBES_PER_FAMILY, "remembered-trick addresses")

    def ledger(self, origins) -> None:
        ctx = self.ctx
        if not ctx.ledger_path.exists():
            self.note_step("R7_discovery_ledger", error="not_run", blocking=True,
                           note=f"ledger file not present: {ctx.ledger_path.name}")
            return
        data = _read_json(ctx.ledger_path, None)
        if not isinstance(data, dict):
            self.note_step("R7_discovery_ledger", error="not_run", blocking=True, note="ledger file could not be read")
            return
        rows = [r for r in data.get("rows") or [] if isinstance(r, dict) and r.get("parish") == self.key]
        rec = self.note_step("R7_discovery_ledger", note=f"ledger is for week {data.get('target_date')}; {len(rows)} row(s) for this parish")
        rec["ledger_rows"] = [{k: r.get(k) for k in ("verdict", "reason", "document_url", "found_on", "issue_date", "candidate_links")} for r in rows[:5]]
        if data.get("target_date") != self.target.isoformat():
            rec["note"] += " - ledger is for a different week, so it cannot show this week (not applicable)"
            return
        try:
            from harvester.discovery_fallback import eligible_discovery_url
            url = eligible_discovery_url(self.key, self.target, [u for u, _ in self.start_pages()], ledger_path=ctx.ledger_path)
        except Exception as exc:  # noqa: BLE001
            rec.update(error="not_run", blocking=True, note=rec["note"] + f"; eligibility check failed: {exc}")
            return
        rec["eligible_url"] = url
        if url:
            self.probe("R7_discovery_ledger", url, "ledger: verified earlier this week", "ledger", {})

    def cloud(self, starts) -> None:
        try:
            from harvester import cloud_folders as cf
            from harvester.cloud_urls import normalize_document_url
        except Exception as exc:  # noqa: BLE001
            self.note_step("R8_cloud_folder", error="not_run", blocking=True, note=f"could not load cloud helpers: {exc}")
            return
        urls = [u for u, _ in starts if cf.is_cloud_folder_url(u)]
        steps = self.recipe.get("steps") or []
        uses = cf.recipe_uses_cloud_folder(steps) if steps else False
        if not urls and not uses:
            return
        self.note_step("R8_cloud_folder", note=f"parish uses a cloud folder; harvest date labels for this Sunday: {cf.cloud_folder_date_tokens(self.target)}")
        for url in urls[:2]:
            rec, body = self.get("R8_cloud_folder", url, page=False)
            if body is None:
                continue
            text = body.decode("utf-8", errors="ignore")
            entries = cf.parse_drive_embedded_entries(text)
            rec["entries"] = len(entries)
            if not entries:
                rec.update(error="unreadable_listing", blocking=True,
                           note="the folder page loaded but its file list could not be read without a browser")
                continue
            year_id = cf.drive_year_folder_id(entries, self.target.year)
            if year_id:
                rec["note"] = f"listing shows year folders; opening {self.target.year}"
                rec2, body2 = self.get("R8_cloud_folder", f"https://drive.google.com/embeddedfolderview?id={year_id}")
                entries = cf.parse_drive_embedded_entries(body2.decode("utf-8", errors="ignore")) if body2 else []
                if not entries:
                    rec2.update(error="unreadable_listing", blocking=True, note="year folder list could not be read")
                    continue
            for entry_id, title in entries:
                d = cf.parse_yy_mm_dd(title)
                file_url = normalize_document_url(f"https://drive.google.com/file/d/{entry_id}/view")
                link = self.add_link(file_url, title, "pdf", url, "R8", rec["step_no"], considered=True)
                if d:
                    link.update(date=_iso(d), date_source="label", in_window=d in self.window)
                self.add_candidate(file_url, title, "pdf", url, "R8_cloud_folder", rec["step_no"], link)

    def browser(self, primary_ok, bulletin_pages_ok) -> None:
        if self.render is None:
            self.note_step("unavailable", error="unavailable", blocking=True,
                           note="Playwright is not installed here, so pages that build their links with JavaScript were NOT checked")
            return
        pages = [u for (u, *_r) in primary_ok][:1] + bulletin_pages_ok[:2]
        if not pages:
            self.note_step("M7_playwright", error="no_page", blocking=True, note="no own-website page to open in the browser")
            return
        for url in pages:
            rec = self.note_step("M7_playwright", url)
            t0 = time.monotonic()
            try:
                res = self.render(url) or {}
            except Exception as exc:  # noqa: BLE001
                res = {"status": 0, "html": "", "final_url": url, "error": f"{classify_exception(exc)}: {exc}"}
            rec["seconds"] = round(time.monotonic() - t0, 2)
            html_text = res.get("html") or ""
            data = html_text.encode("utf-8", errors="ignore")
            rec.update(http_status=res.get("status"), content_type="text/html (rendered)", bytes=len(data),
                       sha256=_sha(data), final_url=res.get("final_url") or url, title=_title(data, "html"))
            if res.get("error"):
                rec["error"] = str(res["error"]).split(":", 1)[0] or "other"
                rec["blocking"] = True
                rec["note"] = str(res["error"])[:160]
                continue
            st = int(res.get("status") or 0)
            err = classify_status(st, data, "text/html", page=True) if st else "no_status"
            if err is None and not html_text:
                err = "empty_body"
            if err is None and not redirect_allowed(url, rec["final_url"]):
                err = "redirect_other_host"
                rec["note"] = f"the browser ended on a different website ({_host(rec['final_url'])})"
            if err:
                rec["error"] = err
                rec["blocking"] = True
                rec["note"] = rec.get("note") or f"the rendered page was not usable ({err})"
                if html_text:
                    self.save_page(data)
                continue
            self.save_page(data)
            rec["scan"] = self.scan(html_text, rec["final_url"], "M7", rec["step_no"])


_HEADING_WORDS = {
    "parish", "bulletin", "newsletter", "weekly", "news", "notices", "sheet", "the", "a", "of", "for", "and", "st", "saint",
    "holy", "family", "ordinary", "time", "advent", "lent", "easter", "christmas", "sunday", "week", "year", "pastoral",
    "first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth", "eleventh", "twelfth",
    "thirteenth", "fourteenth", "fifteenth", "sixteenth", "seventeenth", "eighteenth", "nineteenth", "twentieth",
    "twenty", "thirty", "mary", "mother", "god", "epiphany", "pentecost", "trinity", "lord", "our", "corpus", "christi",
    "all", "saints", "souls", "ascension", "baptism", "christ", "king", "palm", "passion", "no", "issue", "vol", "volume",
    "a", "b", "c", "weekend", "this", "to", "in", "parishes", "church", "united", "diocese",
}
_NOT_HEADING_RE = re.compile(r"\b(mass|masses|confession|confessions|times?|from|after|next|until|deadline|raffle|meeting|"
                             r"collection|rehearsal|rehearsals|starting|begins?|every|on|at)\b", re.I)
_MONTH_WORDS = {"january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december",
                "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept", "oct", "nov", "dec"}


def heading_line_for(first_text: str, when: date, extra_words: set[str]) -> tuple[str | None, bool]:
    """(the first-page line that carries *when*, is it in heading position?).

    Heading position: a line that is only bulletin name / liturgical name / parish name plus the date
    ('Parish Bulletin 20th December 2026', '4th Sunday of Advent 20 December 2026'), or the first line of the
    page when it carries the date and no ordinary-sentence words (Mass, confession, times, from, after...)."""
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in first_text.splitlines() if ln.strip()]
    for idx, line in enumerate(lines[:60]):
        try:
            found = extract_bulletin_date(line) or sd.date_from_label(line, when, "")
        except Exception:
            found = None
        if found != when:
            continue
        words = [w for w in re.findall(r"[a-z]+|\d+", line.lower())]
        rest = [w for w in words if not w.isdigit() and w not in _MONTH_WORDS and w not in ("st", "nd", "rd", "th")
                and w not in _HEADING_WORDS and w not in extra_words]
        vocab_only = not rest
        first_line_ok = idx == 0 and not _NOT_HEADING_RE.search(line)
        return line, bool(vocab_only or first_line_ok)
    return None, False


def label_date_kind(d: date, target: date, window: set) -> str:
    """Why a label date is outside the window: after_window / wrong_year / recent / old."""
    if d > max(window):
        return "after_window"
    for year in (target.year - 1, target.year, target.year + 1):
        try:
            if d.replace(year=year) in window and d.year != year:
                return "wrong_year"
        except ValueError:
            pass
    if 0 < (min(window) - d).days <= OUTSIDE_WINDOW_DAYS:
        return "recent"
    return "old"


def _host(url: str) -> str:
    return (urlparse(url).hostname or "").lower().removeprefix("www.")


def _synthetic_anchors(text: str) -> str:
    """Turn sitemap / RSS / Atom text into <a> tags so the same link reader works."""
    out = []
    for m in re.finditer(r"<item\b.*?</item>|<entry\b.*?</entry>", text, re.S | re.I):
        block = m.group(0)
        title = re.search(r"<title[^>]*>(.*?)</title>", block, re.S | re.I)
        link = re.search(r"<link[^>]*>([^<]+)</link>", block, re.I) or re.search(r"<link[^>]*href=[\"']([^\"']+)", block, re.I)
        if link:
            label = re.sub(r"<!\[CDATA\[|\]\]>", "", title.group(1)).strip() if title else ""
            out.append(f'<a href="{html_lib.escape(link.group(1).strip(), quote=True)}">{label}</a>')
    for m in re.finditer(r"<loc>\s*([^<\s]+)\s*</loc>", text, re.I):
        out.append(f'<a href="{html_lib.escape(html_lib.unescape(m.group(1)), quote=True)}">{html_lib.escape(urlparse(m.group(1)).path.rsplit("/", 1)[-1])}</a>')
    return "\n".join(out)


# --------------------------------------------------------------------------
# harvest's own words, arrival history
# --------------------------------------------------------------------------

def harvest_said(ctx: Context, key: str) -> dict:
    row = (ctx.status.get(key) or {}) if ctx.status_ok else {}
    rows = ctx.report_rows.get(key, [])
    sections = []
    for r in rows:
        sections.append({"section": r["_section"], "error": r.get("error"), "reason": r.get("reason"),
                         "url": r.get("url"), "bulletin_date": r.get("bulletin_date"),
                         "failure_stage": ((r.get("diagnosis") or {}).get("failure_stage") if isinstance(r.get("diagnosis"), dict) else None)})
    published = any(s["section"] in ("downloaded", "html_links") for s in sections)
    bdate = row.get("bulletin_date") or next((s["bulletin_date"] for s in sections if s["section"] == "downloaded"), None)
    current = False
    try:
        current = bool(bdate) and date.fromisoformat(str(bdate)[:10]) in sd.accepted_dates(ctx.target) \
            and (published or row.get("outcome") == "ok")
    except ValueError:
        pass
    texts = [s["error"] or s["reason"] for s in sections if s["section"] in ("failed", "skipped", "stale_rejected") and (s["error"] or s["reason"])]
    if row.get("error") and row.get("error") not in texts:
        texts.append(row["error"])
    if current:
        plain = f"harvest published a bulletin dated {_uk(bdate)}"
    elif texts:
        plain = "harvest said: " + " | ".join(str(t)[:200] for t in texts[:3])
    elif not (ctx.status_ok or ctx.report_ok):
        plain = "harvest data on file is for a different week, so it was not used"
    else:
        plain = "harvest has no record for this parish this week"
    return {"usable": bool(ctx.status_ok or ctx.report_ok), "outcome": row.get("outcome"), "category": row.get("category"), "status_error": row.get("error"),
            "status_bulletin_date": bdate, "sections": sections, "published_current": current,
            "last_pdf_sha256": row.get("last_pdf_sha256"), "text": " | ".join(str(t)[:200] for t in texts[:3]) or None, "plain": plain}


def arrival_history(ctx: Context, key: str) -> dict:
    log = ctx.arrival.get(key) or {}
    weeks = []
    d = FIRST_WEEK
    while d <= ctx.target:
        weeks.append(d)
        d += timedelta(days=7)
    got = [w for w in weeks if w.isoformat() in log]
    hs = harvest_said(ctx, key)
    got_now = ctx.target in got or hs["published_current"]
    earlier = [w for w in got if w < ctx.target]
    return {"weeks_arrived": [_iso(w) for w in got], "weeks_missing": [_iso(w) for w in weeks if w not in got and not (w == ctx.target and got_now)],
            "got_this_week": got_now, "regular_now_missing": bool(len(earlier) >= 2 and not got_now)}


# --------------------------------------------------------------------------
# candidate checking
# --------------------------------------------------------------------------

def check_candidate(L: Ladder, c: dict) -> dict:
    target = L.target
    window = L.window
    rec = dict(c)
    rec.update(proved=False, rejected_reason=None, problem=None, http_status=None, bytes=None, sha256=None,
               starts_with_pdf=None, pages=None, printed_heading_date=None, freshness_from_name=None,
               freshness_from_heading=None, page_limit=None, shared_with=[], download_step=None)
    url = c["url"]
    cached = L.blobs.get(url)
    if cached:
        status, ctype, body, final, step_no = cached
        dl = L.note_step("D_download", url, http_status=status, content_type=ctype, bytes=len(body), sha256=_sha(body),
                         final_url=final, note=f"already downloaded in step {step_no}", reused_step=step_no)
        err = None
    else:
        dl, body = L.get("D_download", url, MAX_FILE_BYTES, save=False, allow_truncated=True)
        err = dl["error"]
        if body is None and err is None:
            err = "other"
    rec["download_step"] = dl["step_no"]
    rec["http_status"] = dl["http_status"]
    if err or body is None:
        rec["problem"] = f"could not download ({err or 'no data'})"
        return rec
    rec.update(bytes=len(body), sha256=_sha(body), final_url=dl["final_url"])
    is_pdf = body.startswith(b"%PDF")
    rec["starts_with_pdf"] = is_pdf
    ctype = (dl["content_type"] or "").lower()
    if len(body) >= MAX_FILE_BYTES:
        dl.update(error="truncated", blocking=True, note="file larger than download limit")
        rec["problem"] = "file bigger than the download limit; not fully read"
        return rec
    if c["kind"] == "pdf" and not is_pdf:
        dl.update(error="not_a_file", blocking=True, note="expected a PDF but got something else (web page or error page?)")
        rec["problem"] = "link says PDF but the answer was not a PDF"
        return rec
    if c["kind"] != "pdf" and "html" in ctype:
        dl.update(error="not_a_file", blocking=True, note="expected a document but got a web page")
        rec["problem"] = "link answered with a web page, not the document"
        return rec
    cdate = date.fromisoformat(c["date"]) if c["date"] else None
    try:
        rec["freshness_from_name"] = check_bulletin_freshness(url, target).status
    except Exception:
        pass
    printed = None
    text_less = True
    first_text = ""
    heading_conflict = False
    heading_unconfirmed = False
    single_reader = False
    p_target = p_any = None
    if is_pdf:
        try:
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(body))
            rec["pages"] = len(reader.pages)
            chars = 0
            for n_pg, pg in enumerate(list(reader.pages)[:6]):
                try:
                    pg_text = (pg.extract_text() or "")
                    chars += len(pg_text.strip())
                    if n_pg == 0:
                        first_text = pg_text
                except Exception:
                    pass
            rec["text_chars"] = chars
            text_less = chars < 30
        except Exception:
            rec["pages"] = None
        # The harvest's own reader (needs the target) AND the plain reader (no target filter):
        # the second one is what shows a stale 13/12 heading under a 20/12 label.
        try:
            p_target = heading_date_in_pdf_bytes(body, target=target)
        except Exception:
            p_target = None
        try:
            p_any = heading_date_in_pdf_bytes(body)
        except Exception:
            p_any = None
        rec["printed_heading_date_target_reader"] = _iso(p_target)
        rec["printed_heading_date_plain_reader"] = _iso(p_any)
        rec["heading_target"], rec["heading_plain"] = _iso(p_target), _iso(p_any)
        # A heading counts as this week's only when BOTH readers agree: the target-aware reader accepts any
        # in-window date anywhere on the front page ("next week 20 December"); the plain reader finds the masthead.
        if p_target is not None and p_target in window and p_any is not None and p_any not in window:
            heading_conflict = True
            printed = p_any                                  # the masthead
        elif p_target is not None and p_target not in window and p_any is not None and p_any in window:
            heading_conflict = True
            printed = p_target
        else:
            printed = p_target if p_target is not None else p_any
        rec["heading_conflict"] = heading_conflict
        # Only the target-aware reader found an in-window date: it may be any front-page line, so it
        # must sit in heading position before it can make a bulletin PRESENT.
        if not heading_conflict and p_target is not None and p_target in window and p_any is None:
            single_reader = True
            extra = {w for w in re.findall(r"[a-z]+", f"{L.ctx.display_name(L.key)} {L.key}".lower())}
            line, in_heading = heading_line_for(first_text, p_target, extra)
            rec["single_reader_line"] = line
            if not in_heading:
                heading_unconfirmed = True
        rec["single_reader"] = single_reader
        dbl = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\s*(?:&|and|\+|/)\s*(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?"
                        r"(jan\w*|feb\w*|mar\w*|apr\w*|may|jun\w*|jul\w*|aug\w*|sep\w*|oct\w*|nov\w*|dec\w*)", first_text[:600], re.I)
        rec["double_issue"] = f"{dbl.group(1)} & {dbl.group(2)} {dbl.group(3)}" if dbl else None
        rec["printed_heading_date"] = _iso(printed)
        if printed:
            rec["freshness_from_heading"] = verdict_for_extracted_date(printed, target).status
        rec["page_limit"] = page_limit_check(body, rec["pages"], L.recipe, target, L.dir / "tmp")
        L.ctx.register_sha(L.key, rec["sha256"])
        rec["shared_with"] = [{"key": k, "declared": _declared(L.ctx, L.key, k)} for k in L.ctx.others_with_sha(L.key, rec["sha256"])]

    rec["blocking"] = False
    rec["confirmation"] = None
    label_date, url_date = _separate_dates(c.get("label") or "", url, target)
    rec["label_date"], rec["url_date"] = _iso(label_date), _iso(url_date)
    in_window = cdate is not None and cdate in window
    printed_in = printed is not None and printed in window

    row = L.ctx.status.get(L.key) or {}
    try:
        last_week = date.fromisoformat(str(row.get("last_pdf_week") or "")[:10])
    except ValueError:
        last_week = None
    rec["same_file_as_last_week"] = bool(row.get("last_pdf_sha256") and row.get("last_pdf_sha256") == rec["sha256"]
                                         and last_week is not None and last_week < target)
    if rec["same_file_as_last_week"]:
        rec["rejected_reason"] = "same_file_as_last_week"
        base = (f"identical bytes (sha256 {rec['sha256'][:12]}) to the bulletin the harvest published for "
                f"{_uk(last_week)}")
        if printed_in or in_window or heading_conflict or heading_unconfirmed:
            # the file says "this week" yet is last week's bytes: a person must decide
            rec.update(blocking=True, problem=(
                f"same file as last week's but its {'heading' if printed_in else 'link'} says this week "
                f"({_uk(printed if printed_in else cdate)}) - double-issue or republished, needs a person. {base}"))
        else:
            rec["problem"] = f"{base}: this is last week's file, not a new one"
        return rec

    heading_conf = "single_reader_heading" if single_reader else "heading_confirmed"

    def block(reason: str, plain: str) -> dict:
        rec.update(blocking=True, rejected_reason=reason, problem=plain)
        return rec

    def prove(how: str, proof: str, d: date | None = None, source: str | None = None) -> dict:
        if rec.get("double_issue"):
            proof += f" FLAG double_issue: the heading names two issues ({rec['double_issue']})."
        rec.update(proved=True, confirmation=how, proof=proof)
        if d is not None:
            rec["date"] = _iso(d)
        if source:
            rec["date_source"] = source
        return rec

    if heading_unconfirmed:
        return block("heading_unconfirmed",
                     "only one reader found a date, and it was not in the heading - "
                     f"{(rec.get('single_reader_line') or 'a line that is not on the first page')!r} - needs a person")
    if heading_conflict:
        other = p_target if p_target in window else p_any
        masthead = p_any if p_target in window else p_target
        return block("masthead_conflict",
                     f"label says {_uk(cdate) if cdate else 'no date'}, masthead says {_uk(masthead)}, another line mentions "
                     f"{_uk(other)} - needs a person")
    if cdate is not None and in_window:
        if printed is not None and not printed_in:
            return block("label_and_printed_date_disagree",
                         f"the link says {_uk(cdate)} but the heading printed inside the file says {_uk(printed)}: "
                         "cannot tell which is right")
        if printed_in:
            return prove(heading_conf, f"dated {_uk(cdate)} by its {c['date_source']}; the heading printed inside the file agrees ({_uk(printed)})"
                         + (" (only one of the two readers found it, in the heading)" if single_reader else ""))
        # label date only, nothing readable inside the file
        if (not is_pdf or text_less) and label_date is not None and label_date == url_date and label_date in window:
            return prove("label_only", f"dated {_uk(cdate)} by both link text and file name; the file has no readable text "
                         "(scan/image), so the content could not be confirmed")
        return block("date_on_label_only", f"the link says {_uk(cdate)} but the date could not be confirmed inside the file "
                     "(date on the label only, content not confirmed)")
    if cdate is not None:
        if printed_in and c.get("label_kind") != "after_window" and cdate.day != printed.day:
            return block("date_typo_unconfirmed",
                         f"the link says {_uk(cdate)} but the heading says {_uk(printed)}: they do not share a day, so this is not a simple "
                         "typo on the link - needs a person")
        if printed_in:
            # label date outside the window (wrong year, typo, after the window) but BOTH readers say this week
            rec.update(proved=True, confirmation=heading_conf, date_typo_on_label=True, label_date_original=c["date"],
                       **({"double_issue_flag": True} if rec.get("double_issue") else {}),
                       date=_iso(printed), date_source="printed_heading",
                       proof=(f"the link says {_uk(cdate)} but the heading printed inside the file says {_uk(printed)}: "
                              "the date on the link looks like a typo (date_typo_on_label); the file itself is this week's"))
            return rec
        if printed is None and c.get("label_kind") in ("after_window", "wrong_year") and (text_less or not is_pdf):
            return block("could_not_confirm_label_date",
                         f"the link says {_uk(cdate)} (wrong year or after this week, which can be a typo) and the file has no readable "
                         "heading, so a typo on the label cannot be ruled out")
        rec["rejected_reason"] = "dated_outside_window"
        return rec
    # undated link
    if not is_pdf:
        return block("could_not_date", "an undated document that is not a PDF: could not date it")
    if printed_in:
        return prove(heading_conf, f"no date in the link; heading printed inside the file is {_uk(printed)}"
                     + (" (only one of the two readers found it, in the heading)" if single_reader else ""), printed, "printed_heading")
    if printed is not None:
        rec["rejected_reason"] = "printed_heading_not_this_week"
        rec["problem"] = f"the heading printed inside the file says {_uk(printed)}, not this week"
        return rec
    if text_less:
        return block("could_not_read_date", "could not read the date: image-only PDF (no text to read)")
    return block("could_not_read_date", "could not find a date in the text of this undated PDF")


def _separate_dates(label: str, url: str, target: date) -> tuple[date | None, date | None]:
    name = urlparse(url).path.rsplit("/", 1)[-1]
    try:
        ld = (extract_bulletin_date(label) or sd.date_from_label(label, target, url)) if label else None
    except Exception:
        ld = None
    try:
        ud = extract_bulletin_date(url) or sd.date_from_label(name, target, url)
    except Exception:
        ud = None
    return ld, ud


def _declared(ctx: Context, a: str, b: str) -> bool:
    try:
        from harvester.shared_bulletins import is_declared_shared
        return bool(is_declared_shared(a, b, ctx.repo / "parishes"))
    except Exception:
        return False


# --------------------------------------------------------------------------
# one parish, end to end
# --------------------------------------------------------------------------

def prove_parish(key: str, ctx: Context, out_dir: Path, fetch: Callable | None = None, render="auto") -> dict:
    fetch = fetch or sd.default_fetch
    if render == "auto":
        render = default_render if playwright_importable() else None
    L = Ladder(key, ctx, fetch, render, out_dir)
    L.dir.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    L.run()

    # which candidates to download
    window = L.window
    pool = []
    outside = []
    skipped = []
    for c in L.cands.values():
        d = date.fromisoformat(c["date"]) if c["date"] else None
        if c["kind"] not in ("pdf", "docx", "image"):
            continue
        if d is not None and d not in window:
            c["label_kind"] = label_date_kind(d, ctx.target, window)
            c["suspect"] = c["label_kind"] in ("after_window", "wrong_year", "recent")
            outside.append(c)          # kept in page order: pages list the newest first
        elif d is None and c["kind"] != "pdf":
            skipped.append({"url": c["url"], "label": c["label"], "date": None, "reason": "undated non-PDF: could not date it"})
            L.note_step("D_download", c["url"], error="could_not_date", blocking=True,
                        note="an undated Word/image file: it could not be dated, so it could not be ruled out")
        else:
            pool.append(c)
    # Every label dated outside the window (wrong year, typo, after the window, older) gets its heading read,
    # newest-by-page-order first, suspicious labels before plainly old ones; the rest are recorded.
    ordered = sorted(outside, key=lambda c: not c["suspect"])
    to_check, rest = ordered[:MAX_OUTSIDE_WINDOW_DOWNLOADS], ordered[MAX_OUTSIDE_WINDOW_DOWNLOADS:]
    unchecked_suspects = [c for c in rest if c["suspect"]]
    if unchecked_suspects:
        L.note_step("cap_reached", error="cap_reached", blocking=True,
                    note=(f"D_download: {len(unchecked_suspects)} files with suspicious label dates (wrong year / after this week / "
                          f"just before it) were NOT opened to read their heading (limit {MAX_OUTSIDE_WINDOW_DOWNLOADS})"),
                    skipped=[c["url"] for c in unchecked_suspects[:20]])
    for c in rest:
        d = date.fromisoformat(c["date"])
        skipped.append({"url": c["url"], "label": c["label"], "date": c["date"], "clearly_stale_by_label": not c["suspect"],
                        "reason": (f"clearly not this week by its label date {_uk(d)} (recorded, not downloaded)" if not c["suspect"]
                                   else f"label date {_uk(d)}: heading NOT read (download limit)")})
    pool.extend(to_check)
    pool.sort(key=lambda c: (c["date"] is not None and date.fromisoformat(c["date"]) not in window, c["date"] is None,
                             abs((date.fromisoformat(c["date"]) - ctx.target).days) if c["date"] else 99, c["kind"] != "pdf"))
    over = pool[MAX_DOWNLOADS:]
    pool = pool[:MAX_DOWNLOADS]
    for c in over:
        L.note_step("D_download", c["url"], error="not_run", blocking=True, note=f"download limit {MAX_DOWNLOADS} reached; this file was not checked")
    checked = [check_candidate(L, c) for c in pool]
    for c in checked:
        if c.get("blocking") and not c["proved"]:
            L.problem_flags.append(f"{c['rejected_reason']}: {c['problem']} [{c['url']}]")

    proved = sorted((c for c in checked if c["proved"]), key=lambda c: c["confirmation"] != "heading_confirmed")
    # an article dated this week that has no downloadable file on it
    article_hits = [r for r in L.links.values() if r["kind"] == "article" and r["in_window"] and r.get("article_page_ok")]
    blocking = [s for s in L.steps if s["error"] and s["blocking"]]
    methods = _method_summary(L, checked)

    ev = {"key": key, "display_name": ctx.display_name(key), "target": ctx.target.isoformat(), "schema": SCHEMA,
          "window": [min(window).isoformat(), max(window).isoformat()],
          "started_with": [{"url": u, "role": r} for u, r in L.start_pages()],
          "steps": L.steps, "links_examined": L.link_total,
          "links": sorted(L.links.values(), key=lambda r: (r["date"] or "", r["url"]), reverse=True)[:500],
          "candidates": checked, "not_downloaded": skipped, "methods": methods,
          "harvest_said": harvest_said(ctx, key), "history": arrival_history(ctx, key),
          "seconds": round(time.monotonic() - t0, 1)}
    all_dates = [(r["date"], r["url"]) for r in L.links.values() if r["date"]]
    all_dates += [(c["printed_heading_date"], c["url"]) for c in checked if c.get("printed_heading_date")]
    if all_dates:
        nd, nu = max(all_dates)
        ev["newest_date_seen"], ev["newest_date_url"] = nd, nu
    else:
        ev["newest_date_seen"] = ev["newest_date_url"] = None

    failing = [{"step_no": s["step_no"], "method": s["method"], "url": s["url"], "error": s["error"], "note": s["note"]} for s in blocking]
    if proved:
        best = proved[0]
        ev["verdict"] = "PRESENT"
        first_no = best["found_step"]
        earlier = [m for m in methods if m["first_step"] < first_no and m["method"] not in ("R1_recipe_on_file", "R2_harvest_result", "R3_shared_bulletins")]
        ev["found"] = {"url": best["url"], "date": best["date"], "date_source": best["date_source"], "sha256": best["sha256"],
                       "bytes": best["bytes"], "pages": best["pages"], "kind": best["kind"], "found_on": best["found_on"],
                       "found_by": best["found_by"], "proof": best.get("proof"), "confirmation": best["confirmation"],
                       "date_typo_on_label": bool(best.get("date_typo_on_label")), "label_date": best.get("label_date_original"),
                       "double_issue": best.get("double_issue"), "heading_target": best.get("heading_target"), "heading_plain": best.get("heading_plain"),
                       "earlier_methods_that_found_nothing_first": [{"method": m["method"], "result": m["result"]} for m in earlier]}
        hs = ev["harvest_said"]
        ev["harvest_said_text"] = hs["plain"]
        ev["missed"] = (not hs["published_current"]) if hs["usable"] else None
        ev["confirmation"] = best["confirmation"]
        ev["explanation"] = (f"A current bulletin is on the site: dated {_uk(best['date'])} ({best['proof']})."
                             + (" FLAG: date_typo_on_label." if best.get("date_typo_on_label") else "")
                             + (f" FLAG: double_issue ({best['double_issue']})." if best.get("double_issue") else "")
                             + (" CONFIRMATION: DATE FROM THE LINK ONLY (label_only), content could not be read." if best["confirmation"] == "label_only" else ""))
    elif blocking or L.problem_flags or article_hits:
        if article_hits and not proved:
            a = article_hits[0]
            L.problem_flags.append(f"page_date_only_file_not_found: a page dated {_uk(a['date'])} ('{a['label'][:80]}') loads, but no file was found on it [{a['url']}]")
            ev["article_page_only"] = {"url": a["url"], "date": a["date"], "label": a["label"], "sha256": a.get("article_page_sha256")}
        ev["verdict"] = "UNPROVEN"
        ev["failing_steps"] = failing
        ev["problem_flags"] = L.problem_flags
        ev["explanation"] = ("Could not prove absence: " + "; ".join(
            [f"step {f['step_no']} ({f['method']}) {f['error']}" for f in failing[:6]] + L.problem_flags[:3]))
        ev["harvest_said_text"] = ev["harvest_said"]["plain"]
    else:
        ev["verdict"] = "ABSENT"
        nd = ev["newest_date_seen"]
        ev["explanation"] = (f"Every method finished with no error and nothing dated this week was found among "
                             f"{L.link_total} links. " + (f"The newest dated item on the site is {_uk(nd)}." if nd else "No dated bulletin of any week was seen."))
        ev["harvest_said_text"] = ev["harvest_said"]["plain"]
    ev["steps_tried"] = len([s for s in L.steps if s["method"] not in ("M2_link_scan",) and s["method"] != "R1_recipe_on_file"])
    ev["why_not_taken"] = derive_why_not_taken(ev, ctx, L.recipe)
    return ev


def _method_summary(L: Ladder, checked: list[dict]) -> list[dict]:
    order: dict[str, dict] = {}
    for s in L.steps:
        m = order.setdefault(s["method"], {"method": s["method"], "first_step": s["step_no"], "steps": 0, "errors": [], "found": 0})
        m["steps"] += 1
        if s["error"] and s["blocking"]:
            m["errors"].append(f"{s['error']}")
    for c in checked:
        for fb in c["found_by"]:
            base = next((k for k in order if fb.startswith(k.split("_")[0]) or fb == k), None)
            if base and c["proved"]:
                order[base]["found"] += 1
    out = []
    for m in sorted(order.values(), key=lambda x: x["first_step"]):
        m["result"] = ("found the current bulletin" if m["found"] else
                       ("ERROR: " + ", ".join(sorted(set(m["errors"]))) if m["errors"] else "ran without error; nothing current found"))
        out.append(m)
    return out


def derive_why_not_taken(ev: dict, ctx: Context, recipe: dict | None = None) -> list[dict]:
    """Reasons the harvest could have missed a PRESENT bulletin. Evidence only."""
    out: list[dict] = []
    hs = ev.get("harvest_said") or {}
    found = ev.get("found") or {}
    cand = next((c for c in ev.get("candidates", []) if c["url"] == found.get("url")), None)
    if ev.get("verdict") == "PRESENT" and ev.get("missed"):
        if hs.get("text"):
            out.append({"reason": "harvest_error", "plain": f"The harvest reported: {hs['text']}", "evidence": hs["text"]})
        if cand and cand.get("page_limit") and cand["page_limit"].get("would_reject"):
            pl = cand["page_limit"]
            out.append({"reason": "page_limit", "plain": f"The current file {pl['plain']}.", "evidence": pl})
        for sh in (cand or {}).get("shared_with", []):
            out.append({"reason": "shared_file", "plain": f"The same file (sha256 {cand['sha256'][:12]}) is also the bulletin of {sh['key']}"
                        + (" (declared as shared)." if sh["declared"] else " (not declared as shared)."), "evidence": sh})
        rcp = recipe if recipe is not None else ctx.recipe(ev["key"])
        known = {_norm_url(u) for u in [rcp.get("start_url")] + [s.get("url") for s in rcp.get("steps") or [] if isinstance(s, dict)] if u}
        page = _norm_url(found.get("found_on") or "")
        if rcp and found.get("url") and page and page not in known and "recipe" in (hs.get("text") or "").lower():
            out.append({"reason": "recipe_click_path_stale", "plain": f"The saved click-path opens {sorted(known)[:2]} but the bulletin is on {found['found_on']}.",
                        "evidence": {"recipe_urls": sorted(known), "found_on": found["found_on"]}})
        status_url = (ctx.status.get(ev["key"]) or {}).get("url") or ""
        if status_url and sd.is_directory_url(status_url):
            out.append({"reason": "harvest_pointed_at_diocese_card", "plain": f"The harvest address on file is a diocese page ({status_url}), not the parish's own website.", "evidence": status_url})
        if cand and cand.get("date_source") == "printed_heading":
            out.append({"reason": "date_only_inside_file", "plain": "The link carries no date; only the heading inside the PDF proves it is current.", "evidence": cand.get("printed_heading_date")})
        if not out:
            out.append({"reason": "no_cause_shown", "plain": "The bulletin is on the site, but nothing in the records shows why the harvest missed it.", "evidence": None})
    for c in ev.get("candidates", []):
        if c.get("same_file_as_last_week"):
            out.append({"reason": "same_file_as_last_week", "plain": c["problem"], "evidence": c["sha256"]})
    if ev.get("verdict") == "ABSENT" and ev.get("newest_date_seen"):
        out.append({"reason": "newest_is_older_than_window", "plain": f"The newest dated item on the site is {_uk(ev['newest_date_seen'])}, before this week.", "evidence": ev.get("newest_date_url")})
    if ev.get("verdict") == "UNPROVEN":
        for flag in ev.get("problem_flags", [])[:5]:
            out.append({"reason": "unconfirmed", "plain": flag, "evidence": flag})
        for f in ev.get("failing_steps", [])[:5]:
            out.append({"reason": "step_failed", "plain": f"Step {f['step_no']} ({PLAIN.get(f['method'], f['method'])}) did not complete: {f['error']}.", "evidence": f})
    return out


# --------------------------------------------------------------------------
# plain-English page for one parish
# --------------------------------------------------------------------------

def _describe(s: dict) -> str:
    what = PLAIN.get(s["method"], s["method"])
    url = f" {s['url']}" if s.get("url") else ""
    if s["method"] == "M2_link_scan":
        sc = s.get("scan") or {}
        return f"{what}{url} - {sc.get('anchors', 0)} links, {sc.get('document_links', 0)} files, {sc.get('dated_articles', 0)} dated articles"
    if s.get("error"):
        if s["error"] == "not_run":
            res = f"NOT RUN - {s.get('note')}"
        elif s["error"] == "unavailable":
            res = f"COULD NOT BE DONE - {s.get('note')}"
        else:
            res = f"PROBLEM ({s['error']})" + (" - blocks a 'not there' verdict" if s.get("blocking") else " - harmless")
    elif s.get("applicable") is False:
        res = "not used by this site (normal)"
    elif s.get("http_status"):
        res = f"OK, {s['http_status']}, {s.get('bytes') or 0} bytes"
    else:
        res = s.get("note") or "recorded"
    extra = ""
    note_used = res == s.get("note")
    if s.get("hit"):
        extra = f" - {s['hit']}"
    elif s.get("note") and not s.get("error") and not note_used and s["method"] not in ("M1_start_page",) \
            and s.get("applicable") is not False:
        extra = f" - {s['note']}"
    text = f"{what}{url} -> {res}{extra}"
    return text if len(text) <= 330 else text[:327] + "..."


def render_why(ev: dict) -> str:
    target = _uk(ev["target"])
    lines = [f"# {ev['display_name']} ({ev['key']}) - week of {target}", ""]
    verdict_plain = {"PRESENT": "A CURRENT BULLETIN IS ON THE SITE", "ABSENT": "NO CURRENT BULLETIN ON THE SITE (every method checked, no errors)",
                     "UNPROVEN": "COULD NOT PROVE EITHER WAY (some checks failed)"}[ev["verdict"]]
    lines += [f"**Verdict: {verdict_plain}**", "", ev["explanation"], ""]
    if ev["verdict"] == "PRESENT":
        f = ev["found"]
        lines += [f"- Link: {f['url']}", f"- Date: {_uk(f['date'])} (from the {f['date_source']})",
                  f"- Fingerprint (sha256): {f.get('sha256')}", f"- Found by: {', '.join(f['found_by'])}",
                  f"- How the date was confirmed: " + ("DATE FROM THE LINK ONLY (confirmation: label_only) - the file has no readable text, so its content was not confirmed"
                                                    if f.get("confirmation") == "label_only" else
                                                    ("confirmation: single_reader_heading - only one reader found the date (in the heading); check by eye"
                                                     if f.get("confirmation") == "single_reader_heading" else "the heading printed inside the file agrees")),
                  f"- Published by the harvest: " + ("unknown (harvest data is for another week)" if ev.get("missed") is None else ('NO - MISSED' if ev.get('missed') else 'yes'))]
        if f.get("double_issue"):
            lines.append(f"- FLAG double_issue: the heading names two issues ({f['double_issue']})")
        lines.append(f"- What the two heading readers said: target-aware reader {_uk(f.get('heading_target'))}, plain masthead reader {_uk(f.get('heading_plain'))}")
        if f.get("date_typo_on_label"):
            lines.append(f"- FLAG date_typo_on_label: the link says {_uk(f.get('label_date'))} but the file's own heading says {_uk(f['date'])}")
        for m in f.get("earlier_methods_that_found_nothing_first", []):
            lines.append(f"- Earlier method: {PLAIN.get(m['method'], m['method'])} - {m['result']}")
        lines.append("")
    lines += [f"What the harvest said: {ev['harvest_said']['plain']}", ""]
    h = ev.get("history") or {}
    if h:
        lines += [f"Weeks we got it: {', '.join(_uk(w) for w in h['weeks_arrived']) or 'none since 22/11/2026'}",
                  f"Weeks missing: {', '.join(_uk(w) for w in h['weeks_missing']) or 'none'}", ""]
    if ev["verdict"] == "UNPROVEN" and ev.get("problem_flags"):
        lines += ["What stops us proving it:"] + [f"- {x}" for x in ev["problem_flags"][:12]] + [""]
    if ev.get("why_not_taken"):
        lines += ["Why the harvest did not take it / what stands in the way:"] + [f"- {w['plain']}" for w in ev["why_not_taken"]] + [""]
    steps = [s for s in ev["steps"] if s["method"] != "M2_link_scan" or True]
    real = [s for s in steps if s["method"] != "R1_recipe_on_file" or s.get("recipe")]
    lines += [f"Ways we tried ({len(real)}):"]
    for n, s in enumerate(real, 1):
        lines.append(f"{n}. [step {s['step_no']}] {_describe(s)}")
    lines += ["", f"Links examined: {ev['links_examined']}. Newest dated item seen: {_uk(ev['newest_date_seen'])}"
              + (f" ({ev['newest_date_url']})" if ev.get("newest_date_url") else "")]
    lines += ["", "Files looked at:"]
    if not ev["candidates"]:
        lines.append("- none dated this week or undated PDF")
    for c in ev["candidates"]:
        lines.append(f"- {c['url']} dated {_uk(c['date'])} ({c['date_source']}); {c['bytes']} bytes; pages {c['pages']}; "
                     f"printed heading {_uk(c['printed_heading_date'])}; sha256 {c['sha256']}; "
                     + (f"PROVED current (confirmation: {c.get('confirmation')})" if c["proved"] else f"not proved ({c['problem'] or c['rejected_reason']})")
                     + (f"; {c['page_limit']['plain']}" if c.get("page_limit") else ""))
    stale = [n for n in ev.get("not_downloaded", []) if n.get("clearly_stale_by_label")]
    others = [n for n in ev.get("not_downloaded", []) if not n.get("clearly_stale_by_label")]
    if stale:
        lines.append(f"Older files the site lists, clearly not this week by their dates ({len(stale)}): "
                     + ", ".join(f"{_uk(n['date'])}" for n in sorted(stale, key=lambda n: n['date'] or '', reverse=True)[:40]))
        for n in stale[:40]:
            lines.append(f"- {_uk(n['date'])}: {n['url']}")
    for n in others[:15]:
        lines.append(f"- not downloaded: {n['url']} ({n['reason']})")
    lines.append("")
    return "\n".join(lines)


# --------------------------------------------------------------------------
# outputs
# --------------------------------------------------------------------------

def write_parish(ev: dict, out_dir: Path) -> None:
    d = Path(out_dir) / ev["key"]
    d.mkdir(parents=True, exist_ok=True)
    (d / "evidence.json").write_text(json.dumps(ev, indent=2, ensure_ascii=False), encoding="utf-8")
    (d / "why.md").write_text(render_why(ev), encoding="utf-8")


SCHEMA = 2


def load_evidence(out_dir: Path, target: date) -> dict[str, dict]:
    out = {}
    for p in sorted(Path(out_dir).glob("*/evidence.json")):
        data = _read_json(p, None)
        if isinstance(data, dict) and data.get("target") == target.isoformat() and data.get("schema") == SCHEMA:
            out[data["key"]] = data
    return out


def finalise(ctx: Context, out_dir: Path, evidence: dict[str, dict], note: str = "",
             expected: list[str] | None = None, not_run: list[str] | None = None,
             expected_count: int | None = None) -> dict:
    """Cross-parish pass (same file under two parishes), then summary files.

    ``expected`` is the full list of parishes this report should cover; any without a result
    (never run, run stopped, missing shard) are listed as NOT RUN, never silently dropped.
    """
    stopped = set(not_run or [])
    if expected is not None:
        evidence = {k: v for k, v in evidence.items() if k in set(expected)}
    evidence = {k: v for k, v in evidence.items() if k not in stopped}
    by_sha: dict[str, set[str]] = {}
    for k, ev in evidence.items():
        for c in ev.get("candidates", []):
            if c.get("sha256") and c.get("starts_with_pdf"):
                by_sha.setdefault(c["sha256"], set()).add(k)
    for k, ev in list(evidence.items()):
        changed = False
        for c in ev.get("candidates", []):
            if not c.get("sha256"):
                continue
            others = (by_sha.get(c["sha256"], set()) | set(ctx.status_sha.get(c["sha256"], []))) - {k}
            have = {s["key"] for s in c.get("shared_with", [])}
            if others - have:
                c["shared_with"] = [{"key": o, "declared": _declared(ctx, k, o)} for o in sorted(others)]
                changed = True
        if changed:
            ev["why_not_taken"] = derive_why_not_taken(ev, ctx)
            write_parish(ev, out_dir)
    rows = [summary_row(ev) for ev in evidence.values()]
    not_run_keys = sorted(stopped | ((set(expected) - set(evidence)) if expected is not None else set()))
    checked = len(rows)
    expected_n = len(expected) if expected is not None else (expected_count if expected_count is not None else checked + len(not_run_keys))
    counts = {"parishes": checked, "expected": expected_n, "not_run": max(len(not_run_keys), expected_n - checked)}
    counts["missed"] = sum(1 for r in rows if r["missed"])
    counts["regular_now_missing"] = sum(1 for r in rows if r["regular_now_missing"])
    for g in ("PRESENT", "UNPROVEN", "ABSENT"):
        counts[g] = sum(1 for r in rows if r["verdict"] == g)
    notes = list(ctx.notes) + ([note] if note else [])
    summary = {"target": ctx.target.isoformat(), "counts": counts, "notes": notes, "not_run": not_run_keys, "parishes": rows}
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    (Path(out_dir) / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    (Path(out_dir) / "summary.md").write_text(render_summary(summary), encoding="utf-8")
    return summary


def summary_row(ev: dict) -> dict:
    f = ev.get("found") or {}
    missed = ev.get("missed") is True
    hist = ev.get("history") or {}
    group = "missed" if missed else ev["verdict"]
    return {"key": ev["key"], "name": ev["display_name"], "verdict": ev["verdict"], "missed": missed,
            "missed_unknown": ev.get("verdict") == "PRESENT" and ev.get("missed") is None, "group": group,
            "confirmation": ev.get("confirmation"), "date_typo_on_label": bool((ev.get("found") or {}).get("date_typo_on_label")),
            "double_issue": (ev.get("found") or {}).get("double_issue"),
            "regular_now_missing": bool(hist.get("regular_now_missing")), "weeks_arrived": hist.get("weeks_arrived", []),
            "newest_date_seen": f.get("date") if ev["verdict"] == "PRESENT" else ev.get("newest_date_seen"),
            "link": f.get("url") or ev.get("newest_date_url") or (ev.get("article_page_only") or {}).get("url"),
            "harvest_said": ev.get("harvest_said_text"),
            "explanation": ev["explanation"], "steps_tried": ev.get("steps_tried")}


def _cell(text) -> str:
    return str(text or "").replace("|", "/").replace("\n", " ")[:160]


def render_summary(summary: dict) -> str:
    rows, c = summary["parishes"], summary["counts"]
    t = _uk(summary["target"])
    LINES = [f"# Parish Press proof report - week of {t}", "",
             f"Parishes expected {c.get('expected', c['parishes'])}, checked {c['parishes']}, not run {c.get('not_run', 0)}. "
             f"Bulletin on site but NOT published (missed): {c['missed']}. "
             f"Used to arrive, now missing: {c['regular_now_missing']}. "
             f"Could not prove either way: {c['UNPROVEN']}. Proved not on the site: {c['ABSENT']}. "
             f"Bulletin found: {c['PRESENT']}.", ""]
    for n in summary.get("notes", []):
        LINES += [f"**Note:** {n}", ""]
    LINES += ["A parish is only listed as 'NOT ON SITE' when every check finished with no error. "
              "Anything blocked, timed out, cut off or not possible is 'COULD NOT PROVE'. "
              "Open `<parish>/why.md` for the full proof.", ""]
    head = "| Parish | Result | Newest date seen | Link | What the harvest said |\n|---|---|---|---|---|"

    def section(title, items, label):
        LINES.append(f"## {title} ({len(items)})")
        LINES.append("")
        if not items:
            LINES.extend(["None.", ""])
            return
        LINES.append(head)
        for r in sorted(items, key=lambda r: r["name"].lower()):
            LINES.append(f"| {_cell(r['name'])} | {label(r)} | {_uk(r['newest_date_seen']) if r['newest_date_seen'] else '-'} | "
                         f"{_cell(r['link'])} | {_cell(r['harvest_said'])} |")
        LINES.append("")

    def found_label(r):
        text = "BULLETIN FOUND"
        if r.get("confirmation") == "label_only":
            text += " (confirmation: label_only - date from the link only, content not confirmed)"
        if r.get("double_issue"):
            text += f" (double_issue: {r['double_issue']})"
        if r.get("date_typo_on_label"):
            text += " (date_typo_on_label: the link's date is wrong, the file's own heading is this week)"
        if r.get("confirmation") == "single_reader_heading":
            text += " (confirmation: single_reader_heading)"
        if r["missed"]:
            text = "FOUND - MISSED" + (" (single_reader_heading)" if r.get("confirmation") == "single_reader_heading" else "") + (" (confirmation: label_only)" if r.get("confirmation") == "label_only" else "")
        if r.get("missed_unknown"):
            text += " (harvest data is for another week)"
        return text

    nr = summary.get("not_run") or []
    if nr or c.get("not_run"):
        LINES.append(f"## NOT RUN ({c.get('not_run', len(nr))})")
        LINES.append("")
        LINES.append("These parishes have NO result for this report (the run stopped, a shard is missing, or they were never reached). "
                     "They are not 'absent' and not 'checked'." + (f" Keys: {', '.join(nr)}" if nr else
                                                                  " Their keys are unknown (only a count was supplied)."))
        LINES.append("")
    lab = {"UNPROVEN": "COULD NOT PROVE", "ABSENT": "NOT ON SITE (all checks clean)"}
    label_any = lambda r: found_label(r) if r["verdict"] == "PRESENT" else lab[r["verdict"]]  # noqa: E731
    section("REGULAR-NOW-MISSING: we used to get these", [r for r in rows if r["regular_now_missing"]], label_any)
    section("MISSED: bulletin is on the site but was not published", [r for r in rows if r["missed"]], found_label)
    section("COULD NOT PROVE: some checks failed or were blocked", [r for r in rows if r["verdict"] == "UNPROVEN"], label_any)
    section("NOT ON SITE: every check clean, nothing current", [r for r in rows if r["verdict"] == "ABSENT"], label_any)
    single = lambda r: r["verdict"] == "PRESENT" and r.get("confirmation") == "single_reader_heading"  # noqa: E731
    section("PRESENT - only one reader confirmed the date (check by eye)", [r for r in rows if single(r)], found_label)
    section("FOUND and published", [r for r in rows if r["verdict"] == "PRESENT" and not r["missed"] and not single(r)], found_label)
    return "\n".join(LINES)


# --------------------------------------------------------------------------
# politeness: one request per host at a time, a pause between requests
# --------------------------------------------------------------------------

STOP = threading.Event()


class HostLimiter:
    def __init__(self, min_delay: float = 1.0):
        self.min_delay = min_delay
        self._locks: dict[str, threading.Lock] = {}
        self._last: dict[str, float] = {}
        self._guard = threading.Lock()

    def hold(self, host: str):
        limiter = self

        class _Ctx:
            def __enter__(self_inner):
                with limiter._guard:
                    self_inner.lock = limiter._locks.setdefault(host, threading.Lock())
                self_inner.lock.acquire()
                wait = limiter._last.get(host, 0.0) + limiter.min_delay - time.monotonic()
                if wait > 0:
                    time.sleep(wait)
                return self_inner

            def __exit__(self_inner, *exc):
                limiter._last[host] = time.monotonic()
                self_inner.lock.release()
        return _Ctx()


class PoliteFetch:
    def __init__(self, fetch: Callable, limiter: HostLimiter):
        self.fetch, self.limiter = fetch, limiter

    def __call__(self, url: str, max_bytes: int = 2_000_000):
        if STOP.is_set():
            raise InterruptedError("run stopped before this request")
        with self.limiter.hold(_host(url) or "?"):
            return self.fetch(url, max_bytes)


class BrowserRenderer:
    """One Chromium per worker thread (Playwright objects must stay on their thread)."""

    def __init__(self, limiter: HostLimiter | None = None):
        self.local = threading.local()
        self.limiter = limiter

    def _state(self):
        st = getattr(self.local, "state", None)
        if st is None:
            try:
                from playwright.sync_api import sync_playwright
                pw = sync_playwright().start()
                st = (pw, pw.chromium.launch())
            except Exception as exc:  # noqa: BLE001
                st = ("failed", exc)
            self.local.state = st
        return st

    def __call__(self, url: str) -> dict:
        if STOP.is_set():
            return {"status": 0, "html": "", "final_url": url, "error": "other: run stopped"}
        st = self._state()
        if st[0] == "failed":
            return {"status": 0, "html": "", "final_url": url, "error": f"{classify_exception(st[1])}: browser could not start: {st[1]}"[:200]}
        try:
            if self.limiter:
                cm = self.limiter.hold(_host(url) or "?")
                cm.__enter__()
            try:
                page = st[1].new_page()
                try:
                    resp = page.goto(url, wait_until="domcontentloaded", timeout=45000)
                    try:
                        page.wait_for_load_state("networkidle", timeout=8000)
                    except Exception:
                        pass
                    page.wait_for_timeout(1500)
                    return {"status": resp.status if resp else 0, "html": page.content(), "final_url": page.url, "error": None}
                finally:
                    page.close()
            finally:
                if self.limiter:
                    cm.__exit__(None, None, None)
        except Exception as exc:  # noqa: BLE001
            return {"status": 0, "html": "", "final_url": url, "error": f"{classify_exception(exc)}: {str(exc)[:120]}"}

    def close_thread(self) -> None:
        st = getattr(self.local, "state", None)
        if st and st[0] != "failed":
            try:
                st[1].close()
                st[0].stop()
            except Exception:
                pass
        self.local.state = None


def interleave_by_host(keys: list[str], ctx: Context) -> list[str]:
    """Round-robin over websites so one host is never hit back to back."""
    groups: dict[str, list[str]] = {}
    for k in keys:
        row = ctx.status.get(k) or {}
        url = str(row.get("url") or ctx.recipe(k).get("start_url") or "")
        groups.setdefault(_host(url) or f"?{k}", []).append(k)
    order = sorted(groups.values(), key=lambda g: -len(g))
    out: list[str] = []
    i = 0
    while len(out) < len(keys):
        for g in order:
            if i < len(g):
                out.append(g[i])
        i += 1
    return out


# --------------------------------------------------------------------------
# run many
# --------------------------------------------------------------------------

REUSABLE = ("PRESENT", "ABSENT")   # an UNPROVEN result is always retried


def run_all(keys: list[str], ctx: Context, out_dir: Path, fetch=None, render="auto", workers: int = 4,
            force: bool = False, log: Callable[[str], None] = print, min_delay: float = 1.0,
            save_every: int = 25, note: str = "") -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    existing = load_evidence(out_dir, ctx.target)
    todo = [k for k in keys if force or existing.get(k, {}).get("verdict") not in REUSABLE]
    todo = interleave_by_host(todo, ctx)
    reused = len(keys) - len(todo)
    log(f"{len(keys)} parishes requested, {reused} already proved (reused), {len(todo)} to run")
    limiter = HostLimiter(min_delay)
    base_fetch = PoliteFetch(fetch or sd.default_fetch, limiter)
    browser = None
    if render == "auto":
        if playwright_importable():
            browser = BrowserRenderer(limiter)
            render = browser
        else:
            render = None
    for ev in existing.values():
        for c in ev.get("candidates", []):
            if c.get("sha256") and c.get("starts_with_pdf"):
                ctx.register_sha(ev["key"], c["sha256"])

    def one(k):
        try:
            ev = prove_parish(k, ctx, out_dir, base_fetch, render)
        except BaseException as exc:  # noqa: BLE001 - never lose a parish to a crash
            if STOP.is_set():
                return None          # the run was stopped: this parish is NOT RUN, not a result
            ev = {"key": k, "display_name": ctx.display_name(k), "target": ctx.target.isoformat(), "verdict": "UNPROVEN", "schema": SCHEMA,
                  "steps": [], "links_examined": 0, "candidates": [], "not_downloaded": [], "methods": [],
                  "explanation": f"The proof tool itself failed for this parish: {type(exc).__name__}: {exc}",
                  "harvest_said": harvest_said(ctx, k), "history": arrival_history(ctx, k), "newest_date_seen": None,
                  "newest_date_url": None, "failing_steps": [{"step_no": 0, "method": "tool", "url": None, "error": "tool_crash", "note": str(exc)}],
                  "why_not_taken": [], "steps_tried": 0}
            ev["harvest_said_text"] = ev["harvest_said"]["plain"]
        if STOP.is_set():
            return None
        write_parish(ev, out_dir)
        return ev

    completed: set[str] = set()
    summary = None
    pool = ThreadPoolExecutor(max_workers=max(1, workers))
    try:
        futures = [pool.submit(one, k) for k in todo]
        for fut in as_completed(futures):
            ev = fut.result()
            if ev is None:
                continue
            existing[ev["key"]] = ev
            completed.add(ev["key"])
            if len(completed) % save_every == 0:
                finalise(ctx, out_dir, existing, note, expected=keys,
                         not_run=[k for k in todo if k not in completed])   # a timeout still leaves a summary
                log(f"  {len(completed)}/{len(todo)} done (summary saved)")
    finally:
        # Write the summary on every exit path, then let any SystemExit / KeyboardInterrupt carry on:
        # a cancelled or killed run must never look like a success.
        STOP.set()
        pool.shutdown(wait=False, cancel_futures=True)
        try:
            summary = finalise(ctx, out_dir, existing, note, expected=keys,
                               not_run=[k for k in todo if k not in completed])
        finally:
            STOP.clear()
            if browser is not None:
                _close_browsers(browser, workers)
    return summary


def _close_browsers(browser: BrowserRenderer, workers: int) -> None:
    barrier = threading.Barrier(workers, timeout=20)

    def close():
        try:
            barrier.wait()
        except threading.BrokenBarrierError:
            pass
        browser.close_thread()
    pool = ThreadPoolExecutor(max_workers=workers)
    try:
        list(pool.map(lambda _i: close(), range(workers)))
    except Exception:
        pass
    finally:
        pool.shutdown(wait=False)


def merge_shards(dirs: list[Path], ctx: Context, out_dir: Path, expected: list[str] | None = None,
                 expected_count: int | None = None) -> dict:
    import shutil
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for d in dirs:
        if not Path(d).is_dir():
            continue     # a shard that never uploaded: its parishes show up as NOT RUN
        for sub in sorted(Path(d).iterdir()):
            if sub.is_dir() and (sub / "evidence.json").exists():
                dest = out_dir / sub.name
                if dest.exists():
                    shutil.rmtree(dest)
                shutil.copytree(sub, dest)
    return finalise(ctx, out_dir, load_evidence(out_dir, ctx.target), f"merged from {len(dirs)} shard folder(s)",
                    expected=expected, expected_count=expected_count)


_KEY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$")
PROTECTED_DIRS = ("Bulletins", "parishes", "docs", "harvester")


def out_problem(out: Path, repo: Path) -> str | None:
    """Why --out may not be used, or None. Output may never touch (or contain) repo data."""
    roots = {repo, REPO}
    for root in roots:
        for name in PROTECTED_DIRS:
            d = root / name
            if out == d or d in out.parents or out in d.parents:
                return (f"--out {out} is, is inside, or contains {name}/ (or the repository root). "
                        "This tool is read-only: choose another folder.")
    for root in roots:
        try:
            rel = out.relative_to(root)
        except ValueError:
            continue
        if not (rel.parts and rel.parts[0].startswith("proof-out")):
            return (f"--out {out} is inside the repository. This tool is read-only: use a folder named proof-out*, "
                    "or a path outside the repository (for example under RUNNER_TEMP).")
    return None


def main(argv: list[str] | None = None) -> int:
    import signal
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", required=True, help="harvest Sunday, YYYY-MM-DD")
    ap.add_argument("--keys", nargs="*", default=[], help="parish keys, or 'all'")
    ap.add_argument("parishes", nargs="*", help="parish keys (put them after '--'), or 'all'")
    ap.add_argument("--from-report", default="", help="comma list of report sections (downloaded,failed,skipped,stale_rejected,html_links) or 'all'")
    ap.add_argument("--keys-file", default="")
    ap.add_argument("--parish", default="", help="fuzzy name lookup; prints the plain-English page for one parish")
    ap.add_argument("--out", default="proof-out")
    ap.add_argument("--repo", default=str(REPO))
    ap.add_argument("--report", default="", help="path to report.json (default Bulletins/report.json)")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--min-delay", type=float, default=1.0, help="seconds between requests to the same host")
    ap.add_argument("--chunk", default="", help="N/M: run only slice N of M (for matrix shards)")
    ap.add_argument("--merge", nargs="+", default=[], help="merge shard output folders into --out and rebuild the summary")
    ap.add_argument("--expect-file", default="", help="with --merge: file with every parish key the report should cover (one per line)")
    ap.add_argument("--expect", type=int, default=None, help="with --merge: how many parishes the report should cover")
    ap.add_argument("--list-keys", action="store_true", help="print the selected parish keys (before sharding) and stop")
    ap.add_argument("--force", action="store_true", help="re-run every parish, even those already proved")
    args = ap.parse_args(argv)

    try:
        target = date.fromisoformat(args.target)
    except ValueError:
        ap.error(f"--target {args.target!r} is not a date (use YYYY-MM-DD)")
    if target.weekday() != 6:
        ap.error(f"--target {args.target} is a {target.strftime('%A')}, not a Sunday. Harvest weeks are named by their Sunday.")
    repo = Path(args.repo).resolve()
    out = Path(args.out).resolve()
    problem = out_problem(out, repo)
    if problem and not args.list_keys:
        ap.error(problem)
    ctx = Context(repo, target, Path(args.report) if args.report else None)

    if args.merge:
        expected = None
        if args.expect_file:
            expected = [l.strip() for l in Path(args.expect_file).read_text(encoding="utf-8").splitlines() if l.strip()]
        summary = merge_shards([Path(d) for d in args.merge], ctx, out, expected=expected, expected_count=args.expect)
        print(json.dumps(summary["counts"]))
        return 0

    if args.parish:
        matches = find_parish(args.parish, ctx)
        if not matches:
            print(f"No parish matches '{args.parish}'.")
            return 2
        print("Closest matches: " + "; ".join(f"{n} ({k}) {s:.2f}" for s, k, n in matches))
        key = matches[0][1]
        run_all([key], ctx, out, workers=1, force=True, log=lambda m: None)
        print((out / key / "why.md").read_text(encoding="utf-8"))
        return 0

    raw_keys = list(args.keys) + list(args.parishes)
    if args.keys_file:
        raw_keys += [l.strip() for l in Path(args.keys_file).read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
    for tok in raw_keys:
        if tok.startswith("-") or (tok != "all" and not _KEY_RE.match(tok)):
            ap.error(f"parish key {tok!r} is not allowed (keys are letters, digits, '-', '_' and never start with '-')")
    keys: list[str] = []
    known = set(ctx.all_keys()) | set(ctx.recipes)
    for tok in raw_keys:
        if tok == "all":
            keys += ctx.all_keys()
        elif tok not in known:
            ap.error(f"unknown parish key {tok!r}")
        else:
            keys.append(tok)
    if args.from_report:
        picked = ctx.keys_from_report([x.strip() for x in args.from_report.split(",") if x.strip()])
        if not picked and not ctx.report_ok:
            ap.error("; ".join(ctx.notes) or "Bulletins/report.json does not match --target, so --from-report has nothing to use")
        keys += picked
    keys = sorted(dict.fromkeys(keys))
    if not keys:
        ap.error("no parishes selected (use --keys, positional keys after '--', --keys-file, --from-report or --parish)")
    if args.list_keys:
        print("\n".join(keys))
        return 0
    note = ""
    if args.chunk:
        m = re.fullmatch(r"(\d+)/(\d+)", args.chunk)
        if not m or not (1 <= int(m.group(1)) <= int(m.group(2))):
            ap.error("--chunk must look like 3/8 (slice 3 of 8)")
        n, total = int(m.group(1)), int(m.group(2))
        keys = keys[n - 1::total]
        note = f"shard {n} of {total}"

    def on_term(_signum, _frame):
        raise SystemExit(143)
    try:
        signal.signal(signal.SIGTERM, on_term)
    except ValueError:
        pass
    summary = run_all(keys, ctx, out, workers=args.workers, force=args.force, min_delay=args.min_delay, note=note)
    print(json.dumps(summary["counts"]))
    print(f"Wrote {out / 'summary.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
