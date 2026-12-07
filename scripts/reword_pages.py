"""Plain wording on pages that were generated before the wording change (07/12/2026, Frank).

Frank: "mega bulletin" / "collated bulletin" sound unprofessional, and the
Facebook/website section on diocese pages was misleading. The generators now
write the new wording, but diocese and parish pages are only rebuilt by the
Sunday harvest / text run, so the deploy step runs this over the built site to
bring the pages already published into line. Words only: no file names, URLs,
JSON keys or layout change. Safe to run again.

Usage: python scripts/reword_pages.py _site
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

# Exact phrases (reader-visible) -> plain replacement.
PHRASES: list[tuple[str, str]] = [
    ("Tap to go to plain text bulletin ↓", "Tap to read the text version ↓"),
    ("Bulletin — Original PDF Version", "Original PDF"),
    ("Bulletin — OCR Extracted Plain Text", "Text version"),
    ("This collated bulletin is a large file.", "This PDF is a large file."),
    ('placeholder="Search OCR text — a parish, a name, a Mass time" aria-label="Search OCR text"',
     'placeholder="Search the text — a parish, a name, a Mass time" aria-label="Search the text"'),
    ('aria-label="Clear OCR search"', 'aria-label="Clear search"'),
    ("Note: The plain text OCR version is auto-generated and may contain errors so it is always best to double-check with the original PDF.",
     "Note: The text version is made automatically from the PDF and may contain errors, so please check the original PDF."),
    ("Auto-generated from the bulletin PDF.", "Made automatically from the newsletter PDF."),
    ("⚠️ OCR failed this week — use the original PDF above for the full text.",
     "⚠️ The text version is not available this week — please use the original PDF above."),
    ("Parishes with Working Bulletin Links", "parishes: newsletter links"),
    (">Mega PDF</a>", ">Download all (PDF)</a>"),
    (">Open bulletin</a>", ">Open newsletters</a>"),
    ("We're still collecting bulletins for this diocese.", "We're still collecting newsletters for this diocese."),
    ("We&#x27;re still collecting bulletins for this diocese.", "We&#x27;re still collecting newsletters for this diocese."),
]

_DOWNLOAD_TOP = re.compile(r'(<a class="download-link-top[^"]*"[^>]*>)\s*Download PDF\s*(</a>)')
_H1_COLLATED = re.compile(r"<h1>([^<]*?)\s+Collated Bulletin</h1>")
_TITLE_COLLATED = re.compile(r"<title>\s*(.*?)\s+Collated Bulletin\s*(?:—\s*([\d/]+))?\s*(?:—\s*Parish Press)?\s*</title>", re.S)
_META_WEEK = re.compile(r'(<p class="meta">)This week(?:&#x27;|\')s bulletin — ')
_PARISH_PART = re.compile(r"Part of the ([^<]*?) collated bulletin\.")
_BACK_PARISH = re.compile(r"← Back to ([^<]*?) bulletin(</a>)")
_SPACE_PARISH_META = re.compile(r'<meta (?:name|property)="(?:description|og:description)"[^>]*>')


def _short(name: str) -> str:
    return name.removesuffix(" Diocese").strip()


def reword(text: str, is_diocese_page: bool, is_parish_page: bool) -> str:
    for old, new in PHRASES:
        text = text.replace(old, new)
    if is_diocese_page:
        text = _DOWNLOAD_TOP.sub(r"\1Download all (PDF)\2", text)
        text = text.replace(">Download PDF</a>", ">Download all (PDF)</a>")
        text = _H1_COLLATED.sub(lambda m: f"<h1>{_short(m.group(1))} parish newsletters</h1>", text)
        text = _META_WEEK.sub(r"\1This week’s newsletters — ", text)
        text = text.replace("This week’s newsletters — ", "This week's newsletters — ")

        def title(m: re.Match) -> str:
            name = _short(html.unescape(m.group(1)))
            when = f" – {m.group(2)}" if m.group(2) else ""
            return f"<title>{html.escape(name)} parish newsletters{when} | Parish Press</title>"

        text = _TITLE_COLLATED.sub(title, text)
    if is_parish_page:
        text = _DOWNLOAD_TOP.sub(r"\1Download (PDF)\2", text)
        text = text.replace(">Download PDF</a>", ">Download (PDF)</a>")
        text = _PARISH_PART.sub(lambda m: f"Also in the {m.group(1)} newsletters.", text)
        text = _BACK_PARISH.sub(lambda m: f"← Back to {_short(m.group(1))} newsletters{m.group(2)}", text)
    text = text.replace("collated bulletin", "diocese newsletters").replace("Collated Bulletin", "parish newsletters")
    return text


def main(site: Path) -> int:
    changed = 0
    for page in site.rglob("*.html"):
        rel = page.relative_to(site).parts
        if rel[0] not in {"dioceses", "parishes", "bulletins", "christmas", "events", "index.html", "sitemap.html"} and page.name != "index.html":
            continue
        try:
            text = page.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        is_diocese = rel[0] == "dioceses"
        is_parish = rel[0] == "parishes"
        new = reword(text, is_diocese, is_parish)
        if new != text:
            page.write_text(new, encoding="utf-8")
            changed += 1
    print(f"Plain wording applied on {changed} pages.")
    return changed


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "_site"))
