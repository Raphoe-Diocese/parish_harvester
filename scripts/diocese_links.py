"""Deploy-time links between a diocese page and its parish pages (Frank 15/12/2026).

Facebook posts link straight to parishes; the diocese page now does too, so a
reader who only wants their own parish does not need the big combined newsletter.

Diocese page (docs/dioceses/<slug>/index.html):
  * TOP: "This week's newsletters": every parish with this week's newsletter,
    a link to its own page and one to its own PDF. Sits above the sign-up box.
  * A-Z (ul#parish-grid): a parish without this week's newsletter is greyed and
    tagged "not in yet" on the Sunday until six and "not found this week" after that
    (scripts/not_in_yet.py); one with only an older issue is tagged
    "older issue, DD/MM/YYYY". The link and its class="parish-link" stay as they
    were (other scripts and the scoreboard read them).
  * BOTTOM: "Not in yet", after six "Newsletters we couldn't find", so readers
    do not open a parish page only to find nothing. Beside each name a button goes
    straight to where the parish itself puts its news (Frank, 22/12/2026). The parishes
    whose newsletter was never here stand apart, below them.

Parish page (docs/parishes/<dir>/<key>.html, holding pages too):
  * "Other newsletters in <Diocese> this week": a compact list of parishes in the
    same diocese that have this week's newsletter, alphabetical neighbours first
    (there is no geography data), the diocese page and "all N" links.

The classification is the one the site already shows on the parish pages:
  holding  page carries name="pp-holding-page"   -> no newsletter this week
  older    page carries class="stale-note" (or a web-page issue dated before this
           week, no PDF)                          -> older issue
  this week  everything else with its own PDF
The intro lists (intro-never, intro-stale, intro-count) are not touched.

Safe to run again (every block carries a marker and is rebuilt).

Usage: python3 scripts/diocese_links.py _site [parish_status.json]
"""
from __future__ import annotations

import html
import json
import posixpath
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harvester import parish_links  # noqa: E402
from harvester.diocese_intro import public_diocese_slug  # noqa: E402
from scripts import not_in_yet  # noqa: E402

NEAR = 10  # neighbours shown on a parish page when the diocese has many newsletters
SHOW_ALL_UP_TO = 12

