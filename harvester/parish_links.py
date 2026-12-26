"""Where a reader finds a parish's newsletter or news when it is not here, and which neighbour's newsletter carries it.

Frank, 22 and 23/12/2026: "All the parish webpages should have a link to the original bulletin and if we haven't got it then it
should be stated beforehand as it's wasting a reader's time." Until then the link beside a parish came from its name alone:
Johnstown in Ossory got the newsletter of Johnstown in Meath, and the diocese's own page, a school or a webcam company was called
"the parish website".

``links`` gives the honest addresses, the best kind first:
  newsletter  the page where the parish puts its newsletter
  webcam      its page at a webcam company, when that is where we take its newsletter from
  site        the parish's own website
  facebook    its Facebook page
  village     the website of the place, when that is where the parish's news may be
  diocese     its page on the diocese's website
  front       the diocese's own website, only when we know of nothing else
``shared_newsletter`` gives the parish whose newsletter is this parish's too.
"""
from __future__ import annotations

import html
import json
import re
import unicodedata
from datetime import date
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote, urlparse

from .discovery_identity import disproved_parish_origin, not_a_parish_site
from .parish_aliases import ALIAS_TO_CANONICAL
from .site_discovery import is_directory_url, is_social_url

ROOT = Path(__file__).resolve().parent.parent
KINDS = ("newsletter", "webcam", "site", "facebook", "village", "diocese", "front")
_FILE = re.compile(r"\.(?:pdf|docx?|jpe?g|png|webp|gif)(?:$|[?#])", re.I)
_NEWSLETTER = re.compile(r"news-?letters?|bulletins?|nuachtlitir|parish-?notes|weekly-?notices", re.I)
_ONE_ISSUE = re.compile(r"(?<!\d)20\d\d(?!\d)|(?<!\d)\d{1,2}(?:st|nd|rd|th)\b|\b(?:january|february|march|april|june|july|august|september|october|november|december)\b", re.I)
_DIOCESE_HOST = re.compile(r"(?:^|\.)(?:clonfertgalway\.ie|downandconnor\.org)$", re.I)  # diocese websites whose name does not say so
_DIOCESE_FRONT = re.compile(r"^/?(?:parishes|find-your-parish|diocese-of-[\w-]+-parishes|directory|parish-directory|map-of-parishes|parishes-ministries)?/?$", re.I)
# Never a parish's website: maps, file stores, the church-newsletter company's file server, this site's own pages, and
# malinparish.ie, which must not be linked to.
_NOWHERE = re.compile(
    r"(?:^|\.)(?:goo\.gl|google\.com|cloudfront\.net|wixmp\.com|wixstatic\.com|wsimg\.com|squarespace\.com|squarespace-cdn\.com|dropbox\.com"
    r"|parishpress\.(?:net|ie)|malinparish\.ie|ipcamlive\.com|twitch\.tv)$", re.I)
_WEBCAMS = re.compile(r"(?:^|\.)(?:churchmedia\.tv|churchservices\.tv|churchtv\.ie|mcn\.live|mcnmedia\.tv)$", re.I)
# Facebook addresses that are no parish's page: a part of Facebook itself, or the page of a web company or the council.
_NOT_A_PAGE = re.compile(r"^/?(?:(?:groups?|group\.php|reel|search|watch|share|sharer(?:\.php)?|events|hashtag|photo(?:\.php)?|login|pages|people|p"
                         r"|plesk|domainmarketcom|wix|squarespace|wordpress|godaddy|mayodotie)/?)?$", re.I)
_FOR_MANY = frozenset(("mayo.ie", "carrickonline.net"))  # a council or town website: only its page for this parish will do, not its front page
_RAPHOE_OWN = re.compile(r"//(?:www\.)?parishpress\.net/bulletin/raphoe/[\w-]+/?$|//drive\.google\.com/file/d/[\w-]+", re.I)


def _http(url: object) -> str:
    url = str(url or "").strip()
    try:
        parts = urlparse(url)
    except ValueError:
        return ""
    return url if parts.scheme in ("http", "https") and parts.hostname and "." in parts.hostname and parts.username is None else ""


def _host(url: str) -> str:
    return (urlparse(url).hostname or "").lower().removeprefix("www.")


