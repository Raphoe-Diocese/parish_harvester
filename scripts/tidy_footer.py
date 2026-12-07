"""One footer on every built page (Frank, 07/12/2026).

* removes the GitHub link and the Donate link (Donate returns when
  harvester.site_chrome.DONATE_URL is set);
* gives the home page the same footer as the diocese pages and removes its
  "Cathedral photos: Wikimedia Commons..." line (credits live on /credits/);
* makes "Photo credits" a very small, quiet link at the end of the footer line.

Safe to run again. Run after photo_credits.py. Usage: python scripts/tidy_footer.py _site
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harvester.site_chrome import DONATE_URL, FOOTER_CSS, site_footer_html  # noqa: E402

STYLE_ID = "pp-footer-css"
STYLE = (
    f'<style id="{STYLE_ID}">\n{FOOTER_CSS}'
    "    footer .footer-inner a.pp-credits-link { font-size: 0.7rem; font-weight: 400; color: #9cc3bf; text-decoration: none; }\n"
    "  </style>\n"
)
BAD_LINK = re.compile(
    r'\s*<a\b[^>]*href="https?://(?:www\.)?(?:github\.com/Frankytyrone[^"]*|buymeacoffee\.com[^"]*)"[^>]*>[^<]*</a>'
)
CREDIT_LINK = re.compile(r'\s*<a class="pp-credits-link"[^>]*>Photo credits</a>')
PHOTO_LINE = re.compile(r'\s*<p class="photo-credit">[^<]*</p>')
EMPTY_DIV = re.compile(r'<div style="display:flex;gap:14px;flex-wrap:wrap;">\s*</div>')
HOME_FOOTER = re.compile(r'<footer class="footer">.*?</footer>', re.S)
INNER = re.compile(r'(<div class="footer-inner">.*?)(</div>\s*</footer>)', re.S)


def tidy(page: str, *, is_home: bool = False) -> str:
    if is_home and HOME_FOOTER.search(page):
        page = HOME_FOOTER.sub(lambda _m: site_footer_html(), page, count=1)
    page = PHOTO_LINE.sub("", page)
    if "<footer" not in page:
        return page
    if not DONATE_URL:
        page = BAD_LINK.sub("", page)
    else:
        page = re.sub(r'\s*<a\b[^>]*github\.com/Frankytyrone[^>]*>[^<]*</a>', "", page)
    page = EMPTY_DIV.sub("", page)
    if "footer-inner" in page and ("has-hero" in page or "pp-credits-link" in page or is_home):
        page = CREDIT_LINK.sub("", page)
        page = INNER.sub(
            lambda m: m.group(1) + '<a class="pp-credits-link" href="/credits/">Photo credits</a>' + m.group(2),
            page, count=1,
        )
    if "pp-credits-link" in page and STYLE_ID not in page and "</head>" in page:
        page = page.replace("</head>", STYLE + "</head>", 1)
    return page


def main(site_dir: str) -> int:
    site = Path(site_dir)
    changed = 0
    for f in site.rglob("*.html"):
        if "_files" in f.parts:
            continue
        page = f.read_text(encoding="utf-8", errors="ignore")
        if "<footer" not in page and "photo-credit" not in page:
            continue
        new = tidy(page, is_home=(f.parent == site and f.name == "index.html"))
        if new != page:
            f.write_text(new, encoding="utf-8")
            changed += 1
    print(f"Footer tidied on {changed} pages.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "_site"))
