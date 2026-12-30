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


def entities_once(text: str) -> str:
    """"Dolphin&amp;#8217;s Barn" (a name escaped twice) shows its code to the reader; it is an apostrophe."""
    return text.replace("&amp;#8217;", "\u2019")


_HALF_ADDRESS = re.compile(r'(?:&lt;)?<a href="(https?://[^"\]<>\s]+?)(?:\]\(https?://[^"]*|&amp;(?:amp;)?(?:gt|lt);?)"([^>]*)>.*?</a>(?:;(?=[.,\s<]))?', re.S)


def whole_addresses(text: str) -> str:
    """An address printed as "<http://eventbrite.ie>" or "[site](site)" kept its brackets in the link, which then led nowhere."""
    return _HALF_ADDRESS.sub(lambda m: f'<a href="{m[1]}"{m[2]}>{m[1]}</a>', text)


FIXES = (remove_empty_pdf_buttons, back_links_same_tab, diocese_names_and, raw_timestamps_as_dates, fix_redirect_stub, entities_once,
         whole_addresses)


def compact_directory(text: str) -> str:
    """Keep the original parish anchors, PDF buttons and source IDs intact."""
    top = re.search(r'<!--pp-dl:top-->.*?<!--/pp-dl:top-->', text, re.S)
    if not top:
        return text
    card = top[0]
    count = card.count('class="pp-dl-pdf"')
    if count:
        card = re.sub(r'<p class="pp-dl-sub">.*?</p>', '', card, flags=re.S)
        card = card.replace('<ul class="pp-dl-list">',
                            f'<details class="pp-fold"><summary>Choose your parish ({count})</summary>'
                            '<ul class="pp-dl-list">', 1).replace('</ul>', '</ul></details>', 1)
    card = re.sub(r'<p class="pp-dl-more">.*?</p>', '', card, flags=re.S)
    bottom = re.search(r'<!--pp-dl:bottom-->.*?<!--/pp-dl:bottom-->', text, re.S)
    extra = ''
    heading = 'Not available this week'
    if bottom:
        # On the Sunday until six it says "Not in yet" (scripts/not_in_yet.py); the boxes come from the list's own heading.
        yet = re.search(r'<h2 id="pp-none-h">((?:<span class="pp-dl-yet"[^>]*>[^<]*</span>)+)', bottom[0])
        if yet:
            heading = f'{yet[1]}<span class="pp-dl-later">{heading}</span>'
        # The parishes we never had keep their own line, or "Not in yet" would seem to be said of them too.
        marked = re.sub(r'<h2 style="margin-top:20px">([^<]*)</h2>', r'<div class="pp-dl-sub" style="margin-top:20px"><strong>\1</strong></div>', bottom[0])
        extra = re.sub(r'<(?:h2|p)\b[^>]*>.*?</(?:h2|p)>', '', marked, flags=re.S)
        extra = extra.replace(' aria-labelledby="pp-none-h"', ' aria-label="Not available this week"')
        extra = extra.replace('id="pp-no-newsletter"', 'id="pp-missing-list"')
        text = text.replace(bottom[0], '', 1)
    intro = re.search(r'<section class="diocese-intro".*?</section>', text, re.S)
    if intro:
        # Keep parish websites, Facebook-only links and the office contact.
        info = re.sub(r'<p class="intro-(?:welcome|count)">.*?</p>', '', intro[0], flags=re.S)
        info = info.replace('aria-label="This week\'s newsletters"', 'aria-label="Parish information"')
        text = text.replace(intro[0], '', 1)
        if 'class="intro-names"' in info:
            extra += info
        else:
            card += info
    links = []
    for target, label in (("panel-pdf", "Read all newsletters (PDF)"), ("panel-ocr", "Read the text version")):
        if f'id="{target}"' in text:
            links.append(f'<a href="#{target}">{label}</a>')
    actions = '<div class="pp-read-links">' + ''.join(links) + '</div>' if links else ''
    if extra:
        actions = ('<details class="pp-fold" id="pp-no-newsletter">'
                   f'<summary>{heading}</summary>' + extra + '</details>' + actions)
    card = card.replace('</section>', actions + '</section>', 1)
    text = text.replace(top[0], card, 1)
    text = re.sub(r'<div class="mobile-jump"[^>]*>.*?</div>', '', text, count=1, flags=re.S)
    return re.sub(r'(<section class="parish-section">)\s*<h2[^>]*>[^<]*</h2>(.*?</ul>\s*)(</section>)',
                  r'\1<details class="pp-fold"><summary>Full parish directory</summary>\2</details>\3',
                  text, count=1, flags=re.S)


