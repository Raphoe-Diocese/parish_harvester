#!/usr/bin/env python3
"""Scoreboard: prove that a change does not lose parishes.

    python scripts/site_scoreboard.py measure --base-url https://www.parishpress.ie --out scoreboard/live-X.json
    python scripts/site_scoreboard.py measure --site-dir docs --out scoreboard/local-docs-sample.json
    python scripts/site_scoreboard.py compare OLD.json NEW.json [--allow allow.json]

``measure`` reads the generated site (live over HTTP, or a local folder such as ``docs/``
or a built ``_site``) and writes FILE.json plus a short FILE.md. Everything in the JSON
under "totals" and "dioceses" is a number; "details" lists the failures behind the counts.

``compare`` prints every metric that went DOWN (or UP, for the few "lower is better"
metrics such as broken links) and exits 1 unless each such change is listed in the allow
file: ``{"dioceses.raphoe.reader_older": "Parish X moved to this week", "mega_pages": "..."}``.
An allow key is a full metric path, a ``scope.metric`` pair, a bare metric name (any scope),
or an fnmatch pattern; the value is the reason and must not be empty.

Gentle on the server: 8 concurrent requests, 20 s timeout, 2 retries, own User-Agent.
Only needs the standard library; PyMuPDF (``pymupdf``) is used, when installed, to count
mega PDF pages. In ``--site-dir`` mode links to other hosts (e.g. the PDF files site) are
counted but not tested.
"""
from __future__ import annotations

import argparse
import fnmatch
import html
import json
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urljoin as _urljoin, urlsplit


def urljoin(base: str, url: str) -> str:
    try:
        return _urljoin(base, url)
    except ValueError:
        return "invalid:" + url

UA = "ParishPress-scoreboard"
TIMEOUT = 20
RETRIES = 2
WORKERS = 8
CANON = "https://www.parishpress.ie"
INTERNAL_PREFIXES = (
    "https://www.parishpress.ie",
    "https://parishpress.ie",
    "http://www.parishpress.ie",
    "http://parishpress.ie",
    "https://raphoe-diocese.github.io/parish_harvester",
)
# Metrics where a rise is the bad direction. Everything else is "higher is better".
LOWER_IS_BETTER = {"internal_links_broken", "pdf_links_failed", "reader_unreachable", "repo_pdf_failures",
                   "feedback_pages_duplicate_form"}
# Recorded for information only; never compared.
INFO_ONLY = {"mega_size_bytes"}

try:  # optional
    import pymupdf as _fitz  # type: ignore
except Exception:  # pragma: no cover
    try:
        import fitz as _fitz  # type: ignore
    except Exception:
        _fitz = None


# --------------------------------------------------------------------------- fetching
def internal_path(url: str) -> str | None:
    """Path (with leading /) if ``url`` is on this site, else None."""
    for p in INTERNAL_PREFIXES:
        if url == p or url.startswith(p + "/") or url.startswith(p + "?") or url.startswith(p + "#"):
            rest = url[len(p):]
            if p.endswith("parish_harvester") or "github.io" in p:
                return rest or "/"
            return rest or "/"
    return None


