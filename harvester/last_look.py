"""A last look for a parish that came back empty: where its newsletters stood before, then its own website.

Every parish has instructions of its own (parishes/recipes), and one changed page breaks them: asked on 23/12/2026 for the
newsletters of 20/12 that we have, the harvest found 429 of 495. This is a second way in, the same for every parish, by
plain requests. It remembers the addresses of the last ten Sundays (parishes/where_found.json) and puts this Sunday's date
in them; then it reads the parish's newsletter page, its front page and, on WordPress, its list of new files.

It only ever fills an empty place, and only with a paper that shows that it is this Sunday's. It says who it is, and a
website that refuses it is left alone.
"""
from __future__ import annotations

import html
import json
import re
import ssl
import threading
import time
import unicodedata
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, wait
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urljoin, urlparse
from urllib.request import Request, urlopen

from harvester import human_check, paper_marks
from harvester.config import OUR_NAME

_ONE_READER = threading.Lock()  # websites are asked side by side, papers are read one by one: PyMuPDF is not made for threads
WHERE_FOUND = Path(__file__).resolve().parent.parent / "parishes" / "where_found.json"

_LONG = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")
_MONTH = "january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sept|sep|oct|nov|dec"
_GAP = r"(?:%20|[\s_.,+-])*"
# "20th-December-2026", "December-20th-2026", "20.12.2026", "20-12-26", "2026-12-20", "20261220", "201226", "20122026", ...
_FORMS = tuple(re.compile(p, re.I) for p in (
    rf"(?<!\d)(?P<d>\d{{1,2}})(?P<o>st|nd|rd|th)?(?P<g1>{_GAP}(?:of{_GAP})?)(?P<m>{_MONTH})(?![a-z])(?:(?P<g2>{_GAP})(?P<y>20\d\d|\d\d)(?!\d))?",
    rf"(?<![a-z])(?P<m>{_MONTH})(?P<g1>{_GAP})(?P<d>\d{{1,2}})(?P<o>st|nd|rd|th)?(?!\d)(?:(?P<g2>{_GAP})(?P<y>20\d\d|\d\d)(?!\d))?",
    r"(?<!\d)(?P<d>\d{1,2})(?P<g1>[.\-_ ])(?P<n>\d{1,2})(?P<g2>[.\-_ ])(?P<y>20\d\d|\d\d)(?!\d)",
    r"(?<!\d)(?P<y>20\d\d)(?P<g1>[.\-_ ]?)(?P<n>0\d|1[0-2])(?P<g2>[.\-_ ]?)(?P<d>[0-3]\d)(?!\d)",
    r"(?<!\d)(?P<d>[0-3]\d)(?P<n>0\d|1[0-2])(?P<y>20\d\d|\d\d)(?!\d)",
    # "26-12-20", "261220" (year first), "12-20-2026", "12.20.26" (month first)
    r"(?<!\d)(?P<y>\d\d)(?P<g1>[.\-_ ]?)(?P<n>0\d|1[0-2])(?P<g2>[.\-_ ]?)(?P<d>[0-3]\d)(?!\d)",
    r"(?<!\d)(?P<n>\d{1,2})(?P<g1>[.\-_ ])(?P<d>\d{1,2})(?P<g2>[.\-_ ])(?P<y>20\d\d|\d\d)(?!\d)",
))


def _ordinal(day: int) -> str:
    return "th" if 10 <= day % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")


def _like(sample: str, word: str) -> str:
    """*word* as long and as capital as *sample*: "Dec" -> "Jan", "DECEMBER" -> "JANUARY", "sept" -> "oct"."""
    word = word if sample.lower() in _LONG and len(sample) > 3 else word[:3]
    return word.upper() if sample.isupper() else word.lower() if sample.islower() else word.capitalize()


def _moved(match: re.Match, week: date, target: date) -> str | None:
    """The date in *match*, if it is of *week*, written the same way for *target*."""
    parts = match.groupdict()
    month = _LONG.index(next(m for m in _LONG if m[:3] == parts["m"][:3].lower())) + 1 if parts.get("m") else int(parts["n"])
    year = int(parts["y"]) if parts.get("y") else None
    for y in [year if year > 99 else 2000 + year] if year is not None else [week.year, week.year - 1, week.year + 1]:
        try:
            day = date(y, month, int(parts["d"]))
        except ValueError:
            continue
        if -6 <= (day - week).days <= 1:
            new = target + (day - week)
            break
    else:
        return None
    out = match[0]
    changes = []
    for name, value in (("d", f"{new.day:02d}" if len(parts["d"]) == 2 and (parts["d"][0] == "0" or not parts.get("m")) else str(new.day)),
                        ("o", _ordinal(new.day) if parts.get("o") else None), ("m", _like(parts["m"], _LONG[new.month - 1]) if parts.get("m") else None),
                        ("n", f"{new.month:02d}" if parts.get("n") and len(parts["n"]) == 2 else str(new.month) if parts.get("n") else None),
                        ("y", None if year is None else str(new.year) if year > 99 else f"{new.year % 100:02d}")):
        if value is not None:
            changes.append((match.start(name) - match.start(), match.end(name) - match.start(), value.upper() if name == "o" and parts["o"].isupper() else value))
    for start, end, value in sorted(changes, reverse=True):
        out = out[:start] + value + out[end:]
    return out


def next_addresses(url: str, week: date, target: date) -> list[str]:
    """The addresses that this Sunday's paper would have, going by where the one of *week* stood."""
    address = unquote(url.split("?bulletin_date=")[0].split("&bulletin_date=")[0])
    parsed = urlparse(address)
    head, _, tail = address.partition(parsed.netloc)
    folder = re.compile(r"/(20\d\d)/(0[1-9]|1[0-2])/")
    path, kept = tail, []

    def hide(match: re.Match) -> str:  # the upload folder is changed apart from the date
        kept.append(match[0])
        return "/\x00/"
    path = folder.sub(hide, path)
    changed = path
    for form in _FORMS:  # one name can hold it twice: "Bulletin_20th_December_2026[2026-12-20].pdf"
        changed = form.sub(lambda m: _moved(m, week, target) or m[0], changed)
    if changed == path:
        return []
    this, following = week.isocalendar()[1], target.isocalendar()[1]  # "parish_notes_wk51_-_17.12.26.pdf", "46-Sunday-15th-November.pdf"
    changed = re.sub(rf"((?:wk|week)[\s_.-]*|/){this}(?=[\s_.-])", rf"\g<1>{following}", changed, flags=re.I)
    out = []
    for month in dict.fromkeys((target + timedelta(days=n)).replace(day=1) for n in (0, -5, 3)):
        new = changed
        for old in kept:
            same = folder.fullmatch(old)
            recent = abs((date(int(same[1]), int(same[2]), 1) - week.replace(day=1)).days) < 45
            new = new.replace("/\x00/", f"/{month:%Y/%m}/" if recent else old, 1)
        for name in (new, re.sub(r"(?:-\d)?(-scaled|_compressed)?(\.\w{3,4})$", r"\1\2", new), re.sub(r"(\.\w{3,4})$", r"-1\1", new)):
            whole = head + parsed.netloc + quote(name, safe="/:?=&%()',;~!*+@$")
            if whole not in out:
                out.append(whole)
    return out


