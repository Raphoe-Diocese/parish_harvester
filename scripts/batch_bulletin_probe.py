#!/usr/bin/env python3
"""Batch-discover genuine weekly parish bulletin documents from research leads.

Never publishes a candidate or edits a parish recipe. Only records verified
PDF/image bytes with a date independently found in the link URL or caption.
A later per-parish harvest must still validate the actual bulletin masthead.
"""
from __future__ import annotations

import argparse
import concurrent.futures
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from http.client import InvalidURL
import json
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
import ssl
import threading
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from harvester import site_discovery
from harvester.config import target_sunday
from harvester.discovery_identity import disproved_parish_origin
from harvester.utils import extract_date_from_string, extract_date_from_slug

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / "docs/discovery/research-queue-2026-11-15.json"
HARVEST_REPORT = ROOT / "Bulletins/report.json"
OUTPUT = ROOT / "docs/discovery/batch-bulletin-probes.json"
CURSOR = ROOT / "parishes/batch_probe_cursor.json"
ADDITIONAL = ROOT / "docs/discovery/additional-web-leads-2026-11-20.json"
# The Brain's memory (GAMEPLAN E9): how each parish's bulletin was found.
# The harvest's site discovery reads it first next week.
DISCOVERY_MEMORY = ROOT / "parishes/discovery_memory.json"
FOUND_WEBSITES = ROOT / "parishes/found_websites.json"
RECIPES = ROOT / "parishes/recipes"
USER_AGENT = "ParishPress-BatchDiscovery/1.0 (+https://www.parishpress.ie/)"
BAD = re.compile(r"gdpr|consent|standing.order|gift.aid|donat|privacy|cookie|safeguard|baptism.form|application.form|finance|accounts|lotto|raffle|poster|advert|logo|background|wedding", re.I)
GOOD = re.compile(r"newsletter|bulletin|parish.news|sunday|mass.sheet|weekly", re.I)
FILES = re.compile(r"\.(pdf|jpe?g|png)(?:$|[?#])", re.I)
SOCIAL = {"facebook.com", "instagram.com", "youtube.com", "x.com", "twitter.com", "tiktok.com"}
SHARED_UPLOAD_HOSTS = {"churchtv.ie", "dioceseofkerry.ie"}
MAX_HTML = 6_000_000  # Wix / Webflow pages run 1.5–4 MB (Frank 02/12: 'the scanner is wrong')
MAX_FILE = 12_000_000


def host(url: str) -> str:
    return (urlparse(url).hostname or "").lower().removeprefix("www.")


def allowed(url: str) -> bool:
    p = urlparse(url)
    return p.scheme in ("https", "http") and bool(p.hostname) and host(url) not in SOCIAL


# Some parish hosts refuse an unknown client name but serve the short
# "Mozilla/5.0" or curl/8.5.0 strings the harvest already uses (recipe notes
# for Togher, Donaghmore-Knockea, Sandyford). 02/12/2026: 156 of 836 leads
# were "unreachable". Try the honest name first, the others only on failure.
FALLBACK_USER_AGENTS = ("Mozilla/5.0", "curl/8.5.0")


_last_error = threading.local()


def last_fetch_error() -> str:
    """Why the last fetch() in this thread got nothing: timeout, ssl, dns,
    http_<code>, too_large, refused, blocked_host or other."""
    return getattr(_last_error, "reason", "")


def url_variants(url: str) -> list[str]:
    """The same page with/without www. and on http/https. Volunteer sites
    often answer only one of these (Frank 02/12/2026)."""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        return [url]
    hosts = [parsed.netloc]
    hosts.append(parsed.netloc[4:] if parsed.netloc.startswith("www.") else "www." + parsed.netloc)
    schemes = [parsed.scheme, "http" if parsed.scheme == "https" else "https"]
    out = []
    for scheme in schemes:
        for name in hosts:
            candidate = parsed._replace(scheme=scheme, netloc=name).geturl()
            if candidate not in out:
                out.append(candidate)
    return out