class Fetcher:
    def __init__(self, base_url: str | None = None, site_dir: str | Path | None = None):
        if bool(base_url) == bool(site_dir):
            raise ValueError("give exactly one of base_url or site_dir")
        self.base = base_url.rstrip("/") if base_url else None
        self.site = Path(site_dir).resolve() if site_dir else None
        if self.base:
            INTERNAL_PREFIXES_EXTRA.add(self.base)

    # -- helpers
    def is_internal(self, url: str) -> bool:
        return self.path_of(url) is not None

    def path_of(self, url: str) -> str | None:
        p = internal_path(url)
        if p is None and self.base and (url == self.base or url.startswith(self.base + "/")):
            p = url[len(self.base):] or "/"
        if p is None:
            return None
        sp = urlsplit(p)
        return unquote(sp.path) or "/"

    def _local_file(self, path: str) -> Path | None:
        assert self.site is not None
        rel = path.lstrip("/")
        f = (self.site / rel).resolve()
        try:
            f.relative_to(self.site)
        except ValueError:
            return None
        if f.is_dir():
            f = f / "index.html"
        return f if f.is_file() else None

    def _http(self, url: str, method: str = "GET", headers: dict | None = None, want_body: bool = True):
        last: tuple = (0, {}, b"")
        for attempt in range(RETRIES + 1):
            req = urllib.request.Request(url, method=method, headers={"User-Agent": UA, **(headers or {})})
            try:
                with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                    body = r.read() if want_body else r.read(1)
                    hdr = {k.lower(): v for k, v in r.headers.items()}
                    return r.status, hdr, body
            except urllib.error.HTTPError as e:
                last = (e.code, {k.lower(): v for k, v in (e.headers or {}).items()}, b"")
                if e.code < 500 and e.code != 429:
                    return last
            except Exception:
                last = (0, {}, b"")
            if attempt < RETRIES:
                time.sleep(1.0 * (attempt + 1))
        return last

    def _url(self, url_or_path: str) -> str:
        if url_or_path.startswith("/"):
            return (self.base or CANON) + url_or_path
        p = self.path_of(url_or_path)
        if p is not None and self.base:
            q = urlsplit(url_or_path)
            return self.base + p + (("?" + q.query) if q.query else "")
        return url_or_path

    # -- public
    def get(self, url_or_path: str) -> tuple[int | None, bytes]:
        """Status and body. Status None means 'not tested' (external URL in --site-dir mode)."""
        path = self.path_of(url_or_path) if not url_or_path.startswith("/") else url_or_path
        if self.site:
            if path is None:
                return None, b""
            f = self._local_file(path)
            return (200, f.read_bytes()) if f else (404, b"")
        status, _, body = self._http(self._url(url_or_path))
        return status, body

    def probe(self, url_or_path: str) -> tuple[int | None, int | None]:
        """(status, size). HEAD, falling back to GET with Range: bytes=0-0. 206 counts as 200."""
        path = self.path_of(url_or_path) if not url_or_path.startswith("/") else url_or_path
        if self.site:
            if path is None:
                return None, None
            f = self._local_file(path)
            return (200, f.stat().st_size) if f else (404, None)
        url = self._url(url_or_path)
        status, hdr, _ = self._http(url, "HEAD", want_body=False)
        size = _size(hdr)
        if status != 200:
            status, hdr, _ = self._http(url, "GET", {"Range": "bytes=0-0"}, want_body=False)
            size = _size(hdr)
            if status == 206:
                status = 200
        return status, size


INTERNAL_PREFIXES_EXTRA: set[str] = set()


def _size(hdr: dict) -> int | None:
    cr = hdr.get("content-range", "")
    m = re.search(r"/(\d+)$", cr)
    if m:
        return int(m.group(1))
    cl = hdr.get("content-length")
    return int(cl) if cl and cl.isdigit() else None


# --------------------------------------------------------------------------- parsing
_A_HREF = re.compile(r"<a\b[^>]*?\bhref\s*=\s*\"([^\"]*)\"", re.I)
_PDF_ATTR = re.compile(r"\bdata-pdf-url\s*=\s*\"([^\"]*)\"", re.I)
_TITLE = re.compile(r"<title>(.*?)</title>", re.I | re.S)
_DATE = re.compile(r"(\d{2})/(\d{2})/(\d{4})")


def text_of(body: bytes) -> str:
    return body.decode("utf-8", "replace")


def hrefs(page: str) -> list[str]:
    return [html.unescape(h).strip() for h in _A_HREF.findall(page)]


def pdf_targets(page: str) -> set[str]:
    """Same targets as scripts/check_published_pdfs.Links: data-pdf-url and any .pdf href."""
    out = {html.unescape(v).strip() for v in _PDF_ATTR.findall(page)}
    for h in hrefs(page):
        if h.partition("#")[0].partition("?")[0].lower().endswith(".pdf"):
            out.add(h)
    return {o for o in out if o}


def clean_link(h: str) -> str | None:
    h = h.strip()
    if not h or h.startswith(("#", "mailto:", "tel:", "javascript:", "data:", "sms:", "whatsapp:")):
        return None
    return h


def parse_diocese(page: str) -> dict:
    m = re.search(r'class="intro-count">\s*(\d+)\s+of\s+(\d+)\s+parishes', page)
    stale = re.search(r'class="intro-stale">(.*?)</div>', page, re.S)
    never = re.findall(r'class="intro-never">(.*?)</div>', page, re.S)
    parishes = []
    for tag in re.findall(r"<a\b[^>]*class=\"parish-link\"[^>]*>(?:.*?)</a>", page, re.S):
        h = re.search(r'href="([^"]*)"', tag)
        n = re.sub(r"<[^>]+>", "", tag)
        if h:
            parishes.append((html.unescape(n).strip(), html.unescape(h.group(1)).strip()))
    az: set[str] = set()
    for names in re.findall(r'class="az-letter"[^>]*\bdata-az-names="([^"]*)"', page):
        az.update(n.strip() for n in html.unescape(names).split("|") if n.strip())
    for names in re.findall(r'\bdata-az-names="([^"]*)"[^>]*class="az-letter"', page):
        az.update(n.strip() for n in html.unescape(names).split("|") if n.strip())
    megas = re.findall(r'href="([^"]*mega_bulletin\.pdf[^"]*)"', page)
    return {
        "this_week_declared": int(m.group(1)) if m else 0,
        "total_declared": int(m.group(2)) if m else 0,
        "stale": len(re.findall(r"<li>", stale.group(1))) if stale else 0,
        "never": sum(len(re.findall(r"<li>", n)) for n in never),
        "parishes": parishes,
        "az": az,
        "mega_links": [html.unescape(x) for x in megas],
    }