CSS_ID = "pp-dl-css"
CSS = (
    f'<style id="{CSS_ID}">'
    ".pp-dl-wk,.pp-dl-none,.pp-dl-oth{box-sizing:border-box;margin:20px 0;padding:14px 16px;background:#fff;"
    "border:1px solid #d6e3e1;border-radius:8px;font-size:1rem}"
    ".pp-dl-wk{border-top:4px solid #166678}.pp-dl-oth{border-top:4px solid #166678}"
    ".pp-dl-none{border-top:4px solid #9aa5b1}"
    ".pp-dl-wk h2,.pp-dl-none h2,.pp-dl-oth h2{margin:0 0 6px;font-size:1.25rem;line-height:1.3;color:#166678}"
    ".pp-dl-none h2{color:#4f5b69}"
    ".pp-dl-sub{margin:0 0 8px;color:#4a5566;font-size:.95rem}"
    ".pp-dl-list{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:minmax(0,1fr);gap:0 24px}"
    ".pp-dl-list li{display:flex;flex-wrap:wrap;align-items:center;gap:0 8px;min-height:44px;"
    "border-bottom:1px solid #eef2f1}"
    ".pp-dl-list a{box-sizing:border-box;display:inline-flex;align-items:center;min-height:44px;"
    "color:#166678;font-weight:600;text-decoration:none}"
    ".pp-dl-list a.pp-dl-n{flex:1 1 0;min-width:0}"
    ".pp-dl-list a.pp-dl-pdf{flex:none;min-width:56px;justify-content:center;padding:0 10px;font-size:.85rem;"
    "border:1px solid #166678;border-radius:6px}"
    ".pp-dl-wk .pp-dl-list a.pp-dl-n{flex-wrap:wrap;align-content:center}"
    ".pp-dl-n small{flex:0 0 100%;color:#5d6878;font-weight:400;font-size:.9rem}"
    ".pp-dl-none .pp-dl-list a{color:#4f5b69;font-weight:500}"
    ".pp-dl-none .pp-dl-list a.pp-dl-out{flex:none;padding:0 12px;font-size:.95rem;font-weight:600;color:#12545d;"
    "background:#eaf3f2;border-radius:8px}"
    ".pp-dl-none .pp-dl-list li.pp-dl-two{display:grid;grid-template-columns:minmax(0,1fr) auto;align-content:center;padding:6px 0}"
    ".pp-dl-two .pp-dl-n{grid-column:1;min-height:0!important}.pp-dl-two .pp-dl-note{grid-column:1}"
    ".pp-dl-two .pp-dl-out{grid-column:2;grid-row:1/3;align-self:center}"
    ".pp-dl-note{color:#5d6878;font-size:.85rem}"
    ".pp-dl-more{margin:8px 0 0;display:flex;flex-wrap:wrap;gap:0 18px}"
    ".pp-dl-more a{display:inline-flex;align-items:center;min-height:44px;color:#166678;font-weight:600}"
    ".pp-dl-st a.parish-link{display:inline-block}"
    ".pp-dl-st-no a.parish-link,.pp-dl-st-old a.parish-link{color:#5d6878;font-weight:500}"
    ".pp-dl-tag{margin-left:6px;color:#5d6878;font-size:.82rem;font-weight:400}"
    "@media(min-width:640px){.pp-dl-list{grid-template-columns:repeat(2,minmax(0,1fr))}}"
    "@media(min-width:960px){.pp-dl-wk .pp-dl-list{grid-template-columns:repeat(3,minmax(0,1fr))}}"
    "@media(max-width:640px){ul.parish-grid .parish-item{display:flex;align-items:center;min-height:44px}"
    "ul.parish-grid .parish-item::before{top:50%!important;transform:translateY(-50%)}"
    ".pp-dl-st{display:flex;flex-wrap:wrap;align-items:center}"
    ".pp-dl-st a.parish-link{padding:10px 0!important}}"
    + not_in_yet.CSS + "</style>"
)

_GRID = re.compile(r'(<ul id="parish-grid" class="parish-grid">)(.*?)(</ul>)', re.S)
_ITEM = re.compile(
    r'<li class="parish-item" data-name="([^"]*)">'
    r'(?:<span class="pp-dl-st[^"]*">)?'
    r'(<a class="parish-link" href="([^"]*)"([^>]*)>(.*?)</a>)'
    r'(?: <small class="pp-dl-tag">(?:[^<]|<span[^>]*>[^<]*</span>)*</small>)?(?:</span>)?</li>',
    re.S,
)
_BLOCK = re.compile(r"<!--pp-dl:(\w+)-->.*?<!--/pp-dl:\1-->\n?", re.S)
_CSS = re.compile(r'<style id="' + CSS_ID + r'">.*?</style>\n?', re.S)
_DATE = re.compile(r"\b(\d{2})/(\d{2})/(\d{4})\b")
_ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")


def _read(path: Path) -> str:
    # Some pages hold NUL bytes; surrogateescape keeps every byte on write-back.
    return path.read_text(encoding="utf-8", errors="surrogateescape")