def fetch(url: str, limit: int, timeout: int = 12) -> tuple[bytes, str, str]:
    """Tolerant GET for small volunteer-run sites.

    Order: the URL as given (honest agent, then browser agents, the last one
    with a longer timeout); then www/no-www and http/https variants; then, only
    for a broken or expired certificate, once without checking it (reading a
    public page; the harvest re-downloads and re-checks anything it uses).
    """
    _last_error.reason = ""
    tries = [(url, USER_AGENT, timeout, True)] + [(url, a, timeout, True) for a in FALLBACK_USER_AGENTS]
    tries.append((url, BROWSER_AGENT, max(timeout, 30), True))
    for variant in url_variants(url)[1:]:
        tries.append((variant, BROWSER_AGENT, max(timeout, 20), True))
    ssl_failed = False
    skip_agents = False
    for target, agent, wait, verify in tries:
        if skip_agents and target == url and agent in FALLBACK_USER_AGENTS:
            continue
        data, kind, final = _fetch_once(target, limit, wait, agent, verify)
        if data or (kind and final):
            return data, kind, final
        reason = last_fetch_error()
        ssl_failed = ssl_failed or reason == "ssl"
        if reason in ("too_large", "blocked_host"):
            break
        if target == url and agent == USER_AGENT and reason in ("timeout", "dns", "refused", "reset", "ssl"):
            # A timeout, DNS or connection problem is not about who is asking:
            # skip the other short agent tries (keeps a dead site to ~1 minute).
            skip_agents = True
    if ssl_failed:
        for target in url_variants(url):
            data, kind, final = _fetch_once(target, limit, max(timeout, 20), BROWSER_AGENT, False)
            if data or (kind and final):
                return data, kind, final
        _last_error.reason = "ssl"
    return b"", "", ""


BROWSER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                 "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
_NO_VERIFY = ssl.create_default_context()
_NO_VERIFY.check_hostname = False
_NO_VERIFY.verify_mode = ssl.CERT_NONE


def _classify(exc: BaseException) -> str:
    if isinstance(exc, HTTPError):
        return f"http_{exc.code}"
    inner = getattr(exc, "reason", exc)
    text = f"{type(inner).__name__} {inner}".lower()
    if isinstance(inner, ssl.SSLError) or "ssl" in text or "certificate" in text:
        return "ssl"
    if "timed out" in text or isinstance(inner, TimeoutError):
        return "timeout"
    if "name or service not known" in text or "nodename" in text or "getaddrinfo" in text or "no address" in text:
        return "dns"
    if "refused" in text:
        return "refused"
    if "reset" in text:
        return "reset"
    return "other"


def _fetch_once(url: str, limit: int, timeout: int, agent: str, verify: bool = True) -> tuple[bytes, str, str]:
    if not allowed(url):
        _last_error.reason = "blocked_host"
        return b"", "", ""
    req = Request(url, headers={
        "User-Agent": agent,
        "Accept": "text/html,application/xhtml+xml,application/pdf,image/*;q=0.8,*/*;q=0.5",
        "Accept-Language": "en-IE,en;q=0.9",
    })
    try:
        with urlopen(req, timeout=timeout, context=None if verify else _NO_VERIFY) as res:
            final = res.geturl()
            if not allowed(final):
                _last_error.reason = "blocked_host"
                return b"", "", ""
            kind = res.headers.get("Content-Type", "").lower()
            length = res.headers.get("Content-Length")
            if length and length.isdigit() and int(length) > limit:
                _last_error.reason = "too_large"
                return b"", kind, final
            data = res.read(limit + 1)
            if len(data) > limit:
                _last_error.reason = "too_large"
                return b"", kind, final
            return data, kind, final
    except (HTTPError, URLError, TimeoutError, OSError, ValueError, InvalidURL) as exc:
        _last_error.reason = _classify(exc)
        return b"", "", ""


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self.href = ""
        self.text: list[str] = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            self.href = attrs.get("href", "")
            self.text = []
        elif tag in {"iframe", "embed", "object"}:
            src = attrs.get("data" if tag == "object" else "src")
            if src:
                self.links.append((src, attrs.get("title") or ""))
        elif tag == "img":
            src = attrs.get("src", "")
            alt = attrs.get("alt") or ""
            if src:
                self.links.append((src, alt))

    def handle_data(self, data):
        if self.href:
            self.text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.href:
            self.links.append((self.href, " ".join(self.text)))
            self.href = ""
            self.text = []


def parse_issue_date(blob: str, year: int) -> date | None:
    found = extract_date_from_string(blob) or extract_date_from_slug(blob)
    if found:
        return found
    # Captions such as "Sunday 15th November" without a year.
    m = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?[\s_-]+(January|February|March|April|May|June|July|August|September|October|November|December)\b", blob, re.I)
    if not m:
        return None
    try:
        return datetime.strptime(f"{m.group(1)} {m.group(2)} {year}", "%d %B %Y").date()
    except ValueError:
        return None


