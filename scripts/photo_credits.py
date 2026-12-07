"""Photo credits on one page instead of under every photo (Frank, 07/12/2026).

The cathedral and church photos are Creative Commons: the licence needs the
photographer, the source and the licence named "in any reasonable manner".
Frank did not want a credit line under every page, so this deploy step:

* builds /credits/ — every photo, its photographer, licence and Commons page;
* takes the small credit line off diocese and parish pages;
* puts a small "Photo credits" link in the green footer (or at the foot of
  pages without one).

Safe to run again. Usage: python scripts/photo_credits.py _site
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harvester.hero_slides import HERO_SLIDES  # noqa: E402

CREDIT_RE = re.compile(r'\s*<p class="hero-credit">.*?</p>', re.DOTALL)
LINK = '<a class="pp-credits-link" href="/credits/">Photo credits</a>'
FOOT_LINK = (
    '<p class="pp-credits-foot" style="text-align:center;font-size:.7rem;margin:6px 0 14px">'
    '<a href="/credits/" style="color:#6b7686">Photo credits</a></p>'
)


def commons_page(image_url: str) -> str:
    """https://upload.wikimedia.org/.../thumb/e/e8/Name.jpg/1280px-Name.jpg -> Commons file page."""
    m = re.search(r"/commons/(?:thumb/)?[0-9a-f]/[0-9a-f]{2}/([^/]+)", image_url or "")
    return f"https://commons.wikimedia.org/wiki/File:{m.group(1)}" if m else ""


def _photos() -> list[tuple[str, str, str, str]]:
    """(place, who, credit text, source page) for every photo the site uses."""
    out = []
    for s in HERO_SLIDES:
        if s.image and s.credit:
            out.append((s.title, s.eyebrow, s.credit.removeprefix("Photo: "), commons_page(s.image)))
    try:
        extra = json.loads((ROOT / "parishes" / "parish_hero_images.json").read_text(encoding="utf-8")).get("parishes", {})
    except (OSError, ValueError):
        extra = {}
    for key, row in sorted(extra.items()):
        if isinstance(row, dict) and row.get("credit"):
            out.append((row.get("place") or key, "Parish", row["credit"].removeprefix("Photo: "),
                        row.get("source") or commons_page(row.get("image", ""))))
    return out


def credits_page() -> str:
    rows = []
    for place, group, credit, source in _photos():
        src = (f' · <a href="{html.escape(source, quote=True)}" target="_blank" rel="noopener noreferrer">source</a>'
               if source else "")
        rows.append(f"<li><strong>{html.escape(place)}</strong> <span>({html.escape(group)})</span><br>"
                    f"{html.escape(credit)}{src}</li>")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Photo credits | Parish Press</title>
<meta name="robots" content="noindex, follow">
<style>
body{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif;color:#1a1a2e;background:#f7faf9;margin:0;line-height:1.6}}
main{{max-width:760px;margin:0 auto;padding:28px 18px 40px}}
h1{{font-family:Georgia,"Times New Roman",serif;font-weight:normal;color:#14524f}}
ul{{list-style:none;padding:0}} li{{background:#fff;border:1px solid #d6e3e1;border-radius:6px;padding:10px 14px;margin:0 0 8px;font-size:.92rem}}
li span{{color:#6b7686}} a{{color:#1a6b6b}}
</style>
</head>
<body>
<main>
<p><a href="/">← Back to home</a></p>
<h1>Photo credits</h1>
<p>The cathedral and church photographs on Parish Press are used under their Creative Commons licences,
with thanks to the photographers.</p>
<ul>
{chr(10).join(rows)}
</ul>
</main>
</body>
</html>
"""


def tidy_page(page: str) -> str:
    if "has-hero" not in page and "hero-credit" not in page:
        return page
    page = CREDIT_RE.sub("", page)
    if "/credits/" in page:
        return page
    m = re.search(r'(<div class="footer-inner">.*?<div[^>]*>)', page, re.DOTALL)
    if m:
        return page[: m.end()] + "\n        " + LINK + page[m.end():]
    return page.replace("</body>", FOOT_LINK + "\n</body>", 1) if "</body>" in page else page


def main(site_dir: str) -> int:
    site = Path(site_dir)
    (site / "credits").mkdir(parents=True, exist_ok=True)
    (site / "credits" / "index.html").write_text(credits_page(), encoding="utf-8")
    changed = 0
    for folder in ("dioceses", "parishes"):
        for f in (site / folder).rglob("*.html") if (site / folder).exists() else []:
            page = f.read_text(encoding="utf-8", errors="ignore")
            new = tidy_page(page)
            if new != page:
                f.write_text(new, encoding="utf-8")
                changed += 1
    print(f"Photo credits page written; credit lines moved off {changed} pages.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "_site"))
