"""Put the hero photo on already-generated diocese and parish pages (07/12/2026).

New pages get their photo from ``render_bulletin_viewer_shell`` when the
harvest rebuilds them. This deploy step adds the same photo, text and credit
to pages built before that change, so they show it without waiting for a
rebuild. Safe to run again: pages that already have a photo are left alone.

Usage: python scripts/inject_page_heroes.py _site
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harvester.hero_images import HeroImage, diocese_hero, parish_hero  # noqa: E402

CSS = """<style id="pp-hero-css">
html,body{overflow-x:hidden}
.page:has(> .header.has-hero){padding-top:0}
.header.has-hero>a.back-link{position:absolute;top:14px;left:18px;z-index:1;margin:0;color:#fff;text-shadow:0 1px 3px rgba(0,0,0,.6)}
.header.has-hero{margin-left:calc(50% - 50vw);margin-right:calc(50% - 50vw);position:relative;overflow:hidden;border:0;background-color:#166678;background-size:cover;background-repeat:no-repeat;padding:clamp(70px,14vw,150px) 20px 22px;color:#fff}
.header.has-hero::before{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(8,38,36,.30) 0%,rgba(8,38,36,.62) 45%,rgba(8,38,36,.86) 100%)}
.header.has-hero>*{position:relative}
.header.has-hero .diocese-label{color:#cfe8e6}
.header.has-hero h1{color:#fff;text-shadow:0 1px 3px rgba(0,0,0,.45)}
.header.has-hero .meta{color:#dcecea}
.header.has-hero .stale-note{color:#ffd89a}
.header.has-hero .download-link-top{background:#fff;color:#166678;padding:8px 18px;border-radius:4px}
.header.has-hero .shortened-note{color:#fff;margin:8px 0 0}
.header.has-hero .hero-full-link{display:inline-block;margin:8px 6px 0;padding:10px 20px;border-radius:6px;border:2px solid #fff;color:#fff;font-weight:700;text-decoration:none}
.hero-text{color:#eef8f7;font-size:1.05rem;margin:0 auto 10px;max-width:40rem}
.hero-credit{color:#6b7686;font-size:.72rem;text-align:center;max-width:960px;margin:8px auto 22px;padding:0 18px}
</style>"""

_HEADER_RE = re.compile(r'<header class="header">(.*?)</header>', re.DOTALL)
_H1_RE = re.compile(r"<h1>(.*?)</h1>", re.DOTALL)


_CREDIT_IN_HEADER_RE = re.compile(r'\s*<p class="hero-credit">.*?</p>', re.DOTALL)


def tidy_existing_hero(page: str) -> str:
    """Pages built with the first hero layout: photo credit off the photo, full-width CSS."""
    start = page.find('<header class="header has-hero"')
    if start < 0:
        return page
    end = page.find("</header>", start)
    header = page[start:end]
    credit = _CREDIT_IN_HEADER_RE.search(header)
    if credit:
        foot = credit.group(0).strip() + "\n"
        page = page[:start] + header.replace(credit.group(0), "", 1) + page[end:]
        page = page[::-1].replace("</body>"[::-1], (foot + "</body>")[::-1], 1)[::-1]
    if 'id="pp-hero-css"' not in page:
        page = page.replace("</head>", CSS + "\n</head>", 1)
    elif "hero-full-link" not in page.split('id="pp-hero-css"', 1)[1].split("</style>", 1)[0]:
        page = re.sub(r'<style id="pp-hero-css">.*?</style>', lambda m: CSS, page, count=1, flags=re.DOTALL)
    return page


TEXT_BUTTON = (
    '<a class="hero-text-link" href="#panel-ocr" style="display:inline-block;margin:12px 6px 0;padding:10px 20px;'
    'border-radius:6px;border:2px solid #fff;color:#fff;font-weight:700;text-decoration:none">'
    'Read the text version</a>'
)


_BACK_LINK_RE = re.compile(r'\s*(<a class="back-link"[^>]*>.*?</a>)\s*(?=<header class="header has-hero")', re.DOTALL)


def move_back_link(page: str) -> str:
    """'← Back' goes onto the photo (white, top left); no white strip above it (Frank 07/12/2026)."""
    m = _BACK_LINK_RE.search(page)
    if not m:
        return page
    link = m.group(1)
    page = page[: m.start()] + "\n    " + page[m.end():]
    start = page.find('<header class="header has-hero"')
    gt = page.find(">", start) + 1
    return page[:gt] + "\n      " + link + page[gt:]


_MOBILE_JUMP_RE = re.compile(r'\s*<div class="mobile-jump"[^>]*>.*?</div>', re.DOTALL)


def drop_duplicate_text_box(page: str) -> str:
    """The boxed 'Tap to read the text version' repeats the hero button; remove it (Frank 08/12/2026)."""
    if 'class="hero-text-link"' not in page:
        return page
    return _MOBILE_JUMP_RE.sub("", page, count=1)


def add_text_button(page: str) -> str:
    """'Read the text version' on the photo, jumping to the plain-text bulletin (Frank 07/12/2026)."""
    if 'class="hero-text-link"' in page:
        return drop_duplicate_text_box(page)
    if 'id="panel-ocr"' not in page:
        return page
    start = page.find('<header class="header has-hero"')
    if start < 0:
        return page
    end = page.find("</header>", start)
    own = page.find('<p class="pp-own"', start, end)  # the link to the parish's own copy stays under the buttons
    if own >= 0:
        return drop_duplicate_text_box(page[:own] + TEXT_BUTTON + "\n      " + page[own:])
    return drop_duplicate_text_box(page[:end] + "  " + TEXT_BUTTON + "\n    " + page[end:])


_OLD_NOTE_RE = re.compile(
    r'<p class="shortened-note">Shortened from (\d+) pages: (.*?) left out \u2014 full newsletter: '
    r'<a href="([^"]*)"[^>]*>original PDF</a></p>',
    re.DOTALL,
)


def upgrade_shortened_note(page: str) -> str:
    """Pages built before 08/12/2026 carry the note with a teal link; make it a hero button."""
    def _new(m):
        n, left, href = m.group(1), m.group(2), m.group(3)
        return (f'<p class="shortened-note">Shortened from {n} pages: {left} left out.</p>\n      '
                f'<a class="hero-full-link" href="{href}" target="_blank" rel="noopener">Full newsletter ({n} pages)</a>')
    return _OLD_NOTE_RE.sub(_new, page, count=1)


def add_hero(page: str, hero: HeroImage | None, text: str) -> str:
    page = upgrade_shortened_note(page)
    if 'class="header has-hero"' in page:
        return move_back_link(add_text_button(tidy_existing_hero(page)))
    if hero is None or not hero.credit:
        return page
    match = _HEADER_RE.search(page)
    if not match:
        return page
    url = hero.image.replace("'", "%27").replace('"', "%22").replace("(", "%28").replace(")", "%29")
    pos = re.sub(r"[^a-z0-9% .-]", "", hero.position.lower()) or "center"
    inner = match.group(1)
    inner = _H1_RE.sub(lambda m: m.group(0) + f'\n      <p class="hero-text">{html.escape(text)}</p>', inner, count=1)
    credit = " — ".join(b for b in (hero.place, hero.credit) if b)
    inner = inner.rstrip() + "\n    "
    header = (
        f'<header class="header has-hero" style="background-image:url(\'{html.escape(url, quote=True)}\');'
        f'background-position:{pos};">{inner}</header>'
    )
    page = move_back_link(add_text_button(page[: match.start()] + header + page[match.end():]))
    # The photo licence asks for a credit; it goes at the foot of the page, not on the photo.
    foot = f'<p class="hero-credit">{html.escape(credit)}</p>\n'
    page = page[::-1].replace("</body>"[::-1], (foot + "</body>")[::-1], 1)[::-1]
    return page.replace("</head>", CSS + "\n</head>", 1)


def run(site: Path) -> tuple[int, int]:
    dioceses = parishes = 0
    for index in sorted((site / "dioceses").glob("*/index.html")):
        page = index.read_text(encoding="utf-8")
        new = add_hero(page, diocese_hero(index.parent.name),
                       "The parish newsletters we have found for this week, in one place.")
        if new != page:
            index.write_text(new, encoding="utf-8")
            dioceses += 1
    for path in sorted((site / "parishes").glob("*/*.html")):
        if path.stem.endswith(("-ocr", "-pdf")) or path.name == "index.html":
            continue
        page = path.read_text(encoding="utf-8")
        h1 = _H1_RE.search(page)
        name = html.unescape(h1.group(1)).replace(" Parish Bulletin", "").strip() if h1 else path.stem
        new = add_hero(page, parish_hero(path.stem, path.parent.name),
                       f"Where to find {name}'s newsletter, Mass times and notices.")
        if new != page:
            path.write_text(new, encoding="utf-8")
            parishes += 1
    return dioceses, parishes


if __name__ == "__main__":
    d, p = run(Path(sys.argv[1] if len(sys.argv) > 1 else "_site"))
    print(f"Hero photos added: {d} diocese pages, {p} parish pages")