def verify_file(raw: bytes, url: str) -> str:
    path = urlparse(url).path.lower()
    if raw.startswith(b"%PDF-") and len(raw) > 2048:
        return "pdf"
    if raw.startswith(b"\xff\xd8\xff") and len(raw) > 2048 and path.endswith((".jpg", ".jpeg")):
        return "jpeg"
    if raw.startswith(b"\x89PNG\r\n\x1a\n") and len(raw) > 2048 and path.endswith(".png"):
        return "png"
    return ""



def wordpress_media_candidates(page_url: str, sunday: date) -> list[str]:
    """Find dated newsletter files in the WordPress REST media library.

    Many WordPress homepages expose no PDF links. Only a dated *filename or
    title* matching the requested Sunday is accepted, never an upload date.
    """
    parsed = urlparse(page_url)
    if not parsed.hostname:
        return []
    api = f"{parsed.scheme}://{parsed.netloc}/wp-json/wp/v2/media?per_page=75&orderby=date&order=desc"
    raw, kind, _resolved = fetch(api, MAX_HTML, timeout=12)
    if not raw or ("json" not in kind and not raw.lstrip().startswith(b"[")):
        return []
    try:
        payload = json.loads(raw.decode("utf-8", "replace"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return []
    if not isinstance(payload, list):
        return []
    results = []
    for entry in payload:
        if not isinstance(entry, dict):
            continue
        url = str(entry.get("source_url") or "")
        title = entry.get("title") or {}
        if isinstance(title, dict):
            title = str(title.get("rendered") or "")
        combined = urlparse(url).path.rsplit("/", 1)[-1] + " " + str(title)
        if not allowed(url) or not FILES.search(url):
            continue
        bulletin_directory = bool(re.search(
            r"/(?:newsletters?|bulletins?|parish-news|weekly-news)/",
            urlparse(url).path, re.I
        ))
        if BAD.search(combined) or not (GOOD.search(combined) or bulletin_directory):
            continue
        filename = urlparse(url).path.rsplit("/", 1)[-1]
        issue = parse_issue_date(filename, sunday.year) or parse_issue_date(str(title), sunday.year)
        if issue == sunday:
            results.append(url)
    return list(dict.fromkeys(results))[:5]


def _own_parish_host(url: str) -> bool:
    """A parish's own site, not a shared upload host, CDN or cloud drive."""
    name = host(url)
    return bool(name) and (
        name not in SHARED_UPLOAD_HOSTS
        and "cdn" not in name
        and "google" not in name
        and "wordpress.com" not in name
        and "wsimg.com" not in name
        and "website-files.com" not in name
    )


# The extra site search can fetch ~15 addresses per parish. Keep the whole
# scan inside the job's 45 minutes: a short timeout per address, and no new
# site searches after SITE_SEARCH_BUDGET_S.
SITE_SEARCH_BUDGET_S = 20 * 60
_site_search_deadline: list[float] = []


def _site_discovery_fetch(url: str, max_bytes: int) -> site_discovery.FetchResult:
    """The scanner's fetch, short timeout, in site_discovery's shape."""
    data, kind, final = fetch(url, max_bytes, 6)
    return (200 if data else 404, kind, data, final or url)


def site_search(item: dict, website: str, sunday: date) -> dict | None:
    """One finding engine (GAMEPLAN E8): the harvest's own site search.

    ``harvester.site_discovery`` is what the Sunday harvest runs for parishes
    without a working recipe (WordPress media search, the start page, the
    page remembered from last week, newsletter pages one click away, Word and
    image files). The scanner used to have its own, narrower copy of that
    search. Now, when the scanner's quick look finds nothing, it runs the
    harvest's search too. Only a PDF whose printed heading is this Sunday is
    accepted here (the harvest may also take link-dated files, but the
    scanner's ledger feeds late pickup, so it keeps the stricter rule).
    """
    import time

    if _site_search_deadline and time.monotonic() > _site_search_deadline[0]:
        return None
    if not website or not _own_parish_host(website):
        return None
    if not site_discovery.eligible_start_url(website):
        return None
    from harvester.bulletin_freshness import heading_date_in_pdf_bytes
    import tempfile

    key = str(item.get("matched_parish") or "")
    remembered = site_discovery.remembered_page_for(key, DISCOVERY_MEMORY) if key else ""
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / "found.pdf"
        found = site_discovery.discover_this_week_file(
            website, sunday, dest, fetch=_site_discovery_fetch, remembered_page=remembered,
        )
        if not found or not dest.exists():
            return None
        body = dest.read_bytes()
    if not body.startswith(b"%PDF-") or heading_date_in_pdf_bytes(body, target=sunday) != sunday:
        return None
    return {
        "verdict": "candidate_verified_masthead",
        "document_url": found.get("url"),
        "file_kind": "pdf",
        "bytes": len(body),
        "issue_date": sunday.isoformat(),
        "masthead_verified": True,
        "found_by": "site_discovery:" + str(found.get("source") or ""),
        "found_on": str(found.get("page") or ""),
        "reason": "Harvest site search found a PDF with the target-Sunday masthead; parish identity still needs harvest check",
    }


def probe_one(item: dict, sunday: date) -> dict:
    initial = str(item.get("url") or "")
    result = {"parish": item.get("matched_parish"), "name": item.get("name"),
              "seed": initial, "status_hint": item.get("status_hint"),
              "source_type": item.get("source_type"), "verdict": "not_verified"}
    if disproved_parish_origin(str(result["parish"] or ""), initial):
        result["reason"] = "different_parish_origin"
        return result
    if not allowed(initial):
        result["reason"] = "unsupported_or_social_source"
        return result
    from harvester.utils import mcn_upload_church_id
    church_id = mcn_upload_church_id(initial)
    if church_id:
        from harvester.webcam_bulletin_dig import _http_json
        from harvester.utils import mcn_newsletter_url_from_profile, mcn_profile_data_url
        from harvester.bulletin_freshness import heading_date_in_pdf_bytes

        profile = _http_json(mcn_profile_data_url("https://mcn.live", church_id), method="POST")
        current = mcn_newsletter_url_from_profile(profile)
        if not current or mcn_upload_church_id(current) != church_id:
            return {**result, "reason": "no_matching_mcn_profile_document"}
        body, _, resolved = fetch(current, MAX_FILE)
        if (mcn_upload_church_id(resolved) == church_id
                and verify_file(body, resolved) == "pdf"
                and heading_date_in_pdf_bytes(body, target=sunday) == sunday):
            return {**result, "verdict": "candidate_verified_masthead",
                    "document_url": resolved, "file_kind": "pdf", "bytes": len(body),
                    "issue_date": sunday.isoformat(), "masthead_verified": True,
                    "reason": "Same MCN church ID and requested printed Sunday"}
        return {**result, "reason": "mcn_file_or_issue_date_unverified"}
    if host(initial) in {"drive.google.com", "churchmedia.tv"}:
        result["reason"] = "specialised_api_needed"
        return result

    content, kind, final = fetch(initial, MAX_FILE if FILES.search(initial) else MAX_HTML)
    if not content and FILES.search(initial) and _own_parish_host(initial):
        # A seed that is last month's file often 404s once the parish tidies
        # its uploads (Bellaghy, Kilmovee, Edgeworthstown 22/11/2026 seeds).
        # The parish's own home page is still the right place to look.
        root = urlparse(initial)
        website = f"{root.scheme}://{root.netloc}/"
        content, kind, final = fetch(website, MAX_HTML)
        if content:
            result["fallback_website"] = website
    if not content:
        result["reason"] = "unreachable_or_too_large"
        result["fetch_error"] = last_fetch_error() or "other"
        return result
    if content.startswith(b"%PDF-"):
        from harvester.bulletin_freshness import heading_date_in_pdf_bytes
        name_date = parse_issue_date(urlparse(final).path, sunday.year)
        heading_date = heading_date_in_pdf_bytes(content, target=sunday)
        if heading_date == sunday and name_date in (sunday, None):
            result.update(verdict="candidate_verified_masthead",
                          document_url=final, file_kind="pdf",
                          issue_date=sunday.isoformat(), masthead_verified=True,
                          bytes=len(content),
                          reason="Direct PDF has target-Sunday masthead; parish identity still needs checking")
        else:
            result["reason"] = "direct_pdf_stale_or_undated"
        if result["verdict"] == "candidate_verified_masthead":
            return result
        # A dated old PDF is a historical pointer, NOT the weekly source.
        # Recover from its own WordPress parish host rather than immediately
        # discarding the entire lead; never pivot into a generic CDN or Drive.
        path = urlparse(final).path.lower()
        host_name = host(final)
        if ("/wp-content/uploads/" in path
                and host_name not in SHARED_UPLOAD_HOSTS
                and "cdn" not in host_name
                and "google" not in host_name
                and "wordpress.com" not in host_name):
            root = urlparse(final)
            website = f"{root.scheme}://{root.netloc}/"
            content, kind, final = fetch(website, MAX_HTML)
            if not content:
                result["reason"] = "stale_pdf_and_website_unreachable"
                return result
            result["fallback_website"] = website
        else:
            return result
    if "html" not in kind and not content[:200].lstrip().lower().startswith((b"<!doctype", b"<html")):
        result["reason"] = "not_html"
        return result
    page = Links()
    try:
        page.feed(content.decode("utf-8", "replace"))
    except ValueError:
        result["reason"] = "invalid_html"
        return result
    # A newsletter is often on an article one click beyond the homepage.
    # Probe only same-host bulletin/newsletter links, never generic navigation.
    # This expands coverage without giving arbitrary links a PDF verdict.
    article_urls = []
    for href, caption in page.links:
        sub = urljoin(final, href.strip())
        if (allowed(sub) and host(sub) == host(final)
                and not FILES.search(sub) and sub != final
                and GOOD.search(urlparse(sub).path + " " + caption)
                and not BAD.search(urlparse(sub).path + " " + caption)):
            article_urls.append(sub)
    expanded = list(page.links)
    found_on: dict[str, str] = {urljoin(final, href.strip()): final for href, _t in page.links}
    for article in list(dict.fromkeys(article_urls))[:2]:
        subcontent, subtype, suburl = fetch(article, MAX_HTML)
        if not subcontent or "html" not in subtype:
            continue
        subpage = Links()
        subpage.feed(subcontent.decode("utf-8", "replace"))
        for href, text in subpage.links:
            absolute = urljoin(suburl or article, href)
            expanded.append((absolute, text))
            found_on.setdefault(absolute, suburl or article)

    candidates = []
    undated_candidates = []
    seen = set()
    for href, caption in expanded:
        url = urljoin(final, href.strip())
        if not allowed(url) or not FILES.search(url) or url in seen:
            continue
        seen.add(url)
        name = urlparse(url).path.rsplit("/", 1)[-1]
        blob = f"{name} {caption}"
        # Some parishes use only a date as the PDF filename, e.g.
        # /images/newsletter/15.11.2026.pdf. Trust a known bulletin directory
        # as a *candidate hint*, never as evidence of a current edition.
        bulletin_directory = bool(re.search(
            r"/(?:newsletters?|bulletins?|parish-news|weekly-news)/",
            urlparse(url).path, re.I
        ))
        if BAD.search(blob) or not (GOOD.search(blob) or bulletin_directory):
            continue
        found = parse_issue_date(name, sunday.year) or parse_issue_date(caption, sunday.year)
        # Dated URLs/captions are the strongest leads. For permanent
        # newsletter.pdf links, inspect the PDF's actual masthead instead:
        # an undated filename alone NEVER establishes freshness.
        if found == sunday:
            candidates.append(url)
        elif found is None and urlparse(url).path.lower().endswith(".pdf"):
            undated_candidates.append(url)
    if not candidates:
        # Broadly reusable recovery: WordPress media often holds the current
        # parish PDF when its homepage and archive pages have none.
        candidates.extend(wordpress_media_candidates(final, sunday))
    # Fetch at most five. Dated links win; undated links need body proof.
    candidates.extend(u for u in undated_candidates if u not in candidates)
    for url in candidates[:5]:
        body, ctype, resolved = fetch(url, MAX_FILE, timeout=20)
        file_kind = verify_file(body, resolved or url)
        if not file_kind:
            continue
        # WordPress automatically generates low-resolution image thumbnails.
        # Prefer the full image before accepting a one-page newsletter scan.
        picture_path = urlparse(resolved or url).path
        thumbnail = re.search(r"-(\d{2,4})x(\d{2,4})(?=\.(?:png|jpe?g)$)", picture_path, re.I)
        if file_kind in ("png", "jpeg") and thumbnail:
            original_url = re.sub(
                r"-(\d{2,4})x(\d{2,4})(?=\.(?:png|jpe?g)$)",
                "", resolved or url, flags=re.I,
            )
            full, _full_type, full_url = fetch(original_url, MAX_FILE, timeout=20)
            if verify_file(full, full_url or original_url) == file_kind and len(full) > len(body):
                body, resolved = full, full_url or original_url
            elif min(int(thumbnail.group(1)), int(thumbnail.group(2))) < 500:
                continue
        # A second-page scan by itself is not a complete parish bulletin.
        basename = urlparse(resolved or url).path.rsplit("/", 1)[-1]
        if file_kind in ("png", "jpeg") and re.search(r"page[-_ ]?0?[2-9](?!\d)", basename, re.I):
            continue
        # Avoid accepting Gurteen's bulletin as Headford's merely because
        # the shared ChurchTV host returned a current PDF.
        named = re.search(
            r"(?:^|[-_/])([a-z][a-z0-9]{2,32})[-_ ]+parish[-_ ]+(?:newsletter|bulletin)",
            basename, re.I,
        )
        if named:
            source_name = re.sub(r"[^a-z0-9]", "", named.group(1).lower())
            requested_name = re.sub(
                r"[^a-z0-9]", "", (str(item.get("name") or "") + " " +
                                   str(item.get("matched_parish") or "")).lower()
            )
            if source_name and source_name not in requested_name:
                continue
        masthead_date = None
        if file_kind == "pdf":
            from harvester.bulletin_freshness import heading_date_in_pdf_bytes
            masthead_date = heading_date_in_pdf_bytes(body, target=sunday)
            # An older masthead invalidates a current-looking filename.
            if masthead_date is not None and masthead_date != sunday:
                continue
        # An undated newsletter.pdf is accepted only with genuine body proof.
        if url in undated_candidates and masthead_date != sunday:
            continue
        confirmed_masthead = masthead_date == sunday
        result.update(
            found_by="scanner",
            found_on=found_on.get(url, final),
            verdict=("candidate_verified_masthead" if confirmed_masthead
                     else "candidate_verified_bytes_and_link_date"),
            document_url=resolved or url, file_kind=file_kind,
            issue_date=sunday.isoformat(), bytes=len(body),
            masthead_verified=confirmed_masthead,
            reason=("PDF masthead and link match target Sunday; parish identity still needs harvest check"
                    if confirmed_masthead else
                    "Document signature and link date verified; image-only or unreadable masthead needs OCR and parish identity check"),
        )
        return result
    root = urlparse(final)
    searched = site_search(item, f"{root.scheme}://{root.netloc}/", sunday)
    if searched:
        result.update(searched)
        return result
    result["reason"] = "no_current_dated_file_with_valid_bytes"
    result["candidate_links"] = len(candidates)
    return result


def audit_existing_candidate(row: dict) -> dict:
    """Demote incomplete or cross-parish matches already stored in the ledger.

    The discovery file is cumulative: tightening a rule must also correct
    older scan rows, without re-fetching every website.
    """
    if not str(row.get("verdict") or "").startswith("candidate_verified_"):
        return row
    url = str(row.get("document_url") or "")
    filename = urlparse(url).path.rsplit("/", 1)[-1]
    kind = row.get("file_kind")
    issue = ""
    if kind in ("png", "jpeg"):
        tiny = re.search(r"-(\d{2,4})x(\d{2,4})(?=\.(?:png|jpe?g)$)", filename, re.I)
        if tiny and min(int(tiny.group(1)), int(tiny.group(2))) < 500:
            issue = "thumbnail_not_full_bulletin"
        if re.search(r"page[-_ ]?0?[2-9](?!\d)", filename, re.I):
            issue = "only_later_page_found"
    named = re.search(
        r"(?:^|[-_/])([a-z][a-z0-9]{2,32})[-_ ]+parish[-_ ]+(?:newsletter|bulletin)",
        filename, re.I,
    )
    if named:
        source = re.sub(r"[^a-z0-9]", "", named.group(1).lower())
        expected = re.sub(
            r"[^a-z0-9]", "", (str(row.get("name") or "") + " " +
                               str(row.get("parish") or "")).lower()
        )
        if source and source not in expected:
            issue = "different_parish_named_in_file"
    if row.get("fallback_website") and host(url) in SHARED_UPLOAD_HOSTS:
        issue = "shared_upload_without_parish_listing"
    # Kerry's diocesan media library serves bulletins for many parishes. A
    # current printed Sunday alone cannot establish which parish issued it.
    if host(url) == "dioceseofkerry.ie":
        parish = re.sub(r"[^a-z0-9]", "", str(row.get("parish") or "").lower())
        name = re.sub(r"[^a-z0-9]", "", str(row.get("name") or "").lower())
        body = re.sub(r"[^a-z0-9]", "", str(row.get("body_text") or "").lower())
        if not body or not any(token and token in body for token in (parish, name)):
            issue = "shared_kerry_upload_parish_identity_unverified"
    if disproved_parish_origin(str(row.get("parish") or ""), url, str(row.get("seed") or ""),
                                str(row.get("fallback_website") or ""), str(row.get("found_on") or "")):
        issue = "different_parish_origin"
    if issue:
        row["previous_verdict"] = row["verdict"]
        row["verdict"] = "candidate_requires_manual_review"
        row["reason"] = issue
    return row


def run(queue: dict, state: dict, sunday: date, limit: int, workers: int) -> tuple[dict, dict]:
    leads = [r for r in queue.get("leads", []) if r.get("status_hint") != "downloaded"
             and r.get("validation") == "unverified_seed"]
    # Stable deduplication: scan each distinct URL once, even if multiple aliases exist.
    # Keep the FULL lead records; iterating a dict directly returns URL
    # strings, which caused every scan to fail with "'str' has no attribute
    # 'get'" (Actions run 44843000034).
    unique = list({
        str(x.get("url")): x
        for x in reversed(leads)
        if isinstance(x, dict) and x.get("url")
    }.values())
    unique.reverse()
    if not unique:
        return {"target_date": sunday.isoformat(), "rows": [], "summary": {}}, {"offset": 0}
    offset = int(state.get("offset", 0)) % len(unique)
    # Finish the tail of the queue without re-scanning the first 90+
    # sources just to fill a fixed 120-source window.
    batch = unique[offset:offset + min(limit, len(unique) - offset)]
    def safe_probe(item: dict) -> dict:
        try:
            return probe_one(item, sunday)
        except Exception as exc:
            # One broken parser or website must not discard 119 other results.
            return {
                "parish": item.get("matched_parish"),
                "name": item.get("name"),
                "seed": str(item.get("url") or ""),
                "status_hint": item.get("status_hint"),
                "verdict": "probe_exception",
                "reason": type(exc).__name__,
            }

    import time

    _site_search_deadline[:] = [time.monotonic() + SITE_SEARCH_BUDGET_S]
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(safe_probe, batch))
    verified = [r for r in rows if str(r.get("verdict", "")).startswith("candidate_verified_")]
    report = {"generated_at": datetime.now(timezone.utc).isoformat(),
              "target_date": sunday.isoformat(), "total_unresolved_leads": len(unique),
              "window_start": offset, "rows": rows,
              "summary": {"probed": len(rows), "verified_candidate_links": len(verified),
                          "not_verified": len(rows) - len(verified),
                          "probe_exceptions": sum(r.get("verdict") == "probe_exception" for r in rows),
                          "requires_masthead_check": sum(not r.get("masthead_verified") for r in verified),
                          "masthead_verified": sum(bool(r.get("masthead_verified")) for r in verified)}}
    return report, {"offset": (offset + len(batch)) % len(unique), "target_date": sunday.isoformat()}


def _recipes() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for path in RECIPES.glob("*/*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict):
            out[path.stem] = data
    return out


def skipped_parish_leads(report: dict, recipes: dict[str, dict] | None = None) -> list[dict]:
    """Leads for skipped parishes whose recipe start page is a real parish site."""
    recipes = _recipes() if recipes is None else recipes
    leads = []
    for row in report.get("skipped") or []:
        key = str((row or {}).get("parish") or "")
        recipe = recipes.get(key)
        if not key or not recipe or recipe.get("duplicate_of"):
            continue
        if not site_discovery.recipe_allows_discovery(recipe):
            continue
        start = str(recipe.get("start_url") or "")
        if not _own_parish_host(start):
            continue
        leads.append({
            "url": start, "name": row.get("display_name") or recipe.get("display_name") or key,
            "matched_parish": key, "status_hint": "skipped",
            "validation": "unverified_seed", "source_type": "website",
        })
    return leads


def found_website_leads(report: dict, path: Path | None = None) -> list[dict]:
    """Parish sites found from diocese cards / web search (scripts/find_parish_websites.py),
    for every parish not already found this week."""
    path = path or FOUND_WEBSITES
    try:
        found = json.loads(path.read_text(encoding="utf-8")).get("parishes", {})
    except (OSError, ValueError):
        return []
    done = {str((row or {}).get("parish") or "") for row in report.get("downloaded") or []}
    leads = []
    for key, row in sorted(found.items()):
        site = str((row or {}).get("website") or "")
        if not site or key in done or not allowed(site):
            continue
        leads.append({
            "url": site, "name": row.get("display_name") or key, "matched_parish": key,
            "status_hint": "found_website", "validation": "unverified_seed", "source_type": "website",
        })
    return leads


def remember_wins(rows: list[dict], sunday: date, memory: Path | None = None) -> int:
    """Every masthead-proved find goes into the Brain's memory (GAMEPLAN E9).

    The harvest reads ``discovery_memory.json`` first next week, so a page
    the scanner found the bulletin on is searched before anything else.
    Only rows proved by the printed heading, on the parish's own host.
    """
    memory = memory or DISCOVERY_MEMORY
    changed = 0
    for row in rows:
        if row.get("verdict") != "candidate_verified_masthead" or row.get("masthead_verified") is not True:
            continue
        key = str(row.get("parish") or "")
        url = str(row.get("document_url") or "")
        page = str(row.get("found_on") or "")
        seed = str(row.get("fallback_website") or row.get("seed") or "")
        if disproved_parish_origin(key, url, seed, page):
            continue
        if not key or not url or not _own_parish_host(url) or host(url) != host(seed or url):
            continue
        if page and host(page) != host(url):
            page = ""
        if FILES.search(page):
            page = ""
        proved = {"source": row.get("found_by") or "scanner", "page": page, "url": url,
                  "date": row.get("issue_date") or sunday.isoformat(), "kind": row.get("file_kind") or "pdf"}
        if site_discovery.remember_discovery_win(key, seed or url, proved, memory,
                                                 display_name=str(row.get("name") or "")):
            changed += 1
    return changed


def discovery_sunday(today: date) -> date:
    """Start the upcoming issue's discovery batch on Saturday."""
    if today.weekday() == 5:
        return today + timedelta(days=1)
    return target_sunday(today)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=120)
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--date", default="")
    ap.add_argument("--remember-only", action="store_true",
                    help="Only copy masthead-proved finds from the saved ledger into discovery_memory.json")
    args = ap.parse_args()
    if args.remember_only:
        ledger = json.loads(OUTPUT.read_text(encoding="utf-8"))
        sunday = date.fromisoformat(str(ledger.get("target_date")))
        print(f"{remember_wins(ledger.get('rows') or [], sunday)} find(s) remembered")
        return 0
    today = datetime.now(ZoneInfo("Europe/Dublin")).date()
    sunday = date.fromisoformat(args.date) if args.date else discovery_sunday(today)
    queue = json.loads(QUEUE.read_text(encoding="utf-8"))
    if ADDITIONAL.exists():
        extra = json.loads(ADDITIONAL.read_text(encoding="utf-8"))
        queue["leads"] = (extra.get("leads") or []) + (queue.get("leads") or [])
    # Recover sources not represented among the old 456 user-supplied leads.
    # Downloaded parishes are deliberately excluded.
    if HARVEST_REPORT.exists():
        historic = json.loads(HARVEST_REPORT.read_text(encoding="utf-8"))
        live_rows = []
        for group in ("failed", "stale_rejected"):
            for row in historic.get(group, []):
                if row.get("url") and row.get("parish"):
                    live_rows.append({
                        "url": row["url"], "name": row.get("display_name") or row["parish"],
                        "matched_parish": row["parish"], "status_hint": group,
                        "validation": "unverified_seed", "source_type": "website",
                    })
        queue["leads"] = live_rows + queue["leads"]
        # Skipped parishes with a real website (GAMEPLAN E8): the harvest's
        # site search used to be the only thing looking at them, once a week.
        queue["leads"] = queue["leads"] + skipped_parish_leads(historic)
        # Parish sites found from diocese cards (GAMEPLAN F1) go first.
        queue["leads"] = found_website_leads(historic) + queue["leads"]
    state = json.loads(CURSOR.read_text(encoding="utf-8")) if CURSOR.exists() else {}
    if state.get("target_date") != sunday.isoformat():
        state = {"offset": 0}
    report, new_state = run(queue, state, sunday, max(1, args.limit), max(1, min(32, args.workers)))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    # Keep a full-week ledger, not only the last 120 probes. Results are
    # refreshed by seed URL on subsequent scans, preserving prior findings.
    if OUTPUT.exists():
        try:
            previous = json.loads(OUTPUT.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            previous = {}
        if previous.get("target_date") == sunday.isoformat():
            ledger = {row["seed"]: row for row in previous.get("rows", []) if row.get("seed")}
            ledger.update({row["seed"]: row for row in report["rows"] if row.get("seed")})
            report["rows"] = list(ledger.values())
            report["summary"]["total_checked_this_week"] = len(ledger)
            report["summary"]["total_verified_links_this_week"] = sum(
                str(row.get("verdict", "")).startswith("candidate_verified_")
                for row in ledger.values()
            )
    report["rows"] = [audit_existing_candidate(row) for row in report["rows"]]
    verified_now = [row for row in report["rows"] if
                    str(row.get("verdict") or "").startswith("candidate_verified_")]
    report["summary"]["total_checked_this_week"] = len(report["rows"])
    report["summary"]["total_verified_links_this_week"] = len(verified_now)
    report["summary"]["total_masthead_verified_this_week"] = sum(
        row.get("masthead_verified") is True for row in verified_now
    )
    report["summary"]["total_candidates_needing_identity_review"] = sum(
        row.get("verdict") == "candidate_requires_manual_review"
        for row in report["rows"]
    )
    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    remembered = remember_wins(report["rows"], sunday)
    if remembered:
        print(f"{remembered} masthead-proved find(s) written to {DISCOVERY_MEMORY.name}")
    CURSOR.write_text(json.dumps(new_state, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
