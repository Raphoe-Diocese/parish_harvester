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

from .config import OUR_NAME
from .utils import extract_date_from_string, quote_http_url
from .discovery_identity import disproved_parish_origin
from .last_look import WORDPRESS, on_wordpress

MAX_FOLLOW_PAGES = 6
MAX_DOCUMENT_PROBES = 8
MAX_FILE_BYTES = 25_000_000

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


_UPLOAD_FOLDER_RE = re.compile(r"/(20\d\d)/(0[1-9]|1[0-2])/")


def date_from_label(text: str, target: date, url: str = "") -> date | None:
    """A date in a file name or link text.

    A day + month with no year takes the year of the WordPress-style upload
    folder in *url* (``/2022/12/``) when there is one — Halston Street's
    "Newsletter-03-December" sits in /2022/12/ and is not this week's
    (probe 30/11/2026). Otherwise the harvest Sunday's year, or the
    next/previous one near New Year.
    """
    raw = html_lib.unescape(text or "")
    found = extract_date_from_string(raw)
    if found is not None:
        return found
    match = _DAY_MONTH_RE.search(raw)
    if not match:
        return None
    day = int(match.group(1))
    month = _MONTHS[match.group(2)[:3].lower()]
    folder = _UPLOAD_FOLDER_RE.search(url or raw)
    if folder:
        folder_year, folder_month = int(folder.group(1)), int(folder.group(2))
        for year in (folder_year, folder_year + 1 if folder_month == 12 and month == 1 else None):
            if year is None:
                continue
            try:
                guess = date(year, month, day)
            except ValueError:
                continue
            if abs((guess.year * 12 + guess.month) - (folder_year * 12 + folder_month)) <= 1:
                return guess
        return None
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
        found = date_from_label(label, target, absolute) or date_from_label(name, target, absolute)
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


