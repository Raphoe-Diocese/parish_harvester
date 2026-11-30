"""Find this Sunday's bulletin on a parish website without a trained recipe.

Why this exists (30/11/2026): 117 parishes with real websites (Raheny,
Malahide, Rathmines, Dún Laoghaire, …) were marked ``skip`` because a
one-off check found no file. Their saved "recipe" only opened the homepage,
so every Sunday the harvest either skipped them or ran a homepage visit that
could never succeed. A trained click-path also breaks the moment a site
moves its newsletter link.

This module looks the way a person would:

1. WordPress media library (``/wp-json/wp/v2/media``), newest first.
2. The start page itself, for links to PDF / Word / image files and
   Google Drive files.
3. Up to ``MAX_FOLLOW_PAGES`` pages one click away whose link text or
   address says newsletter / bulletin / notices / nuacht.

A file is accepted only with **date evidence** for the harvest Sunday:
the date in its link text or file name, or the printed heading inside the
PDF. No date means no file. The harvest's normal freshness gate still checks
the saved file afterwards, so this can only add genuine current issues.

Everything that touches the network goes through one ``fetch`` callable so
the whole module is tested offline (``tests/test_site_discovery.py``).
"""
from __future__ import annotations

import html as html_lib
import io
import json
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Callable
from urllib.parse import parse_qs, urljoin, urlparse

from .utils import extract_date_from_string

MAX_FOLLOW_PAGES = 6
MAX_DOCUMENT_PROBES = 8
MAX_FILE_BYTES = 25_000_000
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0 Safari/537.36 ParishPress/1.0 "
    "(+https://www.parishpress.ie/)"
)

# (status, content_type, body, final_url)
FetchResult = tuple[int, str, bytes, str]
Fetch = Callable[[str, int], FetchResult]

_DOC_EXT_RE = re.compile(r"\.(pdf|docx?|jpe?g|png|webp)(?:$|[?#])", re.I)
_BULLETIN_WORD_RE = re.compile(
    r"news\s*letter|bulletin|notices|nuacht|parish\s+news|weekly|"
    r"this\s+week|sunday\s+sheet|leaflet|duchas|ceiliúr",
    re.I,
)
_NOT_BULLETIN_RE = re.compile(
    r"safeguard|policy|privacy|gdpr|cookie|annual[-_ ]report|accounts|"
    r"financial[-_ ]statement|baptism[-_ ]form|booking[-_ ]form|"
    r"application|consent|synod|pastoral[-_ ]plan|constitution|"
    r"logo|banner|header|favicon|icon|avatar|thumbnail",
    re.I,
)
_ANCHOR_RE = re.compile(
    r"<a\b[^>]*?href\s*=\s*([\"'])(.*?)\1[^>]*>(.*?)</a>",
    re.I | re.S,
)
_IFRAME_RE = re.compile(
    r"<(?:iframe|embed|object)\b[^>]*?(?:src|data)\s*=\s*([\"'])(.*?)\1",
    re.I | re.S,
)
_TAG_RE = re.compile(r"<[^>]+>")
_DRIVE_FILE_RE = re.compile(r"drive\.google\.com/(?:file/d/|open\?id=|uc\?(?:[^\"']*&)?id=)([\w-]{20,})")
_SOCIAL_HOSTS = (
    "facebook.com",
    "fb.com",
    "fb.watch",
    "instagram.com",
    "twitter.com",
    "x.com",
    "youtube.com",
    "youtu.be",
    "tiktok.com",
)
# Diocesan directory cards list every parish and every diocesan PDF
# (policies, synod papers). Picking a file from one is how 98 parishes
# ended up "wrong file scraped" on 29/11/2026, so they are never searched.
_DIRECTORY_HOST_RE = re.compile(
    r"diocese|archdiocese|cashel-emly|ferns\.ie|ossory\.ie|kandle\.ie|"
    r"waterfordlismore|achonryelphin|corkandross|catholicbishops|"
    r"vocations\.ie|dublindiocese",
    re.I,
)
_DAY_MONTH_RE = re.compile(
    r"\b(\d{1,2})(?:st|nd|rd|th)?[\s_\-.]*(?:of[\s_\-]+)?"
    r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|"
    r"aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b",
    re.I,
)
_MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}


@dataclass(frozen=True)
class Candidate:
    url: str
    label: str
    date: date | None
    kind: str  # pdf | docx | image


def accepted_dates(target: date) -> set[date]:
    """Friday before the harvest Sunday through the Saturday after it.

    Parishes date a bulletin by the Sunday, the Saturday vigil, the upload
    day, or "week beginning" Monday. Last Sunday is never accepted.
    """
    return {target + timedelta(days=offset) for offset in range(-2, 7)}