_HERO_PHOTO_HEADER = re.compile(r'(<header class="header has-hero"[^>]*>)(.*?)(</header>)', re.S)
_HERO_PHOTO_TOP = re.compile(r'(\s*<div id="christmas-banner"(?=[\s>])[^>]*>.*?</div>)', re.S)
_HERO_PHOTO_BOTTOM = re.compile(r'(<div id="events-banner"(?=[\s>])[^>]*>.*?</div>\s*)$', re.S)


def _split_hero_photo(text: str) -> str:
    """Give the photo itself a layout box independent of optional seasonal bars."""
    def wrap(match):
        start, middle, end = match.groups()
        if 'class="pp-hero-photo"' in middle:
            return match[0]
        top = _HERO_PHOTO_TOP.match(middle)
        before = top[0] if top else ""
        middle = middle[len(before):]
        bottom = _HERO_PHOTO_BOTTOM.search(middle)
        after = bottom[0] if bottom else ""
        if bottom:
            middle = middle[:bottom.start()]
        # A nonstandard bar placement is safer left untouched than reordered.
        if re.search(r'id="(?:christmas|events)-banner"', middle):
            return match[0]
        return f'{start}{before}<div class="pp-hero-photo">{middle}</div>{after}{end}'
    return _HERO_PHOTO_HEADER.sub(wrap, text, count=1)


def reader_layout(text: str, rel: str) -> str:
    """Final deployment pass, after the header, sign-up and parish list exist."""
    if '</head>' not in text:
        return text
    page_hero = rel.startswith(("parishes/", "dioceses/")) and 'class="header has-hero"' in text
    if page_hero:
        text = _split_hero_photo(text)
    # Retain previously polished structure while invalidating cached CSS.
    if '/assets/reader.css?' in text:
        return re.sub(r'(<link rel="stylesheet" href="/assets/reader\.css\?v=)[\w-]+(">)',
                      r'\g<1>20261218b\2', text)
    home = rel == "index.html" and 'class="intro pp-welcome' in text
    viewer = 'id="panel-pdf"' in text
    inline = 'id="pp-signup"' in text and rel.startswith(("parishes/", "dioceses/"))
    directory = rel.startswith("dioceses/") and '<!--pp-dl:top-->' in text
    if directory:
        text = compact_directory(text)
    if not (home or viewer or directory or inline or page_hero or rel.startswith("events/")):
        return text
    assets = '<link rel="stylesheet" href="/assets/reader.css?v=20261218b">'
    if home:
        text = re.sub(r'(<div class="intro pp-welcome[^"]*">\s*<h1>).*?</h1>',
                      r'\1Parish newsletters across Ireland</h1>', text, count=1)
        text = re.sub(r'<p class="pp-welcome-lead">[^<]*</p>',
                      '<p class="pp-welcome-lead">Parish newsletters we have found, with their Mass times and notices, from the dioceses of Ireland.</p>', text)
        text = re.sub(r'<p class="pp-welcome-or">.*?</p>\s*(<ul class="pp-dio-list">.*?</ul>)',
                      r'<details><summary>Browse by diocese</summary>\1</details>', text, count=1, flags=re.S)
        text = re.sub(r'(<p class="pp-welcome-small">.*?</p>\s*<p class="pp-welcome-note">.*?</p>)',
                      r'<details><summary>About Parish Press and submitting newsletters</summary>\1</details>',
                      text, count=1, flags=re.S)
    if inline:
        match = re.search(r'<section id="pp-signup".*?</section>', text, re.S)
        if match:
            box = match[0].replace('id="pp-signup"', 'id="pp-signup" data-inline-only', 1)
            box = re.sub(r'</h2>\s*<p>.*?(?=<form )', '</h2>\n', box, count=1, flags=re.S)
            box = box.replace('We use your email address only to send this weekly email.',
                              'Free weekly email only. Confirm by email and unsubscribe anytime.')
            box = box.replace("we've sent a confirm link to", "please confirm using the link sent to")
            text = text[:match.start()] + text[match.end():]
            # Do not move config scripts into the text or PDF search areas.
            pos = text.find('<div class="note-box">', text.find('id="panel-ocr"')) if viewer else -1
            end = text.find('</div>', pos + 1) if pos >= 0 else -1
            outer = text.find('</div>', end + 6) if end >= 0 else -1
            insert = outer + 6 if outer >= 0 else match.start()
            text = text[:insert] + box + text[insert:]
    if re.fullmatch(r"events/[^/]+/index.html", rel):
        assets += '<script src="/assets/reader.js?v=20261217" defer></script>'
    if viewer or directory:
        text = re.sub(r"pdf-inpage-viewer\.js\?v=[\w-]+", "pdf-inpage-viewer.js?v=20261216", text)
        assets += '<script src="/assets/reader.js?v=20261217" defer></script>'
        text = text.replace('Every parish newsletter in the diocese, gathered each Sunday in one place.',
                            'Available parish newsletters for this week.')
        text = re.sub(r'<p class="meta">Newsletter for [^<]+?\. Also in the [^<]+ newsletters\.</p>', '', text, count=1)
        # Keep citation IDs intact. Suppress only the repeated visual heading.
        text = re.sub(r'(<p(?: id="pp-source-\d+")?>THOUGHT FOR THE WEEK</p>)(?:\s*<p(?: id="pp-source-\d+")?>THOUGHT FOR THE WEEK</p>)+',
                      lambda m: m[1] + m[0][len(m[1]):].replace("<p", '<p class="pp-duplicate"'), text)
        text = text.replace('<h3 class="b-head">Anniversary</h3>', '<p class="pp-intention">Anniversary</p>')
        text = text.replace("&#38;#8217;", "’").replace("&amp;#8217;", "’")
        text = re.sub(r'<div class="note-box">Note: The text version is made automatically[^<]*</div>',
                      '<div class="note-box"><a href="#panel-pdf">Back to original PDF</a></div>', text, count=1)
        text = text.replace('<div id="ocr-panel">', '<div class="note-box">Automatic text may contain errors. Check the original PDF.</div>\n<div id="ocr-panel">', 1)
    return text.replace("</head>", assets + "\n</head>", 1)