# ── What a parish's website offers ──────────────────────────────────────

_NEWS = re.compile(r"news\s*-?_?letter|bulletin|nuacht|notices?\b|parish[\s_-]*news|sunday[\s_-]*sheet|leaflet|notes\b", re.I)
_NOT_NEWS = re.compile(
    r"safeguard|child[\s_-]*protection|policy|privacy|gdpr|cookie|annual[\s_-]*report|accounts|statement|standing[\s_-]*order|\bform\b|"
    r"application|consent|synod|pastoral[\s_-]*plan|gift[\s_-]*aid|donat|envelope|wedding|baptism|rota|missalette|thought[\s_-]*for|"
    r"kids|children|colou?ring|logo|banner|header|\bicon|avatar|thumb|poster|raffle|lotto|\bdues\b|concert|carol|\bmessage\b|reflection", re.I)
_FILE = re.compile(r"\.(pdf|docx?|rtf|jpe?g|png|webp)(?:$|[?#])", re.I)
_LINK = re.compile(r"<a\b[^>]{0,2000}?href\s*=\s*[\"']([^\"']+)[\"'][^>]*>(.{0,3000}?)</a>", re.I | re.S)
_FRAME = re.compile(r"<(?:iframe|embed|object|img|source)\b[^>]*?(?:data-src|data-lazy-src|src|data)\s*=\s*[\"']([^\"']+)[\"'][^>]*>", re.I)
_DOWNLOAD = re.compile(r"data-downloadurl\s*=\s*[\"']([^\"']+)[\"']", re.I)  # WordPress Download Manager: its button links to "#"
_IN_CODE = re.compile(r"https?:(?:\\?/){2}(?:[^\s\"'<>()\\]|\\/){1,400}?\.(?:pdf|docx?|rtf)(?=[\"'\\?&<\s])", re.I)
_DRIVE = re.compile(r"(?:drive|docs)\.google\.com/(?:file/d/|open\?id=|uc\?(?:[^\"']*&)?id=|document/d/)([\w-]{20,})")


@dataclass
class Offer:
    url: str
    words: str
    kind: str       # file, picture or page
    score: int
    guessed: bool = False
    news: bool = False  # the link, its name or the page it stands on is called newsletter
    ours: bool = False  # it stands on the parish's own page, wherever the file itself is kept

    @property
    def said(self) -> str:
        return f"{self.words} newsletter" if self.news else self.words


@dataclass
class Look:
    """One parish's visit: what was asked, what was offered, and what came of it."""
    url: str = ""
    file: Path | None = None
    why: str = ""
    page: str = ""                 # a newsletter that is a web page: to be printed by the browser
    said: str = ""                 # what the website calls that page
    ours: bool = False             # and that page is this parish's
    met_ours: Path | None = None   # the paper we have already, still offered as the newest
    asked: list[str] = field(default_factory=list)
    turned_down: list[str] = field(default_factory=list)  # papers that did not show that they are this Sunday's

    def story(self) -> str:
        """For the log: what was asked and what came back, so that "nothing found" can be checked."""
        answers = Counter(line.split(" ")[0].rstrip(":") for line in self.asked)
        said = ", ".join(f"{n} x {answer}" for answer, n in answers.most_common(5)) or "nobody to ask"
        return f"nothing for this Sunday ({said})" + (f"; not proved: {' '.join(self.turned_down[:3])}" if self.turned_down else "")


def plain_get(url: str, cap: int = 2_000_000) -> tuple[int, str, bytes, str]:
    """(status, type, body, final address) for a plain, honest request; a broken certificate is read past, as the harvest does."""
    request = Request(quote(url, safe=":/?&=#%+~,;@!$'()*[]"), headers={"User-Agent": OUR_NAME, "Accept": "*/*"})
    for context in (None, ssl._create_unverified_context()):
        try:
            with urlopen(request, timeout=25, context=context) as r:
                return r.status, r.headers.get("Content-Type", ""), r.read(cap), r.geturl()
        except HTTPError as exc:
            return exc.code, "", exc.read(20_000), url  # "Just a moment..." comes with a 403 or a 503
        except URLError as exc:
            if context is not None or not isinstance(exc.reason, ssl.SSLError):
                raise
    return 0, "", b"", url


def shape(url: str) -> str:
    """"Newsletter-20th-December-2026-1.pdf" -> "newsletter-#": the name without its numbers, months and extension."""
    name = unquote(urlparse(url).path).rstrip("/").rsplit("/", 1)[-1].lower()
    name = re.sub(rf"\.\w{{3,4}}$|(?<![a-z])(?:{_MONTH})(?![a-z])|(?<=\d)(?:st|nd|rd|th)|\d+", "#", name)
    return re.sub(r"[#\s_.+-]+", "#", name)


def links_on(body: str, base: str) -> list[tuple[str, str]]:
    """(address, words) of everything a page links to, shows or names in its code. The newest thing usually stands first."""
    text = lambda t: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).strip()  # noqa: E731
    out = [(m[1], text(m[2]) or text(" ".join(re.findall(r"(?:title|aria-label|alt)\s*=\s*[\"']([^\"']+)", m[0], re.I)))) for m in _LINK.finditer(body)]
    out += [(m[1], " ".join(re.findall(r"(?:alt|title)\s*=\s*[\"']([^\"']+)", m[0], re.I))) for m in _FRAME.finditer(body)]
    out += [(m[1], "") for m in _DOWNLOAD.finditer(body)]
    out += [(m[0].replace("\\/", "/"), "") for m in _IN_CODE.finditer(body)]
    if m := re.search(r"<base\b[^>]{0,300}?href\s*=\s*[\"']([^\"']+)", body, re.I):  # Malahide: every link is meant from there
        base = urljoin(base, html.unescape(m[1]))
    done, whole = set(), []
    for href, words in out:
        href = html.unescape(href.strip())
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:", "data:")):
            continue
        address = urljoin(base, href)
        for inner in re.findall(r"[?&](?:file|url|src|pdf)=([^&]+)", address):  # a viewer names the real file
            if _FILE.search(unquote(inner)):
                address = urljoin(base, unquote(inner))
        if m := _DRIVE.search(address):
            address = f"https://drive.google.com/uc?export=download&id={m[1]}" if "document/d/" not in address else f"https://docs.google.com/document/d/{m[1]}/export?format=pdf"
        address = address.split("#")[0]
        if urlparse(address).scheme in ("http", "https") and address not in done:
            done.add(address)
            whole.append((address, words[:160]))
    return whole