def _host(url: str) -> str:
    return (urlparse(url).hostname or "").lower().removeprefix("www.")


def is_social_url(url: str) -> bool:
    host = _host(url)
    return any(host == s or host.endswith("." + s) for s in _SOCIAL_HOSTS)


def is_directory_url(url: str) -> bool:
    return bool(_DIRECTORY_HOST_RE.search(_host(url)))


def eligible_start_url(url: str) -> bool:
    """A parish's own website (not social media, not a diocesan directory)."""
    parsed = urlparse(url or "")
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return False
    if is_social_url(url) or is_directory_url(url):
        return False
    return True


def date_from_label(text: str, target: date) -> date | None:
    """A date in a file name or link text; a day + month with no year
    takes the harvest Sunday's year (or the next/previous one near New Year)."""
    raw = html_lib.unescape(text or "")
    found = extract_date_from_string(raw)
    if found is not None:
        return found
    match = _DAY_MONTH_RE.search(raw)
    if not match:
        return None
    day = int(match.group(1))
    month = _MONTHS[match.group(2)[:3].lower()]
    best: date | None = None
    for year in (target.year - 1, target.year, target.year + 1):
        try:
            guess = date(year, month, day)
        except ValueError:
            continue
        if best is None or abs((guess - target).days) < abs((best - target).days):
            best = guess
    if best is not None and abs((best - target).days) <= 45:
        return best
    return None


def _kind_for(url: str) -> str | None:
    if _DRIVE_FILE_RE.search(url):
        return "pdf"
    match = _DOC_EXT_RE.search(url)
    if not match:
        return None
    ext = match.group(1).lower()
    if ext == "pdf":
        return "pdf"
    if ext in {"doc", "docx"}:
        return "docx"
    return "image"


def _normalise_document_url(url: str) -> str:
    match = _DRIVE_FILE_RE.search(url)
    if match:
        return f"https://drive.google.com/uc?export=download&id={match.group(1)}"
    return url


