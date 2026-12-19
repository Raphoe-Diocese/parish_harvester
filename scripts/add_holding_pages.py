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
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from harvester.hero_images import diocese_hero  # noqa: E402
from harvester.diocese_intro import public_diocese_slug  # noqa: E402
from harvester.hero_slides import HERO_SLIDES  # noqa: E402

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
.office{background:#eef4f3;border-left:4px solid #1a6b6b;padding:14px 16px;border-radius:4px;margin:18px 0 0}
.hero-credit{color:#6b7686;font-size:.72rem;text-align:center;margin:8px auto 22px}
</style>"""


def _norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", html.unescape(name or "").lower())


OK_KEYS: set[str] = set()


def status_names(status_path: Path) -> dict[str, list[str]]:
    """Normalised display name -> parish keys, from parishes/parish_status.json."""
    try:
        rows = json.loads(status_path.read_text(encoding="utf-8")).get("parishes", {})
    except (OSError, ValueError):
        return {}
    out: dict[str, list[str]] = {}
    for key, row in rows.items():
        name = _norm((row or {}).get("display_name") or "")
        if (row or {}).get("outcome") == "ok":
            OK_KEYS.add(key)
        if name:
            out.setdefault(name, []).append(key)
    return out


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "parish"


def _diocese_name(diocese_dir: str) -> str:
    key = _PARISH_DIR.get(diocese_dir, diocese_dir)
    for slide in HERO_SLIDES:
        if slide.diocese_key in (diocese_dir, key):
            return slide.eyebrow.removesuffix(" Diocese")
    return diocese_dir.replace("-", " ").title()


def _where_they_post(url: str) -> str:
    """One line pointing to where the parish does post, or ''."""
    url = html.unescape(url or "").strip()
    if not url.lower().startswith(("http://", "https://")):
        return ""
    host = urlparse(url).netloc.lower()
    path = urlparse(url).path.lower()
    safe = html.escape(url, quote=True)
    blank = 'target="_blank" rel="noopener noreferrer"'
    if "facebook.com" in host:
        return (
            "<p>This parish shares its news on Facebook only, so we can't collect its newsletter. "
            f'See <a href="{safe}" {blank}>their Facebook page</a>.</p>'
        )
    if path.endswith((".pdf", ".doc", ".docx")) or "bulletin" in path or "newsletter" in path:
        return f'<p>The last newsletter we could find is <a href="{safe}" {blank}>here</a>; it may be out of date.</p>'
    return f'<p>Visit <a href="{safe}" {blank}>the parish website</a>.</p>'


def _holding_body(n: str, d: str, back: str, external_url: str, in_collated: bool) -> str:
    if in_collated:
        return (
            "<h2>This week's newsletter</h2>\n"
            f'<p>This week\'s {n} newsletter is in <a href="{back}">the {d} newsletters for this Sunday</a>.</p>\n'
            f"{_where_they_post(external_url)}"
        )
    return (
        "<h2>No newsletter here this week</h2>\n"
        f"<p>We don't have a {n} newsletter for this Sunday. If the parish puts one online, it will appear here once we find it.</p>\n"
        f"{_where_they_post(external_url)}"
    )


def holding_page(name: str, diocese_dir: str, external_url: str, in_collated: bool = False) -> str:
    diocese = _diocese_name(diocese_dir)
    hero = diocese_hero(diocese_dir)
    n = html.escape(name)
    d = html.escape(diocese)
    back = f"../../dioceses/{public_diocese_slug(diocese_dir)}/index.html"  # cork_and_ross -> cork-and-ross (Frank 12/12/2026)
    style = ""
    credit = ""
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
<title>{n} — {d} — Parish Press</title>
{STYLE}
</head>
<body>
<div class="page">
<header class="header has-hero"{style}>
<a class="back-link" href="{back}">← Back to {d}</a>
<div class="diocese-label">{html.escape(diocese.upper())}</div>
<h1>{n}</h1>
<p class="hero-text">Where to find {n}'s newsletter, Mass times and notices.</p>
</header>
<main class="holding">
{_holding_body(n, d, back, external_url, in_collated)}
<p><a href="{back}">See this week's newsletters from the other parishes in {d}</a></p>
<div class="office"><strong>Parish office?</strong> Email your weekly newsletter to
<a href="mailto:{EMAIL}">{EMAIL}</a> and it will appear on this page when we find it, free of charge.</div>
</main>
{credit}
</div>
</body>
</html>
"""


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
        name = html.unescape(re.sub(r"<[^>]+>", "", match.group(4))).strip()
        if not name or name.lower().startswith("their facebook"):
            return match.group(0)  # "their Facebook page" stays a link to Facebook
        # The parish does have a real page (Dunfanaghy = holy-cross-church, 07/12/2026):
        # the diocese page missed it, so link there instead of a holding page.
        for key in (names or {}).get(_norm(name), []):
            real = out_dir / f"{key}.html"
            if real.exists() and MARK not in real.read_text(encoding="utf-8", errors="ignore"):
                tail = match.group(3).replace(' target="_blank" rel="noopener noreferrer"', "")
                return match.group(1) + f"../../parishes/{parish_dir}/{real.name}" + tail + match.group(4) + match.group(5)
        keys = (names or {}).get(_norm(name), [])
        in_collated = any(k in OK_KEYS for k in keys)
        # Name the page after the parish key when we know it, so outreach emails can link to it.
        slug = keys[0] if len(keys) == 1 else _slug(name)
        target = out_dir / f"{slug}.html"
        if target.exists() and MARK not in target.read_text(encoding="utf-8", errors="ignore"):
            target = out_dir / f"{slug}-parish.html"
        out_dir.mkdir(parents=True, exist_ok=True)
        target.write_text(holding_page(name, diocese_dir, href, in_collated), encoding="utf-8")
        made += 1
        new_href = f"../../parishes/{parish_dir}/{target.name}"
        # Same tab, like a normal page on the site.
        tail = match.group(3).replace(' target="_blank" rel="noopener noreferrer"', "")
        return match.group(1) + new_href + tail + match.group(4) + match.group(5)

    new_page = _LINK_RE.sub(swap, page)
    new_page = _INTRO_NAMES_RE.sub(lambda m: _ANY_LINK_RE.sub(swap, m.group(0)), new_page)
    if diocese_dir == "dromore" and parish_dir == "dromore":
        new_page = _repair_dromore_links(new_page, out_dir, diocese_dir)
    if diocese_dir == "kildare-and-leighlin" and parish_dir == "kildare_and_leighlin":
        _repair_ballon_rathoe_source(out_dir)
    if diocese_dir == "kilmore":
        _add_verified_original(
            site / "parishes" / "kilmore" / "dromahair.html",
            "https://www.churchtv.ie/wp-content/uploads/2021/02/Dromahair-Newsletter-06-12-2026.pdf",
        )
    if diocese_dir == "kildare-and-leighlin":
        _add_verified_original(
            site / "parishes" / "kildare_and_leighlin" / "ballonrathoe.html",
            "https://www.ballonvillage.com/wp-content/uploads/2026/12/December-6th-2026.pdf",
        )
    new_page = _link_plain_status_names(new_page, out_dir, parish_dir)
    if new_page != page:
        page_path.write_text(new_page, encoding="utf-8")
    return made


def _add_verified_original(parish: Path, url: str) -> None:
    """Offer the dated official PDF without certifying a missing searchable copy."""
    if not parish.is_file():
        return
    raw = parish.read_text(encoding="utf-8")
    if MARK not in raw:
        return
    # Both links below are immutable verified 6 December issues; the date is
    # explicit so these do not imply they are still the latest on later weeks.
    replacement = (
        "<h2>Original parish newsletter</h2>\n"
        f'<p><a href="{html.escape(url, quote=True)}">Open the 6 December 2026 parish PDF</a>. '
        "The searchable version is not available here yet.</p>"
    )
    updated = re.sub(
        r"<h2>(?:No newsletter here this week|This week's newsletter)</h2>\s*"
        r"<p>(?:We don't have a [^<]+|This week's [^<]+newsletter is in <a href=\"[^\"]+\">[^<]+ for this Sunday</a>\.)</p>",
        lambda _: replacement, raw, count=1,
    )
    if updated != raw:
        parish.write_text(updated, encoding="utf-8")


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
            if MARK in body and "<h2>No newsletter here this week</h2>" in body:
                body = body.replace(
                    "<h2>No newsletter here this week</h2>\n"
                    "<p>We don't have a Dromore newsletter for this Sunday. "
                    "If the parish puts one online, it will appear here once we find it.</p>",
                    "<h2>Read the latest newsletter on the parish website</h2>\n"
                    "<p>Parish Press has not yet added this issue to the searchable edition. "
                    '<a href="http://www.stcolmans.org/get_pdf.php?do=latest">'
                    "Open the latest Dromore newsletter (original PDF)</a> or "
                    '<a href="http://www.stcolmans.org/bulletins.php">browse the parish archive</a>.</p>',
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


def _repair_ballon_rathoe_source(out_dir: Path) -> None:
    """The diocesan profile embeds school URLs; do not label either a parish site."""
    parish = out_dir / "ballonrathoe.html"
    if not parish.is_file():
        return
    raw = parish.read_text(encoding="utf-8")
    if MARK not in raw:
        return
    updated = re.sub(
        r'(href=")https://rathoens\.wordpress\.com/?(" [^>]*>)the parish website(</a>)',
        r'\g<1>https://www.kandle.ie/parish/ballon-rathoe/\2the diocesan parish profile\3',
        raw,
        count=1,
    )
    if updated != raw:
        parish.write_text(updated, encoding="utf-8")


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
        target.write_text(holding_page(name, diocese_dir, ""), encoding="utf-8")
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
    total = 0
    for d in sorted((site / "dioceses").iterdir()) if (site / "dioceses").exists() else []:
        if d.is_dir():
            total += process_diocese(site, d.name, names)
    missing = add_missing_parishes(site)
    beacons = add_click_beacon(site) if (site / "parishes").exists() else 0
    print(f"Holding pages: {total}; parishes on no list yet: {missing}; click counters: {beacons}")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]) if len(sys.argv) > 1 else main("_site"))