_FEAST = r"(?:most\s+)?(?:holy\s+family|christ\s+the\s+king|(?:holy\s+)?trinity|corpus\s+christi)"
_NAMED_FOR_IT = re.compile(rf"\b(?:church|parish|chapel|oratory|school)\s+of\s+(?:the\s+)?{_FEAST}\b|\b{_FEAST}\s+(?:r\.?c\.?\s+|catholic\s+|pastoral\s+)*"
                           r"(?:church|parish|chapel|cathedral|school|n\.?s\b|hall|centre|convent|college|newsletter|bulletin|webcam|office)", re.I)


def withoutnames_parish(text: str, parish: str = "") -> str:
    """The text without the feasts that are only the name of a church: "Holy Family Parish Newsletter" does not name 27/12/2026."""
    text = _NAMED_FOR_IT.sub(" ", re.sub(r"[_+-]|%20", " ", text))
    for feast in re.findall(_FEAST, parish, re.I):
        text = re.sub(rf"\b{feast}\b", " ", text, flags=re.I)
    return text


_SPAN = re.compile(rf"(?<!\d)(\d{{1,2}})(?:st|nd|rd|th)?\s*({_MONTH})?\s*(20\d\d)?\s*(?:to|until|-|\u2013|&)\s*(\d{{1,2}})(?:st|nd|rd|th)?\s*({_MONTH})\s*(20\d\d)?(?!\d)", re.I)


def _spans(text: str, target: date) -> bool:
    """"19 December 2026 to 11 January 2027": is *target* one of those days?"""
    month = lambda word: next(n for n, name in enumerate(_LONG, 1) if name[:3] == word[:3].lower())  # noqa: E731
    for m in _SPAN.finditer(text):
        for year in [int(m[6])] if m[6] else [target.year, target.year + 1]:
            try:
                last = date(year, month(m[5]), int(m[4]))
                first = date(year, month(m[2] or m[5]), int(m[1]))
                first = first if first <= last else first.replace(year=year - 1)
            except ValueError:
                continue
            if first <= target <= last and (last - first).days <= 35:
                return True
    return False


def day_named(text: str, target: date, url: str = "", parish: str = "") -> date | None:
    """The Sunday or other day that a link's words or name give, or None."""
    from harvester.bulletin_freshness import range_covering_target
    from harvester.keep_this_week import _dates_with_a_year
    from harvester.liturgical import church_sundays_named, is_church_sunday, liturgical_date_from_text
    from harvester.site_discovery import date_from_label
    from harvester.utils import _irish_month_date

    spaced = re.sub(r"[_+]|%20", " ", unquote(text))
    if range_covering_target(text, target) or _spans(spaced, target) or _spans(spaced.replace("-", " "), target):
        return target
    sundays = withoutnames_parish(spaced, parish)
    found = date_from_label(spaced, target, url) or liturgical_date_from_text(sundays, target.year) or _irish_month_date(spaced)
    if found is None and (exact := _dates_with_a_year(spaced)):  # 27/12/2026
        found = min(exact, key=lambda day: abs((day - target).days))
    if found is None:  # "newsletter-fourth-sunday-in-advent"
        near = sorted((target + timedelta(days=7 * n) for n in range(-8, 9)), key=lambda day: abs((day - target).days))
        found = next((day for named in church_sundays_named(sundays) for day in near if is_church_sunday(named, day)), None)
    return found


def offers_on(links: list[tuple[str, str]], target: date, shapes: set[str], news_page: bool, posted: dict[str, date] | None = None, ours: bool = False, parish: str = "") -> list[Offer]:
    """The links that can be this Sunday's newsletter, the likeliest first."""
    out = []
    for url, words in links:
        name = unquote(urlparse(url).path).rstrip("/").rsplit("/", 1)[-1]
        extension = _FILE.search(url)
        kind = "file" if re.search(r"(?:drive|docs)\.google\.com/|[?&]wpdmdl=\d", url) or (extension and extension[1].lower() in ("pdf", "doc", "docx", "rtf")) else "picture" if extension else "page"
        day = day_named(words, target, url, parish) or day_named(name, target, url, parish)
        near = day is not None and target - timedelta(days=2) <= day <= target + timedelta(days=6)
        if day is not None and not near:
            continue
        said = f"{words} {name}"
        if _NOT_NEWS.search(said) and not _NEWS.search(said):
            continue
        news, same = bool(_NEWS.search(f"{said} {urlparse(url).path}")), shape(url) in shapes and len(shape(url)) > 1
        up = (posted or {}).get(url)
        fresh = up is not None and up > target - timedelta(days=7)
        if up is not None and not fresh and not near:
            continue
        score = (60 if day == target else 45 if near else 0) + 25 * same + 20 * news + 15 * fresh + 20 * (news_page and kind != "page")
        least = {"file": 20, "picture": 40, "page": 60}[kind]  # 40: named as last week's was, and put up this week (Wexford's page01-2.jpg)
        if score >= least:
            out.append(Offer(url, words, kind, score, news=news or same or news_page, ours=ours))
    return sorted(out, key=lambda offer: -offer.score)


def _host(url: str) -> str:
    return (urlparse(url).hostname or "").lower().removeprefix("www.")


# Websites that carry the newsletters of many parishes: there only a parish's own page and its next address count.
_MANY = frozenset("""churchservices.tv churchservices.ie churchmedia.tv churchtv.ie mcnmedia.tv mcn.live ipcamlive.com webcamsireland.ie drive.google.com
    docs.google.com sites.google.com google.com d3gxiup807zlof.cloudfront.net img1.wsimg.com filesusr.com parishpress.ie parishpress.net
    clonfertgalway.ie downandconnor.org onefaith.ie mayo.ie""".split())
# Where a parish without room of its own keeps its files, or its blog. What its page links to there is its own.
_STORE = re.compile(r"(?:^|\.)(?:(?:drive|docs|sites)\.google|storage\.googleapis|drive\.usercontent\.google|googleusercontent|squarespace(?:-cdn)?|wixstatic|filesusr|wsimg|editmysite|"
                    r"cloudfront|amazonaws|dropbox(?:usercontent)?|1drv|sharepoint|onedrive\.live|leadconnectorhq|filesafe|mcusercontent|campaign-archive|blogspot|wordpress|weebly|wixsite)"
                    r"\.(?:com|net|ms|space|ie|co\.uk)$", re.I)
_PARISH_PAGE = re.compile(r"/parish[\w-]*/(?:[^/?]+|\?\w)", re.I)  # /parish/moyvane/, /parishes/?parishID=32, not /map-of-parishes


