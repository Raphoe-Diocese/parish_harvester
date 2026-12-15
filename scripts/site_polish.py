"""Deploy-time page fixes for the published site (site-fixes, 15/12/2026).

The generators now write these correctly, but most pages are only rebuilt by
the Sunday harvest / text run, so the deploy step runs this over the built
site to bring the pages already published into line. Safe to run again.

1. A PDF button ("Open PDF", "Download") with an empty href is removed: with
   no PDF there is nothing to open.

2. Internal "Back" links (class="back-link") open in the same tab: the
   target="_blank" rel="noopener noreferrer" is dropped. Off-site Back links
   keep it.

3. Diocese names read "and", not "&" (Down and Connor, Cork and Ross, Kildare
   and Leighlin, Galway, Kilmacduagh and Kilfenora, plus Waterford and
   Lismore, Cashel and Emly, Ardagh and Clonmacnoise) in visible text:
   page text, titles and descriptions, and the parish find box list. Newsletter
   text (the text-version panel), organisation names in the contacts
   directory (ul.c-list: they keep their own spelling), scripts, styles, URLs and data-* attributes
   are never touched. The "&" spelling is also a data key (parish_status.json,
   tests), so it is changed here, at deploy, not in the data.

4. One <h1> per page. Home: the slideshow titles become <h2> (same class, so
   the look is unchanged; the page keeps its own welcome <h1>). Viewer
   -pdf / -ocr pages had no <h1>: their title line (<span class="title-line">)
   becomes the <h1>, with margin 0 so nothing moves.

5. A raw timestamp such as "2026-11-29 23:01:22 UTC" is shown as DD/MM/YYYY,
   but only in a text line that is part of a captured website error page
   (the line mentions Cloudflare). Any other newsletter text is left alone. (It comes from a Cloudflare "Error 525" page that was captured
   and read as if it were a newsletter, e.g. Clontarf St Anthony's page 48.)

6. Redirect stubs (<meta http-equiv="refresh">): 0-second refresh (not on
   pages whose script waits for the visitor counter), a viewport
   meta, a favicon, and a visible link to the target in the body.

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


_DIOCESE_AMP = re.compile(
    r"\b(Down|Cork|Kildare|Waterford|Cashel|Ardagh) (?:&amp;|&) (Connor|Ross|Leighlin|Lismore|Emly|Clonmacnoise)\b"
    r"|\b(Galway,?) (Kilmacduagh) (?:&amp;|&) (Kilfenora)\b"
)
_TOKEN = re.compile(r"(<!--.*?-->|<[^>]+>)", re.S)
_VISIBLE_ATTR = re.compile(r'((?<![-\w])(?:aria-label|title|alt|placeholder)=")([^"]*)(")', re.I)
_META = re.compile(r'(<meta\b[^>]*\b(?:name|property)="(?:description|og:title|og:description|twitter:title|twitter:description)"[^>]*\bcontent=")([^"]*)(")', re.I)
_SKIP_TAGS = ("script", "style")


def _diocese_and(text: str) -> str:
    def sub(m: re.Match) -> str:
        if m.group(1):
            return f"{m.group(1)} and {m.group(2)}"
        return f"{m.group(3)} {m.group(4)} and {m.group(5)}"
    return _DIOCESE_AMP.sub(sub, text)


def diocese_names_and(text: str) -> str:
    if "&" not in text:
        return text
    out: list[str] = []
    skip_until: str | None = None  # closing tag that ends a protected region
    depth = 0  # nesting of the protected element's own tag name
    protect_tag = ""
    for tok in _TOKEN.split(text):
        if tok.startswith("<") and not tok.startswith("<!--"):
            name = re.match(r"</?\s*([a-zA-Z0-9]+)", tok)
            tag = name.group(1).lower() if name else ""
            closing = tok.startswith("</")
            if protect_tag:
                if tag == protect_tag:
                    depth += -1 if closing else (0 if tok.endswith("/>") else 1)
                    if depth <= 0:
                        protect_tag = ""
                out.append(tok)
                continue
            if not closing and (tag in _SKIP_TAGS or re.search(r'\bid="(?:ocr-panel|ocr-text)"|\bclass="c-list"', tok)):
                protect_tag, depth = tag, 1
                out.append(tok)
                continue
            tok = _META.sub(lambda m: m.group(1) + _diocese_and(m.group(2)) + m.group(3), tok)
            tok = _VISIBLE_ATTR.sub(lambda m: m.group(1) + _diocese_and(m.group(2)) + m.group(3), tok)
            out.append(tok)
        else:
            out.append(tok if protect_tag else _diocese_and(tok))
    return "".join(out)


_HERO_H1 = re.compile(r'<h1 class="hero-slide-title">(.*?)</h1>', re.S)
_TITLE_LINE = re.compile(r'<span class="title-line">(.*?)</span>', re.S)
_H1_FIX_CSS = '<style id="pp-h1-fix">h1.title-line{margin:0}</style>\n'


def one_h1(text: str, rel: str = "") -> str:
    if rel in ("", "index.html"):
        text = _HERO_H1.sub(r'<h2 class="hero-slide-title">\1</h2>', text)
    if (rel == "" or rel.endswith(("-pdf.html", "-ocr.html"))) and "<h1" not in text:
        new = _TITLE_LINE.sub(lambda m: f'<h1 class="title-line">{m.group(1)}</h1>', text, count=1)
        if new != text:
            text = new.replace("</head>", _H1_FIX_CSS + "</head>", 1) if "</head>" in new else new
    return text


_RAW_STAMP = re.compile(r"\b(\d{4})-(\d{2})-(\d{2}) \d{2}:\d{2}:\d{2}(?: UTC)?(?![\d:])")


def raw_timestamps_as_dates(text: str) -> str:
    if not _RAW_STAMP.search(text):
        return text
    out: list[str] = []
    protect = ""
    for tok in _TOKEN.split(text):
        if tok.startswith("<") and not tok.startswith("<!--"):
            name = re.match(r"</?\s*([a-zA-Z0-9]+)", tok)
            tag = name.group(1).lower() if name else ""
            if protect:
                if tag == protect and tok.startswith("</"):
                    protect = ""
            elif tag in _SKIP_TAGS and not tok.startswith("</"):
                protect = tag
            out.append(tok)
        elif protect or tok.startswith("<!--"):
            out.append(tok)
        else:
            if "cloudflare" in tok.lower():
                tok = _RAW_STAMP.sub(lambda m: f"{m.group(3)}/{m.group(2)}/{m.group(1)}", tok)
            out.append(tok)
    return "".join(out)


_REFRESH = re.compile(
    r'(<meta\b[^>]*\bhttp-equiv\s*=\s*["\']refresh["\'][^>]*\bcontent\s*=\s*")\s*\d+(\s*;\s*url\s*=\s*)([^"]*)(")',
    re.I,
)
_VIEWPORT = '<meta name="viewport" content="width=device-width,initial-scale=1">'
_FAVICON = '<link rel="icon" href="/favicon.ico" sizes="any"><link rel="icon" type="image/png" href="/favicon.png">'


def fix_redirect_stub(text: str) -> str:
    m = _REFRESH.search(text)
    if not m:
        return text
    headless = "</head>" not in text  # tiny stubs written without <head>
    if headless and "<meta" not in text:
        return text
    target = m.group(3).strip()
    if "location.replace(" not in text:  # pages with a counting script keep their delay
        text = _REFRESH.sub(lambda x: f"{x.group(1)}0{x.group(2)}{x.group(3)}{x.group(4)}", text, count=1)
    add = ""
    if not re.search(r'<meta\b[^>]*name=["\']viewport["\']', text, re.I):
        add += _VIEWPORT + "\n"
    if not re.search(r'<link\b[^>]*rel=["\'](?:shortcut )?icon["\']', text, re.I):
        add += _FAVICON + "\n"
    if add:
        if headless:
            text = re.sub(r"(<meta\b[^>]*charset[^>]*>)", lambda x: x.group(1) + add.replace("\n", ""), text, count=1, flags=re.I)
        else:
            text = text.replace("</head>", add + "</head>", 1)
    body = text.split("<body", 1)[1] if "<body" in text else ""
    has_link = re.search(r'<a\b[^>]*\bhref=["\']' + re.escape(target) + r'["\']', body)
    if not has_link and target and "</body>" in text:
        link = f'<p><a href="{target}">Continue to the new page</a></p>\n'
        text = text.replace("</body>", link + "</body>", 1)
    return text


FIXES = (remove_empty_pdf_buttons, back_links_same_tab, diocese_names_and, raw_timestamps_as_dates, fix_redirect_stub)


def apply(text: str, rel: str) -> str:
    for fix in FIXES:
        text = fix(text)
    return one_h1(text, rel)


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
    find = site / "assets" / "parish-find.json"
    if find.is_file():
        old = find.read_text(encoding="utf-8")
        new = _diocese_and(old)
        if new != old:
            find.write_text(new, encoding="utf-8")
            changed += 1
    print(f"Site polish applied on {changed} pages.")
    return changed


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "_site"))
