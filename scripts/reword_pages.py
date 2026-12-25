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

PHRASES += [
    ("Parish Press — Irish Catholic Bulletins", "Parish Press — parish newsletters from across Ireland"),
    ("· Irish Catholic Bulletins", "· parish newsletters from across Ireland"),
    ("Weekly parish bulletins, free to read.", "Weekly parish newsletters, free to read."),
    ("OCR Bulletin Archive", "Newsletter archive"),
    ("Newest generated bulletin viewer pages appear first", "Newest newsletters appear first"),
    ("Live dioceses", "Dioceses on Parish Press"),
    ("More dioceses — coming soon (", "More dioceses soon ("),
    ("Open bulletin</a>", "Open newsletters</a>"),
    ("Back to dashboard", "Back to home"),
    ("missing bulletins are linked at the bottom of each diocesan page.",
     "some parishes do not put their newsletter online. Each diocese page lists the parishes we don't have yet and why."),
    ("Searchable text is automatic and may be incomplete, so please check details against the original PDF.",
     "The text version is made automatically from the PDF and may have mistakes, so please check Mass times and names in the PDF."),
    ("Older newsletters only", "No newsletter online for some weeks"),
]

_LIVE_CARD = re.compile(
    r'<span class="live-card-ready">[^<]*</span><span class="live-card-count">(\d+)/(\d+) available</span>')
_INTRO_WIP = re.compile(r'\s*<p class="intro-wip">This page is unfinished\.[^<]*</p>')
_INTRO_COUNT = re.compile(r'(<p class="intro-count">)This week(?:&#x27;|\')s newsletters: (\d+) of (\d+) parish newsletters were found\.')
_LAST_KNOWN = re.compile(r"last newsletter we have is from (\d\d/\d\d/\d{4})")
_TOKENS = re.compile(r"(<script\b.*?</script>|<style\b.*?</style>|<[^>]+>)", re.S | re.I)
_WORD = re.compile(r"(?<![\w/@.\-_])([Bb])ulletin(s?)(?![\w@/_]|\.\w)")
_ATTR = re.compile(r'((?:title|alt|aria-label|placeholder)=")([^"]*)(")|(<meta [^>]*content=")([^"]*)(")')


def _newsletter(match: re.Match) -> str:
    return ("N" if match.group(1) == "B" else "n") + "ewsletter" + match.group(2)


_NEWSLETTER = re.compile(r'<div\b[^>]*class="(?:[^"]*\s)?ocr-body(?:\s[^"]*)?"', re.I)
_DIV = re.compile(r"<(/?)div\b", re.I)


def _fix_words(text: str) -> str:
    out = []
    inside = 0  # what stands in the newsletter is the parish's own wording, and stays: "the bulletin will be back on 3 January"
    for tok in _TOKENS.split(text):
        low = tok[:7].lower()
        if inside or _NEWSLETTER.match(tok):
            if div := _DIV.match(tok):
                inside += -1 if div.group(1) else 1
            out.append(tok)
        elif low.startswith(("<script", "<style")):
            out.append(tok)
        elif tok.startswith("<"):
            def attr(m: re.Match) -> str:
                a, v, z = (m.group(1), m.group(2), m.group(3)) if m.group(1) else (m.group(4), m.group(5), m.group(6))
                if v.startswith(("http", "/")):
                    return m.group(0)
                return a + _WORD.sub(_newsletter, v) + z
            out.append(_ATTR.sub(attr, tok))
        else:
            out.append(_WORD.sub(_newsletter, tok))
    return "".join(out)


def _home_and_diocese_wording(text: str) -> str:
    text = _LIVE_CARD.sub(
        lambda m: '<span class="live-card-ready">This week\'s newsletters</span>'
                  f'<span class="live-card-count">{m.group(1)} of {m.group(2)} parishes</span>', text)
    text = _INTRO_WIP.sub("", text)
    text = _INTRO_COUNT.sub(lambda m: f"{m.group(1)}{m.group(2)} of {m.group(3)} parishes have a newsletter here this week.", text)
    text = _LAST_KNOWN.sub(r"no newsletter online since \1", text)
    return text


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
    text = _home_and_diocese_wording(text)
    return _fix_words(text)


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
