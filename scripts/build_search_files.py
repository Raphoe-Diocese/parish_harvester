"""Write sitemap.xml and robots.txt into the built site, and (optionally) the
Google Search Console verification tag on the home page.

Run in deploy-pages.yml on ``_site`` after the pages are built.

Usage: python scripts/build_search_files.py _site [google-verification-code]
"""
from __future__ import annotations

import html
import re
import sys
from datetime import date
from pathlib import Path

BASE = "https://www.parishpress.ie"

# Public reading pages only. Internal notes (docs/*.md, audit/, discovery/)
# and tool pages are left out of the sitemap and asked not to be crawled.
INCLUDE = (
    re.compile(r"^index\.html$"),
    re.compile(r"^sitemap\.html$"),
    re.compile(r"^dioceses/[^/]+/index\.html$"),
    re.compile(r"^parishes/[^/]+/[^/]+\.html$"),
    re.compile(r"^bulletins/[^/]+\.html$"),
)
DISALLOW = ("/audit/", "/discovery/", "/extension/", "/*.md$", "/embed-examples.html")
_VERIFY = re.compile(r"^[A-Za-z0-9_-]{20,100}$")


def page_url(rel: str) -> str:
    if rel == "index.html":
        return BASE + "/"
    if rel.endswith("/index.html"):
        return f"{BASE}/{rel[: -len('index.html')]}"
    return f"{BASE}/{rel}"


def build(site: Path, verification: str = "") -> int:
    today = date.today().isoformat()
    rels = sorted(
        p.relative_to(site).as_posix()
        for p in site.rglob("*.html")
        if any(rx.match(p.relative_to(site).as_posix()) for rx in INCLUDE)
    )
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for rel in rels:
        lines.append(f"  <url><loc>{html.escape(page_url(rel))}</loc><lastmod>{today}</lastmod></url>")
    lines.append("</urlset>")
    (site / "sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")

    robots = ["User-agent: *"] + [f"Disallow: {path}" for path in DISALLOW]
    robots += ["", f"Sitemap: {BASE}/sitemap.xml", ""]
    (site / "robots.txt").write_text("\n".join(robots), encoding="utf-8")
    print(f"sitemap.xml: {len(rels)} pages; robots.txt written.")

    code = (verification or "").strip()
    if code:
        if not _VERIFY.match(code):
            raise SystemExit("GOOGLE_SITE_VERIFICATION looks wrong: paste only the content=\"…\" value")
        home = site / "index.html"
        text = home.read_text(encoding="utf-8")
        if "google-site-verification" not in text:
            tag = f'<meta name="google-site-verification" content="{code}">\n'
            text = re.sub(r"</head\s*>", lambda m: tag + m.group(0), text, count=1, flags=re.I)
            home.write_text(text, encoding="utf-8")
            print("Google Search Console verification tag added to the home page.")
    return len(rels)


if __name__ == "__main__":
    build(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "")