def classify_reader(page: str, target: str | None) -> str:
    """current / older / holding / other. ``target`` is dd/mm/yyyy."""
    if 'name="pp-holding-page"' in page:
        return "holding"
    t = _TITLE.search(page)
    d = _DATE.search(html.unescape(t.group(1))) if t else None
    if not d:
        return "other"
    stamp = d.group(0)
    if target is None or stamp == target:
        return "current"
    return "older"


# Reader feedback form (id="pp-feedback"); counted in text already fetched, no extra requests.
_FEEDBACK_ID = re.compile(r"""(?<![\w-])id\s*=\s*["']pp-feedback["']""", re.I)
FEEDBACK_ENDPOINT_PATH = "/assets/feedback-endpoint.txt"
_FEEDBACK_ENDPOINT = re.compile(r"^https://script\.google\.com/macros/s/[A-Za-z0-9_-]+/exec\s*$")


def count_feedback_forms(page: str) -> int:
    return len(_FEEDBACK_ID.findall(page))


def feedback_endpoint_ok(fx: "Fetcher") -> int:
    """1 if the endpoint file is served and holds one script.google.com exec URL. Never contacts Google."""
    st, body = fx.get(FEEDBACK_ENDPOINT_PATH)
    if st != 200:
        return 0
    return int(bool(_FEEDBACK_ENDPOINT.match(text_of(body))))


# --------------------------------------------------------------------------- measure
def _slug_of(url: str) -> str:
    return [p for p in urlsplit(url).path.split("/") if p][-1]


