"""A page on parishpress.ie for every parish, even without a newsletter yet (Frank, 07/12/2026).

Parishes whose newsletter we collect have their own page (ocr/parish_pages.py).
The rest were plain links on the diocese page to Facebook, an old PDF or the
diocese site — a dead end. This deploy step gives each of those a "holding"
page in the same design (cathedral photo, parish name, hero text) that says
the newsletter isn't online yet, links to where the parish does post, and tells
the parish office to email bulletins@parishpress.ie. The diocese page then
links to that page instead.

Holding pages are indexed (Frank 07/12/2026: people already find these parishes on Google,
so the search lands on our page with the parish's own link and the email address). When the parish's
newsletter starts arriving, the harvest builds the real page and the diocese
page links there; this step only touches names that still link off the site.

Usage: python scripts/add_holding_pages.py _site
"""
from __future__ import annotations

import html
import json
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harvester.hero_images import diocese_hero  # noqa: E402
from harvester.diocese_intro import public_diocese_slug  # noqa: E402
from harvester.hero_slides import HERO_SLIDES  # noqa: E402
from harvester import parish_links  # noqa: E402
from scripts import not_in_yet  # noqa: E402

EMAIL = "bulletins@parishpress.ie"
MARK = 'name="pp-holding-page"'

_LINK_RE = re.compile(r'(<a class="parish-link" href=")([^"]*)("[^>]*>)(.*?)(</a>)', re.DOTALL)
_ANY_LINK_RE = re.compile(r'(<a href=")([^"]*)("[^>]*>)(.*?)(</a>)', re.DOTALL)
# "Newsletter on Facebook only" / "Not posted yet" etc. lists on diocese pages.
_INTRO_NAMES_RE = re.compile(r'<ul class="intro-names">.*?</ul>', re.DOTALL)
_INTERNAL_DIR_RE = re.compile(r'class="parish-link" href="\.\./\.\./parishes/([^/"]+)/')

# Diocese page folder -> parish page folder when no page on it shows one yet.
_PARISH_DIR = {
    "ardagh-and-clonmacnoise": "ardagh",
    "galway-kilmacduagh-and-kilfenora": "galway",
    "kilfenora-and-kilmacduagh": "galway",
}

STYLE = """<style>
*{box-sizing:border-box}
html,body{margin:0;overflow-x:hidden}
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif;color:#1a1a2e;background:#f7faf9;line-height:1.6}
.page{max-width:960px;margin:0 auto;padding:0 18px}
.header.has-hero{margin-left:calc(50% - 50vw);margin-right:calc(50% - 50vw);position:relative;overflow:hidden;background-color:#166678;background-size:cover;background-repeat:no-repeat;padding:clamp(70px,14vw,150px) 20px 26px;color:#fff;text-align:center}
.header.has-hero::before{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(8,38,36,.30) 0%,rgba(8,38,36,.62) 45%,rgba(8,38,36,.86) 100%)}
.header.has-hero>*{position:relative}
.header.has-hero>a.back-link{position:absolute;top:14px;left:18px;z-index:1;color:#fff;text-decoration:none;font-weight:600;text-shadow:0 1px 3px rgba(0,0,0,.6)}
.diocese-label{color:#cfe8e6;font-size:.8rem;letter-spacing:.15em;text-transform:uppercase;font-weight:700}
h1{font-family:Georgia,"Times New Roman",serif;font-weight:normal;font-size:clamp(1.9rem,5vw,2.8rem);margin:.2em 0 .3em;text-shadow:0 1px 3px rgba(0,0,0,.45)}
.hero-text{color:#eef8f7;font-size:1.05rem;margin:0 auto;max-width:40rem}
.holding{background:#fff;border:1px solid #d6e3e1;border-radius:8px;padding:26px 24px;margin:28px 0}
.holding h2{font-family:Georgia,"Times New Roman",serif;font-weight:normal;color:#166678;margin:0 0 10px;font-size:1.5rem}
.holding p{margin:0 0 14px}
.holding a{color:#1a6b6b}
.meta{color:#fff;font-size:1.15rem;margin:0 auto 12px;max-width:40rem}
.office{background:#eef4f3;border-left:4px solid #1a6b6b;padding:14px 16px;border-radius:4px;margin:18px 0 0}
.hero-credit{color:#6b7686;font-size:.72rem;text-align:center;margin:8px auto 22px}
""" + not_in_yet.CSS + "\n</style>"


def _norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", html.unescape(name or "").lower())


OK_KEYS: set[str] = set()
ROWS: dict[str, dict] = {}
WEEK: list[str] = [""]  # the Sunday the status is for


def status_names(status_path: Path) -> dict[str, list[str]]:
    """Normalised display name -> parish keys, from parishes/parish_status.json."""
    try:
        status = json.loads(status_path.read_text(encoding="utf-8"))
        rows = status.get("parishes", {})
    except (OSError, ValueError):
        return {}
    WEEK[0] = str(status.get("target_date") or "")
    out: dict[str, list[str]] = {}
    OK_KEYS.clear()
    ROWS.clear()
    ROWS.update(rows)
    for key, row in rows.items():
        name = _norm((row or {}).get("display_name") or "")
        if (row or {}).get("outcome") == "ok":
            OK_KEYS.add(key)
        if name:
            out.setdefault(name, []).append(key)
    return out


