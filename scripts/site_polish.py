"""Deploy-time page fixes for the published site (site-fixes, 15/12/2026).

The generators now write these correctly, but most pages are only rebuilt by
the Sunday harvest / text run, so the deploy step runs this over the built
site to bring the pages already published into line. Safe to run again.

1. A PDF button ("Open PDF", "Download") with an empty href is removed: with
   no PDF there is nothing to open.

2. Internal "Back" links (class="back-link") open in the same tab: the
   target="_blank" rel="noopener noreferrer" is dropped. Off-site Back links
   keep it.

Usage: python3 scripts/site_polish.py _site
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

# <a ... href="" ...>Open PDF</a> / Download / Download (PDF)
_EMPTY_PDF_BUTTON = re.compile(
    r'[ \t]*<a\b(?=[^>]*\bhref="")(?=[^>]*\bclass="[^"]*\b(?:download-link(?:-top)?|pdf-open-newtab|pdf-force-download)\b)[^>]*>'
    r'\s*(?:Open PDF|Download(?: \(PDF\)| PDF)?)\s*</a>[ \t]*\n?',
    re.I,
)
_EMPTY_BACKUP_DIV = re.compile(r'[ \t]*<div class="pdf-inpage-backup">\s*</div>[ \t]*\n?')


def remove_empty_pdf_buttons(text: str) -> str:
    if 'href=""' not in text:
        return text
    text = _EMPTY_PDF_BUTTON.sub("", text)
    return _EMPTY_BACKUP_DIV.sub("", text)


_BACK_LINK = re.compile(r'<a\b[^>]*\bclass="back-link"[^>]*>')


def _same_tab(m: re.Match) -> str:
    tag = m.group(0)
    href = re.search(r'\bhref="([^"]*)"', tag)
    if not href or re.match(r"(?:[a-z][a-z0-9+.-]*:)?//", href.group(1), re.I) or href.group(1).lower().startswith(("http:", "https:", "mailto:")):
        return tag
    tag = re.sub(r'\s+target="_blank"', "", tag)
    return re.sub(r'\s+rel="noopener noreferrer"', "", tag)


def back_links_same_tab(text: str) -> str:
    if 'back-link' not in text or '_blank' not in text:
        return text
    return _BACK_LINK.sub(_same_tab, text)


FIXES = (remove_empty_pdf_buttons, back_links_same_tab)


def apply(text: str, rel: str) -> str:
    for fix in FIXES:
        text = fix(text)
    return text


def main(site: Path) -> int:
    changed = 0
    for page in site.rglob("*.html"):
        try:
            text = page.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        new = apply(text, page.relative_to(site).as_posix())
        if new != text:
            page.write_text(new, encoding="utf-8")
            changed += 1
    print(f"Site polish applied on {changed} pages.")
    return changed


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "_site"))