def measure(fx: Fetcher, *, download_mega: bool = True, repo_checks: Path | None = None, log=print) -> dict:
    pool = ThreadPoolExecutor(max_workers=WORKERS)
    result: dict = {
        "schema": 1,
        "tool": "ParishPress-scoreboard",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": fx.base or f"dir:{fx.site}",
        "target_date": None,
        "totals": {},
        "dioceses": {},
        "details": {},
    }
    det: dict = result["details"]
    notes: list[str] = det.setdefault("notes", [])

    # manifest: target week, and mega PDF fallbacks
    manifest: dict = {}
    st, body = fx.get("/manifest.json")
    if st == 200:
        try:
            manifest = json.loads(text_of(body))
        except ValueError:
            notes.append("manifest.json not valid JSON")
    else:
        notes.append(f"manifest.json: status {st}")
    target_iso = manifest.get("target_date")
    result["target_date"] = target_iso
    target_uk = None
    if target_iso and re.match(r"\d{4}-\d{2}-\d{2}$", target_iso):
        y, mo, d = target_iso.split("-")
        target_uk = f"{d}/{mo}/{y}"
    manifest_mega: dict[str, str] = {}
    for entry in (manifest.get("dioceses") or {}).values():
        if entry.get("parish_page") and entry.get("mega_pdf"):
            manifest_mega[_slug_of(entry["parish_page"])] = entry["mega_pdf"]

    # home -> dioceses
    st, body = fx.get("/")
    if st != 200:
        notes.append(f"home page status {st}")
    home = text_of(body)
    slugs: list[str] = []
    for h in hrefs(home):
        p = fx.path_of(urljoin(CANON + "/", h)) if not h.startswith("/") else h
        mm = re.match(r"^/dioceses/([^/]+)/?$", p or "")
        if mm and mm.group(1) not in slugs:
            slugs.append(mm.group(1))
    if not slugs and fx.site:
        slugs = sorted(p.parent.name for p in (fx.site / "dioceses").glob("*/index.html") if p.stat().st_size)
        notes.append("no diocese links on home page; used folders")

    # diocese pages (parallel)
    def get_diocese(slug):
        return slug, fx.get(f"/dioceses/{slug}/")

    dpages: dict[str, dict] = {}
    for slug, (st, body) in pool.map(get_diocese, slugs):
        m = {"status": st}
        if st == 200:
            m.update(parse_diocese(text_of(body)))
            m["html"] = text_of(body)
        dpages[slug] = m

    # reader pages: fetch every distinct internal parish link
    def abs_url(base_path: str, h: str) -> str:
        return urljoin(CANON + base_path, h)

    reader_urls: dict[str, str] = {}  # url -> path
    external_parish: dict[str, int] = {}
    per_d_readers: dict[str, list[tuple[str, str, str]]] = {}
    for slug, m in dpages.items():
        lst = []
        ext = 0
        for name, h in m.get("parishes", []):
            u = abs_url(f"/dioceses/{slug}/", h)
            p = fx.path_of(u)
            if p is None:
                ext += 1
                continue
            reader_urls[u] = p
            lst.append((name, u, p))
        per_d_readers[slug] = lst
        external_parish[slug] = ext

    def get_reader(u):
        return u, fx.get(reader_urls[u])

    readers: dict[str, tuple[int | None, str]] = {}
    log(f"fetching {len(reader_urls)} parish reader pages")
    for u, (st, body) in pool.map(get_reader, list(reader_urls)):
        readers[u] = (st, text_of(body) if st == 200 else "")

    # if no manifest date: the most common newest date on readers
    if target_uk is None:
        dates = [m.group(0) for st, t in readers.values() if st == 200
                 for m in [_DATE.search(html.unescape((_TITLE.search(t) or [None, ""])[1] if _TITLE.search(t) else ""))] if m]
        if dates:
            newest = max(dates, key=lambda s: s[6:] + s[3:5] + s[:2])
            target_uk = newest
            notes.append(f"no manifest target_date; used newest reader date {newest}")
            result["target_date"] = f"{newest[6:]}-{newest[3:5]}-{newest[:2]}"

    # PDF links per diocese
    pdf_by_d: dict[str, set[str]] = {}
    pdf_where: dict[str, set[str]] = {}
    for slug, lst in per_d_readers.items():
        s: set[str] = set()
        for _, u, p in lst:
            st, t = readers[u]
            if st != 200:
                continue
            for target in pdf_targets(t):
                pu = urljoin(u, target)
                s.add(pu)
                pdf_where.setdefault(pu, set()).add(p)
        pdf_by_d[slug] = s
    all_pdf = sorted(set().union(*pdf_by_d.values())) if pdf_by_d else []
    log(f"probing {len(all_pdf)} parish PDF links")
    pdf_status: dict[str, int | None] = {}
    for u, (st, _) in zip(all_pdf, pool.map(fx.probe, all_pdf)):
        pdf_status[u] = st

    # mega PDFs
    mega_info: dict[str, dict] = {}

    def do_mega(slug):
        m = dpages[slug]
        cand = [abs_url(f"/dioceses/{slug}/", h) for h in m.get("mega_links", [])]
        if not cand and slug in manifest_mega:
            cand = [manifest_mega[slug]]
        info: dict = {"url": cand[0] if cand else None}
        if not cand:
            return slug, info
        url = cand[0]
        stem = Path(urlsplit(url).path).name.rsplit(".", 1)[0]
        st, size = fx.probe(url)
        info.update(status=st, size=size)
        # pages.json always lives on the site itself
        pst, pbody = fx.get(f"/mega_pdf/{stem}.pages.json")
        info["pages_json_status"] = pst
        last, count = None, 0
        if pst == 200:
            try:
                parishes = json.loads(text_of(pbody)).get("parishes", {})
                count = len(parishes)
                ends = [int(v.get("end_page") or 0) for v in parishes.values()]
                last = max(ends) if ends else None
            except (ValueError, AttributeError):
                info["pages_json_error"] = "unreadable"
        info.update(index_last_page=last, indexed_parishes=count)
        if download_mega and st == 200 and _fitz is not None:
            dst, data = fx.get(url)
            if dst == 200 and data:
                try:
                    with _fitz.open(stream=data, filetype="pdf") as doc:
                        info["pages"] = len(doc)
                except Exception as exc:
                    info["pdf_error"] = str(exc)[:100]
                info["size"] = len(data)
        return slug, info

    log(f"checking {len(slugs)} mega PDFs")
    for slug, info in pool.map(do_mega, slugs):
        mega_info[slug] = info
    det["mega"] = mega_info
    if _fitz is None and download_mega:
        notes.append("pymupdf not installed: mega page counts not measured")

    # christmas and events
    xmas: dict[str, dict] = {}
    events: dict[str, int] = {}
    cslugs: list[str] = []
    st, body = fx.get("/christmas/")
    if st == 200:
        for h in hrefs(text_of(body)):
            mm = re.match(r"^/christmas/([^/]+)/?$", urljoin("/", h))
            if mm and mm.group(1) not in cslugs:
                cslugs.append(mm.group(1))
    eslugs: list[str] = []
    st, body = fx.get("/events/")
    if st == 200:
        for h in hrefs(text_of(body)):
            mm = re.match(r"^/events/([^/]+)/?$", urljoin("/", h))
            if mm and mm.group(1) not in eslugs:
                eslugs.append(mm.group(1))
    extra_pages: dict[str, str] = {"/": home}
    for slug in cslugs:
        st, body = fx.get(f"/christmas/{slug}/")
        t = text_of(body) if st == 200 else ""
        xmas[slug] = {
            "parishes": len(re.findall(r'<div class="parish"><h3>', t)),
            "with_times": max(len(re.findall(r"<tr>", (re.search(r'<table class="times">.*?</table>', t, re.S) or [""])[0])) - 1, 0)
            if 'class="times"' in t else 0,
        }
        if st == 200:
            extra_pages[f"/christmas/{slug}/"] = t
    for slug in eslugs:
        st, body = fx.get(f"/events/{slug}/")
        t = text_of(body) if st == 200 else ""
        events[slug] = len(re.findall(r'class="from-line"', t))
        if st == 200:
            extra_pages[f"/events/{slug}/"] = t

    # internal link check across home, diocese, christmas, events and reader pages
    link_sources: dict[str, str] = dict(extra_pages)
    for slug, m in dpages.items():
        if m.get("html"):
            link_sources[f"/dioceses/{slug}/"] = m["html"]
    for u, (st, t) in readers.items():
        if st == 200:
            link_sources[reader_urls[u]] = t
    link_owner: dict[str, set[str]] = {}  # internal path -> dioceses referencing it
    link_from: dict[str, str] = {}
    to_check: dict[str, str] = {}
    reader_diocese = {p: slug for slug, lst in per_d_readers.items() for _, _, p in lst}
    for page_path, t in link_sources.items():
        owner = (re.match(r"^/dioceses/([^/]+)/", page_path) or re.match(r"^/(?:christmas|events)/([^/]+)/", page_path))
        owner_slug = owner.group(1) if owner else reader_diocese.get(page_path)
        for h in hrefs(t):
            h = clean_link(h)
            if not h:
                continue
            u = urljoin(CANON + page_path, h)
            p = fx.path_of(u)
            if p is None or p in readers_paths(readers, reader_urls):
                continue
            to_check.setdefault(p, u)
            link_from.setdefault(p, page_path)
            if owner_slug:
                link_owner.setdefault(p, set()).add(owner_slug)
    paths = sorted(to_check)
    log(f"checking {len(paths)} other internal links")
    link_status: dict[str, int | None] = {}
    for p, (st, _) in zip(paths, pool.map(fx.probe, paths)):
        link_status[p] = st
    # reader pages themselves count as checked links too
    for u, (st, _) in readers.items():
        link_status[reader_urls[u]] = st

    pool.shutdown()

    # ------------------------------------------------------------- assemble metrics
    sitemap_readers = None
    st, body = fx.get("/sitemap.xml")
    if st == 200:
        sitemap_readers = len({u for u in re.findall(r"<loc>([^<]+)</loc>", text_of(body))
                               if re.search(r"/parishes/[^/]+/[^/]+\.html$", u) and not re.search(r"-(?:ocr|pdf)\.html$", u)})
    elif fx.site:
        sitemap_readers = sum(1 for f in (fx.site / "parishes").glob("*/*.html") if not f.stem.endswith(("-ocr", "-pdf")))

    failing_pdfs: list[dict] = []
    broken_links: list[dict] = []
    holding: list[str] = []
    older: list[str] = []
    unreachable: list[str] = []
    dm: dict[str, dict] = {}
    for slug in slugs:
        m = dpages[slug]
        c = {
            "page_ok": int(m["status"] == 200),
            "parishes_listed": len(m.get("parishes", [])),
            "parishes_declared": m.get("total_declared", 0),
            "newsletters_this_week_declared": m.get("this_week_declared", 0),
            "not_posted_yet_listed": m.get("stale", 0),
            "no_newsletter_listed": m.get("never", 0),
            "az_entries": len(m.get("az", ())),
            "parish_links_external": external_parish.get(slug, 0),
            "reader_this_week": 0, "reader_older": 0, "reader_holding": 0,
            "reader_other": 0, "reader_unreachable": 0,
            "feedback_parish_pages_total": 0, "feedback_parish_pages_with_form": 0,
            "feedback_diocese_pages_total": 0, "feedback_diocese_pages_with_form": 0,
            "feedback_pages_duplicate_form": 0,
        }
        if m["status"] == 200:
            n_forms = count_feedback_forms(m["html"])
            c["feedback_diocese_pages_total"] += 1
            c["feedback_diocese_pages_with_form"] += int(n_forms == 1)
            c["feedback_pages_duplicate_form"] += int(n_forms > 1)
        seen_readers: set[str] = set()
        for name, u, p in per_d_readers.get(slug, []):
            if u in seen_readers:
                continue
            seen_readers.add(u)
            st, t = readers[u]
            if st is None:
                continue
            if st != 200:
                c["reader_unreachable"] += 1
                unreachable.append(f"{slug}: {name} {p} -> {st}")
                continue
            n_forms = count_feedback_forms(t)
            c["feedback_parish_pages_total"] += 1
            c["feedback_parish_pages_with_form"] += int(n_forms == 1)
            c["feedback_pages_duplicate_form"] += int(n_forms > 1)
            kind = classify_reader(t, target_uk)
            c["reader_" + {"current": "this_week"}.get(kind, kind)] += 1
            if kind == "holding":
                holding.append(f"{slug}: {name}")
            elif kind == "older":
                older.append(f"{slug}: {name}")
        c["reader_pages"] = len(seen_readers) - c["reader_unreachable"]
        pset = pdf_by_d.get(slug, set())
        tested = [u for u in pset if pdf_status.get(u) is not None]
        c["pdf_links"] = len(pset)
        c["pdf_links_ok"] = sum(1 for u in tested if pdf_status[u] == 200)
        c["pdf_links_failed"] = len(tested) - c["pdf_links_ok"]
        c["pdf_links_untested"] = len(pset) - len(tested)
        for u in sorted(tested):
            if pdf_status[u] != 200:
                failing_pdfs.append({"diocese": slug, "url": u, "status": pdf_status[u],
                                     "pages": sorted(pdf_where.get(u, []))[:3]})
        mi = mega_info.get(slug, {})
        c["mega_present"] = int(bool(mi.get("url")))
        c["mega_http_ok"] = int(mi.get("status") == 200)
        c["mega_size_bytes"] = mi.get("size") or 0
        c["mega_pages"] = mi.get("pages") or 0
        c["mega_index_last_page"] = mi.get("index_last_page") or 0
        c["mega_indexed_parishes"] = mi.get("indexed_parishes", 0)
        c["mega_index_matches_pages"] = int(bool(c["mega_pages"]) and c["mega_pages"] == c["mega_index_last_page"])
        xm = xmas.get(slug, {})
        c["christmas_parishes"] = xm.get("parishes", 0)
        c["christmas_with_times"] = xm.get("with_times", 0)
        c["events_entries"] = events.get(slug, 0)
        mine = [p for p, owners in link_owner.items() if slug in owners]
        mine += [pp for _, _, pp in per_d_readers.get(slug, [])]
        mine = sorted(set(mine))
        tested_l = [p for p in mine if link_status.get(p) is not None]
        c["internal_links_checked"] = len(tested_l)
        c["internal_links_ok"] = sum(1 for p in tested_l if link_status[p] == 200)
        c["internal_links_broken"] = len(tested_l) - c["internal_links_ok"]
        dm[slug] = c
    # christmas/events slugs that have no diocese page: keep them visible under their own key
    for slug in sorted((set(xmas) | set(events)) - set(dm)):
        xm = xmas.get(slug, {})
        dm[slug] = {"page_ok": 0, "christmas_parishes": xm.get("parishes", 0),
                    "christmas_with_times": xm.get("with_times", 0), "events_entries": events.get(slug, 0)}
        notes.append(f"christmas/events slug without diocese page: {slug}")

    for p, st in sorted(link_status.items()):
        if st is not None and st != 200:
            broken_links.append({"url": p, "status": st, "from": link_from.get(p, "")})

    tot: dict[str, int | float] = {}
    keys = {k for c in dm.values() for k in c}
    for k in sorted(keys):
        tot[k] = sum(c.get(k, 0) for c in dm.values())
    tested_all = [u for u in all_pdf if pdf_status.get(u) is not None]
    tot["pdf_links"] = len(all_pdf)
    tot["pdf_links_ok"] = sum(1 for u in tested_all if pdf_status[u] == 200)
    tot["pdf_links_failed"] = len(tested_all) - tot["pdf_links_ok"]
    tot["pdf_links_untested"] = len(all_pdf) - len(tested_all)
    checked = [s for s in link_status.values() if s is not None]
    tot["internal_links_checked"] = len(checked)
    tot["internal_links_ok"] = sum(1 for s in checked if s == 200)
    tot["internal_links_broken"] = len(checked) - tot["internal_links_ok"]
    tot["dioceses_found"] = sum(1 for s in slugs if dpages[s]["status"] == 200)
    tot["parish_reader_pages_site"] = sitemap_readers or 0
    tot["christmas_dioceses"] = len(xmas)
    tot["events_dioceses"] = len(events)
    tot["feedback_endpoint_ok"] = feedback_endpoint_ok(fx)

    if repo_checks:
        tot.update(run_repo_checks(Path(repo_checks), det, fx.site))

    result["dioceses"] = dm
    result["totals"] = tot
    det["pdf_failures"] = failing_pdfs
    det["broken_internal_links"] = broken_links[:500]
    det["holding_parishes"] = holding
    det["older_notice_parishes"] = older
    det["unreachable_readers"] = unreachable
    det["mega_index_mismatch"] = [s for s, c in dm.items() if c.get("mega_http_ok") and c.get("mega_pages")
                                  and not c.get("mega_index_matches_pages")]
    return result