def _folder(row: dict) -> str:
    """The parish folder of a status row's diocese; '' when it names none."""
    from scripts.enrich_site import _status_diocese_folder

    return _status_diocese_folder(row) if (row or {}).get("diocese") else ""


def _known(name: str, names: dict[str, list[str]], folder: str) -> list[str]:
    """The keys of the parish a diocese page calls by this name, in this diocese.

    The page and our records do not always use the same words: "Buncrana Parish" is Buncrana and "Blessington & Valleymount" is
    Blessington, whose newsletter is Valleymount's too. Until 23/12/2026 those got a page saying "No newsletter here" beside
    the one that has it.
    """
    if keys := _here(names.get(_norm(name), []), folder):
        return keys
    plain = re.sub(r"\s+parish$", "", name.strip(), flags=re.I)
    if _folder(ROWS.get(_norm(name)) or {}) == folder:
        return [_norm(name)]

    def one(part: str) -> str:
        found = [k for k, row in ROWS.items() if _folder(row) == folder and _norm(_short(html.unescape(row.get("display_name") or ""))) == _norm(part)]
        return found[0] if len(found) == 1 else ""

    if key := one(plain) or one(_short(plain)):
        return [key]
    parts = [p for p in re.split(r"\s*(?:&|/|,|\(|\)|\band\b)\s*", plain) if p]
    first = one(parts[0]) if len(parts) > 1 else ""
    if first and all((other := one(p)) in ("", first) or parish_links.shared_newsletter(folder, other) == first for p in parts[1:]) \
            and any(parish_links.shared_newsletter(folder, k) == first for k, row in ROWS.items() if _folder(row) == folder):
        return [first]
    return []


def _here(keys: list[str], folder: str) -> list[str]:
    """Only this diocese's own parishes: Johnstown in Ossory is not Johnstown in Meath (it was given the Meath newsletter until 23/12/2026)."""
    return [k for k in keys if _folder(ROWS.get(k) or {}) in ("", folder)]


def _has_this_week(page: str) -> bool:
    return MARK not in page and not _STALE.search(page) and "data-no-bulletin" not in page and not _REFRESH.search(page)


def _shared(folder: str, keys: list[str], out_dir: Path, ask=parish_links.newsletter_with) -> tuple[str, str] | None:
    """(name, page) of the parish whose newsletter of this week is this parish's too (or prints its Mass times: ask=times_with).

    Only when that page has a newsletter of this week now: on a Sunday when the neighbour has none either, nobody is sent there."""
    for key in keys:
        name = html.unescape((ROWS.get(key) or {}).get("display_name") or key.replace("-", " "))
        other = ask(folder, key, name, out_dir.parent)
        page = out_dir / f"{other}.html"
        if other in OK_KEYS and page.is_file() and _has_this_week(page.read_text(encoding="utf-8", errors="ignore")):
            return html.unescape(ROWS[other].get("display_name") or other), page.name
    return None


def _links(folder: str, keys: list[str], href: str) -> list[tuple[str, str]] | None:
    """The honest links of a parish we know by its key; of a name we do not know, only the address beside it."""
    if len(keys) == 1:
        return parish_links.links(folder, keys[0], ROWS.get(keys[0]))
    return None


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "parish"


def _diocese_name(diocese_dir: str) -> str:
    key = _PARISH_DIR.get(diocese_dir, diocese_dir)
    for slide in HERO_SLIDES:
        if slide.diocese_key in (diocese_dir, key):
            return slide.eyebrow.removesuffix(" Diocese")
    return diocese_dir.replace("-", " ").title()


BLANK = 'target="_blank" rel="noopener noreferrer"'
# For each kind of link (harvester/parish_links.py): the button, what we can honestly say of it, and its name in a sentence.
_KIND = {
    "newsletter": ("Open {n}'s newsletter page", "The parish puts its newsletters on {a}.", "its newsletter page"),
    "webcam": ("Open the parish's webcam page", "The parish puts its newsletter on {a}.", "its webcam page"),
    "site": ("Open the parish website", "There may be news on {a}.", "the parish website"),
    "facebook": ("Open their Facebook page", "This parish shares its news on Facebook, so we can't collect its newsletter. See {a}.", "their Facebook page"),
    "village": ("Open the local website", "We know of no website of its own. There may be parish news on {a}.", "the local website"),
    "diocese": ("Open {n} on the diocese website", "We know of no website of its own. See {a}.", "its page on the diocese website"),
    "front": ("Open the diocese website", "We know of no website for this parish. You could try {a}.", "the diocese website"),
}
GO = ('<a class="pp-go" data-kind="{kind}" href="{href}"{blank} style="display:inline-block;margin:4px auto 0;padding:12px 20px;border-radius:8px;'
      'background:#fff;color:#166678;font-weight:700;text-decoration:none;line-height:1.3">{label}</a>')


