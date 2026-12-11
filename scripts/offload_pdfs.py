#!/usr/bin/env python3
"""Serve the site's PDFs from a free Cloudflare Pages project (GAMEPLAN C2).

GitHub Pages keeps the HTML; the heavy PDFs (parish newsletters and diocese
mega PDFs) go to a second, PDF-only site on Cloudflare Pages' free plan (no
card, no bandwidth bill). Two steps, so the live site never points at files
that failed to upload:

    python scripts/offload_pdfs.py stage _site _files https://files.parishpress.ie
    npx wrangler pages deploy _files --project-name parishpress-files
    python scripts/offload_pdfs.py apply _site _files https://files.parishpress.ie

``stage`` copies every PDF small enough for Cloudflare (25 MiB per file) from
``_site`` to ``_files`` at the same path, and writes ``_headers`` (CORS for
the in-page PDF viewer, short cache) and ``manifest.json`` (every file, its
size and its public URL — the parish uploader can read it too).

``apply`` points every link to a staged PDF at the Cloudflare copy and
removes the PDF from ``_site``. A PDF over the limit (a big mega PDF, until
mega PDFs are split into volumes) stays on GitHub Pages with its link
unchanged.
"""
from __future__ import annotations

import html
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
import json
import posixpath
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import urljoin, urlsplit

# Cloudflare Pages: 25 MiB per file. Keep a margin.
MAX_BYTES = 24 * 1024 * 1024

HEADERS = """/*
  Access-Control-Allow-Origin: *
  Access-Control-Allow-Headers: Range
  Access-Control-Expose-Headers: Accept-Ranges, Content-Length, Content-Range
  Cache-Control: public, max-age=600
  X-Robots-Tag: noindex
"""

INDEX = (
    "<!doctype html><meta charset=utf-8><title>Parish Press files</title>"
    '<meta http-equiv="refresh" content="0; url=https://www.parishpress.ie/">'
    '<p>Newsletter files for <a href="https://www.parishpress.ie/">Parish Press</a>.</p>\n'
)

# href="…pdf", src='…pdf?d=…', data-pdf-src="…" etc.
_ATTR = re.compile(r"""(?P<lead>\b(?:href|src|data-[a-z-]+)\s*=\s*)(?P<q>["'])(?P<url>[^"'<>]+?\.pdf)(?P<query>[?#][^"'<>]*)?(?P=q)""", re.I)
# "/parishes/x/y.pdf" inside JSON / JS strings (root-relative only).
_JSON = re.compile(r'"(?P<url>/[^"\s]+?\.pdf)(?P<query>[?#][^"\s]*)?"', re.I)

# Plain-text copies are stored HTML-escaped in a dedicated textarea, not in
# link attributes. They must follow the same PDF move as the reader's links.
_COPY = re.compile(r'(<textarea\b[^>]*\bid=["\']pp-plain["\'][^>]*>)(.*?)(</textarea\s*>)', re.I | re.S)
_COPY_PDF = re.compile(r'(?<![\w/])https://(?:www\.)?parishpress\.ie(?P<path>/[^\s<>"\'#?]+?\.pdf)(?=$|[\s#?;])', re.I)


def _base(url: str) -> str:
    url = (url or "").strip().rstrip("/")
    if not url.startswith("https://"):
        raise SystemExit(f"Files address must start with https:// (got {url!r})")
    return url


def stage(site: Path, files: Path, base: str) -> list[str]:
    """Copy PDFs ≤ MAX_BYTES into *files*. Returns their site paths ("/a/b.pdf")."""
    base = _base(base)
    if files.exists():
        shutil.rmtree(files)
    files.mkdir(parents=True)
    staged: list[dict] = []
    kept: list[str] = []
    for pdf in sorted(site.rglob("*.pdf")):
        rel = pdf.relative_to(site).as_posix()
        size = pdf.stat().st_size
        if size > MAX_BYTES:
            kept.append(f"{rel} ({size / 1048576:.1f} MB)")
            continue
        dest = files / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(pdf, dest)
        staged.append({"path": "/" + rel, "bytes": size, "url": f"{base}/{rel}"})
    (files / "_headers").write_text(HEADERS, encoding="utf-8")
    (files / "index.html").write_text(INDEX, encoding="utf-8")
    (files / "manifest.json").write_text(
        json.dumps({"base": base, "files": staged}, indent=1) + "\n", encoding="utf-8"
    )
    total = sum(item["bytes"] for item in staged)
    print(f"Staged {len(staged)} PDFs ({total / 1048576:.0f} MB) for {base}.")
    for item in kept:
        print(f"Too big for Cloudflare, stays on GitHub Pages: {item}")
    return [item["path"] for item in staged]