def _load(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


@lru_cache(maxsize=4)
def _checked(root: Path) -> tuple[dict, dict, dict, dict, frozenset]:
    data = _load(root / "parishes" / "parish_links.json")
    return (*(data.get(k) or {} for k in ("gone", "better", "dioceses", "no_parish_pages")), frozenset(data.get("village") or ()))


@lru_cache(maxsize=4)
def _facebooks(root: Path) -> dict:
    return _load(root / "parishes" / "found_facebook.json").get("parishes") or {}


@lru_cache(maxsize=4)
def _found(root: Path) -> dict:
    return _load(root / "parishes" / "found_websites.json").get("parishes") or {}


@lru_cache(maxsize=64)
def _contacts(root: Path, folder: str) -> dict:
    for name in (f"{folder}_diocese_contacts.json", f"{folder}_contacts.json"):
        if data := _load(root / "parishes" / name):
            return data
    return {}


def _recipe(root: Path, folder: str, key: str) -> dict:
    return _load(root / "parishes" / "recipes" / folder / f"{key}.json")


def _mine(root: Path, folder: str, key: str) -> str:
    """The key of the parish of that name in this diocese: Donaghmore in Armagh is "donaghmorearmagh", "donaghmore" is Dromore's."""
    recipes = root / "parishes" / "recipes"
    if (recipes / folder / f"{key}.json").is_file() or not any(recipes.glob(f"*/{key}.json")):
        return key
    return key + folder.replace("_", "")


def is_lasting(url: str) -> bool:
    """True for a link that hands over the newest paper itself, the same link every week: /bulletin/raphoe/drumholm-parish."""
    return bool(_RAPHOE_OWN.search(url or "")) and "drive.google" not in url


def place(folder: str, key: str, url: object, *, root: Path = ROOT) -> tuple[str, str] | None:
    """(kind, address) for one address of a parish; None when a reader should not be sent there."""
    if not (url := _http(url)):
        return None
    gone, better, _, empty, villages = _checked(root)
    site = "site"
    url = better.get(url) or re.sub(r"([?&])format=json(?=&|$)&?", r"\1", url).rstrip("?&")
    host, path = _host(url), unquote(urlparse(url).path)
    if folder == "raphoe" and _RAPHOE_OWN.search(url):
        return "newsletter", url  # the Raphoe parishes' own lasting links: each week's newsletter is put there
    if _WEBCAMS.search(host):
        return ("webcam", url) if path.strip("/") and not _FILE.search(url) and "/wp-content/" not in path else None
    if host in gone or _NOWHERE.search(host) or disproved_parish_origin(key, url) or not_a_parish_site(url):
        return None
    if host.endswith("facebook.com"):
        if _NOT_A_PAGE.match(path):
            return None
        return None if re.search(r"diocese|catholicbishops|facebook\.com/downandconnor/?$", url, re.I) else ("facebook", url)  # the diocese's own page is not the parish's
    if is_social_url(url):
        return None
    if is_directory_url(url) or _DIOCESE_HOST.search(host):
        return None if host in empty or (_DIOCESE_FRONT.match(path) and not urlparse(url).query) else ("diocese", url)
    if host in villages:
        site = "village"
    if _FILE.search(url) or "/wp-json/" in path or (_ONE_ISSUE.search(path) and _NEWSLETTER.search(path)):
        return None if host in _FOR_MANY else (site, f"{urlparse(url).scheme}://{urlparse(url).netloc}/")  # one week's paper: the website it is on
    if _NEWSLETTER.search(path) or _NEWSLETTER.search(unquote(urlparse(url).query)):
        return "newsletter", url
    return None if host in _FOR_MANY else (site, url)


def _says_its_name(url: str, key: str) -> bool:
    """True for an address with the parish's own name in it: glanmireparish.ie, stanthonyscraigavon.org/moyravertyparish."""
    name = re.sub(r"parishof|parish", "", _squash(key))
    return len(name) > 3 and name in _squash(_host(url) + unquote(urlparse(url).path))


def links(folder: str, key: str, row: dict | None = None, *, root: Path = ROOT) -> list[tuple[str, str]]:
    """[(kind, address)] for a parish, the best kind first; one address of each kind at most."""
    if (mine := _mine(root, folder, key)) != key:
        key, row = mine, None
    recipe, contact = _recipe(root, folder, key), _contacts(root, folder).get(key) or {}
    said = [recipe.get("start_url"), recipe.get("website"), (_found(root).get(key) or {}).get("website"), contact.get("website"), (row or {}).get("url"),
            *(step.get("url") for step in recipe.get("steps") or [] if isinstance(step, dict)), recipe.get("facebook"), contact.get("facebook"), (_facebooks(root).get(key) or {}).get("facebook")]
    out: dict[str, str] = {}
    for n, url in enumerate(said):
        kind, at = place(folder, key, url, root=root) or ("", "")
        if kind and (kind != "webcam" or (n == 0 and not recipe.get("skip"))):  # a webcam alone has no newsletter
            # Desertmartin's newsletter is on Ballinascreen's website, but it has one of its own.
            if kind == "site" and kind in out and _says_its_name(at, key) and not _says_its_name(out[kind], key) \
                    and (_host(at) != _host(out[kind]) or not urlparse(out[kind]).path.strip("/")):
                out[kind] = at
            out.setdefault(kind, at)
    if not out and (front := _checked(root)[2].get(folder)):
        out["front"] = front
    return [(kind, out[kind]) for kind in KINDS if kind in out]


def shared_newsletter(folder: str, key: str, *, root: Path = ROOT) -> str:
    """The key of the parish, in the same diocese, whose newsletter is this parish's as well; '' when it has its own or none."""
    recipe = _recipe(root, folder, key)
    other = next((str(recipe[f]).strip() for f in ("alias_of", "shared_with", "duplicate_of") if isinstance(recipe.get(f), str) and recipe[f].strip()), "")
    other = other or ALIAS_TO_CANONICAL.get(key, "")
    return other if other != key and (root / "parishes" / "recipes" / folder / f"{other}.json").is_file() else ""


@lru_cache(maxsize=4)
def _neighbours(root: Path) -> dict:
    return _load(root / "parishes" / "neighbour_newsletters.json").get("parishes") or {}


def _squash(text: str) -> str:
    flat = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)).lower().replace("&", "and")
    return re.sub(r"[^a-z0-9]+", "", flat)


