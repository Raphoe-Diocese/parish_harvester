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
    re.compile(r"^christmas/(?:[^/]+/)?index\.html$"),
)
# /upload/ is the parishes' private uploader (GAMEPLAN G1): never in search.
DISALLOW = ("/audit/", "/discovery/", "/extension/", "/upload/", "/*.md$", "/embed-examples.html")
_VERIFY = re.compile(r"^[A-Za-z0-9_-]{20,100}$")
# Bing Webmaster Tools ownership (added 01/12/2026, account digitaladmin@).
# Public by design — it is a meta tag on the home page. Do not remove.
BING_SITE_VERIFICATION = "F8C71308DF9F6196CCC8435AAE8CECD6"


AI_BOTS = ("GPTBot", "ChatGPT-User", "OAI-SearchBot", "ClaudeBot", "Claude-User", "Claude-SearchBot", "anthropic-ai",
           "CCBot", "Google-Extended", "Applebot-Extended", "PerplexityBot", "Perplexity-User", "Bytespider", "Amazonbot",
           "Meta-ExternalAgent", "Meta-ExternalFetcher", "cohere-ai", "Diffbot", "ImagesiftBot", "omgili", "YouBot",
           "AhrefsBot", "SemrushBot", "MJ12bot", "DotBot", "DataForSeoBot", "Scrapy")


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
        and 'http-equiv="refresh"' not in p.read_text(encoding="utf-8", errors="ignore")[:600]
    )
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for rel in rels:
        lines.append(f"  <url><loc>{html.escape(page_url(rel))}</loc><lastmod>{today}</lastmod></url>")
    lines.append("</urlset>")
    (site / "sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")

    robots = ["User-agent: *"] + [f"Disallow: {path}" for path in DISALLOW] + ["Disallow: /parishes/*-issue-*"]
    # Frank, 02/01/2027: no AI agents or scrapers, and no robot at all on the contact pages.
    robots += ["Disallow: /directory/", "Disallow: /phone-book/", "Disallow: /contacts/"]
    for bot in AI_BOTS:
        robots += ["", f"User-agent: {bot}", "Disallow: /"]
    robots += ["", f"Sitemap: {BASE}/sitemap.xml", ""]
    (site / "robots.txt").write_text("\n".join(robots), encoding="utf-8")
    print(f"sitemap.xml: {len(rels)} pages; robots.txt written.")

    code = (verification or "").strip()
    if code and not _VERIFY.match(code):
        raise SystemExit("GOOGLE_SITE_VERIFICATION looks wrong: paste only the content=\"…\" value")
    tags = []
    if code:
        tags.append(("google-site-verification", code))
    tags.append(("msvalidate.01", BING_SITE_VERIFICATION))
    home = site / "index.html"
    if home.exists():
        text = home.read_text(encoding="utf-8")
        added = []
        for name, value in tags:
            if f'name="{name}"' in text:
                continue
            tag = f'<meta name="{name}" content="{value}">\n'
            text = re.sub(r"</head\s*>", lambda m, t=tag: t + m.group(0), text, count=1, flags=re.I)
            added.append(name)
        home.write_text(text, encoding="utf-8")
        if added:
            print("Search engine verification on the home page: " + ", ".join(added))
    return len(rels)


if __name__ == "__main__":
    build(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "")