def _short(name: str) -> str:
    """"Bournea (Couraganeen) (bulletin with Roscrea)" -> "Bournea"."""
    return re.sub(r"\s*\(.*", "", name).strip() or name


def _a(url: str, words: str) -> str:
    return f'<a href="{html.escape(url, quote=True)}" {BLANK}>{words}</a>'


def _button(name: str, links: list[tuple[str, str]]) -> str:
    if not links:
        return ""
    kind, url = links[0]
    n = html.escape(_short(name), quote=False)
    return GO.format(kind=kind, href=html.escape(url, quote=True), blank=" " + BLANK, label=_KIND[kind][0].format(n=n))


def _ways(links: list[tuple[str, str]]) -> str:
    """Where to look instead, in words: the best place first; one honest sentence when we know of none."""
    if not links:
        return "<p>We know of no website for this parish.</p>"
    (kind, url), rest = links[0], links[1:]
    out = f"<p>{_KIND[kind][1].format(a=_a(url, _KIND[kind][2]))}</p>"
    if parish_links.is_lasting(url):
        out = f'<p>The parish puts each week\'s newsletter at {_a(url, "the same link")}.</p>'
    if rest:
        out += f'\n<p>You could also try {" or ".join(_a(u, _KIND[k][2]) for k, u in rest)}.</p>'
    return out


def _at(url: str) -> list[tuple[str, str]]:
    """The same for a parish of which we have only one address."""
    found = parish_links.place("", "", html.unescape(url or ""))
    return [found] if found else []


def _where_they_post(url: str) -> str:
    return _ways(_at(url)) if _at(url) else ""


_OLD_DATE = re.compile(r"\b(?:heading|printed|bulletin) date (\d{4}-\d\d-\d\d)")


def _found_there(row: dict | None, week: str = "") -> str:
    """The date of the older paper the harvest found and turned away this week, when it is of the last six weeks; '' when there was none.

    So a reader knows before tapping that the paper at the parish's own link is not this week's (Drumholm, Frank 23/12/2026).
    """
    row, week = row or {}, week or WEEK[0]
    said = f'{json.dumps(row.get("diagnosis") or "")} {row.get("error") or ""}'
    m = _OLD_DATE.search(said) if row.get("outcome") != "ok" and week else None
    try:
        day = date.fromisoformat(m[1]) if m else None
        return f"{day:%d/%m/%Y}" if day and 0 < (date.fromisoformat(week) - day).days <= 42 else ""
    except ValueError:
        return ""


def _holding_body(n: str, d: str, back: str, external_url: str, in_collated: bool,
                  links: list[tuple[str, str]] | None = None, shared: tuple[str, str] | None = None,
                  last: tuple[str, str] | None = None, times: tuple[str, str] | None = None, found: str = "", never: bool = False) -> str:
    where = _where_they_post(external_url) if links is None else _ways(links)
    if times:
        where += f'\n<p>You may find its Mass times in the <a href="{html.escape(times[1], quote=True)}">{html.escape(_short(times[0]), quote=False)} newsletter</a>.</p>'
    if last:
        where += f'\n<p>The last one here was for {last[0]}: <a href="{html.escape(last[1], quote=True)}">read its text</a>.</p>'
    elif found:
        where += f"\n<p>When we last looked, the newest one we found was for {found}.</p>"
    if shared:  # one newsletter for two or more parishes, kept here under the other's name
        other, href = html.escape(_short(shared[0]), quote=False), html.escape(shared[1], quote=True)
        return (
            "<h2>This week's newsletter</h2>\n"
            f'<p>{html.escape(_short(html.unescape(n)), quote=False)} has one newsletter with {other}: <a href="{href}">read this week\'s</a>.</p>'
        )
    if in_collated:
        return (
            "<h2>This week's newsletter</h2>\n"
            f'<p>This week\'s {n} newsletter is in <a href="{back}">the {d} newsletters for this Sunday</a>.</p>\n'
            f"{where}"
        )
    if never:
        known = _at(external_url) if links is None else links
        return ("" if known and known[0][0] in _KNOWN_PLACE else TELL_US + "\n") + f"<h2>Where to look instead</h2>\n{where}"
    return (
        "<h2>Where to look instead</h2>\n"
        f"{where}\n"
        "<p>If this Sunday's newsletter goes online, it will appear here once we find it.</p>"
    )


# Frank, 25/12/2026: no false hope for a parish that we never had, and a way to help. The button opens the form of docs/assets/reader-feedback.js.
TELL_US = (
    "<h2>Do you know where it is?</h2>\n"
    "<p>If you know where this parish's newsletter is online, please tell us, and we will look there every Sunday.</p>\n"
    f'<p id="pp-tell-us"><a href="mailto:{EMAIL}">Email us at {EMAIL}</a></p>'
)
_KNOWN_PLACE = {"facebook": "This parish shares its news on Facebook.", "newsletter": "We don't have this parish's newsletter here.",
                "webcam": "We don't have this parish's newsletter here."}