def _read_pair(folder: str, key: str, name: str, pages: Path, how: str, root: Path) -> str:
    """The neighbour of a pair found by reading (parishes/neighbour_newsletters.json), while its newsletter still names the parish."""
    row = _neighbours(root).get(f"{folder}/{key}") or {}
    other = str(row.get("in") or "")
    page = pages / folder / f"{other}.html"
    if not other or row.get("how") != how or date.today().isoformat() > str(row.get("until") or "9999") or not page.is_file():
        return ""
    text = _squash(html.unescape(re.sub(r"(?s)<(style|script)\b.*?</\1>|<[^>]+>", " ", page.read_text(encoding="utf-8", errors="ignore"))))
    said = [part for part in (_squash(p) for p in re.split(r"\s*(?:&|/|,|\band\b|\(| - )\s*", row.get("named") or name)) if len(part) > 3]
    return other if any(part in text for part in said) else ""


def newsletter_with(folder: str, key: str, name: str, pages: Path, *, root: Path = ROOT) -> str:
    """The key of the neighbour whose newsletter is this parish's too; '' when there is none.

    pages: the folder of parish pages of the site being made. A joint newsletter that a recipe tells of is always so.
    """
    return shared_newsletter(folder, key, root=root) or _read_pair(folder, key, name, pages, "joint", root)


def shares_with(folder: str, key: str, *, root: Path = ROOT) -> str:
    """The same, whether that newsletter is on the site this week or not."""
    row = _neighbours(root).get(f"{folder}/{key}") or {}
    return shared_newsletter(folder, key, root=root) or (str(row.get("in") or "") if row.get("how") == "joint" else "")


def times_with(folder: str, key: str, name: str, pages: Path, *, root: Path = ROOT) -> str:
    """The key of the neighbour whose newsletter prints this parish's Mass times beside its own; '' when there is none."""
    return _read_pair(folder, key, name, pages, "times", root)


_DAY_ADDED = re.compile(r"([?&])bulletin_date=\d{4}-\d\d-\d\d(?:&|$)")


def original(row: dict) -> str:
    """The address of the very file or page a parish's newsletter was taken from, as a reader can open it; '' when there is none."""
    url = _http(row.get("url"))
    url = _DAY_ADDED.sub(lambda m: m[1], url).rstrip("?&")
    if m := re.search(r"drive\.(?:usercontent\.)?google\.com/(?:download|uc)\?(?:[^#]*&)?id=([\w-]{20,})", url):
        return f"https://drive.google.com/file/d/{m[1]}/view"
    return "" if _host(url) == "malinparish.ie" else url
