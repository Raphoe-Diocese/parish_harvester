"""Small publisher-specific selectors for bulletin files with similar neighbours."""
from datetime import date
from html import unescape
import io
import re
import subprocess
import time
from urllib.parse import urlsplit

from pypdf import PdfReader

from .bulletin_freshness import _pdf_page_texts, heading_date_in_pdf_bytes, weighed_as_this_week

GL = "https://parishestogether.ie/notices/newsletters"
YO = "https://www.youghalcatholicparish.com/"
CR = "https://www.stmarysparishcreggan.com/bulletins"
PROFILES = {"glounthaune": GL, "youghal": YO, "stmarysparishcreggan": CR,
            "edenderry": "https://www.edenderryparish.ie/newsletter/",
            "kilmoreandkillyleagh": "https://www.kilmoreandkillyleagh.com/latest-notices--downloads.html"}

_FILE_HOSTS = {
    "edenderry": "www.edenderryparish.ie",
    "kilmoreandkillyleagh": "www.kilmoreandkillyleagh.com",
    "glounthaune": "parishestogether.ie",
    "youghal": "www.youghalcatholicparish.com",
    "stmarysparishcreggan": "files.leadconnectorhq.com",
}
_HTML_LIMIT = 4 * 1024 * 1024
_PDF_LIMIT = 20 * 1024 * 1024


def _read_bounded(proc: subprocess.Popen, limit: int) -> bytes | None:
    body = bytearray()
    while len(body) <= limit:
        block = proc.stdout.read1(min(65536, limit + 1 - len(body)))
        if not block:
            return bytes(body)
        body.extend(block)
    return None


def fetch_document(profile: str, url: str, *, listing: bool, deadline: float | None = None) -> bytes | None:
    """One explicitly scoped, bounded, verified HTTPS GET; never follow redirects."""
    authority = urlsplit(PROFILES[profile]).netloc if listing else _FILE_HOSTS[profile]
    try:
        split = urlsplit(url)
        if (split.scheme != "https" or split.netloc != authority or split.query or split.fragment
                or (listing and url != PROFILES[profile])):
            return None
        limit = _HTML_LIMIT if listing else {"edenderry": 8 * 1024 * 1024,
                                            "kilmoreandkillyleagh": 12 * 1024 * 1024}.get(profile, _PDF_LIMIT)
        budget = min(16.0, deadline - time.monotonic()) if deadline is not None else 16.0
        if budget < .05:
            return None
        # -q disables user curlrc. No insecure TLS or redirect options: keep
        # curl's certificate/hostname verification and restrict protocols.
        cmd = [
            "curl", "-q", "--silent", "--fail", "--proto", "=https",
            "--no-location", "--max-redirs", "0", "--connect-timeout", "8",
            "--max-time", "16" if deadline is None else f"{budget:.3f}", "--max-filesize", str(limit),
            "--header", "Accept-Encoding: identity",
            "--write-out", "%{stderr}%{http_code}\t%{content_type}\t%{url_effective}",
            "--", url,
        ]
        with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
            try:
                body = _read_bounded(proc, limit)
                if body is None or proc.wait(timeout=2) != 0:
                    return None
                status, content_type, effective = proc.stderr.read(8192).decode("utf-8").split("\t", 2)
                if status != "200" or effective != url:
                    return None
                media_type = content_type.split(";", 1)[0].strip().lower()
                if listing and media_type != "text/html":
                    return None
                if not listing and profile in {"edenderry", "kilmoreandkillyleagh"} and media_type not in (
                    {"image/jpeg", "image/png"} if profile == "edenderry" else {"application/pdf"}
                ):
                    return None
                return body
            finally:
                if proc.poll() is None:
                    proc.kill()
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def candidate_url(profile: str, links: list[tuple[str, str]], target: date) -> str | None:
    hits = set()
    for url, text in links:
        try:
            parsed = urlsplit(url)
        except ValueError:
            continue
        if parsed.scheme != "https" or parsed.query or parsed.fragment:
            continue
        label = " ".join(unescape(text).split())  # Wix writes "This week&#x27;s"
        month = target.strftime("%B")
        if profile == "glounthaune":
            # Use only the publisher's matching issue link. Do not fetch a
            # plausible filename unless the publisher actually lists it.
            if (parsed.netloc == "parishestogether.ie"
                    and parsed.path == f"/images/newsletters/Glounthaune-{target.day}-{target.month}-{target.year % 100:02d}.pdf"
                    and re.fullmatch(rf"{target.day} {month} {target.year}", label, re.I)):
                hits.add(url)
        elif profile == "youghal":
            if (parsed.netloc == "www.youghalcatholicparish.com"
                    and re.fullmatch(r"/_files/ugd/[0-9a-f]{6}_[0-9a-f]{32}\.pdf", parsed.path)
                    and re.fullmatch(rf"(?:Download )?(?:{month} {target.year}|This week['’]s) Parish Newsletter", label, re.I)):
                hits.add(url)
        elif profile == "stmarysparishcreggan":
            if (parsed.netloc == "files.leadconnectorhq.com"
                    and re.fullmatch(r"/file/[0-9a-f]{24}/[a-zA-Z0-9_.-]+\.pdf", parsed.path)
                    and re.fullmatch(rf"Sunday {target.day}(?:st|nd|rd|th)? {month}(?: {target.year})?", label, re.I)):
                hits.add(url)
    if profile == "youghal" and len(hits) > 1:
        # "December 2026 Parish Newsletter" (monthly) and "This week's Parish Newsletter" are both up.
        weekly = {url for url, text in links if url in hits and "this week" in text.lower()}
        hits = weekly or hits
    return next(iter(hits)) if len(hits) == 1 else None


def proved_bulletin(profile: str, body: bytes, target: date) -> bool:
    if not body.startswith(b"%PDF-") or len(body) > _PDF_LIMIT:
        return False
    try:
        pages = _pdf_page_texts(PdfReader(io.BytesIO(body)), 2 if profile == "youghal" else 1, body)
    except Exception:
        return False
    first = "\n".join(line.strip() for line in pages[0].splitlines() if line.strip()) if pages else ""
    if profile == "glounthaune":
        # The PDF has no dated masthead. The first listed Sunday beneath its
        # own Glounthaune church must agree with the exact dated filename.
        return bool(
            re.match(r"Glounthaune Parish\b", first, re.I)
            and re.search(
                rf"Sacred Heart Church, Glounthaune\s+Sunday,?\s+{target.day}(?:st|nd|rd|th)?\s+"
                rf"{target.strftime('%B')}\b", first[:400], re.I
            )
        )
    if profile == "youghal":
        # Publisher link proves the month only; a Sunday date must never be
        # created from an opaque hash. Check this is a real parish bulletin.
        # "This week's Parish Newsletter" (20/12/2026) can be left up: the paper itself must show this Sunday.
        return bool(re.search(r"\bYoughal\b", first, re.I) and weighed_as_this_week(pages, target, schedule_is_enough=True)[0])
    if profile == "stmarysparishcreggan":
        return bool(
            re.search(r"Parish of St Mary['’]s\s+Creggan\b", first[:2000], re.I)
            and heading_date_in_pdf_bytes(body, target=target) == target
        )
    return False