def of_many(url: str) -> bool:
    from harvester.site_discovery import is_directory_url, is_social_url

    host = _host(url)
    return host in _MANY or any(host.endswith("." + many) for many in _MANY) or is_directory_url(url) or is_social_url(url)


_ANY_PAPER = frozenset("""newsletter news bulletin parish sunday weekly week of the in for and st nd rd th advent lent easter christmas ordinary time year holy family
    first second third fourth fifth copy scaled compressed final web page current download image img pdf new""".split())


_SAYS_NOBODY = _ANY_PAPER | frozenset("""newsletters bulletins missalette leaflet parishes church churches catholic pastoral area unit cluster grouping team diocese irish english polish
    january february march april june july august september october november december sept monday tuesday wednesday thursday friday saturday weekend vigil feast solemnity epiphany baptism
    lord christ king nativity stephens stephen eucharist masses mass intentions times notices notice schedule schedules dates date message this these next last latest current click here read
    view open download downloads downloaded file files document documents pages print printable version online edition issue number link full text large double from with your ours please more
    available today monthly archive archives previous past item items updated update revised attachment images scan scanned colour color website preview edit sharing share uploads upload
    content static assets media fill crop nebula blobby storage securesc docs drive live west east north south central welcome weekly family weeks todays export nuachtlitir nuacht
    pentecost ascension assumption palm immaculate conception corpus christi trinity annunciation saints souls morning evening night midnight nollaig nollag domhnach aifreann aifrinn docx html aspx jpeg jfif webp index orig small auto quality avif greyscale
    grayscale cycle ahead sundays notes parishnews noticeboard newsboard board booklet curr main home site link post posts category printing""".split())