# This final pass runs after the Christmas, events and directory generators.
_SHARE_SRC = re.compile(r"""(<script\b[^>]*\bsrc\s*=\s*["'])/assets/share\.js(?:\?[^"']*)?(["'])""", re.I)
_SHARE_SKIP = re.compile(r"""<meta\b[^>]*\bhttp-equiv\s*=\s*["']?refresh\b""", re.I)
_SHARE_URL = "/assets/share.js?v=20261217-share-count"


def add_public_share(text: str, rel: str) -> str:
    """Supply one Share script on readable HTML pages, not redirects or 404s."""
    if Path(rel).name == "404.html" or _SHARE_SKIP.search(text):
        return text
    if _SHARE_SRC.search(text):
        return _SHARE_SRC.sub(lambda m: m[1] + _SHARE_URL + m[2], text, count=1)
    return re.sub(r"</body\s*>", lambda m: f'<script src="{_SHARE_URL}" defer></script>\n' + m[0],
                  text, count=1, flags=re.I)


def apply(text: str, rel: str) -> str:
    for fix in FIXES:
        text = fix(text)
    return add_public_share(reader_layout(one_h1(text, rel), rel), rel)


TO_TOP = '<script src="/assets/to-top.js" defer></script>\n'


def add_to_top(text: str, name: str) -> str:
    """The back-to-top arrow on every page (Frank, 30/12/2026). Google's ownership file must stay exactly as it is."""
    at = text.lower().rfind("</body>")
    if at < 0 or name.startswith("googlec") or "/assets/to-top.js" in text or 'http-equiv="refresh"' in text[:600]:
        return text
    return text[:at] + TO_TOP + text[at:]


def main(site: Path) -> int:
    changed = 0
    for page in site.rglob("*.html"):
        try:
            text = page.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        new = add_to_top(apply(text, page.relative_to(site).as_posix()), page.name)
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