def _anchors(body: str, page_url: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for _quote, href, inner in _ANCHOR_RE.findall(body):
        href = html_lib.unescape(href.strip())
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        label = re.sub(r"\s+", " ", html_lib.unescape(_TAG_RE.sub(" ", inner))).strip()
        out.append((urljoin(page_url, href), label))
    for _quote, src in _IFRAME_RE.findall(body):
        src = html_lib.unescape(src.strip())
        if src:
            absolute = urljoin(page_url, src)
            # PDF viewers embed the real file as ?file=… or ?url=…
            query = parse_qs(urlparse(absolute).query)
            for key in ("file", "url", "src"):
                for value in query.get(key, []):
                    out.append((urljoin(page_url, value), "embedded document"))
            out.append((absolute, "embedded document"))
    return out


def document_candidates(body: str, page_url: str, target: date) -> list[Candidate]:
    """Links on one page that point at a bulletin-shaped file."""
    seen: set[str] = set()
    out: list[Candidate] = []
    for absolute, label in _anchors(body, page_url):
        kind = _kind_for(absolute)
        if kind is None or is_social_url(absolute):
            continue
        name = urlparse(absolute).path.rsplit("/", 1)[-1]
        text = f"{label} {name}"
        if _NOT_BULLETIN_RE.search(text) and not _BULLETIN_WORD_RE.search(text):
            continue
        url = _normalise_document_url(absolute)
        if url in seen:
            continue
        seen.add(url)
        found = date_from_label(label, target) or date_from_label(name, target)
        if kind == "image" and found is None:
            # An undated photo is far more likely to be a logo than a bulletin.
            continue
        out.append(Candidate(url=url, label=label, date=found, kind=kind))
    return out


def bulletin_page_links(body: str, page_url: str) -> list[str]:
    """Same-site pages one click away that look like a newsletter page."""
    origin_host = _host(page_url)
    out: list[str] = []
    for absolute, label in _anchors(body, page_url):
        if _kind_for(absolute) is not None:
            continue
        if _host(absolute) != origin_host:
            continue
        path = urlparse(absolute).path
        if not (_BULLETIN_WORD_RE.search(label) or _BULLETIN_WORD_RE.search(path)):
            continue
        clean = absolute.split("#", 1)[0]
        if clean not in out and clean.rstrip("/") != page_url.split("#", 1)[0].rstrip("/"):
            out.append(clean)
    return out[:MAX_FOLLOW_PAGES]


def wordpress_media_url(start_url: str, search: str) -> str:
    parsed = urlparse(start_url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    return (
        f"{origin}/wp-json/wp/v2/media?search={search}&per_page=20"
        "&orderby=date&order=desc&_fields=source_url,title,date,mime_type"
    )


def wordpress_candidates(payload: bytes, target: date) -> list[Candidate]:
    try:
        items = json.loads(payload.decode("utf-8", errors="ignore"))
    except (ValueError, UnicodeDecodeError):
        return []
    if not isinstance(items, list):
        return []
    window = accepted_dates(target)
    out: list[Candidate] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        source = str(item.get("source_url") or "")
        kind = _kind_for(source)
        if kind is None:
            continue
        title = item.get("title")
        title = str(title.get("rendered") if isinstance(title, dict) else title or "")
        text = f"{title} {source.rsplit('/', 1)[-1]}"
        if _NOT_BULLETIN_RE.search(text) and not _BULLETIN_WORD_RE.search(text):
            continue
        found = date_from_label(title, target) or date_from_label(source.rsplit("/", 1)[-1], target)
        if found is None:
            try:
                uploaded = date.fromisoformat(str(item.get("date") or "")[:10])
            except ValueError:
                uploaded = None
            # An upload date alone only counts for a file that calls itself
            # a newsletter/bulletin, and only inside the harvest window.
            if uploaded in window and _BULLETIN_WORD_RE.search(text):
                found = uploaded
        if kind == "image" and found is None:
            continue
        out.append(Candidate(url=source, label=title, date=found, kind=kind))
    return out


def default_fetch(url: str, max_bytes: int = 2_000_000) -> FetchResult:
    """GET with a real browser TLS fingerprint when curl_cffi is installed.

    Several parish hosts return a 403 page to Python's urllib but serve
    Chrome normally (see requirements.txt: curl_cffi).
    """
    try:
        from curl_cffi import requests as curl_requests

        response = curl_requests.get(
            url,
            impersonate="chrome",
            timeout=25,
            headers={"User-Agent": USER_AGENT},
            allow_redirects=True,
        )
        body = response.content[:max_bytes]
        return (
            int(response.status_code),
            str(response.headers.get("content-type") or ""),
            body,
            str(response.url or url),
        )
    except ImportError:
        pass
    from urllib.request import Request, urlopen

    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=25) as response:
        return (
            int(response.status),
            str(response.headers.get("Content-Type") or ""),
            response.read(max_bytes),
            str(response.geturl() or url),
        )


def _safe_fetch(fetch: Fetch, url: str, max_bytes: int) -> FetchResult | None:
    try:
        return fetch(url, max_bytes)
    except Exception:
        return None


def _pdf_heading_date(blob: bytes, target: date) -> date | None:
    try:
        from .bulletin_freshness import heading_date_in_pdf_bytes

        return heading_date_in_pdf_bytes(blob, target=target)
    except Exception:
        return None


def _image_to_pdf(blob: bytes) -> bytes | None:
    try:
        from PIL import Image
    except ImportError:
        return None
    try:
        image = Image.open(io.BytesIO(blob))
        if image.mode not in ("RGB", "L"):
            image = image.convert("RGB")
        if min(image.size) < 500:
            return None  # logo / thumbnail, not a bulletin page
        out = io.BytesIO()
        image.save(out, format="PDF", resolution=150)
        return out.getvalue()
    except Exception:
        return None


def _docx_to_pdf(blob: bytes) -> bytes | None:
    binary = shutil.which("libreoffice") or shutil.which("soffice")
    if not binary:
        return None
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "bulletin.docx"
        src.write_bytes(blob)
        try:
            subprocess.run(
                [binary, "--headless", "--convert-to", "pdf", "--outdir", tmp, str(src)],
                check=True,
                capture_output=True,
                timeout=120,
            )
        except Exception:
            return None
        out = Path(tmp) / "bulletin.pdf"
        return out.read_bytes() if out.exists() else None


def _prove_candidate(
    candidate: Candidate,
    target: date,
    fetch: Fetch,
) -> tuple[bytes, date, str] | None:
    """Download *candidate*; return (pdf_bytes, issue_date, final_url) when proved."""
    window = accepted_dates(target)
    if candidate.date is not None and candidate.date not in window:
        return None
    got = _safe_fetch(fetch, candidate.url, MAX_FILE_BYTES)
    if got is None:
        return None
    status, ctype, blob, final = got
    if status != 200 or not blob:
        return None
    lowered = ctype.lower()
    if candidate.kind == "pdf" or blob.startswith(b"%PDF"):
        if not blob.startswith(b"%PDF"):
            return None
        if candidate.date is not None:
            # Dated by its link or file name. The harvest's own freshness
            # gate re-reads the masthead after this (it knows about raffle
            # dates and Mass-time tables, which a quick heading read does not).
            return blob, candidate.date, final
        printed = _pdf_heading_date(blob, target)
        if printed is None or printed not in window:
            return None
        return blob, printed, final
    if candidate.date is None:
        return None
    if candidate.kind == "docx" or "word" in lowered or "officedocument" in lowered:
        pdf = _docx_to_pdf(blob)
    else:
        pdf = _image_to_pdf(blob)
    if not pdf:
        return None
    return pdf, candidate.date, final


def _rank(candidates: list[Candidate], target: date) -> list[Candidate]:
    """Dated this-week files first (closest to the Sunday), then undated PDFs."""
    window = accepted_dates(target)
    dated = [c for c in candidates if c.date in window]
    dated.sort(key=lambda c: (abs((c.date - target).days), 0 if c.kind == "pdf" else 1))
    undated = [c for c in candidates if c.date is None and c.kind == "pdf"]
    undated.sort(key=lambda c: 0 if _BULLETIN_WORD_RE.search(f"{c.label} {c.url}") else 1)
    return dated + undated


def discover_this_week_file(
    start_url: str,
    target: date,
    dest: Path,
    *,
    fetch: Fetch | None = None,
    log: Callable[[str], None] | None = None,
) -> dict | None:
    """Save this Sunday's bulletin from *start_url*'s site to *dest* (as PDF).

    Returns ``{"url", "date", "kind", "source"}`` or None. Never writes
    *dest* unless the file has date evidence for the harvest window.
    """
    fetch = fetch or default_fetch
    say = log or (lambda _msg: None)
    if not eligible_start_url(start_url):
        return None

    candidates: list[tuple[Candidate, str]] = []
    seen: set[str] = set()

    def add(items: list[Candidate], source: str) -> None:
        for item in items:
            if item.url not in seen:
                seen.add(item.url)
                candidates.append((item, source))

    for word in ("newsletter", "bulletin"):
        got = _safe_fetch(fetch, wordpress_media_url(start_url, word), 400_000)
        if got and got[0] == 200 and "json" in got[1].lower():
            add(wordpress_candidates(got[2], target), "wordpress_media")

    got = _safe_fetch(fetch, start_url, 2_000_000)
    pages: list[str] = []
    if got and got[0] == 200:
        body = got[2].decode("utf-8", errors="ignore")
        page_url = got[3] or start_url
        add(document_candidates(body, page_url, target), "start_page")
        pages = bulletin_page_links(body, page_url)

    for page in pages:
        got = _safe_fetch(fetch, page, 2_000_000)
        if not got or got[0] != 200:
            continue
        body = got[2].decode("utf-8", errors="ignore")
        add(document_candidates(body, got[3] or page, target), "bulletin_page")

    ranked = _rank([c for c, _src in candidates], target)
    sources = {c.url: src for c, src in candidates}
    for candidate in ranked[:MAX_DOCUMENT_PROBES]:
        proved = _prove_candidate(candidate, target, fetch)
        if not proved:
            continue
        pdf, issue, final = proved
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(pdf)
        say(f"site discovery: {candidate.url} dated {issue.isoformat()}")
        return {
            "url": final or candidate.url,
            "date": issue.isoformat(),
            "kind": candidate.kind,
            "source": sources.get(candidate.url, ""),
        }
    return None


def recipe_is_placeholder(recipe: dict) -> bool:
    """A saved "recipe" that only opens a page and can never return a file."""
    steps = recipe.get("steps") if isinstance(recipe, dict) else None
    if not isinstance(steps, list) or not steps:
        return True
    if str(recipe.get("site_type") or "").lower() == "link_only":
        return True
    return all(str((s or {}).get("action") or "").lower() == "goto" for s in steps)


def recipe_allows_discovery(recipe: dict) -> bool:
    """Skip Facebook-only, shared-bulletin aliases and dead hosts."""
    if not isinstance(recipe, dict):
        return False
    if recipe.get("alias_of") or recipe.get("shared_with"):
        return False
    status = str(recipe.get("status") or "").lower()
    if status == "dead_url":
        return False
    reason = " ".join(
        str(recipe.get(key) or "") for key in ("reason", "dead_reason")
    ).lower()
    for marker in (
        "facebook-only",
        "cannot scrape facebook",
        "harvest once under",
        "shared bulletin with",
        "same ",
        "dns_nxdomain",
        "no parish website",
    ):
        if marker in reason:
            return False
    return eligible_start_url(str(recipe.get("start_url") or ""))