def _plain(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", re.sub("['\u2019\u2018`\u00b4]", "", text.lower())).encode("ascii", "ignore").decode())


def says_another(words: str, parish: str) -> bool:
    """Do a link's words or an address name somebody who is not this parish? "Bunbeg Parish Newsletter", "bunbegparish"."""
    own = sorted((word for word in _plain(parish).split() if len(word) > 2), key=len, reverse=True)
    for word in _plain(re.sub(r"(?<=/d/)[\w-]{20,}", " ", words)).split():
        if len(word) > 3 and word not in _SAYS_NOBODY and not re.search(r"\d|^[a-f]+$", word):  # "174ccb44f1644170a9", "beef": a number, not a name
            if any(len(known) > 4 and known in word for known in own):  # "stmarysnavan"
                continue
            for known in (*own, "newsletter", "bulletin", "parish", "church", "catholic", "saint"):
                word = word.replace(known, "")
            if len(word) > 3 and word not in _SAYS_NOBODY:
                return True
    return False


def says_whose(name: str) -> bool:
    """Does a paper's name say more than "newsletter" and a date? "rath#", "wgh#", "ardfertnewsletter#"."""
    return any(len(word) > 1 and word not in _ANY_PAPER for word in name.split("#"))


def neighbours(known: dict[str, dict[str, str]]) -> dict[str, dict[str, str]]:
    """{website: {parish: the name of its newest paper}} where one website carries different papers of several parishes."""
    on: dict[str, dict[str, str]] = {}
    for key, trail in known.items():
        if trail:
            newest = trail[max(trail)]
            on.setdefault(_host(newest), {})[key] = newest
    return {host: {key: shape(url) for key, url in there.items()} for host, there in on.items() if len(set(there.values())) > 1}


def _json_rows(got) -> list[dict]:
    try:
        rows = json.loads(got[1].decode("utf-8", "ignore")) if got else []
    except ValueError:
        return []
    return [row for row in rows if isinstance(row, dict)] if isinstance(rows, list) else []


def _title(row: dict) -> str:
    title = row.get("title")
    return html.unescape(str(title.get("rendered") if isinstance(title, dict) else title or ""))


def _day(stamp) -> date | None:
    try:
        return date.fromisoformat(str(stamp or "")[:10])
    except ValueError:
        return None


# ── One parish ──────────────────────────────────────────────────────────

def _as_pdf(blobs: list[bytes], dest: Path) -> bool:
    """One file, or the pictures of its pages, saved as a PDF."""
    import pymupdf

    from harvester.site_discovery import _docx_to_pdf, _image_to_pdf

    pages = []
    for blob in blobs:
        if blob[:5] == b"%PDF-":
            pages.append(blob)
        elif blob[:2] == b"PK" or blob[:4] == b"\xd0\xcf\x11\xe0" or blob[:5] == b"{\\rtf":
            pages.append(_docx_to_pdf(blob))
        elif blob[:3] == b"\xff\xd8\xff" or blob[:8] == b"\x89PNG\r\n\x1a\n" or blob[:4] == b"RIFF":
            pages.append(_image_to_pdf(blob))
    pages = [page for page in pages if page]
    if not pages:
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    if len(pages) == 1:
        dest.write_bytes(pages[0])
        return True
    with pymupdf.open() as whole:
        for page in pages:
            with pymupdf.open(stream=page, filetype="pdf") as part:
                whole.insert_pdf(part)
        whole.save(dest)
    return True


_PAGE_NUMBER = re.compile(r"((?:page|pg)[-_ ]?0*|[-_ ]p0*|[-_]0*)([1-8])(?=(?:-\d)?(?:-scaled|-\d+x\d+)?\.\w{3,4}$|[-_][^/]*\.\w{3,4}$)", re.I)


def page_series(url: str, offered) -> list[str]:
    """A newsletter put up as pictures: the addresses of its pages in order, going by the ones on offer."""
    name = url.rsplit("/", 1)[-1]
    for match in _PAGE_NUMBER.finditer(name):
        number = lambda n: url[:len(url) - len(name)] + name[:match.start(2)] + str(n) + name[match.end(2):]  # noqa: E731, B023
        there = [number(n) for n in range(1, 9) if number(n) in offered or number(n) == url]
        if len(there) > 1:
            return there
    return [url]


def names_parish(head: str, parish: str) -> bool:
    """Does the head of the paper give this parish's name? "MOYVANE PARISH NEWSLETTER"."""
    plain = lambda text: re.sub(r"[^a-z]+", " ", _plain(text))  # noqa: E731
    wanted, said = [word for word in plain(parish).split() if len(word) > 4 and word not in ("parish", "saint", "church", "cathedral", "upper", "lower")], f" {plain(head)} "
    if not re.search(r"parish|parois", said) and any(re.search(rf" {word} (?:dioces|deois)| (?:diocese|deoise?) (?:of |na |an )?{word} ", said) for word in wanted):
        return False  # "Killala-Diocese-Newsletter-27-12-2026.pdf" is not the parish of Killala's
    return bool(wanted) and all(f" {word} " in said for word in wanted)


_MASS = re.compile(r"\bmass(?:es)?\b|\baif(?:reann|rinn|reannta)\b|\beucharist|\bliturg", re.I)


# The Sunday leaflet with the readings (Ballyfermot, 23/12/2026). Not one of the 551 newsletters of 20/12/2026 has these words.
_MASS_LEAFLET = re.compile(r"concordat cum originali|roman missal,? ?(?:\u00a9|\(c\)|copyright)|international commission on english in the liturgy", re.I)


def _is_a_newsletter(text: str, typed: bool, called: bool) -> bool:
    """Newsletter words enough? Of 495 typed newsletters of 20/12/2026 all but eight have five different ones and a Mass; a concert
    poster or a bishop's Christmas message with the right date on it has two or three."""
    from harvester.keep_this_week import _PAPER_WORDS_RE

    different = {word.lower() for word in _PAPER_WORDS_RE.findall(text)}
    irish = bool(re.search(r"\baif(?:reann|rinn|reannta)\b", text, re.I))
    return bool(_MASS.search(text)) and len(different) >= (3 if irish else 5 if typed and not called else 4)


def headed_for_another(head: str, parish: str) -> bool:
    """"BUNBEG PARISH NEWSLETTER", "The Parish of Bunbeg" at the head of the paper."""
    word = r"[^\W\d_][\w'’.]*[\s,&-]+"
    return any(says_another(m[1] or m[2], parish) for m in
               re.finditer(rf"(?i)((?:{word}){{1,4}})(?:catholic )?parish(?:es)? (?:newsletter|bulletin|news|notes|link|leaflet)|\bparish(?:es)? of (?:the )?((?:{word}){{1,3}})", f"{head} "))


def _same_series(url: str, last_url: str) -> bool:
    """The same folder, the same name but for the date: "/uploads/2026/12/newsletter-27-12.pdf" after "/uploads/2026/11/newsletter-29-11.pdf"."""
    folder = lambda u: re.sub(r"\d+", "#", unquote(urlparse(u).path).lower().rpartition("/")[0])  # noqa: E731
    return bool(last_url) and _host(url) == _host(last_url) and shape(url) == shape(last_url) and folder(url) == folder(last_url)


def proof(pdf: Path, url: str, target: date, last: Path | None, last_url: str, own_site: bool, said: str = "", named: bool = True, parish: str = "", key: str = "") -> str:
    """What shows that *pdf* is this Sunday's newsletter of this parish, or "".

    Stricter than the harvest, for nobody pointed us to it. Above all it must carry the marks of this parish's newsletter (paper_marks.py)
    or its name. For a parish that we never had one of, *own_site* counts: it is where this parish keeps its papers. *said*: what the
    website calls it. *named*: the name in the address
    is the website's own, not one that we made up for a website that takes any name. Typed words must give a day of this
    weekend or of the week after it, whatever the address says.
    """
    from harvester import keep_this_week as kw
    from harvester.bulletin_freshness import range_covering_target, read_pdf_page_texts, saved_bulletin_issue_date, week_window
    from harvester.liturgical import church_sundays_named, is_church_sunday
    from harvester.replay import _is_non_bulletin_url
    from harvester.report import _pdf_error_page_reason

    if _is_non_bulletin_url(url) or _pdf_error_page_reason(pdf) or kw.is_archive_landing_page(pdf) or kw.picture_without_a_newsletter(pdf):
        return ""
    if not 0 < _pages(pdf) <= 16 or kw.another_document(pdf, url, target, last, last_url):
        return ""
    words = kw._words(pdf)
    typed = len(words) >= 60
    seen = "" if typed else kw._read_picture(pdf)
    if not typed and len(words | set(re.findall(r"[^\W\d_]{3,}", seen.lower()))) < 60:
        return ""  # a blank page, a poster, "Please wait while your request is being verified": of 56 picture newsletters 51 had 175 words
    pages = [*read_pdf_page_texts(pdf), seen]
    text = re.sub(r"\s+", " ", " ".join(pages)).strip()
    name = unquote(urlparse(url).path).rstrip("/").rsplit("/", 1)[-1]
    head, owner = text[:300], paper_marks.whose(text, key) if key else paper_marks.UNKNOWN
    if owner == paper_marks.ANOTHERS or owner == paper_marks.STRANGE and not names_parish(head, parish):
        return ""  # a neighbour's, or something that has nothing of this parish's newsletter in it
    if owner == paper_marks.UNKNOWN and not names_parish(head, parish):  # we never had a newsletter of this parish
        another = bool(parish) and (says_another(said, parish) or headed_for_another(head, parish)
                                    or says_another(unquote(urlparse(url).path), parish) and not _same_series(url, last_url))
        if another or not own_site and not names_parish(name, parish):
            ours = kw._words(last) if last is not None else set()
            if len(ours) < 60 or len(ours & words) < 0.3 * len(ours | words):
                return ""
    as_before = bool(last_url) and shape(url) == shape(last_url)  # "Missalette-20122026.pdf" is Clonmellon's newsletter
    called = as_before or bool(_NEWS.search(f"{said} {name} {text[:600]}"))
    if _MASS_LEAFLET.search(text) and not as_before:
        return ""
    if not _is_a_newsletter(text, typed, called) or _NOT_NEWS.search(name) and not _NEWS.search(name) and not as_before:
        return ""
    start = week_window(target)[0]
    found, _ = saved_bulletin_issue_date(pdf, target=target)
    if found in (target, target - timedelta(days=1)):  # so on all but two of the 416 newsletters of 20/12 that print one
        return "this Sunday's date is printed on it"
    if _pages(pdf) > 8:
        return ""
    front = kw._first_heading_dates(["\n".join(line for line in page.split("\n") if not kw._MASS_INTENTION_RE.search(line)) for page in pages], target)
    if front and (max(front) < start or min(front) > target):  # an old one, or next Sunday's that is up already
        return ""
    sundays, this = church_sundays_named(withoutnames_parish(text, parish)), lambda named: is_church_sunday(named, target)
    first = church_sundays_named(withoutnames_parish(text[:max(400, len(text) * 17 // 20)], parish))[:1]  # not "Older: Third Sunday of Advent" at the foot of a web page
    if first and any(is_church_sunday(first[0], target - timedelta(days=7 * n)) for n in range(1, 9)):
        return ""  # it opens with an earlier Sunday: "Third Sunday of Advent"
    if (head := church_sundays_named(withoutnames_parish(text[:400], parish))) and not any(map(this, head)):
        return ""
    week = [target + timedelta(days=n) for n in range(-1, 9)]
    ahead = {day for day in kw._days_with_their_weekday(text, start)[0] if day in week}
    over = {day for day in kw._days_with_their_weekday(text, start - timedelta(days=21))[0] if day < start}
    also = any(day in week for page in pages for line in page.split("\n") for day in kw._line_dates(line, target)) or any(map(this, sundays))
    weekend = (target, target - timedelta(days=1))
    given = day_named(said, target, url, parish) in weekend or (named and (day_named(name, target, url, parish) in weekend or range_covering_target(name, target)))
    if given and (ahead or not typed or also and len(over) < 3):
        return "its address names this Sunday"
    if called and len(ahead) >= 3 and min(ahead) <= target and not over:
        return "it gives the Masses of this Sunday's week"
    return ""


def _pages(pdf: Path) -> int:
    import pymupdf

    try:
        with pymupdf.open(pdf) as paper:
            return paper.page_count
    except Exception:  # noqa: BLE001 - a broken file is no newsletter
        return 0


def _reads_like_one(body: str, target: date) -> bool:
    """Is the newsletter itself on this web page, or does it only say "will be here shortly"?"""
    from harvester import keep_this_week as kw

    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]*>", " ", re.sub(r"(?is)<(script|style|nav|header|footer)\b.*?</\1>", " ", body))))
    days = [day for day in kw._days_with_their_weekday(text, target - timedelta(days=1))[0] if day <= target + timedelta(days=8)]
    return _is_a_newsletter(text, True, True) and (len(days) >= 2 or len(text) > 2500)


def find(target: date, trail: dict[str, str], starts: list[str], dest: Path, *, own: bool = True, last: Path | None = None, parish: str = "", key: str = "", others=None, elsewhere=frozenset(),
         is_ours=lambda file: False, get=plain_get, seconds: float = 100, pause: float | None = None, look: Look | None = None) -> Look:
    """This Sunday's newsletter of one parish. *trail*: {Sunday: address} of earlier ones; *starts*: pages of its website.

    *own*: the website is not a diocese's or a webcam company's; there only the parish's own page and its next address count.
    *others*: {website: the names of other parishes' papers on it} (Clonfert's twelve, West Cork's five).
    *elsewhere*: the websites of other parishes. A file kept anywhere else (Google Drive, Squarespace) is this parish's when its own page links to it.
    """
    look, others = look or Look(), others or {}
    end = time.monotonic() + seconds
    pause = (1.0 if get is plain_get else 0.0) if pause is None else pause
    shut: set[str] = set()
    before = sorted(trail.items(), reverse=True)
    last_url = before[0][1] if before else ""
    shapes = {shape(url) for _, url in before if _FILE.search(url)}
    tried: set[str] = set()
    offers: dict[str, Offer] = {}
    quiet: dict[str, float] = {}

    def fetch(url: str, cap: int = 2_000_000):
        host = urlparse(url).netloc
        if url in tried or host in shut or human_check.left_alone(url) or time.monotonic() > end:
            return None
        tried.add(url)
        for again in (False, True):
            time.sleep(max(0.0, quiet.get(host, 0.0) - time.monotonic()))  # one question a second for a volunteer's website
            quiet[host] = time.monotonic() + (pause if not again else 3 * pause)
            try:
                status, kind, body, final = get(url, cap)
                break
            except Exception as exc:  # noqa: BLE001 - it hung up on us, or did not answer
                look.asked.append(f"{type(exc).__name__} {url}"[:200])
                if again or time.monotonic() > end:
                    return None
        look.asked.append(f"{status} {url}"[:200])
        if human_check.shown(body):
            human_check.leave_alone(url)
        if status in (401, 403, 429) or human_check.left_alone(url):
            shut.add(host)  # it does not want us: leave it alone
            return None
        return (kind, body, final) if status == 200 and body else None

    def keep(*paper, **said) -> bool:
        nonlocal end
        began = time.monotonic()
        with _ONE_READER:
            good = judge(*paper, **said)
        end += time.monotonic() - began  # a parish's time is for asking its website, not for the queue of scans to be read
        return good

    def judge(blobs: list[bytes], url: str, final: str, said: str = "", named: bool = True, ours: bool = False) -> bool:
        if not _as_pdf(blobs, dest):
            return False
        if is_ours(dest):
            if look.met_ours is None:
                look.met_ours = dest.rename(dest.with_suffix(".ours.pdf"))
            return False
        name = shape(url)
        its_own = trusted(final, ours, f"{said} {unquote(urlparse(url).path)}") or name in shapes and name not in others.get(_host(final), ()) and says_whose(name)
        look.why = proof(dest, url, target, last, last_url, its_own, said, named, parish, key)
        if look.why:
            look.url, look.file = url, dest
            return True
        look.turned_down.append(url[-110:])
        dest.unlink(missing_ok=True)
        return False

    def mine(address: str) -> bool:
        return own and _host(address) in homes and not others.get(_host(address))

    def trusted(address: str, ours: bool, said: str = "") -> bool:
        """On its own website, or in a file store or a blog that its own page leads to. "Our neighbours: Bunbeg Parish Newsletter" is somebody
        else's, wherever it is kept: then the paper itself must read like this parish's."""
        host = _host(address)
        return mine(address) or bool(ours and _STORE.search(host)) and host not in elsewhere and not says_another(f"{said} {_STORE.sub('', host)} {unquote(urlparse(address).path)}", parish)

    def take(url: str, said: str = "", ours: bool = False) -> bool:
        series = page_series(url, offers) if _FILE.search(url) else [url]
        parts = [got for page in series if (got := fetch(page, 25_000_000)) is not None]
        return bool(parts) and keep([part[1] for part in parts], series[0], parts[0][2], said, ours=ours)

    def takes_any_name(url: str, body: bytes) -> bool:
        """mayo.ie, charlevilleparish.ie and threepatrons.org hand over the same old paper whatever name is asked for."""
        start = url.rindex("/", 0, len(url.split("?")[0].rstrip("/"))) + 1
        got = fetch(f"{url[:start]}x7q9-{url[start:]}", 25_000_000)
        return got is not None and got[1][:4] == body[:4]

    homes = {_host(url) for url in [*starts, last_url] if url and not of_many(url)}
    # 1. The address it should have, and the address that never changes.
    guesses = [g for week, url in before[:3] for g in next_addresses(url, date.fromisoformat(week), target)]
    same_every_week = [url for url, n in Counter(url for _, url in before).items() if n > 1][:2]
    loose: set[str] = set()  # websites that take any name: guessing there brings nothing new
    read: dict[str, tuple] = {}  # pages that were opened here and are gone through below
    for url in dict.fromkeys([*guesses[:14], *same_every_week]):
        if (guess := url not in same_every_week) and _host(url) in loose:
            continue
        got = fetch(url, 25_000_000)
        if got is None:
            continue
        if not guess and "html" in got[0]:
            read[url] = got  # the list at the address that never changes (Creggan, Killannin, Kilskyre)
            continue
        if keep([got[1]], url, got[2], named=not guess):
            return look
        if guess and "html" not in got[0]:  # the paper does not say it: is the name in the address worth something here?
            if takes_any_name(url, got[1]):
                loose.add(_host(url))
            elif keep([got[1]], url, got[2]):
                return look
        if "html" in got[0] and not _FILE.search(url) and urlparse(got[2]).path.strip("/") == urlparse(url).path.strip("/") and day_named(url.rstrip("/").rsplit("/", 1)[-1], target, url) == target:
            offers[url] = Offer(url, "", "page", 70, guessed=True)  # the newsletter is a web page of its own
    # 2. Its pages: the newsletter page first, then the front page, then what they call the newsletter.
    pages = [url for url in dict.fromkeys([*read, *starts]) if url and not _FILE.search(url)]
    opened, ours_there = 0, False
    while pages and opened < 8:
        page = pages.pop(0)
        got = read.pop(page, None) or fetch(page)
        if got is None:
            continue
        opened += 1
        kind, body, final = got
        if body[:5] == b"%PDF-":
            if keep([body], page, final):
                return look
            continue
        if "html" not in kind and b"<" not in body[:200]:
            continue
        links = links_on(body.decode("utf-8", "ignore"), final)
        ours_there = ours_there or any(unquote(url) == unquote(last_url) for url, _ in links)
        its_page_there = of_many(final) and page in starts  # the parish's own page on the diocese's website: what leads away from it is the parish's
        for offer in offers_on(links, target, shapes, bool(_NEWS.search(final)), ours=mine(final), parish=parish):
            offer.ours = offer.ours or its_page_there and _host(offer.url) != _host(final)
            if offer.url not in tried and offer.score > (offers[offer.url].score if offer.url in offers else 0):
                offers[offer.url] = offer
        if not of_many(final):
            for url, words in links:
                if _host(url) == _host(final) and not _FILE.search(url) and _NEWS.search(f"{words} {urlparse(url).path}") and not _NOT_NEWS.search(words) \
                        and url not in pages and url not in tried and len(pages) < 10 and day_named(f"{words} {url}", target, url) is None:
                    pages.append(url)
    # 3. WordPress keeps a list of what was put up, the newest first.
    if own:
        for root in list(dict.fromkeys(f"{urlparse(u).scheme}://{urlparse(u).netloc}" for u in starts if not of_many(u)))[:2]:
            got = fetch(f"{root}/wp-json/wp/v2/media?per_page=40&orderby=date&order=desc&_fields=source_url,title,date")
            rows = _json_rows(got)
            posted = {row["source_url"]: day for row in rows if row.get("source_url") and (day := _day(row.get("date")))}
            for offer in offers_on([(row["source_url"], _title(row)) for row in rows if row.get("source_url")], target, shapes, False, posted, mine(root), parish):
                if offer.url not in tried and offer.score > (offers[offer.url].score if offer.url in offers else 0):
                    offers[offer.url] = offer
            if rows:
                posts = _json_rows(fetch(f"{root}/wp-json/wp/v2/posts?per_page=20&_fields=link,title,date"))
                posted = {row["link"]: day for row in posts if row.get("link") and (day := _day(row.get("date")))}
                for offer in offers_on([(row["link"], _title(row)) for row in posts if row.get("link")], target, shapes, False, posted, mine(root), parish):
                    offers.setdefault(offer.url, offer)
    # 4. The likeliest first. This Sunday's own page comes before a file that nobody calls this Sunday's, when the paper stands on it.
    whole = False
    for offer in sorted(offers.values(), key=lambda o: -o.score)[:8]:
        if offer.kind != "page":
            if (not whole or offer.score >= 80) and take(offer.url, offer.said, offer.ours):  # 80: a newsletter that names this very Sunday
                return look
            continue
        if look.page:
            continue
        tried.discard(offer.url)
        got = fetch(offer.url)
        if got is None:
            continue
        for inner in offers_on(links_on(got[1].decode("utf-8", "ignore"), got[2]), target, shapes, True, parish=parish)[:3]:  # the newsletter can hang on that page
            if inner.kind != "page" and inner.url not in tried and take(inner.url, f"{inner.said} {offer.said}", mine(got[2])):
                return look
        look.page, look.said = offer.url, "" if offer.guessed else f"{offer.said} {unquote(offer.url).rstrip('/').rsplit('/', 1)[-1]}"  # or be it: for the browser to print
        look.ours = trusted(offer.url, offer.ours, offer.said)
        whole = _reads_like_one(got[1].decode("utf-8", "ignore"), target)
    if ours_there and not look.page and not any(offer.score >= 45 for offer in offers.values()):
        take(last_url)  # nothing for this Sunday on its pages, and our paper still is: keep_this_week.py weighs that in the Christmas break
    return look


# ── What is remembered from week to week ────────────────────────────────

ABOUT = ("Where each parish's newsletter stood on the last ten Sundays, by parish and Sunday. Written after each harvest, read by "
         "harvester/last_look.py: this Sunday's paper mostly stands at the same address with the new date in it.")


def trails(path: Path = WHERE_FOUND) -> dict[str, dict[str, str]]:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8")).get("parishes") or {}
    except (OSError, ValueError):
        return {}


def remember(status: dict, path: Path = WHERE_FOUND, weeks: int = 10) -> int:
    """Add this Sunday's addresses. A paper kept from an earlier Sunday, or put up by the parish on our own page, teaches nothing."""
    week, known = str(status.get("target_date") or ""), trails(path)
    added = 0
    for key, row in (status.get("parishes") or {}).items():
        url, own = str(row.get("url") or ""), row.get("diagnosis") if isinstance(row.get("diagnosis"), dict) else {}
        if row.get("outcome") != "ok" or row.get("last_pdf_week") != week or not url.startswith("http") or own.get("source") in ("parish_upload", "also_for_this_sunday") \
                or human_check.is_its_address(url):
            continue
        trail = known.setdefault(key, {})
        added += trail.get(week) != url
        trail[week] = url
        known[key] = dict(sorted(trail.items())[-weeks:])
    if added:
        Path(path).write_text(json.dumps({"about": ABOUT, "parishes": dict(sorted(known.items()))}, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    return added


# ── All parishes of a diocese that came back empty ──────────────────────

def _starts_at(recipe: Path, hosts: set[str]) -> bool:
    try:
        return _host(str(json.loads(recipe.read_text(encoding="utf-8-sig")).get("start_url") or "")) in hosts
    except (OSError, ValueError, AttributeError):
        return False


def _is_empty(result, target: date) -> bool:
    """No paper, or one that the last gate turns away after all: Kimmage Manor's of 13/12 at its usual address, an error page."""
    from harvester.bulletin_freshness import safety_net_verdict
    from harvester.report import _pdf_error_page_reason

    if result.status != "ok" or result.is_stale or not result.file_path or not Path(result.file_path).is_file():
        return result.status != "html_link"
    try:
        verdict = safety_net_verdict(result, target)
        return bool(verdict and verdict.status == "stale" or _pdf_error_page_reason(Path(result.file_path)))
    except Exception:  # noqa: BLE001 - a paper that cannot be judged here is left to the gate itself
        return False


def last_look(results: list, entries: list, target: date, raw_dir: Path, *, print_pages=None, minutes: float = 12, get=plain_get,
              published_root: Path | None = None, status_path: Path | None = None) -> dict[str, str]:
    """Fill the empty places in *results*. Returns {parish: what shows that it is this Sunday's}. Never raises.

    *print_pages([(entry, address, file), ...])* prints newsletters that are web pages and returns the parishes it could print.
    """
    from harvester import keep_this_week as kw
    from harvester.fetcher import FetchResult, _load_recipe_metadata, _recipe_start_url
    from harvester.config import PARISHES_DIR
    from harvester.replay import recipe_path_for
    from harvester.site_discovery import found_website_for, recipe_allows_discovery
    from harvester.utils import url_with_stated_issue_date

    published_root, rows = published_root or kw.PUBLISHED_PARISH_PDFS, kw._status_rows(status_path or kw.PARISH_STATUS_JSON)
    by_key, known, jobs = {entry.key: entry for entry in entries}, trails(), []
    shared = neighbours({key: trail for key, trail in known.items() if key in rows or not rows})  # not the old names of the same parish
    everywhere = {(_host(trail[max(trail)]), key) for key, trail in known.items() if trail}
    for place, result in enumerate(results):
        entry, row = by_key.get(result.key), rows.get(result.key) or {}
        if entry is None or row.get("outcome") == "disabled" or not _is_empty(result, target):
            continue
        recipe = _load_recipe_metadata(recipe_path_for(result.key, PARISHES_DIR)) or {}
        site = found_website_for(result.key)
        trail = {week: url for week, url in (known.get(result.key) or {}).items() if week < target.isoformat()}
        if recipe.get("alias_of") or recipe.get("shared_with") or recipe.get("duplicate_of"):
            continue
        if not trail and not site and not recipe_allows_discovery(recipe):
            continue
        here = [u for u in dict.fromkeys([_recipe_start_url(entry, recipe, entry.bulletin_page or entry.example_url) or "", site, *(u for _, u in sorted(trail.items(), reverse=True)[:2])])
                if u.startswith("http")]
        own = [u for u in here if not of_many(u)]
        starts = own + [u for u in here if of_many(u) and _PARISH_PAGE.search(u)]
        root = next((f"{urlparse(u).scheme}://{urlparse(u).netloc}/" for u in own), "")
        others = {_host(u): {name for key, name in shared.get(_host(u), {}).items() if key != result.key} for u in [*starts, *trail.values()]}
        if recipe.get("parish_scoped_only") is True and any(_starts_at(path, {_host(u) for u in own}) for path in Path(PARISHES_DIR).glob("recipes/*/*.json") if path.stem != result.key):
            others |= {_host(u): {"?"} for u in own}  # its publisher has other parishes too
        elsewhere = {host for host, key in everywhere if key != result.key} - _MANY - {_host(u) for u in own}
        jobs.append((place, entry, row, trail, list(dict.fromkeys([*starts, *([root] if root else [])])), bool(own), others, elsewhere))
    jobs.sort(key=lambda job: not job[3])  # time can run out: first those that had newsletters before

    def visit(job):
        _, entry, row, trail, starts, own, others, elsewhere = job
        ours = kw._published_pdf(entry.key, published_root)
        look = Look()
        dest = Path(raw_dir) / "last_look" / f"{entry.key}.pdf"
        try:
            return find(target, trail, starts, dest, own=own, last=ours, parish=entry.display_name, key=entry.key, others=others, elsewhere=elsewhere, is_ours=lambda file: kw._is_that_paper(row, ours, file), get=get, look=look)
        except Exception as exc:  # noqa: BLE001 - a second look must never cost a diocese its harvest
            look.asked.append(f"{type(exc).__name__}: {exc}"[:200])
            return look

    took: dict[str, str] = {}
    pool = ThreadPoolExecutor(8)
    futures = {pool.submit(visit, job): job for job in jobs}
    done, late = wait(futures, timeout=minutes * 60)
    pool.shutdown(wait=False, cancel_futures=True)
    if late:
        print(f"  \u26a0\ufe0f  Last look: out of time for {len(late)} of {len(jobs)} parishes")
    looks = sorted(((futures[future], future.result()) for future in done), key=lambda pair: pair[0][0])
    pages = {job[1].key: Path(raw_dir) / "last_look" / f"{job[1].key}.pdf" for job, look in looks if look.file is None and look.page}
    for page in pages.values():
        page.unlink(missing_ok=True)
        page.parent.mkdir(parents=True, exist_ok=True)
    printed = print_pages([(job[1], look.page, pages[job[1].key]) for job, look in looks if job[1].key in pages]) if pages and print_pages else set()
    for (place, entry, row, trail, *_), look in looks:
        page, ours = pages.get(entry.key), kw._published_pdf(entry.key, published_root)
        if page is not None:
            with _ONE_READER:
                if entry.key in printed and page.is_file() and len(kw._words(page)) >= 60 and not kw._is_that_paper(row, ours, page):
                    look.why = proof(page, look.page, target, ours, max(trail.items())[1] if trail else "", look.ours, look.said, named=False, parish=entry.display_name, key=entry.key)
            if look.why:
                look.file, look.url = page, look.page
            else:
                look.turned_down.append(look.page[-110:] if entry.key in printed else f"could not be printed: {look.page[-90:]}")
        if look.file is not None:
            found = FetchResult(key=entry.key, display_name=entry.display_name, status="ok", url=look.url, file_path=look.file, file_type="pdf",
                                diagnosis={"recovery": "last_look", "proof": look.why})
            if _is_empty(found, target):  # the last gate goes by the address: Slane's ends in "to-1st-january-2027"
                found.url = url_with_stated_issue_date(look.url, target)
            if _is_empty(found, target):
                look.turned_down.append(f"at the last gate: {look.url[-90:]}")
            else:
                results[place] = found
                took[entry.key] = f"{look.why}: {look.url}"
        elif look.met_ours is not None and getattr(results[place], "refused_path", None) is None:
            results[place].refused_path = look.met_ours  # the paper we have is still the one there: keep_this_week.py weighs that
        if entry.key not in took:
            print(f"  \U0001f50e Last look: {entry.key}: {look.story()}"[:420])
    return took


if __name__ == "__main__":  # python -m harvester.last_look: after a harvest, remember where this Sunday's papers stood
    from harvester.keep_this_week import PARISH_STATUS_JSON

    status = json.loads(Path(PARISH_STATUS_JSON).read_text(encoding="utf-8"))
    print(f"where_found.json: {remember(status)} addresses noted")
    print(f"paper_marks.json: the marks of {paper_marks.learn_from_the_site(status)} newsletters noted")