def _write(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8", errors="surrogateescape")


def _esc(text: str) -> str:
    return html.escape(text, quote=True)


def _plain(inner: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", inner)).split())


def _uk(iso: str) -> str:
    m = _ISO.match(iso or "")
    return f"{m.group(3)}/{m.group(2)}/{m.group(1)}" if m else ""


def _iso(uk: str) -> str:
    m = _DATE.search(uk or "")
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else ""


def strip_marks(page: str) -> str:
    """Undo an earlier run so the page is rebuilt from scratch."""
    page = _BLOCK.sub("", page)
    page = _CSS.sub("", page)
    return _ITEM.sub(
        lambda m: f'<li class="parish-item" data-name="{m.group(1)}">{m.group(2)}</li>', page
    )


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", text.lower().replace(" diocese", ""))


class Page:
    """What a reader finds on one parish page: this week / older / none / shared (its news is in a neighbour's newsletter;
    out is then the neighbour's name and page file)."""

    __slots__ = ("kind", "date", "pdf", "out", "never")

    def __init__(self, kind: str, date: str = "", pdf: str = "", out: tuple[str, str] | None = None, never: bool = False):
        self.kind, self.date, self.pdf, self.out, self.never = kind, date, pdf, out, never  # never: its newsletter has never been here


_GO = re.compile(r'<a class="pp-go" data-kind="(\w+)" href="([^"]+)"')
_SHARES = re.compile(r'<a class="pp-go" data-kind="here" href="([^"/]+\.html)"[^>]*>Read this week\'s (.*?) newsletter</a>')
_OUT = {"newsletter": "Newsletter page", "webcam": "Webcam page", "site": "Website", "facebook": "Facebook", "village": "Local website", "diocese": "Diocese page"}


HERE = ("week", "shared")  # this week's newsletter can be read here: its own, or the one it shares


def _outside(text: str) -> tuple[str, str] | None:
    """(kind, address) of the button on the parish's page that leads to the parish's own page."""
    m = _GO.search(text)
    return (m[1], html.unescape(m[2])) if m and m[1] in _OUT else None


def classify(path: Path, week_iso: str, status_rows: dict) -> Page:
    """kind is 'week', 'older' or 'none'. PDF is the file name next to the page, if present."""
    try:
        text = _read(path)
    except OSError:
        return Page("none")
    if 'name="pp-holding-page"' in text:
        m = _SHARES.search(text)
        if m and path.with_name(html.unescape(m[1])).is_file():
            return Page("shared", out=(html.unescape(m[2]), html.unescape(m[1])))
        return Page("none", out=_outside(text), never=' data-never="1"' in text)
    pdf = path.with_suffix(".pdf")
    has_pdf = pdf.is_file()
    stale = re.search(
        r'<(\w+)\b[^>]*\bclass="[^"]*\bstale-note\b[^"]*"[^>]*>(.*?)</\1>', text, re.S
    )
    no_bulletin = re.search(r"""<[^>]+\sdata-no-bulletin\s*=\s*["']1["']""", text, re.I)
    issue = re.search(r'data-issue(?:-iso)?="(\d{4}-\d{2}-\d{2})"', text)
    older = bool(stale) or bool(no_bulletin) or (
        not has_pdf and bool(issue) and issue.group(1) < week_iso
    )
    if not older:
        # In the Christmas break an earlier Sunday's paper may stand for this one too: the list says which one it is.
        also = re.search(r'data-also-printed="(\d{4}-\d{2}-\d{2})"', text)
        return Page("week", date=_uk(also[1]) if also else "", pdf=pdf.name) if has_pdf else Page("none")
    date = ""
    if stale:
        m = _DATE.search(html.unescape(stale.group(2)))
        date = m.group(0) if m else ""
    if not date and issue and issue.group(1) < week_iso:
        date = _uk(issue.group(1))
    if not date:
        row = status_rows.get(path.stem) or {}
        folder = _norm(path.parent.name)
        drow = _norm(str(row.get("diocese") or ""))
        if row and drow and (drow.startswith(folder) or folder.startswith(drow)):
            for field in ("bulletin_date", "last_pdf_week"):
                got = str(row.get(field) or "")[:10]
                if _ISO.fullmatch(got) and (not week_iso or got < week_iso):
                    date = _uk(got)
                    break
    if not date:
        title = re.search(r"<title>(.*?)</title>", text, re.S)
        m = _DATE.search(html.unescape(title.group(1))) if title else None
        if m and _iso(m.group(0)) != week_iso:
            date = m.group(0)
    if date and week_iso and _iso(date) >= week_iso:
        date = ""  # never print this week's date next to "older issue"
    return Page("older", date=date, out=_outside(text))


class Item:
    def __init__(self, name_html: str, file: Path | None, page: Page):
        self.name_html = name_html
        self.name = _plain(name_html)
        self.file = file
        self.page = page
        self.facebook = False


def _resolve(site: Path, base_dir: Path, href: str) -> Path | None:
    href = html.unescape(href).split("#")[0].split("?")[0]
    if not href or re.match(r"^[a-z][a-z0-9+.-]*:", href, re.I) or href.startswith("//"):
        return None
    target = (site / href.lstrip("/")) if href.startswith("/") else (base_dir / href)
    try:
        target = target.resolve()
        target.relative_to((site / "parishes").resolve())
    except (ValueError, OSError):
        return None
    return target if target.suffix == ".html" and target.is_file() else None


def _rel(from_file: Path, to: Path) -> str:
    return posixpath.relpath(to.as_posix(), from_file.parent.as_posix())


def _diocese_name(page: str, slug: str) -> str:
    m = re.search(r"<h1>(.*?)</h1>", page, re.S)
    if m:
        name = _plain(m.group(1))
        for tail in (" parish newsletters", " newsletters"):
            if name.lower().endswith(tail):
                return name[: -len(tail)].strip() or slug
        return name
    return slug.replace("-", " ").title()


def _facebook_hrefs(page: str) -> set[str]:
    """Internal links named in the existing 'Newsletter on Facebook only' intro list."""
    out: set[str] = set()
    for block in re.findall(r'<div class="intro-never">(.*?)</div>', page, re.S):
        if "Facebook only" not in block:
            continue
        out.update(html.unescape(h) for h in re.findall(r'<li><a href="([^"]+)"', block))
    return out


def _items(site: Path, index: Path, page: str, week_iso: str, rows: dict, cache: dict) -> list[Item]:
    grid = _GRID.search(page)
    if not grid:
        return []
    fb = {_resolve(site, index.parent, h) for h in _facebook_hrefs(page)} - {None}
    items: list[Item] = []
    for m in _ITEM.finditer(grid.group(2)):
        file = _resolve(site, index.parent, m.group(3))
        if file is None:
            items.append(Item(m.group(5), None, Page("none")))
            continue
        if file not in cache:
            cache[file] = classify(file, week_iso, rows)
        item = Item(m.group(5), file, cache[file])
        item.facebook = file in fb and item.page.kind == "none"
        items.append(item)
    return items


def _week_label(page: str, status_week: str) -> str:
    m = re.search(r"This week(?:&#x27;|&#39;|')s newsletters\s*(?:—|&#8212;|-)\s*(\d{2}/\d{2}/\d{4})", page)
    return m.group(1) if m else _uk(status_week)


def _unique(items: list[Item]) -> list[Item]:
    seen: set = set()
    out = []
    for it in items:
        key = it.file or it.name
        if key in seen:
            continue
        seen.add(key)
        out.append(it)
    return out


def _words(text: str) -> str:
    return " " + re.sub(r"[^a-z0-9]+", " ", _fold(text).replace("'", "").replace("\u2019", "").replace("&", " and ")).strip() + " "


def _fold(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)).lower()


def shared_parishes(site: Path, rows: dict) -> list[tuple[str, str, str, str]]:
    """(folder, name, file of the neighbour's page, the neighbour's name) for every parish whose newsletter is its neighbour's."""
    from scripts.enrich_site import _status_diocese_folder

    out = []
    for key, row in rows.items():
        folder = _status_diocese_folder(row) if row.get("diocese") else ""
        name = html.unescape(str(row.get("display_name") or key))
        other = parish_links.newsletter_with(folder, key, name, site / "parishes") if folder else ""
        if other and (site / "parishes" / folder / f"{other}.html").is_file():
            short = [re.sub(r"\s*\(.*", "", html.unescape(str((rows.get(k) or {}).get("display_name") or k))) for k in (key, other)]
            out.append((folder, short[0], f"{other}.html", short[1]))
    return out


def _says(entry: str, name: str) -> bool:
    """A list entry already names this parish: "Tynagh & Killeen (Abbey & Duniry)" says "Duniry & Abbey", "Mallow & Mourneabbey" says "Mourne Abbey"."""
    return set(_words(name).split()) - {"and"} <= set(_words(entry).split()) or _words(name).replace(" ", "") in _words(entry).replace(" ", "")


def _not_named(index: Path, site: Path, items: list[Item], rows: dict, cache: dict, week_iso: str) -> list[Item]:
    """What the diocese's own list leaves out: a newsletter of this week that no entry leads to (St Agnes in Belfast), and
    the parishes that share a newsletter and are not named beside it (Portrush and Bushmills, in Portstewart's)."""
    folders = {i.file.parent.name for i in items if i.file}
    named = [i.name for i in items if i.page.kind in HERE]
    linked = {i.file for i in items if i.file}
    out = []
    for folder in folders:
        for page in sorted((site / "parishes" / folder).glob("*.pdf")):
            page = page.with_suffix(".html").resolve()
            if page in linked or not page.is_file():
                continue
            if page not in cache:
                cache[page] = classify(page, week_iso, rows)
            name = html.unescape(str((rows.get(page.stem) or {}).get("display_name") or ""))
            if cache[page].kind == "week" and name and not any(_says(n, name) for n in named):
                out.append(Item(_esc(name), page, cache[page]))
                named.append(name)
    for folder, name, file, other in shared_parishes(site, rows):
        if folder not in folders or any(_says(n, name) for n in named):
            continue
        page = (site / "parishes" / folder / file).resolve()
        if page not in cache:
            cache[page] = classify(page, week_iso, rows)
        if cache[page].kind == "week":
            out.append(Item(_esc(name), page, Page("shared", out=(other, file))))
    return out


def _top_html(index: Path, items: list[Item], week: str, also: list[Item] = (), iso: str = "") -> str:
    wk = [i for i in _unique(items) if i.page.kind in HERE]
    if also:
        wk = sorted([*wk, *also], key=lambda i: _fold(i.name))
    parts = [
        "<!--pp-dl:top-->",
        '<section class="pp-dl-wk" id="pp-this-week" aria-labelledby="pp-wk-h">',
        '<h2 id="pp-wk-h">This week\'s newsletters</h2>',
    ]
    if not wk:
        parts.append('<p class="pp-dl-sub">No parish newsletter is in yet this week. Please check back later.</p>')
    else:
        when = f" Newsletters for {week}." if week else ""
        parts.append(
            f'<p class="pp-dl-sub">Tap your parish to read its own newsletter, or PDF to open the original.{when}</p>'
        )
        lis = []
        for i in wk:
            page_href = _esc(_rel(index, i.file))
            if i.page.kind == "shared":  # straight to the newsletter that has its news
                other, file = i.page.out
                own = f' data-own="{page_href}"' if i.file.name != file else ""
                lis.append(f'<li><a class="pp-dl-n" href="{_esc(_rel(index, i.file.with_name(file)))}"{own}>'
                           f'{i.name_html} <small>in the {_esc(other)} newsletter</small></a></li>')
                continue
            pdf_href = _esc(_rel(index, i.file.with_name(i.page.pdf)))
            label = _esc(i.name)
            of = f" <small>newsletter of {i.page.date}, for this Sunday too</small>" if i.page.date else ""
            lis.append(
                f'<li><a class="pp-dl-n" href="{page_href}">{i.name_html}{of}</a>'
                f'<a class="pp-dl-pdf" href="{pdf_href}" target="_blank" rel="noopener noreferrer" '
                f'aria-label="{label} newsletter (PDF)">PDF</a></li>'
            )
        parts.append(f'<ul class="pp-dl-list">{"".join(lis)}</ul>')
    if any(i.page.kind not in HERE for i in _unique(items)):
        words = not_in_yet.by_the_clock(iso, "Not in yet", "Newsletters we couldn't find")
        parts.append(f'<p class="pp-dl-more"><a href="#pp-no-newsletter">{words} &darr;</a></p>')
    parts.append("</section>")
    parts.append("<!--/pp-dl:top-->")
    return "\n".join(parts) + "\n"


def _note(i: Item) -> str:
    if i.page.kind == "older":
        return f"older issue, {i.page.date}" if i.page.date else "older issue"
    return "newsletter on Facebook only" if i.facebook and not i.page.out else ""  # the button beside it says so already


def _bottom_html(index: Path, items: list[Item], iso: str = "") -> str:
    rest = [i for i in _unique(items) if i.page.kind not in HERE]
    if not rest:
        return ""

    def listed(some: list[Item]) -> str:
        lis = []
        for i in some:
            note = _note(i)
            tail = f'<span class="pp-dl-note">{_esc(note)}</span>' if note else ""
            if i.page.out:
                kind, url = i.page.out
                tail += (f'<a class="pp-dl-out" href="{_esc(url)}" target="_blank" rel="noopener noreferrer" '
                         f'aria-label="{_esc(i.name)}: {_OUT[kind].lower()}, opens outside Parish Press">{_OUT[kind]}</a>')
            li = '<li class="pp-dl-two">' if note else "<li>"  # the note stands under the name
            if i.file is None:
                lis.append(f'{li}<span class="pp-dl-n">{i.name_html}</span>{tail}</li>')
            else:
                lis.append(f'{li}<a class="pp-dl-n" href="{_esc(_rel(index, i.file))}">{i.name_html}</a>{tail}</li>')
        return f'<ul class="pp-dl-list">{"".join(lis)}</ul>\n'

    late, never = [i for i in rest if not i.page.never], [i for i in rest if i.page.never]
    out = '<!--pp-dl:bottom-->\n<section class="pp-dl-none" id="pp-no-newsletter" aria-labelledby="pp-none-h">\n'
    if late:
        out += (
            f'<h2 id="pp-none-h">{not_in_yet.by_the_clock(iso, "Not in yet", "Newsletters we couldn&#39;t find")}</h2>\n'
            + '<p class="pp-dl-sub">' + not_in_yet.by_the_clock(
                iso, "These parishes&#39; newsletters are not in yet. Please check again after six.",
                "We couldn&#39;t find this week&#39;s newsletter for these parishes. The button beside a name goes to the parish&#39;s own page.") + "</p>\n"
            + listed(late))
    if never:
        out += (
            f'<h2{"" if late else " id=" + chr(34) + "pp-none-h" + chr(34)}{" style=" + chr(34) + "margin-top:20px" + chr(34) if late else ""}>Newsletters we don&#39;t have</h2>\n'
            '<p class="pp-dl-sub">We haven&#39;t been able to find or collect these parishes&#39; newsletters. The button beside a name goes to where the parish puts its news. '
            'If you know where a newsletter is online, please tap the parish and tell us.</p>\n'
            + listed(never))
    return out + '<p class="pp-dl-more"><a href="#pp-this-week">&uarr; This week\'s newsletters</a></p>\n</section>\n<!--/pp-dl:bottom-->\n'


def mark_grid(grid_html: str, page_file: Path, site: Path, cache: dict, week_iso: str, rows: dict) -> str:
    """Grey tag on a grid entry without this week's newsletter. Week entries are left as they are."""

    def one(m: re.Match) -> str:
        file = _resolve(site, page_file.parent, m.group(3))
        if file is None:
            kind, date = "none", ""
        else:
            if file not in cache:
                cache[file] = classify(file, week_iso, rows)
            kind, date = cache[file].kind, cache[file].date
        if kind == "week":
            return m.group(0)
        if kind == "shared":
            cls, tag = "pp-dl-st", f"in the {cache[file].out[0]} newsletter"
        elif kind == "older":
            cls, tag = "pp-dl-st pp-dl-st-old", f"older issue, {date}" if date else "older issue"
        elif file is not None and cache[file].never:
            cls, tag = "pp-dl-st pp-dl-st-no", "no newsletter here"
        else:
            cls, tag = "pp-dl-st pp-dl-st-no", ""
        words = _esc(tag) if tag else not_in_yet.by_the_clock(week_iso, "not in yet", "not found this week")
        return (
            f'<li class="parish-item" data-name="{m.group(1)}"><span class="{cls}">{m.group(2)} '
            f'<small class="pp-dl-tag">{words}</small></span></li>'
        )

    return _ITEM.sub(one, grid_html)


def _put_css(page: str) -> str:
    return page.replace("</head>", CSS + "\n</head>", 1) if "</head>" in page else CSS + page


def _insert_top(page: str, block: str) -> str:
    for anchor in ('<section id="pp-signup"', '<section class="diocese-intro"'):
        i = page.find(anchor)
        if i != -1:
            return page[:i] + block + page[i:]
    i = page.find("</header>")
    return page[: i + 9] + "\n" + block + page[i + 9 :] if i != -1 else page


def _insert_bottom(page: str, block: str, grid_end: int) -> str:
    close = page.find("</section>", grid_end)
    if close != -1:
        close += len("</section>")
        return page[:close] + block + page[close:]
    i = page.find("<footer")
    return page[:i] + block + page[i:] if i != -1 else page


# Directory pages can retain the old combined slug while the harvester writes
# to the parish key. Scope these verified pairs to their own parish folder.
GROUP_PAGES = {
    ("ardagh", "mohill-fenagh-gortletteragh"): "mohill",
    ("dublin", "saggart-newcastle"): "saggart",
    ("meath", "drogheda-st-mary-s-holy-family"): "stmarysdrogheda",
    ("raphoe", "dunfanaghy-creeslough-clondahorkey"): "holy-cross-church",
    ("waterford_and_lismore", "touraneena"): "ardfinnan",
}


def prefer_current_group_page(site, index, page, rows, status_week):
    grid = _GRID.search(page)
    if not grid:
        return page

    def redirect(match):
        href = match[3]
        if not any(href.endswith("/" + slug + ".html") for _, slug in GROUP_PAGES):
            return match[0]
        old = _resolve(site, index.parent, href)
        if not old:
            return match[0]
        key = GROUP_PAGES.get((old.parent.name, old.stem))
        if not key:
            return match[0]
        new = old.with_name(key + ".html")
        if (classify(new, status_week, rows).kind == "week"
                and classify(old, status_week, rows).kind != "week"):
            return match[0].replace('href="' + href + '"', 'href="' + _esc(_rel(index, new)) + '"', 1)
        return match[0]

    return page[:grid.start(2)] + _ITEM.sub(redirect, grid[2]) + page[grid.end(2):]


def process_diocese(site: Path, index: Path, rows: dict, status_week: str, cache: dict):
    page = strip_marks(_read(index))
    page = prefer_current_group_page(site, index, page, rows, status_week)
    items = _items(site, index, page, status_week, rows, cache)
    if not items:
        return None
    week = _week_label(page, status_week)
    grid = _GRID.search(page)
    marked = mark_grid(grid.group(2), index, site, cache, status_week, rows)
    page = page[: grid.start(2)] + marked + page[grid.end(2) :]
    grid_end = _GRID.search(page).end()
    page = _insert_bottom(page, _bottom_html(index, items, status_week), grid_end)
    page = _insert_top(page, _top_html(index, items, week, _not_named(index, site, items, rows, cache, status_week), status_week))
    _write(index, _put_css(page))
    return items, _diocese_name(page, index.parent.name)


def _neighbours(order: list[Item], me: Path, my_name: str) -> list[Item]:
    wk = [i for i in order if i.page.kind == "week" and i.file != me]
    if len(wk) <= SHOW_ALL_UP_TO:
        return wk
    pos = next((n for n, i in enumerate(order) if i.file == me), None)
    if pos is None:
        pos = sum(1 for i in order if i.name.casefold() < my_name.casefold())
    index_of = {id(i): n for n, i in enumerate(order)}
    ranked = sorted(wk, key=lambda i: (abs(index_of[id(i)] - pos), index_of[id(i)]))
    return ranked[:NEAR]


def _parish_html(page_file: Path, slug: str, dio_name: str, order: list[Item], total: int, my_name: str,
                 site: Path) -> str:
    dio_index = site / "dioceses" / slug / "index.html"
    near = _neighbours(order, page_file.resolve(), my_name)
    dio_name_h = _esc(dio_name)
    parts = [
        "<!--pp-dl:other-->",
        '<section class="pp-dl-oth" id="pp-other-newsletters" aria-labelledby="pp-oth-h">',
        f'<h2 id="pp-oth-h">Other newsletters in {dio_name_h} this week</h2>',
    ]
    if near:
        lis = "".join(
            f'<li><a class="pp-dl-n" href="{_esc(_rel(page_file, i.file))}">{i.name_html}</a></li>' for i in near
        )
        parts.append(f'<ul class="pp-dl-list">{lis}</ul>')
    else:
        parts.append('<p class="pp-dl-sub">No other parish newsletter is in yet this week.</p>')
    back = _esc(_rel(page_file, dio_index))
    more = f"See all {total} newsletters in {dio_name_h} this week" if total > len(near) else ""
    links = []
    if more:
        links.append(f'<a href="{back}#pp-this-week">{more}</a>')
    links.append(f'<a href="{back}">{dio_name_h} diocese page</a>')
    parts.append(f'<p class="pp-dl-more">{"".join(links)}</p>')
    parts.append("</section>")
    parts.append("<!--/pp-dl:other-->")
    return "\n".join(parts) + "\n"


def _insert_parish(page: str, block: str) -> str | None:
    i = page.find("</main>")
    if 'class="holding"' in page and i != -1:
        i += len("</main>")
        return page[:i] + block + page[i:]
    return None


def _page_diocese(page: str, f: Path, data: dict) -> str:
    """Diocese slug of a parish page: its Back link, else its folder. Never the first diocese link
    on the page (the site header lists every diocese)."""
    for tag in re.findall(r"<a\b[^>]*>", page):
        if not re.search(r'\bclass="[^"]*\bback-link\b', tag):
            continue
        m = re.search(r'\bhref="(?:\.\./)*/?dioceses/([^/"]+)/', tag)
        if m:
            raw = m.group(1)
            # Pages built before 12/12/2026 say /dioceses/cork_and_ross/ (fixed later in the deploy).
            for c in (raw, raw.replace("_", "-"), public_diocese_slug(raw)):
                if c in data:
                    return c
    for c in (f.parent.name, f.parent.name.replace("_", "-"), public_diocese_slug(f.parent.name)):
        if c in data:
            return c
    return ""


def process_parish(site: Path, f: Path, data: dict, week_cache: dict, rows: dict, status_week: str):
    """Pages with the site's own "Other X Parishes" list keep it (grey marks only).
    Pages without one (holding pages) get "Other newsletters in <diocese> this week"."""
    page = strip_marks(_read(f))
    slug = _page_diocese(page, f, data)
    if not slug:
        return "skip"
    order, dio_name = data[slug]
    grid = _GRID.search(page)
    if grid:
        marked = mark_grid(grid.group(2), f, site, week_cache, status_week, rows)
        out = page[: grid.start(2)] + marked + page[grid.end(2) :]
        _write(f, _put_css(out))
        return "marked"
    if 'class="holding"' not in page:
        return "skip"
    total = sum(1 for i in _unique(order) if i.page.kind == "week")
    h1 = re.search(r"<h1>(.*?)</h1>", page, re.S)
    my_name = _plain(h1.group(1)) if h1 else f.stem
    block = _parish_html(f, slug, dio_name, _unique(order), total, my_name, site)
    out = _insert_parish(page, block)
    if out is None:
        return "skip"
    _write(f, _put_css(out))
    return "ok"


def main(site_dir: str, status_path: str = "") -> int:
    site = Path(site_dir)
    rows: dict = {}
    status_week = ""
    if status_path:
        try:
            payload = json.loads(Path(status_path).read_text(encoding="utf-8"))
            rows = payload.get("parishes") or {}
            status_week = str(payload.get("target_date") or "")[:10]
        except (OSError, ValueError):
            pass
    if not status_week:
        dates = []
        for index in (site / "dioceses").glob("*/index.html"):
            m = _week_label(_read(index), "")
            if m:
                dates.append(_iso(m))
        status_week = max(set(dates), key=dates.count) if dates else ""
    cache: dict = {}
    data: dict = {}
    for index in sorted((site / "dioceses").glob("*/index.html")):
        got = process_diocese(site, index, rows, status_week, cache)
        if got:
            data[index.parent.name] = got
    done = marked = skipped = 0
    for f in sorted((site / "parishes").glob("*/*.html")):
        if f.stem.endswith(("-ocr", "-pdf")):
            continue
        result = process_parish(site, f, data, cache, rows, status_week)
        done += result == "ok"
        marked += result == "marked"
        skipped += result == "skip"
    print(f"Diocese links: {len(data)} diocese pages, {done} holding pages with the list, {marked} parish lists marked, {skipped} left as they were.")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]) if len(sys.argv) > 1 else main("_site"))