def readers_paths(readers, reader_urls) -> set[str]:
    return {reader_urls[u] for u in readers}


def run_repo_checks(root: Path, det: dict, site: Path | None) -> dict:
    """Reuse the repo's own checkers on a local site folder (never run in live mode)."""
    out: dict[str, int] = {}
    if site is None:
        return out
    sys.path.insert(0, str(root))
    try:
        from scripts import check_published_pdfs as cpp  # type: ignore
        rep = cpp.check_site(site)
        out["repo_pdf_readers"] = rep.readers
        out["repo_pdf_readers_linked"] = rep.linked
        out["repo_pdfs_opened"] = rep.checked
        out["repo_pdf_failures"] = len(rep.failures)
        det["repo_pdf_failures"] = rep.failures[:200]
    except BaseException as exc:  # SystemExit from the checker counts as a note, not a crash
        det.setdefault("notes", []).append(f"check_published_pdfs not run: {type(exc).__name__}: {str(exc)[:160]}")
    return out


def write_outputs(result: dict, out: Path) -> None:
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    out.with_suffix(".md").write_text(render_md(result), encoding="utf-8")


def render_md(r: dict) -> str:
    t = r["totals"]
    lines = [
        f"# Parish Press scoreboard",
        f"Source: {r['source']}  ",
        f"Generated: {r['generated_at']}  Newsletter week: {r.get('target_date') or 'unknown'}",
        "",
        f"- Dioceses: {t.get('dioceses_found', 0)}; parishes listed: {t.get('parishes_listed', 0)}; "
        f"reader pages on site: {t.get('parish_reader_pages_site', 0)}",
        f"- This week: {t.get('reader_this_week', 0)}, older notice: {t.get('reader_older', 0)}, "
        f"holding page: {t.get('reader_holding', 0)}, other: {t.get('reader_other', 0)}, "
        f"unreachable: {t.get('reader_unreachable', 0)}",
        f"- Parish PDFs: {t.get('pdf_links_ok', 0)} of {t.get('pdf_links', 0)} return 200 "
        f"({t.get('pdf_links_failed', 0)} failed, {t.get('pdf_links_untested', 0)} untested)",
        f"- Mega PDFs OK: {t.get('mega_http_ok', 0)} of {t.get('mega_present', 0)}; "
        f"index matches page count: {t.get('mega_index_matches_pages', 0)}",
        f"- A-Z entries: {t.get('az_entries', 0)}; Christmas entries: {t.get('christmas_parishes', 0)} "
        f"({t.get('christmas_with_times', 0)} with times); events: {t.get('events_entries', 0)}",
        f"- Internal links: {t.get('internal_links_ok', 0)} of {t.get('internal_links_checked', 0)} ok, "
        f"{t.get('internal_links_broken', 0)} broken",
        f"- Reader feedback form: parish pages {t.get('feedback_parish_pages_with_form', 0)} of "
        f"{t.get('feedback_parish_pages_total', 0)}, diocese pages {t.get('feedback_diocese_pages_with_form', 0)} of "
        f"{t.get('feedback_diocese_pages_total', 0)}, duplicate forms {t.get('feedback_pages_duplicate_form', 0)}, "
        f"endpoint file ok: {t.get('feedback_endpoint_ok', 0)}",
        "",
        "| Diocese | Listed | This wk | Older | Holding | PDF ok/all | Mega ok | Mega pp | Idx last | A-Z | Xmas | Events | Form | Broken |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for s, c in sorted(r["dioceses"].items()):
        lines.append(
            f"| {s} | {c.get('parishes_listed', 0)} | {c.get('reader_this_week', 0)} | {c.get('reader_older', 0)} | "
            f"{c.get('reader_holding', 0)} | {c.get('pdf_links_ok', 0)}/{c.get('pdf_links', 0)} | "
            f"{c.get('mega_http_ok', 0)} | {c.get('mega_pages', 0)} | {c.get('mega_index_last_page', 0)} | "
            f"{c.get('az_entries', 0)} | {c.get('christmas_parishes', 0)} | {c.get('events_entries', 0)} | "
            f"{c.get('feedback_parish_pages_with_form', 0)}/{c.get('feedback_parish_pages_total', 0)} | "
            f"{c.get('internal_links_broken', 0)} |"
        )
    d = r["details"]
    for key, title in (("pdf_failures", "Failing parish PDF links"), ("broken_internal_links", "Broken internal links"),
                       ("mega_index_mismatch", "Mega PDFs whose last indexed page differs from the page count")):
        items = d.get(key) or []
        if items:
            lines += ["", f"## {title} ({len(items)})"]
            for i in items[:40]:
                lines.append(f"- {i if isinstance(i, str) else json.dumps(i, ensure_ascii=False)}")
            if len(items) > 40:
                lines.append(f"- ... {len(items) - 40} more in the JSON")
    for n in d.get("notes", []):
        lines.append(f"\nNote: {n}")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- compare
def flatten(r: dict) -> dict[str, float]:
    flat: dict[str, float] = {}
    for k, v in (r.get("totals") or {}).items():
        if isinstance(v, (int, float)):
            flat[f"totals.{k}"] = v
    for s, c in (r.get("dioceses") or {}).items():
        for k, v in c.items():
            if isinstance(v, (int, float)):
                flat[f"dioceses.{s}.{k}"] = v
    return flat


def _allowed(path: str, allow: dict[str, str]) -> str | None:
    parts = path.split(".")
    metric = parts[-1]
    scope_metric = ".".join(parts[-2:]) if parts[0] == "dioceses" else path
    for pat, reason in allow.items():
        if pat in (path, metric, scope_metric) or fnmatch.fnmatch(path, pat):
            return reason
    return None


def load_allow(path: Path | None) -> dict[str, str]:
    if not path:
        return {}
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    out = {}
    for k, v in data.items():
        reason = v.get("reason") if isinstance(v, dict) else v
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError(f"allow entry {k!r} needs a reason")
        out[k] = reason.strip()
    return out


def compare(old: dict, new: dict, allow: dict[str, str]) -> tuple[list[str], list[str]]:
    """Return (unexplained, explained) lines."""
    fo, fn = flatten(old), flatten(new)
    bad: list[str] = []
    ok: list[str] = []
    for path in sorted(fo):
        metric = path.split(".")[-1]
        if metric in INFO_ONLY:
            continue
        a, b = fo[path], fn.get(path)
        missing = b is None
        b = 0 if missing else b
        worse = b > a if metric in LOWER_IS_BETTER else b < a
        if not worse:
            continue
        arrow = "UP  " if metric in LOWER_IS_BETTER else "DOWN"
        line = f"{arrow} {path}: {a:g} -> {b:g} ({b - a:+g}){' [missing in new]' if missing else ''}"
        reason = _allowed(path, allow)
        if reason:
            ok.append(f"{line}  ALLOWED: {reason}")
        else:
            bad.append(line)
    return bad, ok


def cmd_compare(a) -> int:
    old = json.loads(Path(a.old).read_text(encoding="utf-8"))
    new = json.loads(Path(a.new).read_text(encoding="utf-8"))
    try:
        allow = load_allow(a.allow)
    except (ValueError, OSError) as exc:
        print(f"bad allow file: {exc}", file=sys.stderr)
        return 2
    print(f"old: {old.get('source')} {old.get('generated_at')} week {old.get('target_date')}")
    print(f"new: {new.get('source')} {new.get('generated_at')} week {new.get('target_date')}")
    bad, ok = compare(old, new, allow)
    for line in bad:
        print(line)
    for line in ok:
        print(line)
    if bad:
        print(f"\n{len(bad)} unexplained drop(s), {len(ok)} explained.")
        return 1
    print(f"\nNo unexplained drops ({len(ok)} explained).")
    return 0


def cmd_measure(a) -> int:
    fx = Fetcher(base_url=a.base_url, site_dir=a.site_dir)
    res = measure(fx, download_mega=not a.no_mega_download,
                  repo_checks=Path(a.repo_root) if a.repo_checks else None)
    write_outputs(res, Path(a.out))
    t = res["totals"]
    print(f"wrote {a.out} and {Path(a.out).with_suffix('.md')}: {t.get('dioceses_found', 0)} dioceses, "
          f"{t.get('parishes_listed', 0)} parishes listed, {t.get('reader_this_week', 0)} this week")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("measure")
    g = m.add_mutually_exclusive_group(required=True)
    g.add_argument("--base-url")
    g.add_argument("--site-dir")
    m.add_argument("--out", required=True)
    m.add_argument("--no-mega-download", action="store_true", help="skip downloading mega PDFs for page counts")
    m.add_argument("--repo-checks", action="store_true", help="also run repo checkers (needs --site-dir)")
    m.add_argument("--repo-root", default=str(Path(__file__).resolve().parents[1]))
    c = sub.add_parser("compare")
    c.add_argument("old")
    c.add_argument("new")
    c.add_argument("--allow")
    a = ap.parse_args(argv)
    return cmd_measure(a) if a.cmd == "measure" else cmd_compare(a)


if __name__ == "__main__":
    raise SystemExit(main())
