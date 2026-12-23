"""One honest notice for every reader-facing page that shows Mass times, confessions or events.

Frank, 19/12/2026: readers must be told plainly that these are picked out of the parish
bulletins automatically, that we do not catch everything yet, and that they should check the
parish's own bulletin. The wording lives here and nowhere else.
"""
from __future__ import annotations

import html
import re

NOTICE = (
    "Mass times, confessions and events on this site are picked out of the parish bulletins "
    "automatically, and we do not catch everything yet. Please check the parish's own bulletin "
    "before you travel or rely on a time."
)

# What a parish shows when we have no time for it. Never "no Mass".
NONE_SHOWN = "none shown here; not confirmed, check the parish's own bulletin"

MARK = "data-pp-notice"
_STYLE = ("background:#fff3cd;color:#3d2f00;border:2px solid #b38600;border-radius:8px;"
          "padding:10px 14px;margin:14px auto;max-width:960px;font-size:1rem;line-height:1.45;")


def notice_html(*, extra_class: str = "", styled: bool = True) -> str:
    """The notice as a real, always-visible element (inline style so it reads the same on every page)."""
    cls = ("pp-notice " + extra_class).strip()
    style = f' style="{_STYLE}"' if styled else ""
    return f'<p class="{cls}" role="note" {MARK}="1"{style}><strong>{html.escape(NOTICE)}</strong></p>'


_H1 = re.compile(r"<h1\b[^>]*>.*?</h1>", re.I | re.S)


def add_notice(page_html: str) -> str:
    """Insert the notice once, near the top of a reader page. Idempotent."""
    if MARK in page_html:
        return page_html
    block = "\n" + notice_html() + "\n"
    ocr_body = page_html.find('<div class="ocr-body"')
    if ocr_body >= 0:  # the text version of a bulletin: above the text
        return page_html[:ocr_body] + block + page_html[ocr_body:]
    if 'class="holding"' in page_html and "</main>" in page_html:  # no newsletter here: where to look comes first
        return page_html.replace("</main>", "</main>" + block, 1)
    home = re.search(r'<div class="intro[^"]*pp-welcome', page_html)
    main = re.search(r"<main\b[^>]*>", page_html, re.I)
    if home and main:  # the home page: top of the main column (its first h1 sits inside the photo slider)
        return page_html[:main.end()] + block + page_html[main.end():]
    m = _H1.search(page_html)
    if m:
        end = m.end()
        header_end = re.search(r"</header\s*>", page_html[end:end + 4000], re.I)
        if header_end and not re.search(r"<(?:main|section)\b", page_html[end:end + header_end.start()], re.I):
            end += header_end.end()  # h1 sits in a photo header: go below the photo, not on it
        return page_html[:end] + block + page_html[end:]
    body = re.search(r"<body\b[^>]*>", page_html, re.I)
    if body:
        return page_html[:body.end()] + block + page_html[body.end():]
    return block + page_html  # a bare fragment: still never leave a reader page without it