def current_bulletin_article_links(body: str, page_url: str, target: date) -> list[str]:
    """Same-site dated parish-news posts; never traverse undated menu links."""
    out = []
    for absolute, label in _anchors(body, page_url):
        parsed = urlparse(absolute)
        clean = absolute.split("#", 1)[0]
        if (not eligible_start_url(clean) or _host(clean) != _host(page_url)
                or parsed.username or parsed.password or ":" in parsed.netloc
                or _kind_for(clean) is not None
                or _NOT_BULLETIN_RE.search(f"{label} {parsed.path}")
                or not _BULLETIN_WORD_RE.search(label)
                or not re.search(r"\b20\d{2}\b", label)):
            continue
        if date_from_label(label, target, clean) not in {target, target - timedelta(days=1)}:
            continue
        if clean not in out and clean.rstrip("/") != page_url.rstrip("/"):
            out.append(clean)
        if len(out) == 2:
            break
    return out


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
        found = date_from_label(title, target, source) or date_from_label(source.rsplit("/", 1)[-1], target, source)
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
    """One plain GET in our own name. A website that asks for proof of a human is left alone for the rest of the run."""
    from urllib.error import HTTPError
    from urllib.request import Request, urlopen

    from . import human_check

    if human_check.left_alone(url):
        raise PermissionError(human_check.SAYS)
    request = Request(quote_http_url(url), headers={"User-Agent": OUR_NAME, "Accept": "*/*"})
    try:
        answer = urlopen(request, timeout=25)
    except HTTPError as exc:
        if human_check.shown(exc.read(20_000)):
            human_check.leave_alone(url)
        raise
    with answer as response:
        body = response.read(max_bytes)
        if human_check.shown(body):
            human_check.leave_alone(url)
            raise PermissionError(human_check.SAYS)
        return (
            int(response.status),
            str(response.headers.get("Content-Type") or ""),
            body,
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
    remembered_page: str = "",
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
    found_on: dict[str, str] = {}
    article_links: list[str] = []
    origin = _host(start_url)

    def remember_articles(body: str, page: str) -> None:
        if _host(page) != origin:
            return
        for link in current_bulletin_article_links(body, page, target):
            if link not in article_links:
                article_links.append(link)


    def add(items: list[Candidate], source: str, page: str = "") -> None:
        for item in items:
            if item.url not in seen:
                seen.add(item.url)
                candidates.append((item, source))
                found_on[item.url] = page

    # The Brain's memory: the page where this parish's bulletin was found
    # last time (parishes/site_patterns.json). Look there first.
    if remembered_page and _host(remembered_page) == _host(start_url):
        got = _safe_fetch(fetch, remembered_page, 2_000_000)
        if got and got[0] == 200:
            body = got[2].decode("utf-8", errors="ignore")
            add(document_candidates(body, got[3] or remembered_page, target), "remembered_page", remembered_page)

    got = _safe_fetch(fetch, start_url, 2_000_000)
    pages: list[str] = []
    body = got[2].decode("utf-8", errors="ignore") if got and got[0] == 200 else ""
    # Only a WordPress website is asked for WordPress's list of files (last_look.WORDPRESS). One whose start page is too slow, by what we know of it.
    for word in ("newsletter", "bulletin") if WORDPRESS.search(body) or (not body and on_wordpress(start_url)) else ():
        listed = _safe_fetch(fetch, wordpress_media_url(start_url, word), 400_000)
        if listed and listed[0] == 200 and "json" in listed[1].lower():
            add(wordpress_candidates(listed[2], target), "wordpress_media", wordpress_media_url(start_url, word))
    if body:
        page_url = got[3] or start_url
        add(document_candidates(body, page_url, target), "start_page", page_url)
        pages = bulletin_page_links(body, page_url)

    for page in pages:
        got = _safe_fetch(fetch, page, 2_000_000)
        if not got or got[0] != 200:
            continue
        body = got[2].decode("utf-8", errors="ignore")
        page_url = got[3] or page
        add(document_candidates(body, page_url, target), "bulletin_page", page_url)
        remember_articles(body, page_url)

    def probe(items: list[tuple[Candidate, str]], limit: int) -> dict | None:
        sources = {candidate.url: src for candidate, src in items}
        for candidate in _rank([c for c, _src in items], target)[:limit]:
            proved = _prove_candidate(candidate, target, fetch)
            if not proved:
                continue
            pdf, issue, final = proved
            if sources[candidate.url] == "dated_bulletin_article" and _host(final or candidate.url) != origin:
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(pdf)
            say(f"site discovery: {candidate.url} dated {issue.isoformat()}")
            return {
                "url": final or candidate.url,
                "date": issue.isoformat(),
                "kind": candidate.kind,
                "source": sources[candidate.url],
                "page": found_on[candidate.url],
            }
        return None

    if found := probe(candidates, MAX_DOCUMENT_PROBES):
        return found

    # A parish homepage can link only to an archive; the actual dated
    # newsletter post may be where the attachment is exposed.
    previous = len(candidates)
    visited = {p.split("#", 1)[0].rstrip("/") for p in [start_url, remembered_page, *pages]}
    follow = [link for link in article_links if link.rstrip("/") not in visited]
    for article in follow[:2]:
        got = _safe_fetch(fetch, article, 2_000_000)
        if not got or got[0] != 200 or _host(got[3] or article) != origin:
            continue
        page_url = got[3] or article
        body = got[2].decode("utf-8", errors="ignore")
        items = [c for c in document_candidates(body, page_url, target)
                 if _host(c.url) == origin]
        add(items, "dated_bulletin_article", page_url)
    return probe(candidates[previous:], 2)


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


# --- Brain memory -------------------------------------------------------

_DATE_BITS_RE = re.compile(
    r"\d{1,4}|jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|"
    r"aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?",
    re.I,
)


def file_name_shape(url: str) -> str:
    """"Newsletter-29th-November-2026.pdf" -> "Newsletter-#th-<month>-#.pdf"."""
    name = urlparse(url).path.rsplit("/", 1)[-1]

    def repl(match: re.Match[str]) -> str:
        return "#" if match.group(0).isdigit() else "<month>"

    return _DATE_BITS_RE.sub(repl, name)[:120]


FOUND_WEBSITES = Path(__file__).resolve().parent.parent / "parishes" / "found_websites.json"


def found_website_for(parish_key: str, path: Path | None = None) -> str:
    """The parish's own site found from its diocese card or web search
    (scripts/find_parish_websites.py), or "" (GAMEPLAN F1)."""
    try:
        data = json.loads(Path(path or FOUND_WEBSITES).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    site = str(((data.get("parishes") or {}).get(parish_key) or {}).get("website") or "")
    return site if eligible_start_url(site) and not disproved_parish_origin(parish_key, site) else ""


def remembered_page_for(parish_key: str, patterns_path: Path) -> str:
    try:
        data = json.loads(Path(patterns_path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    row = ((data.get("parishes") or {}).get(parish_key) or {}).get("site_discovery") or {}
    page = str(row.get("page") or "")
    # A WordPress API query is not a page to re-read.
    return "" if "/wp-json/" in page or disproved_parish_origin(parish_key, page) else page


def remember_discovery_win(
    parish_key: str,
    start_url: str,
    proved: dict,
    patterns_path: Path,
    *,
    display_name: str = "",
) -> bool:
    """Write how this parish's bulletin was found into the Brain's memory.

    The memory is ``parishes/discovery_memory.json``, written by the harvest,
    the discovery probe and the batch scanner (``remember_wins``). The harvest
    keeps its own copy on a push clash; the scanner re-adds its finds from its
    week ledger every run, so nothing is lost for long.

    Returns True when the file changed. One row per parish, updated each
    week it is found again, so a proved technique is never forgotten.
    """
    if disproved_parish_origin(parish_key, start_url, str(proved.get("url") or ""),
                                str(proved.get("page") or "")):
        return False
    path = Path(patterns_path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {
            "version": 1,
            "description": "How site discovery found each parish's bulletin. Written by the harvest and scripts/discovery_probe.py; read first next week.",
            "parishes": {},
        }
    parishes = data.setdefault("parishes", {})
    row = parishes.setdefault(parish_key, {})
    if display_name and not row.get("display_name"):
        row["display_name"] = display_name
    row.setdefault("start_url_host", _host(start_url))
    old = dict(row.get("site_discovery") or {})
    new = {
        "how": str(proved.get("source") or ""),
        "page": str(proved.get("page") or ""),
        "file_shape": file_name_shape(str(proved.get("url") or "")),
        "kind": str(proved.get("kind") or ""),
        "last_proved": str(proved.get("date") or ""),
        "times_proved": int(old.get("times_proved") or 0)
        + (0 if old.get("last_proved") == proved.get("date") else 1),
    }
    if old == new:
        return False
    row["site_discovery"] = new
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return True