def _says_first(week: str, never: bool, links: list[tuple[str, str]]) -> str:
    """The sentence at the top of the page of a parish whose newsletter is not here (scripts/not_in_yet.py)."""
    if not never:
        return not_in_yet.by_the_clock(week)
    return _KNOWN_PLACE.get(links[0][0] if links else "", not_in_yet.NEVER)


def _never_here(folder: str, keys: list[str]) -> bool:
    """No newsletter of this parish, or of the one whose newsletter is its own too, has ever been here."""
    all_keys = [*keys, *(parish_links.shares_with(folder, key) for key in keys)]
    return not any(not_in_yet.was_ever_here(key, ROWS.get(key)) for key in all_keys if key)


def holding_page(name: str, diocese_dir: str, external_url: str, in_collated: bool = False, *,
                 links: list[tuple[str, str]] | None = None, shared: tuple[str, str] | None = None,
                 last: tuple[str, str] | None = None, times: tuple[str, str] | None = None, found: str = "", never: bool = False) -> str:
    """The page of a parish whose newsletter of this week is not here. shared: (name, page) of the neighbour whose newsletter it shares;
    times: of the one that prints its Mass times; last: (date, page) of its own last newsletter; found: the date of an older one
    the harvest found and turned away; never: no newsletter of this parish has ever been here."""
    diocese = _diocese_name(diocese_dir)
    hero = diocese_hero(diocese_dir)
    n = html.escape(name)
    d = html.escape(diocese)
    back = f"../../dioceses/{public_diocese_slug(diocese_dir)}/index.html"  # cork_and_ross -> cork-and-ross (Frank 12/12/2026)
    style = ""
    credit = ""
    # Said at the top, before anybody scrolls (Frank, 22/12/2026: "it should be stated beforehand as it's wasting a reader's time").
    known = _at(external_url) if links is None else links
    if shared:
        other = html.escape(_short(shared[0]), quote=False)
        said = f"{html.escape(_short(name), quote=False)} shares the {other} newsletter."
        button = GO.format(kind="here", href=html.escape(shared[1], quote=True), blank="", label=f"Read this week's {other} newsletter")
    elif in_collated:
        said, button = "This week's newsletter is with the others in the diocese.", GO.format(kind="here", href=back, blank="", label=f"This week's {d} newsletters")
    else:
        said, button = _says_first(WEEK[0], never, known), _button(name, known)
    if hero:
        style = (
            f' style="background-image:url(&quot;{html.escape(hero.image, quote=True)}&quot;);'
            f'background-position:{html.escape(hero.position, quote=True)}"'
        )
        if hero.credit:
            credit = f'<p class="hero-credit">Photo: {html.escape(hero.place)} — {html.escape(hero.credit)}</p>'
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta {MARK} content="1">
<meta name="description" content="Where to find {n}'s newsletter, Mass times and notices.">
<title>{n} — {d} — Parish Press</title>
{STYLE}
</head>
<body>
<div class="page">
<header class="header has-hero"{style}>
<a class="back-link" href="{back}">← Back to {d}</a>
<div class="diocese-label">{html.escape(diocese.upper())}</div>
<h1>{n}</h1>
<p class="meta"><strong>{said}</strong></p>
{button}
</header>
<main class="holding">{'<span data-never="1" hidden></span>' if never and not (shared or in_collated) else ""}
{_holding_body(n, d, back, external_url, in_collated, links, shared, last, times, found, never)}
<p><a href="{back}">See this week's newsletters from the other parishes in {d}</a></p>
<div class="office"><strong>Parish office?</strong> Email your weekly newsletter to
<a href="mailto:{EMAIL}">{EMAIL}</a> and it will appear on this page when we find it, free of charge.</div>
</main>
{credit}
</div>
</body>
</html>
"""


def _lead_on(out_dir: Path, name: str, to: str, named: list[str]) -> None:
    """The address a parish's page had while our records did not know the name leads to its page now.

    "johnstown.html" (Ossory) was the page of johnstownossory, "buncrana-parish.html" stood beside the real buncranaparish.html.
    """
    if len(named) == 1:  # a name we knew: its page always had this address
        return

    def real(page: Path) -> bool:
        return page.exists() and MARK not in (text := page.read_text(encoding="utf-8", errors="ignore")) and not _REFRESH.search(text)

    old = out_dir / f"{_slug(name)}.html"
    if real(old):
        old = out_dir / f"{_slug(name)}-parish.html"
    if old.name != to and not real(old):
        old.write_text(_moved(name, to), encoding="utf-8")


def _moved(name: str, to: str) -> str:
    n = html.escape(name)
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<meta http-equiv="refresh" content="0; url={to}"><link rel="canonical" href="{to}"><title>{n} — Parish Press</title>'
            f'</head><body><a href="{to}">{n}</a></body></html>')


def same_links_in_viewers(site: Path, names: dict[str, list[str]] | None = None) -> int:
    """The full newsletter of a diocese (bulletins/armagh-2026-12-20.html) has the diocese page's list of parishes as well.

    Its names still led straight to the addresses the list was made from, a hotel's among them; now they lead where the
    diocese page's own list leads, or to the parish's page when the two lists do not use the same words for it (Monaghan
    & Rackwallace led to a newsletter of August). An old paper is never led to.
    """
    done = 0
    for viewer in sorted((site / "bulletins").glob("*-20[0-9][0-9]-[0-9][0-9]-[0-9][0-9].html")):
        index = site / "dioceses" / public_diocese_slug(viewer.stem[:-11]) / "index.html"
        page = viewer.read_text(encoding="utf-8", errors="surrogateescape")
        if not index.is_file() or 'class="parish-link"' not in page:
            continue
        listed = index.read_text(encoding="utf-8", errors="ignore")
        said = {_norm(m[4]): m[2] for m in _LINK_RE.finditer(listed) if m[2].startswith("../../parishes/")}
        folder = found[1] if (found := _INTERNAL_DIR_RE.search(listed)) else ""

        def lead(m: re.Match, said: dict = said, folder: str = folder) -> str:
            if m[2].startswith(("../parishes/", "/parishes/")):
                return m[0]
            to = said.get(_norm(m[4])) or next(
                (f"../../parishes/{folder}/{key}.html" for key in _known(html.unescape(m[4]), names or {}, folder)
                 if (site / "parishes" / folder / f"{key}.html").is_file()), "")
            if not to:
                return m[4] if re.search(r"\.(?:pdf|docx?)(?:$|[?#])", m[2], re.I) else m[0]
            return m[1] + to.removeprefix("../") + m[3].replace(' target="_blank" rel="noopener noreferrer"', "") + m[4] + m[5]

        new = _LINK_RE.sub(lead, page)
        if new != page:
            viewer.write_text(new, encoding="utf-8", errors="surrogateescape")
            done += 1
    return done


_TIMES = re.compile(r'\n?<p>You may find its Mass times in the <a href="([^"]+)">.*?</a>\.</p>')


def lead_nowhere(folder: Path, key: str) -> int:
    """The newsletter of ``key`` was taken down after the pages were made: no page may lead to it any more."""
    done = 0
    for page in folder.glob("*.html"):
        text = page.read_text(encoding="utf-8", errors="ignore")
        if MARK in text and (m := _TIMES.search(text)) and m[1] == f"{key}.html":
            text = text.replace(m[0], "", 1)
            page.write_text(text, encoding="utf-8")
            done += 1
        if MARK in text and f'data-kind="here" href="{key}.html"' in text and page.stem != key:
            name = html.unescape(re.sub(r"<[^>]+>", "", re.search(r"<h1>(.*?)</h1>", text, re.S)[1])).strip()
            page.write_text(holding_page(name, public_diocese_slug(folder.name), "", links=parish_links.links(folder.name, page.stem),
                                         never=_never_here(folder.name, [page.stem])), encoding="utf-8")
            done += 1
    return done


def process_diocese(site: Path, diocese_dir: str, names: dict[str, list[str]] | None = None) -> int:
    page_path = site / "dioceses" / diocese_dir / "index.html"
    if not page_path.exists():
        return 0
    page = page_path.read_text(encoding="utf-8")
    m = _INTERNAL_DIR_RE.search(page)
    parish_dir = m.group(1) if m else _PARISH_DIR.get(diocese_dir, diocese_dir.replace("-", "_"))
    out_dir = site / "parishes" / parish_dir
    made = 0

    def swap(match: re.Match) -> str:
        nonlocal made
        href = match.group(2)
        if href.startswith("../../parishes/") or href.startswith("/parishes/"):
            return match.group(0)
        name = html.unescape(html.unescape(re.sub(r"<[^>]+>", "", match.group(4)))).strip()  # "Dolphin&amp;#8217;s Barn"
        if not name or name.lower().startswith("their facebook"):
            return match.group(0)  # "their Facebook page" stays a link to Facebook
        # The parish does have a real page (Dunfanaghy = holy-cross-church, 07/12/2026):
        # the diocese page missed it, so link there instead of a holding page.
        named = (names or {}).get(_norm(name), [])
        keys = _known(name, names or {}, parish_dir)
        for key in keys:
            real = out_dir / f"{key}.html"
            if real.exists() and MARK not in real.read_text(encoding="utf-8", errors="ignore"):
                _lead_on(out_dir, name, real.name, named)
                tail = match.group(3).replace(' target="_blank" rel="noopener noreferrer"', "")
                return match.group(1) + f"../../parishes/{parish_dir}/{real.name}" + tail + match.group(4) + match.group(5)
        in_collated = any(k in OK_KEYS for k in keys)
        # Name the page after the parish key when we know it, so outreach emails can link to it.
        slug = keys[0] if len(keys) == 1 else _slug(name)
        target = out_dir / f"{slug}.html"
        if target.exists() and MARK not in target.read_text(encoding="utf-8", errors="ignore"):
            target = out_dir / f"{slug}-parish.html"
        out_dir.mkdir(parents=True, exist_ok=True)
        who = keys or [_slug(name)]
        target.write_text(holding_page(name, diocese_dir, href, in_collated, links=_links(parish_dir, keys, href), shared=_shared(parish_dir, who, out_dir),
                                       times=_shared(parish_dir, who, out_dir, parish_links.times_with), found=_found_there(ROWS.get(who[0])),
                                       never=_never_here(parish_dir, who)), encoding="utf-8")
        made += 1
        _lead_on(out_dir, name, target.name, named)
        new_href = f"../../parishes/{parish_dir}/{target.name}"
        # Same tab, like a normal page on the site.
        tail = match.group(3).replace(' target="_blank" rel="noopener noreferrer"', "")
        return match.group(1) + new_href + tail + match.group(4) + match.group(5)

    new_page = _LINK_RE.sub(swap, page)
    new_page = _INTRO_NAMES_RE.sub(lambda m: _ANY_LINK_RE.sub(swap, m.group(0)), new_page)
    if diocese_dir == "dromore" and parish_dir == "dromore":
        new_page = _repair_dromore_links(new_page, out_dir, diocese_dir)
    new_page = _link_plain_status_names(new_page, out_dir, parish_dir)
    if new_page != page:
        page_path.write_text(new_page, encoding="utf-8")
    return made


def _repair_dromore_links(page: str, out_dir: Path, diocese_dir: str) -> str:
    """Keep the Co Down parish separate from the same-name parish in Clogher."""
    prefix = "../../parishes/dromore/"
    legacy_href, canonical_href = prefix + "dromore.html", prefix + "dromoreparish.html"
    legacy = out_dir / "dromore.html"
    canonical = out_dir / "dromoreparish.html"
    # The slug of the Co Tyrone parish was reused by the Dromore directory.
    # Prefer the canonical recipe key when that directory publicly lists Dromore.
    if re.search(r'class="parish-link" href="(?:' + re.escape(legacy_href) +
                 "|" + re.escape(canonical_href) + r')"[^>]*>Dromore</a>', page):
        if not canonical.exists():
            out_dir.mkdir(parents=True, exist_ok=True)
            canonical.write_text(holding_page("Dromore", diocese_dir, "http://www.stcolmans.org/"),
                                 encoding="utf-8")
        # The parish publishes online even when our harvest is late. Only add
        # the direct source on a holding page; leave a harvested PDF/OCR intact.
        if canonical.is_file():
            body = canonical.read_text(encoding="utf-8")
            said = f"<strong>{_says_first(WEEK[0], False, [])}</strong>"
            if MARK in body and said in body:
                body = body.replace(said, "<strong>Read the latest newsletter on the parish website.</strong>", 1).replace(
                    "<h2>Where to look instead</h2>\n",
                    "<h2>Read the latest newsletter on the parish website</h2>\n"
                    "<p>Parish Press has not yet added this issue to the searchable edition. "
                    '<a href="http://www.stcolmans.org/get_pdf.php?do=latest">'
                    "Open the latest Dromore newsletter (original PDF)</a> or "
                    '<a href="http://www.stcolmans.org/bulletins.php">browse the parish archive</a>.</p>\n',
                    1,
                )
                canonical.write_text(body, encoding="utf-8")
        page = page.replace(f'href="{legacy_href}"', f'href="{canonical_href}"')
        wrong_county = legacy.is_file() and re.search(
            r"<title>[^<]*\bClogher\b[^<]*</title>",
            legacy.read_text(encoding="utf-8"), re.I,
        )
        if not legacy.exists() or wrong_county:
            # Publish the redirect even if the staging snapshot omitted the old URL;
            # keep the genuine Clogher route and any correctly owned page intact.
            legacy.write_text(
                '<!doctype html><html lang="en"><head><meta charset="utf-8">'
                '<meta http-equiv="refresh" content="0; url=dromoreparish.html">'
                '<link rel="canonical" href="dromoreparish.html"><title>Dromore — Parish Press</title>'
                '</head><body><a href="dromoreparish.html">Dromore parish, County Down</a></body></html>',
                encoding="utf-8",
            )
    saval = out_dir / "saval.html"
    if saval.is_file():
        raw = saval.read_text(encoding="utf-8")
        updated = re.sub(
            r'(href=")https://www\.dromorediocese\.org/parishes/?(" [^>]*>the parish website</a>)',
            r'\g<1>https://www.savalparish.com/\2',
            raw,
            count=1,
        )
        if updated != raw:
            saval.write_text(updated, encoding="utf-8")
    return page


def _link_plain_status_names(page: str, out_dir: Path, parish_dir: str) -> str:
    """Link an exact status label only to a unique existing same-diocese grid page."""
    prefix = f"../../parishes/{parish_dir}/"

    def label(text: str) -> str:
        return " ".join(html.unescape(text).split()).casefold()

    candidates: dict[str, set[str]] = {}
    for m in _LINK_RE.finditer(page):
        name = label(re.sub(r"<[^>]+>", "", m.group(4)))
        href = m.group(2)
        candidates.setdefault(name, set()).add(href)

    def link_plain(match: re.Match) -> str:
        def link_name(item: re.Match) -> str:
            name, note = item.group(1), item.group(2) or ""
            matches = candidates.get(label(name), set())
            if len(matches) != 1:
                return item.group(0)
            href = next(iter(matches))
            if not href.startswith(prefix):
                return item.group(0)
            filename = href.removeprefix(prefix)
            if not re.fullmatch(r"[a-z0-9_-]+\.html", filename) or not (out_dir / filename).is_file():
                return item.group(0)
            return f'<li><a href="{href}">{name}</a>{note}</li>'
        return re.sub(r"<li>([^<]+?)( — [^<]*)?</li>", link_name, match.group(0))

    return _INTRO_NAMES_RE.sub(link_plain, page)


MISSING_PATH = ROOT / "parishes" / "missing_parishes.json"
_GRID_RE = re.compile(r'(<ul id="parish-grid" class="parish-grid">)(.*?)(</ul>)', re.DOTALL)
_ITEM_RE = re.compile(r'<li class="parish-item" data-name="([^"]*)">.*?</li>', re.DOTALL)


def add_missing_parishes(site: Path, missing_path: Path = MISSING_PATH) -> int:
    """Parishes on no list yet (parishes/missing_parishes.json): a holding page each, named in the diocese A–Z."""
    try:
        rows = json.loads(missing_path.read_text(encoding="utf-8")).get("parishes", [])
    except (OSError, ValueError):
        return 0
    made = 0
    for row in rows:
        key, name, diocese_dir = row.get("key"), row.get("name"), str(row.get("diocese") or "").replace("_", "-")
        page_path = site / "dioceses" / diocese_dir / "index.html"
        if not (key and name and page_path.exists()):
            continue
        page = page_path.read_text(encoding="utf-8")
        # Already named on the page another way ("Gaoth Dobhair (Gweedore)" vs "Gweedore (Derrybeg)").
        base = _norm(name.split("(")[0])
        shown = [_norm(re.sub(r"<[^>]+>", "", t)) for t in re.findall(r"<a [^>]*>(.*?)</a>", page, re.DOTALL)]
        if base and any(base in t for t in shown):
            continue
        m = _INTERNAL_DIR_RE.search(page)
        parish_dir = m.group(1) if m else _PARISH_DIR.get(diocese_dir, diocese_dir.replace("-", "_"))
        target = site / "parishes" / parish_dir / f"{key}.html"
        if target.exists() and MARK not in target.read_text(encoding="utf-8", errors="ignore"):
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(holding_page(name, diocese_dir, "", links=parish_links.links(parish_dir, key, ROWS.get(key)), found=_found_there(ROWS.get(key)),
                                       never=_never_here(parish_dir, [key])), encoding="utf-8")
        made += 1
        href = f"../../parishes/{parish_dir}/{key}.html"
        if href in page:
            continue
        grid = _GRID_RE.search(page)
        if not grid:
            continue
        item = (f'<li class="parish-item" data-name="{html.escape(name.lower(), quote=True)}">'
                f'<a class="parish-link" href="{href}">{html.escape(name)}</a></li>')
        items = [mm.group(0) for mm in _ITEM_RE.finditer(grid.group(2))] + [item]
        items.sort(key=lambda it: _ITEM_RE.match(it).group(1))
        page = page[: grid.start(2)] + "".join(items) + page[grid.end(2):]
        page_path.write_text(page, encoding="utf-8")
    return made


_HEADER = re.compile(r'(<header class="header[^>]*>.*?)(\s*</header>)', re.S)
_STALE = re.compile(r'<p class="stale-note">.*?</p>', re.S)
_REFRESH = re.compile(r'http-equiv=["\']?refresh', re.I)
_OWN = '<p class="pp-own" style="color:#fff;margin:12px auto 0;font-size:1rem">{words}</p>'
_UK = re.compile(r"\b(\d{2})/(\d{2})/(\d{4})\b")
LAST_ONE_DAYS = 14


def _white(link: str) -> str:
    return link.replace("<a ", '<a style="color:#fff;text-decoration:underline" ', 1)


def _last_one(path: Path, note: str, week: str) -> tuple[str, str] | None:
    """(date, text page) of the parish's own last newsletter, when it is a real one of the last two weeks.

    Many "older" pages never held a newsletter: a website's front page, a cookie notice, "There is no newsletter for this Sunday".
    """
    text_page = path.with_name(path.stem + "-ocr.html")
    m = _UK.search(note)
    if not m or not week or not text_page.is_file():
        return None
    try:
        age = (date.fromisoformat(week) - date(int(m[3]), int(m[2]), int(m[1]))).days
    except ValueError:
        return None
    words = " ".join(re.sub(r"(?s)<(style|script)\b.*?</\1>|<[^>]+>", " ", text_page.read_text(encoding="utf-8", errors="ignore")).split())
    return (m[0], text_page.name) if 0 < age <= LAST_ONE_DAYS and m[0] in words[:3000] and len(words) > 1500 else None


def add_original_links(site: Path, week: str = "") -> tuple[int, int, int]:
    """Every parish page with a newsletter of this week gets the parish's own copy of it, on the photo under the buttons.

    A page without one is the same plain page everywhere: it says so at the top and says where to look. Until 23/12/2026 118
    parishes had a page of three warnings, a missing PDF and the text of an old newsletter or of a website's menu.
    A parish whose news is in its neighbour's newsletter leads there (Bohola, Clontibret, Tyholland, Sion Mills, Rathmullan).
    Frank, 22/12/2026: "All the parish webpages should have a link to the original bulletin, and if we haven't got it then it
    should be stated beforehand as it's wasting a reader's time."
    """
    this_week = older = led = 0
    for path in sorted((site / "parishes").glob("*/*.html")):
        if path.stem.endswith(("-ocr", "-pdf")) or path.name == "index.html":
            continue
        page = path.read_text(encoding="utf-8", errors="surrogateescape")
        if MARK in page or 'class="pp-own"' in page or _REFRESH.search(page) or not _HEADER.search(page):
            continue
        folder, key = path.parent.name, path.stem
        row = ROWS.get(key) or {}
        if _folder(row) != folder:
            row = {}  # a parish of the same name in another diocese
        name = re.sub(r"\s*\((?:bulletin|newsletter) with .*?\)", "", html.unescape(row.get("display_name") or key.replace("-", " ").title()))
        links = parish_links.links(folder, key, row)
        if _STALE.search(page) or "data-no-bulletin" in page:
            shared = _shared(folder, [key], path.parent)
            last = _last_one(path, _STALE.search(page)[0] if _STALE.search(page) else "", week)
            path.write_text(holding_page(name, public_diocese_slug(folder), "", links=links, shared=shared, last=None if shared else last,
                                         times=_shared(folder, [key], path.parent, parish_links.times_with), found=_found_there(row, week),
                                         never=_never_here(folder, [key])), encoding="utf-8")
            led += bool(shared)
            older += not shared
            continue
        first = parish_links.original(row)
        said = [_white(_a(first, "original newsletter"))] if first else []
        said += [_white(_a(url, _KIND[kind][2])) for kind, url in links[:1] if url != first and kind != "front"]
        if not said:
            continue
        words = "See " + ("the " if first else "") + " or ".join(said) + "."
        page = _HEADER.sub(lambda m: m[1] + "\n      " + _OWN.format(words=words) + m[2], page, count=1)
        path.write_text(page, encoding="utf-8", errors="surrogateescape")
        this_week += 1
    return this_week, older, led


ENDPOINT = "https://script.google.com/macros/s/AKfycbwXlNQQiaey6t9q6AuppbUVilWBMBSJsb5DX4LjFeSQYgrHKF7XYeKQTAPp4NoE_EtEFQ/exec"
# The January parish email links to the parish's own page with ?from=parish-email&p=<key>.
# This tells the outreach sheet that someone at the parish opened the link (no cookies, nothing
# about the visitor is sent), then tidies the address bar so a reload or a shared link isn't counted.
BEACON = (
    '<script id="pp-outreach-click">(function(){try{var q=new URLSearchParams(location.search);'
    "if(q.get('from')!=='parish-email')return;var p=q.get('p')||'';"
    "if(!/^[a-z0-9_-]{2,80}$/.test(p))return;window.__ppOutreach=p;"
    "fetch('" + ENDPOINT + "',{method:'POST',mode:'no-cors',headers:{'Content-Type':'text/plain'},"
    "body:JSON.stringify({action:'outreach_click',key:p})});"
    "history.replaceState(null,'',location.pathname+location.hash);}catch(e){}})();</script>"
)


def add_click_beacon(site: Path) -> int:
    n = 0
    for f in (site / "parishes").rglob("*.html"):
        if f.name.endswith(("-ocr.html", "-pdf.html")):
            continue
        page = f.read_text(encoding="utf-8", errors="ignore")
        if 'id="pp-outreach-click"' in page or "</body>" not in page:
            continue
        f.write_text(page.replace("</body>", BEACON + "\n</body>", 1), encoding="utf-8")
        n += 1
    return n


def main(site_dir: str, status_path: str = str(ROOT / "parishes" / "parish_status.json")) -> int:
    site = Path(site_dir)
    names = status_names(Path(status_path))
    try:
        week = str(json.loads(Path(status_path).read_text(encoding="utf-8")).get("target_date") or "")[:10]
    except (OSError, ValueError):
        week = ""
    total = 0
    for d in sorted((site / "dioceses").iterdir()) if (site / "dioceses").exists() else []:
        if d.is_dir():
            total += process_diocese(site, d.name, names)
    missing = add_missing_parishes(site)
    originals = add_original_links(site, week)
    viewers = same_links_in_viewers(site, names)
    beacons = add_click_beacon(site) if (site / "parishes").exists() else 0
    print(f"Holding pages: {total}; parishes on no list yet: {missing}; click counters: {beacons}; pages with the parish's own copy: "
          f"{originals[0]}, older ones now plain: {originals[1]}, led to the neighbour's newsletter: {originals[2]}; "
          f"full newsletters with the same parish links: {viewers}")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]) if len(sys.argv) > 1 else main("_site"))