def _rewrite_html(text: str, page_url: str, moved: set[str], base: str) -> tuple[str, int]:
    count = 0

    def swap(match: re.Match) -> str:
        nonlocal count
        url = match.group("url")
        parts = urlsplit(url)
        if (parts.scheme or parts.netloc) and parts.hostname not in {"www.parishpress.ie", "parishpress.ie"}:
            return match.group(0)  # already absolute (another host)
        path = posixpath.normpath(urlsplit(urljoin(page_url, url)).path)
        if path not in moved:
            return match.group(0)
        count += 1
        q = match.group("q")
        return f"{match.group('lead')}{q}{base}{path}{match.group('query') or ''}{q}"

    def swap_clipboard(block: re.Match) -> str:
        def move(match: re.Match) -> str:
            nonlocal count
            path = match["path"]
            if path not in moved:
                return match[0]
            count += 1
            return base + path
        return block[1] + _COPY_PDF.sub(move, block[2]) + block[3]

    rewritten = _ATTR.sub(swap, text)
    rewritten = _COPY.sub(swap_clipboard, rewritten)
    return rewritten, count


def _rewrite_json(text: str, moved: set[str], base: str) -> tuple[str, int]:
    count = 0

    def swap(match: re.Match) -> str:
        nonlocal count
        if match.group("url") not in moved:
            return match.group(0)
        count += 1
        return f'"{base}{match.group("url")}{match.group("query") or ""}"'

    return _JSON.sub(swap, text), count


def verified_paths(files: Path, manifest: dict, base: str) -> set[str]:
    """Only point to a remote object after the complete body matches staging."""
    def check(item):
        path = item["path"]
        if item["url"] != base + path or ".." in path.split("/"):
            raise ValueError(f"Bad manifest entry: {path}")
        expected = (files / path.lstrip("/")).read_bytes()
        try:
            with urlopen(item["url"], timeout=20) as response:
                if (response.status == 200 and response.geturl() == item["url"]
                        and expected.startswith(b"%PDF-")
                        and response.read(len(expected) + 1) == expected):
                    return path
        except (OSError, ValueError) as exc:
            print(f"{path}: {exc}")
        print(f"Remote verification failed, retaining local PDF: {path}")
        return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        return {p for p in pool.map(check, manifest["files"]) if p}


def apply(site: Path, files: Path, base: str, *, verify=False) -> int:
    """Point links at the Cloudflare copies and drop those PDFs from *site*."""
    base = _base(base)
    manifest = json.loads((files / "manifest.json").read_text(encoding="utf-8"))
    moved = verified_paths(files, manifest, base) if verify else {item["path"] for item in manifest["files"]}
    links = 0
    for page in site.rglob("*"):
        if page.suffix.lower() not in {".html", ".json", ".js"} or not page.is_file():
            continue
        try:
            text = page.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if ".pdf" not in text:
            continue
        rel = page.relative_to(site).as_posix()
        if page.suffix.lower() == ".html":
            new, n = _rewrite_html(text, "https://site.invalid/" + rel, moved, base)
        else:
            new, n = _rewrite_json(text, moved, base)
        if n:
            page.write_text(new, encoding="utf-8")
            links += n
    removed = 0
    for path in moved:
        local = site / path.lstrip("/")
        if local.is_file():
            local.unlink()
            removed += 1
    print(f"{links} links now point at {base}; {removed} PDFs removed from the GitHub Pages copy.")
    return links


def verify_christmas_clipboards(site: Path) -> list[str]:
    """PDF captions and copy payload must resolve to the same public URLs."""
    origin = "https://www.parishpress.ie"
    pdf_url = re.compile(r"https?://[^\s<>]+?\.pdf(?:[?#][^\s<>;]*)?(?=$|[\s;])", re.I | re.M)
    errors = []
    for page in sorted(p for section in ("christmas", "events")
                       for p in site.glob(f"{section}/*/broadcast/index.html")):
        text = page.read_text(encoding="utf-8")
        copy = _COPY.search(text)
        if not copy:
            errors.append(f"{page}: missing broadcast copy")
            continue
        actual = set(pdf_url.findall(html.unescape(copy[2])))
        expected = {
            urljoin(origin, html.unescape(m["url"] + (m["query"] or "")))
            for m in _ATTR.finditer(text) if m["lead"].strip().lower().startswith("href")
        }
        for url in sorted(expected ^ actual):
            errors.append(f"{page}: PDF address differs between displayed and copied sources: {url}")
        for url in sorted(actual):
            parsed = urlsplit(url)
            if (parsed.netloc == "www.parishpress.ie"
                    and not (site / parsed.path.lstrip("/")).is_file()):
                errors.append(f"{page}: copied PDF not present in the site being published: {url}")
    return errors


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "verify-broadcast":
        errors = verify_christmas_clipboards(Path(argv[1]))
        for error in errors:
            print(error)
        return bool(errors)
    if len(argv) != 4 or argv[0] not in {"stage", "apply"}:
        print(__doc__)
        return 2
    step, site, files, base = argv
    if step == "stage":
        stage(Path(site), Path(files), base)
    else:
        apply(Path(site), Path(files), base, verify=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
