#!/usr/bin/env python3
"""Read-only look at parish websites from a GitHub runner (02/12/2026).

The cloud assistant cannot open parish sites itself. Push a list of recipe
paths (one ``folder/key`` per line) to ``.github/site-look.txt`` and this
prints, for each parish: the pages it tried, every bulletin-looking link
(file links and newsletter/bulletin pages), and the newest WordPress media
items. Nothing is written to recipes or status.

    python scripts/site_look.py --list .github/site-look.txt > site-look.md
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.batch_bulletin_probe import fetch  # noqa: E402  (UA fallbacks)

INTEREST = re.compile(
    r"newsletter|bulletin|notices|parish.news|sunday|weekly|nuachtlitir|beacon|\.pdf|\.docx?|\.jpe?g|\.png|\.webp",
    re.I,
)
MAX_HTML = 1_500_000


class Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href = dict(attrs).get("href") or ""
            self._text = []
        elif tag in ("iframe", "embed") and dict(attrs).get("src"):
            self.links.append((dict(attrs)["src"], f"<{tag}>"))

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data.strip())

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            self.links.append((self._href, " ".join(t for t in self._text if t)[:80]))
            self._href = None


def evidence_pages(key: str) -> list[str]:
    pages: list[str] = []
    for path in sorted((ROOT / "parishes").glob("*_bulletin_urls.txt")):
        lines = path.read_text(encoding="utf-8-sig").splitlines()
        for i, line in enumerate(lines):
            if line.strip().lower() == f"# key: {key}":
                for nxt in lines[i + 1: i + 12]:
                    s = nxt.strip()
                    if s.startswith("# ---"):
                        break
                    if s.lower().startswith("# page:"):
                        pages.append(s.split(":", 1)[1].strip())
                    elif s.startswith("http"):
                        pages.append(s)
    return pages


def look_page(url: str, out: list[str], every: bool = False) -> list[str]:
    body, kind, final = fetch(url, MAX_HTML, timeout=20)
    out.append(f"- GET {url} -> {len(body)} bytes {kind or '-'} {('final ' + final) if final and final != url else ''}")
    if not body or "html" not in (kind or "html"):
        return []
    parser = Links()
    try:
        parser.feed(body.decode("utf-8", "replace"))
    except Exception:
        return []
    found = []
    for href, text in parser.links:
        full = urljoin(final or url, href.strip())
        if full.startswith("http") and (every or INTEREST.search(full + " " + text)) and full not in found:
            found.append(full)
            out.append(f"    - {text!r} {full}")
            if len(found) >= (150 if every else 30):
                break
    return found


def look_media(origin: str, out: list[str]) -> None:
    api = origin.rstrip("/") + "/wp-json/wp/v2/media?per_page=15&orderby=date&order=desc"
    body, kind, _final = fetch(api, 2_000_000, timeout=20)
    if not body or not body.lstrip().startswith(b"["):
        out.append(f"- wp-json media: none ({len(body)} bytes {kind or '-'})")
        return
    try:
        items = json.loads(body.decode("utf-8", "replace"))
    except ValueError:
        out.append("- wp-json media: not JSON")
        return
    out.append("- wp-json media (newest 15):")
    for item in items:
        if isinstance(item, dict):
            out.append(f"    - {str(item.get('date'))[:10]} {item.get('source_url')}")


def look(rel: str) -> str:
    out = [f"## {rel}"]
    path = ROOT / "parishes" / "recipes" / f"{rel}.json"
    try:
        recipe = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return "\n".join(out + ["- recipe missing"])
    key = path.stem
    urls = [str(recipe.get("start_url") or "")] + [
        str(s.get("url") or "") for s in recipe.get("steps") or [] if isinstance(s, dict)
    ] + evidence_pages(key)
    origins, pages = [], []
    for u in urls:
        p = urlparse(u)
        if p.scheme in ("http", "https") and p.netloc:
            origin = f"{p.scheme}://{p.netloc}/"
            if origin not in origins:
                origins.append(origin)
            if not re.search(r"\.(pdf|docx?|jpe?g|png|webp)(\?|$)", p.path, re.I) and u not in pages:
                pages.append(u)
    for origin in origins[:2]:
        if origin not in pages:
            pages.append(origin)
    seen_sub: set[str] = set()
    for page in pages[:4]:
        found = look_page(page, out)
        # One click further: newsletter/bulletin pages on the same host.
        for sub in found:
            sp = urlparse(sub)
            if (sp.netloc == urlparse(page).netloc and sub not in pages and sub not in seen_sub
                    and not re.search(r"\.(pdf|docx?|jpe?g|png|webp)(\?|$)", sp.path, re.I)
                    and re.search(r"newsletter|bulletin|notices|nuachtlitir", sub, re.I)):
                seen_sub.add(sub)
                if len(seen_sub) <= 2:
                    look_page(sub, out)
    for origin in origins[:1]:
        look_media(origin, out)
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", required=True)
    args = ap.parse_args()
    rels = [
        line.strip() for line in Path(args.list).read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    ]
    print("# Site look\n")
    for rel in rels:
        try:
            if rel.startswith("http"):
                # A bare URL: list every link on that one page.
                out = [f"## {rel} (all links)"]
                look_page(rel, out, every=True)
                print("\n".join(out))
                continue
            print(look(rel))
        except Exception as exc:  # one bad site must not stop the rest
            print(f"## {rel}\n- error {type(exc).__name__}: {exc}")
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
