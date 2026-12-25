"""The Christmas Mass times pages as a reader sees them: one line per Mass, the time first, then the church.

enrich_site.christmas_entries gathers and checks the times. This file only lays them out. Until 22/12/2026
the pages printed every checker's note after every Mass ("no Christmas times found in the 06/12 newsletter",
"time_24 is the Mass time"), listed some parishes twice, and ran to 180,000 pixels on a phone.
"""
from __future__ import annotations

import html
import json
import re
import unicodedata
from datetime import date
from functools import lru_cache
from pathlib import Path

_PARISHES = Path(__file__).resolve().parent.parent / "parishes"

CSS_LINK = '<link rel="stylesheet" href="/assets/pp.css?v=1" />'
SCRIPT = '<script defer src="/assets/mass-times.js?v=1"></script>'

# ── Notes: only what a churchgoer can use ───────────────────────────────
_CHECKERS_WORDS = re.compile(
    r"\b(?:print(?:ed|s)?|ocr|pdfs?|time_24|layout|columns?|sections?|shared|schedules?|newsletters?|bulletins?|notices?"
    r"|headings?|conflicts?|labels?|labelled|spelling|partnership|pastoral area|family of parishes|cluster|read from"
    r"|verified|filed|already past|not specified|exact start|as usual in|venues?|church(?:es)? (?:not|names?|per)|this line"
    r"|joint|vicariate|neighbouring|sessions?|per|see|parish of|same|listed|given|gives|source|text|omits?|drops?"
    r"|intentions?|confirm(?:ed)?|unsure|as printed|found|further times|may have|normal (?:weekend|weekday|sunday) times?)\b|[|\"“”]",
    re.I,
)
_SAYS_NOTHING = re.compile(
    r"^(?:the|a|an|of|for|and|&|in|at|to|with|advent|christmas|parish|communal|sacrament|brief|holy|eve|day|morning|evening|night"
    r"|mass(?:es)?|vigil|penitential|penance|reconciliation|confessions?|celebrations?|services?|times?|liturg(?:y|ies)|noon"
    r"|preparation|l[áa]|o[íi]che|nollag|[\s,'’.\-–/()])+$",
    re.I,
)


# "Mass, 9:30pm (Polish Mass)" reads as two Masses: "Mass in Polish".
_TONGUE = re.compile(r"(Irish|Latin|Polish|Ukrainian|Croatian|Lithuanian|Romanian|Chinese|Portuguese|Spanish|Filipino|Slovak) mass", re.I)
_SYRO = re.compile(r"syro[ -]?malabar(?: rite| mass)?", re.I)


def reader_note(note: str) -> str:
    """The parts of a checker's note that help a reader; '' when none do."""
    keep = []
    for part in re.split(r"\s*;\s*", (note or "").strip()):
        part = part.strip(" .,")
        if not part or len(part) > 60 or _CHECKERS_WORDS.search(part) or _SAYS_NOTHING.match(part):
            continue
        keep.append(f"in {m[1].capitalize()}" if (m := _TONGUE.fullmatch(part)) else "Syro-Malabar Mass" if _SYRO.fullmatch(part) else part)
    return ", ".join(keep)


# ── Times ───────────────────────────────────────────────────────────────
_CLOCK = re.compile(
    r"(?<![\d.:])(?:(?P<mid>(?:12(?:[.:]00)?\s*)?mid-?night|(?:12(?:[.:]00)?\s*)a\.?\s?m\b\.?)"
    r"|(?P<noon>(?:12(?:[.:]00)?\s*)?(?:noon|mid-?day)|12(?:[.:]00)?\s*p\.?\s?m\b\.?)"
    r"|(?P<h>1[0-2]|0?[1-9])(?:\s?[.:]\s?(?P<m>[0-5]\d)|\s(?P<m1>00|15|30|45))?\s*(?P<ap>[ap])\.?\s?m\b\.?"
    r"|(?P<h3>1[3-9]|2[0-3])[.:](?P<m3>[0-5]\d)(?![\d.:])"
    r"|(?P<h2>1[0-2]|0?[1-9])[.:](?P<m2>[0-5]\d)(?![\d.:]))",
    re.I,
)
# "6-7pm", "10.30 to 1pm": it starts at the first of the two.
_RANGE = re.compile(
    r"(?<![\d.:])(?P<h>1[0-2]|0?[1-9])(?:\s?[.:]\s?(?P<m>[0-5]\d))?\s*(?:[-–—]|to)\s*"
    r"(?P<to>1[0-2]|0?[1-9])(?:\s?[.:]\s?(?P<tm>[0-5]\d))?\s*(?P<ap>[ap])\.?\s?m\b", re.I)


def nice_time(text: str) -> str:
    """'6.00 p.m.' -> '6pm', '17:00' -> '5pm', '12.00 noon' -> '12 noon', '9:30-10am' -> '9:30–10am'. Words around a clock stay."""

    def one(m: re.Match) -> str:
        if m["mid"]:
            return "Midnight"
        if m["noon"]:
            return "12 noon"
        if m["h3"]:
            return f"{int(m['h3']) - 12}{':' + m['m3'] if m['m3'] != '00' else ''}pm"
        hour, minute, ap = m["h"] or m["h2"], m["m"] or m["m1"] or m["m2"], (m["ap"] or "").lower()
        return f"{int(hour)}{':' + minute if minute and minute != '00' else ''}{ap + 'm' if ap else '' if minute != '00' else ':00'}"

    out = _CLOCK.sub(one, " ".join((text or "").split()))
    out = re.sub(r"(?<=\d|m)\s*[-–—]\s*(?=\d)", "–", out)
    out = re.sub(r"\b(\d{1,2}):00–(?=\d)", r"\1–", out)  # "2.00 - 3.00 p.m." reads "2–3pm"
    return out[:1].upper() + out[1:] if out else out


def _minutes(text: str, eve: bool = False) -> int:
    """For putting the Masses of a day in order. A midnight Mass on Christmas Eve is the last of the day.

    A clock with no am or pm is an evening on Christmas Eve and a morning on other days, unless the hour says otherwise.
    """
    m = _CLOCK.search(text or "")
    if not m:
        return 24 * 60 + 30
    span = _RANGE.search(text)
    if span and span.start() <= m.start():
        half = 12 if span["ap"].lower() == "p" else 0
        begin = (int(span["h"]) % 12 + half) * 60 + int(span["m"] or 0)
        end = (int(span["to"]) % 12 + half) * 60 + int(span["tm"] or 0)
        return begin if begin <= end else begin + (12 * 60 if half == 0 else -12 * 60)
    if m["mid"]:
        return 24 * 60
    if m["noon"]:
        return 12 * 60
    if m["h3"]:
        return int(m["h3"]) * 60 + int(m["m3"])
    hour, ap = int(m["h"] or m["h2"]), (m["ap"] or "").lower()
    if ap:
        hour = hour % 12 + (12 if ap == "p" else 0)
    elif hour < (10 if eve else 7):
        hour += 12
    return hour * 60 + int(m["m"] or m["m1"] or m["m2"] or 0)


# ── One printed line -> its time, church and kind ───────────────────────
_ISSUE = re.compile(r"\s*\(from the \d{2}/\d{2}/\d{4} newsletter\)\s*$")
_KIND = (r"(?:Mass|Vigil Mass|Midnight Mass|Family Mass|Children['’]s Mass|Carol service|Service|Confessions?"
         r"|Penitential service|Christmas Mass|Morning Mass|Evening Mass|Night Mass|Dawn Mass|Latin Mass|Polish Mass"
         r"|Irish Mass|[A-Z][\w'’ -]{0,40}? Mass|Vigil|First Mass of Christmas)")
_CHECKED = re.compile(rf"^(?:(?P<place>.*?):\s+)?(?P<kind>{_KIND}),\s+(?P<rest>.+)$", re.S)
_ONLY_CLOCKS = re.compile(rf"^(?:\s*(?:{_CLOCK.pattern.replace('?P<', '?P<_')})\s*(?:,|&|and|\+|/|;)?\s*)+$", re.I)
# "Christmas Vigil Mass", "Morning Mass": the day and the time beside it already say so.
_PLAIN_KINDS = re.compile(r"(?:christmas |the |first )*(?:vigil|morning|evening|night|day|dawn)? ?(?:mass)?|confessions?", re.I)


# "Vigil Mass. 7.00 p.m.", "10:00am Mass", "St Mary's Church 6pm & 9pm": plain enough to read without a comma.
_ONE_CLOCK = _CLOCK.pattern.replace("?P<", "?P<c_")
_KIND_CLOCK = re.compile(rf"^(?P<kind>{_KIND})[\s.,:;–-]*(?:at\s+)?(?P<when>{_ONE_CLOCK})[\s.]*$")
_CLOCK_KIND = re.compile(rf"^(?P<when>{_ONE_CLOCK})[\s.,:;–-]*(?P<kind>{_KIND})[\s.]*$")
_PLACE_CLOCKS = (
    re.compile(r"^(?P<place>[A-Z][^:]{2,60}):\s*(?:at\s+)?(?P<rest>.+)$"),
    re.compile(r"^(?P<place>(?:[A-Z][\w'’.&/ -]{1,50}\s)?(?:Church|Cathedral|Chapel|Oratory|Abbey|Friary|Priory))[\s.,;–-]+(?:at\s+)?(?P<rest>.+)$"),
)


_PLACE_IN_TIME = re.compile(r"^(?P<place>[^\d]{3,60}?)(?:,| at)\s+(?P<when>\d.*)$")


def split_line(line: str, eve: bool = False) -> list[dict]:
    """[{t, sort, place, kind, note}] for a checked line; [{raw}] when the words can only be shown as printed."""
    text = _ISSUE.sub("", " ".join((line or "").split()))
    if m := _CHECKED.match(text):
        when, _, note = m["rest"].partition(" (")
        if note:
            note = note[:-1] if note.endswith(")") else note
        when, place = when.strip(" .,;"), (m["place"] or "").strip(" .,;")
        if not place and (inside := _PLACE_IN_TIME.match(when)):  # "Confessions, Sacred Heart Church, Roscommon, 2.00 - 3.00 p.m."
            place, when = inside["place"].strip(" .,;"), inside["when"]
        kind = "" if _PLAIN_KINDS.fullmatch(m["kind"]) or (m["kind"].lower() == "midnight mass" and _minutes(when, eve) == 24 * 60) else m["kind"]
        note = reader_note(note)
        if note.lower() == kind.lower():
            note = ""
        return [{"t": nice_time(when), "sort": _minutes(when, eve), "place": place, "kind": kind, "note": note}]
    raw = re.sub(r"^[\s*•·\-–—:;,.]+", "", text).strip(" ,;")
    while raw.count(")") > raw.count("(") and raw.endswith(")"):
        raw = raw[:-1].rstrip()
    if raw.startswith("(") and raw.count("(") > raw.count(")"):
        raw = raw[1:].lstrip()
    if m := _KIND_CLOCK.match(raw) or _CLOCK_KIND.match(raw):
        return split_line(f'{m["kind"]}, {m["when"]}', eve)
    for place, times in [("", raw), *((m["place"], m["rest"]) for p in _PLACE_CLOCKS if (m := p.match(raw)))]:
        if _ONLY_CLOCKS.match(times):
            return [{"t": nice_time(c.group(0)), "sort": _minutes(c.group(0), eve), "place": place, "kind": "", "note": ""} for c in _CLOCK.finditer(times)]
    return [{"raw": raw, "sort": _minutes(raw, eve)}] if raw else []


def clean_line(line: str) -> str:
    """The same line without the checkers' notes, for the printable page and the copied text."""
    out = []
    for row in split_line(line):
        if "raw" in row:
            out.append(row["raw"])
            continue
        what = row["kind"] or "Mass"
        out.append((f'{row["place"]}: ' if row["place"] else "") + f'{what}, {row["t"]}' + (f' ({row["note"]})' if row["note"] else ""))
    return "; ".join(out)


def _row(row: dict, what: str = "Mass") -> str:
    """One Mass: the time (it opens the newsletter at that printed line), then the church, or what it is when no church is named."""
    url = row.get("url") or ""

    def linked(text: str) -> str:
        return f'<a href="{html.escape(url)}">{text}</a>' if url else text

    if "raw" in row:
        safe = _CLOCK.sub(lambda m: f"<b>{linked(m.group(0))}</b>", html.escape(row["raw"], quote=False))
        return f'<li class="plain">{safe}</li>'
    where = row["place"] or row["kind"] or what
    kind = html.escape(row["kind"]) if row["place"] else ""
    small = kind + (f'<span class="n">{", " if kind else ""}{html.escape(row["note"])}</span>' if row["note"] else "")
    cls = "t long" if len(row["t"]) > 9 else "t"
    return (f'<li><span class="{cls}">{linked(html.escape(row["t"]))}</span> <span class="{"w" if row["place"] else "w k"}">{html.escape(where)}'
            + (f"<small>{small}</small>" if small else "") + "</span></li>")


def _same_mass(a: dict, b: dict, other_paper: bool = False) -> bool:
    """One Mass written twice: same clock and church, and no two different names for what it is."""
    if "raw" in a or "raw" in b:
        return a.get("raw") == b.get("raw")
    if a["sort"] != b["sort"] or a["t"] != b["t"]:
        return False
    x, y = a["kind"].lower(), b["kind"].lower()
    if x != y and ((x and y) or not (x or y).endswith("mass")):
        return False
    p, q = key_words(a["place"]), key_words(b["place"])
    return p == q or other_paper and (not p or not q or f" {p} " in f" {q} " or f" {q} " in f" {p} ")


def _day_rows(lines: list[str], urls: list[str] | None = None, eve: bool = False, near=None) -> list[dict]:
    """The Masses of a day in order of time. One printed twice is shown once, in its fuller form."""
    rows: list[dict] = []
    for n, line in enumerate(lines):
        for row in split_line(line, eve):
            row = {**row, "url": urls[n] if urls and n < len(urls) else "", "near": bool(near and near(row.get("place") or ""))}
            twin = next((i for i, r in enumerate(rows) if _same_mass(row, r)), None)
            if twin is None:
                rows.append(row)
            elif "t" in row and len(row["kind"] + row["note"]) > len(rows[twin]["kind"] + rows[twin]["note"]):
                rows[twin] = row
    return sorted(rows, key=lambda r: r["sort"])


def near_test(entry: dict):
    """Tells whether a church on this parish's card belongs to another parish whose Masses the same newsletter prints."""
    own = [f" {key_words(x)} " for x in entry.get("own") or []]
    guests = {key_words(x) for x in entry.get("guests") or []}
    if not own and not guests:
        return None
    return lambda place: bool(key_words(place)) and (
        key_words(place) in guests or bool(own) and not any(x in f" {key_words(place)} " for x in own))


def one_church(rows: list[dict]) -> str:
    """The parish's church, when every line names the same one: it is then said once, under the parish's name."""
    names = {key_words(r.get("place") or "") for r in rows}
    return rows[0]["place"] if len(rows) > 1 and len(names) == 1 and rows[0].get("place") and not any(r.get("near") for r in rows) else ""


def _rows(rows: list[dict], church: str = "", what: str = "Mass") -> str:
    """The parish's own Masses, then those of its neighbours that the same newsletter prints."""
    if church:
        rows = [{**r, "place": ""} if "raw" not in r else r for r in rows]
    own, near = [r for r in rows if not r.get("near")], [r for r in rows if r.get("near")]
    out = f'<ul class="rows">{"".join(_row(r, what) for r in own)}</ul>' if own else ""
    if near:
        out += f'<p class="near">Nearby, from the same newsletter</p><ul class="rows">{"".join(_row(r, what) for r in near)}</ul>'
    return out


# ── Other days: "St Stephen's Day: ...", "Sun 27 Dec: ...", "Confessions, Wed 23 Dec: ..." ──
_MONTH = {"dec": 12, "jan": 1}
_DATED = re.compile(r"^(?P<conf>Confessions?,\s+)?(?:(?P<st>St\.? Stephen['’]s Day)|\w{3,9}\s+(?P<d>\d{1,2})\s+(?P<m>Dec|Jan)\w*):\s+(?P<rest>.+)$", re.S)
_DAY_NAMES = {(12, 24): "Christmas Eve", (12, 25): "Christmas Day", (12, 26): "St Stephen's Day", (12, 27): "Holy Family Sunday",
              (12, 31): "New Year's Eve", (1, 1): "New Year's Day", (1, 5): "Epiphany vigil", (1, 6): "Epiphany"}


def other_days(entry: dict, year: int) -> tuple[list[tuple[date, bool, str, str]], list[tuple[str, str]]]:
    """((day, is confession, line, link) for dated checked lines, (notice, link) for those that carry no such date)."""
    dated, loose = [], []
    urls = entry.get("item_urls") or []
    for n, (kind, text) in enumerate(entry.get("items") or []):
        url = urls[n] if n < len(urls) else ""
        m = _DATED.match(" ".join(text.split()))
        if not m:
            loose.append((text, url))
            continue
        month, day = (12, 26) if m["st"] else (_MONTH[m["m"].lower()], int(m["d"]))
        try:
            when = date(year + (month == 1), month, day)
        except ValueError:
            loose.append((text, url))
            continue
        conf = kind == "cconf" or bool(re.search(r"confession|reconciliation|penitential", m["rest"], re.I))
        dated.append((when, conf, m["rest"], url))
    return dated, loose


def day_heading(d: date, evening: bool = True) -> str:
    """*evening*: every Mass under it is in the evening. A morning Mass on 5 January is no vigil of the Epiphany."""
    name = _DAY_NAMES.get((d.month, d.day)) if evening or (d.month, d.day) != (1, 5) else None
    full = f"{d:%A} {d.day} {d:%B}"
    return f"{html.escape(name)} <span>{full}</span>" if name else full


def _days(dated: list[tuple], church: str = "") -> str:
    """dated: (day, is confession, line, link, the test for a neighbour's church) ..."""
    out = []
    for d in sorted({x[0] for x in dated}):
        for conf in (False, True):
            here = [x for x in dated if x[0] == d and x[1] == conf]
            if here:
                rows = _day_rows([x[2] for x in here], [x[3] for x in here], (d.month, d.day) == (12, 24), here[0][4])
                heading = day_heading(d, all(r["sort"] >= 15 * 60 for r in rows))
                out.append(f'<h4 class="day">{"Confessions, " if conf else ""}{heading}</h4>{_rows(rows, church, what="Confessions" if conf else "Mass")}')
    return "".join(out)


# ── One parish ──────────────────────────────────────────────────────────
def key_words(text: str) -> str:
    flat = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", flat.replace("'", "").replace("’", "")).split())


def _iso(uk: str) -> str:
    m = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", uk or "")
    return f"{m[3]}-{m[2]}-{m[1]}" if m else "9999"  # an official timetable without a date comes first


def parishes(entries: list[dict]) -> list[list[dict]]:
    """Entries of the same parish together, newest newsletter first, parishes A to Z."""
    groups: dict[tuple[str, str], list[dict]] = {}
    for e in entries:
        groups.setdefault((e.get("folder") or "", e["key"]), []).append(e)
    out = [sorted(g, key=lambda e: _iso(e.get("date_uk") or ""), reverse=True) for g in groups.values()]
    return _joined(sorted(out, key=lambda g: key_words(g[0]["name"])))


def _same_dated(a: str, b: str) -> bool:
    """One dated Mass printed by two parishes, one of them with more of the church's name: "Sacred Heart Church, Derry Rd"."""
    x, y = _DATED.match(" ".join(a.split())), _DATED.match(" ".join(b.split()))
    if not x or not y or any(x[g] != y[g] for g in ("conf", "st", "d", "m")):
        return False
    p, q = split_line(x["rest"]), split_line(y["rest"])
    return len(p) == len(q) == 1 and all(r.get("place") for r in (*p, *q)) and _same_mass(p[0], q[0], other_paper=True)


def _joined(groups: list[list[dict]]) -> list[list[dict]]:
    """Neighbouring parishes that print one timetable between them stand on one card, under all their names.

    Only when every line names its church and each parish has just the one newsletter here: "Mass, 6pm" in two
    newsletters is two Masses. Confessions and notices that only one of them prints are kept.
    """
    out: list[list[dict]] = []
    at: dict[tuple, int] = {}
    for g in groups:
        first = g[0]
        lines = [_ISSUE.sub("", line) for day in ("eve", "day") for line in first["times"][day]]
        named = len(lines) >= 3 and len(g) == 1 and all(r.get("place") for line in lines for r in split_line(line))
        same = (first.get("folder"), first.get("date_uk"), *sorted(lines))
        if not named or same not in at:
            if named:
                at[same] = len(out)
            out.append(g)
            continue
        host = out[at[same]][0]
        items, urls = [*(host.get("items") or [])], [*(host.get("item_urls") or [])]
        urls += [""] * (len(items) - len(urls))
        for n, item in enumerate(first.get("items") or []):
            url = (first.get("item_urls") or [])[n] if n < len(first.get("item_urls") or []) else ""
            twin = next((i for i, x in enumerate(items) if item == x or _same_dated(item[1], x[1])), None)
            if twin is None:
                items.append(item)
                urls.append(url)
            elif len(item[1]) > len(items[twin][1]):  # the fuller name of the church stays
                items[twin], urls[twin] = item, url
        own = [*(host.get("own") or []), *(first.get("own") or [])] if host.get("own") and first.get("own") else []
        guests = [x for x in dict.fromkeys([*(host.get("guests") or []), *(first.get("guests") or [])])]
        out[at[same]][0] = {**host, "with": [*host.get("with", []), first], "items": items, "item_urls": urls, "own": own, "guests": guests}
    return out


def names(group: list[dict]) -> list[str]:
    return [group[0]["name"], *(e["name"] for e in group[0].get("with", []))]


def how_many(groups: list[list[dict]]) -> int:
    return sum(len(names(g)) for g in groups)


@lru_cache(maxsize=1)
def _towns() -> tuple[dict, dict]:
    """(towns to show, by diocese folder and parish; towns from parish office addresses, for the search only)."""
    try:
        shown = json.loads((_PARISHES / "parish_towns.json").read_text(encoding="utf-8")).get("dioceses") or {}
    except (OSError, ValueError):
        shown = {}
    found: dict[tuple[str, str], str] = {}
    try:
        offices = json.loads((_PARISHES / "parish_office_contacts.json").read_text(encoding="utf-8")).get("dioceses") or {}
    except (OSError, ValueError):
        offices = {}
    for folder, rows in offices.items():
        for key, row in rows.items():
            words: list[str] = []
            for contact in row.get("contacts") or []:
                parts = [p.strip(" .") for p in re.split(r"[,|]", contact.get("label") or "")]
                for i, part in enumerate(parts):
                    if i and re.match(r"(?:Co\.?|County)\s", part):
                        words.append(parts[i - 1])
                    elif m := re.match(r"(.+?)\s+(?:Co\.?|County)\s+[A-Z]", part):
                        words.append(m[1])
            if words:
                found[folder, key] = " ".join(dict.fromkeys(words))
    return shown, found


def town(folder: str, key: str) -> str:
    return (_towns()[0].get(folder) or {}).get(key) or ""


def has_masses(group: list[dict]) -> bool:
    return any(e["times"]["eve"] or e["times"]["day"] for e in group)


def _source(e: dict) -> str:
    urls = [u for day in ("eve", "day") for u in e.get("time_urls", {}).get(day, []) if u] or [u for u in e.get("item_urls") or [] if u]
    url = e.get("publisher_schedule") or (urls[0] if urls else e.get("href") or "")
    link = f'<a href="{html.escape(url)}">'
    if e.get("source_label"):  # the parish's or the diocese's own timetable rather than a newsletter
        line = f'From the {link}{html.escape(e["source_label"])}</a>' + (f'. {html.escape(e["source_note"])}' if e.get("source_note") else "")
    elif e.get("printed_in"):  # this parish has no newsletter here: its Masses are in the neighbour's
        neighbour = re.sub(r"\s*\([^)]*\)", "", e["printed_in"][0])
        line = f'From the {html.escape(neighbour)} newsletter of {html.escape(e["date_uk"])}, which prints these too. {link}See the newsletter</a>'
    else:
        said = f"From the newsletter of {html.escape(e['date_uk'])}." if e.get("date_uk") else "From the parish newsletter."
        line = f"{said} {link}See the newsletter</a>"
    if e.get("shared_mass_proof"):
        line += ". Also printed in " + ", ".join(f'<a href="{html.escape(u)}">{html.escape(name)}</a>' for name, u in e["shared_mass_proof"])
    if e.get("href") and e.get("newer_here") is False:
        line += f'. We don\'t have a newer one, so please <a href="{html.escape(e["href"])}">check with the parish</a>'
    elif e.get("href") and e.get("newer_note"):
        line += f'. A newer one is out: <a href="{html.escape(e["href"])}">check it for changes</a>'
    return line


_A_MASS = re.compile(r"\b(?:mass|masses|vigil|aifreann|aifrinn)\b", re.I)
_SOMETHING_ELSE = re.compile(r"\b(?:carols?|confessions?|reconciliation|penitential|concert|play|pageant|adoration|rosary|prayers?|blessing|service|swim|open)\b", re.I)


def _is_mass(row: dict) -> bool:
    """A line that could not be split stands for a Mass unless its own words say it is something else."""
    if "raw" in row:
        return bool(_A_MASS.search(row["raw"])) or not _SOMETHING_ELSE.search(row["raw"])
    return not row["kind"] or row["kind"].lower().endswith("mass")


def own_mass(entry: dict, slot: str) -> bool:
    """True when this newsletter gives a Mass of the parish itself for that day (not a carol service, not only its neighbours')."""
    return any(not r["near"] and _is_mass(r) for r in _day_rows(entry["times"].get(slot) or [], None, slot == "eve", near_test(entry)))


def _slot(group: list[dict], slot: str) -> tuple[list[dict], list[dict]]:
    """(the Masses of Christmas Eve or Day, the newsletters they came from).

    The newest newsletter that prints a Mass of this parish for the day speaks for it. When the newest one has only a
    carol service, or only its neighbours' Masses, the next one is asked as well.
    """
    rows: list[dict] = []
    used: list[dict] = []
    spoken = False
    for e in sorted(group, key=lambda e: bool(e.get("from_list"))):  # a list only fills what the newsletters leave out, whatever its date
        if spoken and slot not in (e.get("adds") or ()):
            continue
        new = [r for r in _day_rows(e["times"][slot], (e.get("time_urls") or {}).get(slot), slot == "eve", near_test(e))
               if not any(_same_mass(r, x, other_paper=True) for x in rows)]
        if new:
            rows += new
            used.append(e)
        spoken = spoken or any(not r["near"] and _is_mass(r) for r in new)
    return sorted(rows, key=lambda r: r["sort"]), used


def _body(group: list[dict], today: date, year: int) -> tuple[list[str], list[dict], str, dict[bool, list[str]]]:
    """(the days and notices, the newsletters they came from, the one church of every Mass, the churches named) of one card."""
    first = group[0]
    used: list[dict] = []
    parts = []
    slots = {slot: _slot(group, slot) for slot in ("eve", "day")}
    church = one_church([r for rows, _ in slots.values() for r in rows])
    places = {near: [r["place"] for rows, _ in slots.values() for r in rows if r.get("place") and bool(r.get("near")) == near] for near in (False, True)}
    for slot, name in (("eve", "Christmas Eve"), ("day", "Christmas Day")):
        rows, papers = slots[slot]
        used += [e for e in papers if e not in used]
        where = "for this parish in that newsletter" if first.get("printed_in") else "there" if first.get("from_list") else "in this newsletter"
        if rows:
            none = "" if any(not r.get("near") for r in rows) else '<p class="miss">We found none for this parish.</p>'
            parts.append(f'<h4 class="day">{name} <span>{date(year, 12, 24 if slot == "eve" else 25):%A}</span></h4>{none}{_rows(rows, church)}')
        elif has_masses(group):
            parts.append(f'<p class="miss">We found no {name} times {where}.</p>')
    dated: list[tuple] = []
    loose: list[tuple[str, str]] = []
    seen_days: set[tuple[date, bool]] = set()
    # Newest first: a day already given by a newer newsletter is not repeated from an older one, nor from a list.
    for e in sorted(group, key=lambda e: bool(e.get("from_list"))):
        mine, rest = other_days(e, year)
        new = [(*x, near_test(e)) for x in mine if x[0] >= today and (x[0], x[1]) not in seen_days]
        seen_days |= {(x[0], x[1]) for x in new}
        dated += new
        # Notices the automatic reading picked out of the text are too rough to stand beside checked Mass times.
        rest = rest if e.get("curated") or e.get("publisher_schedule") or not has_masses(group) else []
        loose += rest
        if (new or rest) and e not in used:
            used.append(e)
    before = [x for x in dated if x[0] <= date(year, 12, 25)]
    after = [x for x in dated if x[0] > date(year, 12, 25)]
    if before:
        parts.append(f"<details><summary>Confessions and services before Christmas</summary>{_days(before)}</details>")
    if after:
        parts.append(f"<details><summary>After Christmas</summary>{_days(after)}</details>")
    if loose:
        notices = "".join(f'<li class="plain">{html.escape(t)}' + (f' <a href="{html.escape(u)}">See it printed</a>' if u else "") + "</li>"
                          for t, u in dict(loose).items())
        parts.append(f'<details><summary>Christmas notices</summary><ul class="rows">{notices}</ul></details>')
    return parts, used, church, places


# ── After Christmas: from St Stephen's Day to the Epiphany ──────────────
# The pages carry both. The reader's own calendar shows one or the other (docs/assets/season.js), so nothing has to be rebuilt on St Stephen's Day.
NEW_YEAR = ((12, 31), (1, 1), (1, 5), (1, 6))


def _later(group: list[dict], today: date, year: int) -> tuple[list[tuple], list[dict]]:
    """(the checked lines for the days after Christmas Day, the newsletters they came from). A day that a newer newsletter gives is not repeated."""
    dated: list[tuple] = []
    used: list[dict] = []
    seen: set[tuple[date, bool]] = set()
    for e in sorted(group, key=lambda e: bool(e.get("from_list"))):
        new = [(*x, near_test(e)) for x in other_days(e, year)[0] if x[0] > date(year, 12, 25) and x[0] >= today and (x[0], x[1]) not in seen]
        seen |= {(x[0], x[1]) for x in new}
        if new:
            dated += new
            used.append({**e, "time_urls": {}, "item_urls": [x[3] for x in new if x[3]]})
    return dated, used


def _has_mass(group: list[dict], today: date, year: int, days: tuple = ()) -> bool:
    """A Mass on one of *days* (any day after Christmas when none are given). A holy hour or a carol service is not one."""
    return any(not conf and (not days or (d.month, d.day) in days) and any(map(_is_mass, split_line(line)))
               for d, conf, line, *_ in _later(group, today, year)[0])


def has_new_year(group: list[dict], today: date, year: int) -> bool:
    """A Mass for New Year or the Epiphany, not only for St Stephen's Day and the Sundays."""
    return _has_mass(group, today, year, NEW_YEAR)


def _body_later(group: list[dict], today: date, year: int) -> tuple[list[str], list[dict], str, dict[bool, list[str]]]:
    """As _body, for the days after Christmas. Each day goes when it is over."""
    dated, used = _later(group, today, year)
    if not any(not conf for _, conf, *_ in dated):
        return [], [], "", {False: [], True: []}
    rows = [r for line in dated for r in _day_rows([line[2]], None, False, line[4])]
    church = one_church(rows)
    places = {near: [r["place"] for r in rows if r.get("place") and bool(r.get("near")) == near] for near in (False, True)}
    parts = [f'<div data-until="{d}">{_days([x for x in dated if x[0] == d], church)}</div>' for d in sorted({x[0] for x in dated})]
    return parts, used, church, places


def last_day(group: list[dict], today: date, year: int) -> date:
    return max((x[0] for x in _later(group, today, year)[0]), default=date(year, 12, 25))


def later_on_parish_page(group: list[dict], *, today: date, year: int, name: str, slug: str) -> str:
    """The Masses after Christmas on the parish's own page, from St Stephen's Day until the last of them."""
    parts, used, church, _ = _body_later(group, today, year)
    if not parts:
        return ""
    title = ("New Year and Epiphany Masses" if has_new_year(group, today, year)
             else "Masses after Christmas" if _has_mass(group, today, year) else "After Christmas")
    under = html.escape(church) if church and key_words(church) not in key_words(" ".join(names(group))) else ""
    return (f'<section class="pp pp-here" id="pp-new-year" data-from="{year}-12-26" data-until="{last_day(group, today, year)}" hidden aria-label="{title}"><article class="px"><h2>{title}</h2>'
            + (f'<p class="dio">{under}</p>' if under else "") + "".join(parts)
            + f'<p class="from">{"<br>".join(_source(e) for e in used[:2])}<br><strong>{CARE_TEXT}</strong></p>'
            f'<p class="from"><a href="/new-year/{slug}/">New Year Masses in other {html.escape(name)} parishes</a></p></article></section>')


def on_parish_page(group: list[dict], *, today: date, year: int, name: str, slug: str) -> str:
    """The same Christmas times on the parish's own page, near the top; '' when it has no Masses. Gone after Christmas Day, when
    later_on_parish_page takes over."""
    parts, used, church, _ = _body(group, today, year)
    if not parts or not has_masses(group):
        return ""
    called = names(group)
    under = [f"For {', '.join(called[:-1])} and {called[-1]}"] if len(called) > 1 else []
    if church and key_words(church) not in key_words(" ".join(called)):
        under.append(church)
    return (f'<section class="pp pp-here" id="pp-christmas" data-until="{year}-12-25" aria-label="Christmas Mass times"><article class="px"><h2>Christmas Masses</h2>'
            + (f'<p class="dio">{html.escape(". ".join(under))}</p>' if under else "") + "".join(parts)
            + f'<p class="from">{"<br>".join(_source(e) for e in used[:2])}<br><strong>{CARE_TEXT}</strong></p>'
            f'<p class="from"><a href="/christmas/{slug}/">Christmas Masses in other {html.escape(name)} parishes</a></p></article></section>')


def card(group: list[dict], *, today: date, year: int, diocese: str = "", later: bool = False) -> str:
    """*later*: the days after Christmas."""
    first = group[0]
    parts, used, church, places = (_body_later if later else _body)(group, today, year)
    if not parts:
        return ""
    sources = "<br>".join(_source(e) for e in used[:2])
    folder = first.get("folder") or ""
    where = town(folder, first["key"])
    called = names(group)
    linked = [f'<a href="{html.escape(e["href"])}">{html.escape(e["name"])}</a>' for e in (first, *first.get("with", []))]
    title = linked[0] if len(linked) == 1 else ", ".join(linked[:-1]) + " and " + linked[-1]
    find = key_words(" ".join([*called, where, *places[False], *(_towns()[1].get((folder, e["key"]), "") for e in (first, *first.get("with", []))), diocese]))
    nearby = key_words(" ".join(dict.fromkeys(places[True])))
    said = key_words(" ".join(called))
    # data-c: the one church of every Mass here, whether the parish's name already says it or the line under it does
    only = f' data-c="{html.escape(church)}"' if church else ""
    under = ", ".join(x for x in ("" if key_words(church) in said else html.escape(church), "" if where and key_words(where) in said else html.escape(where),
                                  html.escape(f"{diocese} diocese") if diocese else "") if x)
    until = f' data-until="{last_day(group, today, year)}"' if later else ""
    return (f'<article class="px" data-n="{html.escape("|".join(key_words(n) for n in called))}" data-k="{html.escape(find)}"{only}{until}'
            + (f' data-z="{html.escape(nearby)}"' if nearby else "") + ">"
            f"<h3>{title}</h3>"
            + (f'<p class="dio">{under}</p>' if under else "")
            + "".join(parts) + f'<p class="from">{sources}</p></article>')


# ── Whole pages ─────────────────────────────────────────────────────────
CARE_TEXT = "Check with the parish before you travel."
CARE_MORE = ("We copy these times from parish newsletters, from parish and diocese websites, and from church webcam timetables. "
             "Times change, and we can miss some. Tap a time to see where it is printed.")
CARE = f'<p class="care" role="note" data-pp-notice="1"><strong>{CARE_TEXT}</strong> {CARE_MORE}</p>'
CARE_FIRST = f'<p class="care first" role="note" data-pp-notice="1"><strong>{CARE_TEXT}</strong></p>'


def _find(label: str) -> str:
    return (f'<div class="find" role="search"><label for="px-find">{html.escape(label)}</label>'
            '<input id="px-find" type="search" autocomplete="off" spellcheck="false" placeholder="Start typing a name" /></div>'
            '<p class="said" id="px-said" role="status" aria-live="polite"></p><div class="board" id="px-found" hidden></div>')


def diocese_page(name: str, slug: str, entries: list[dict], missing: list[tuple[str, str]], *, today: date, year: int, radio: bool) -> str:
    groups = parishes(entries)
    cards = [c for g in groups if has_masses(g) and (c := card(g, today=today, year=year))]
    rest = [c for g in groups if not has_masses(g) and (c := card(g, today=today, year=year))]
    n = how_many([g for g in groups if has_masses(g)])
    said = f"{n} parish{'' if n == 1 else 'es'} with times so far." if cards else "No times found yet."
    out = [f'<a class="back" href="/christmas/">← All of Ireland</a><h1>Christmas Mass times {year} in {html.escape(name)}</h1>',
           f'{_over(year, f"/new-year/{slug}/")}<p class="lead">{said}</p>{CARE}<div class="top"><span id="pp-share-here"></span></div>']
    if len(cards) > 8:
        out.append(_find("Your parish, church or town"))
    out.append('<div id="px-rest">')
    if cards:
        out.append(f'<div class="board">{"".join(cards)}</div>')
    if rest:
        out.append(f'<h2>Other Christmas notices</h2><div class="board">{"".join(rest)}</div>')
    if missing:
        links = "".join(f'<li><a href="{html.escape(href)}">{html.escape(n)}</a></li>' for n, href in missing)
        out.append(f'<h2>No times found yet for these parishes</h2><p class="care">That does not mean there are none. Open the parish to see its newsletter or how to reach it.</p>'
                   f'<ul class="none-list">{links}</ul>')
    out.append("</div>")
    out.append(f'<p class="from"><a href="/dioceses/{slug}/">All {html.escape(name)} newsletters</a>'
               + (f'<br><a href="/christmas/{slug}/broadcast/">For radio and newspapers: plain printable page</a>' if radio else "") + "</p>")
    return "".join(out)


_OVER = '<p class="lead" data-from="{year}-12-26" data-until="{until}" hidden><a href="{link}"><strong>New Year and Epiphany Masses are here</strong></a>. This page is about Christmas Eve and Christmas Day.</p>'


def _over(year: int, link: str) -> str:
    """On the Christmas pages, from St Stephen's Day to the Epiphany: the way over to the New Year pages."""
    return _OVER.format(year=year, until=date(year + 1, 1, 6), link=link)


def _until_epiphany(year: int, page: str) -> str:
    """What the New Year pages say up to the Epiphany, and the one line that is left the day after."""
    return (f'<div data-until="{year + 1}-01-06">{page}</div><p class="lead" data-from="{year + 1}-01-07" hidden>New Year and the Epiphany are over. '
            'Sunday and weekday Masses are in <a href="/">your parish newsletter</a>.</p>')


def _later_groups(entries: list[dict], today: date, year: int) -> tuple[list[list[dict]], list[list[dict]]]:
    """(the parishes with a Mass for New Year or the Epiphany, those with one for St Stephen's Day or a Sunday only)."""
    groups = [g for g in parishes(entries) if _body_later(g, today, year)[0]]
    return [g for g in groups if has_new_year(g, today, year)], [g for g in groups if not has_new_year(g, today, year)]


def new_year_diocese_page(name: str, slug: str, entries: list[dict], *, today: date, year: int) -> str:
    main, rest = _later_groups(entries, today, year)
    n = how_many(main)
    said = f"{n} parish{'' if n == 1 else 'es'} with times so far." if main else "No New Year or Epiphany times found yet."
    top = f'<a class="back" href="/new-year/">← All of Ireland</a><h1>New Year and Epiphany Masses in {html.escape(name)}</h1>'
    out = [f'<p class="lead">{said} More are added as the parish newsletters come out.</p>{CARE}<div class="top"><span id="pp-share-here"></span></div>']
    if len(main) + len(rest) > 8:
        out.append(_find("Your parish, church or town"))
    out.append('<div id="px-rest">')
    if main:
        out.append(f'<div class="board">{"".join(card(g, today=today, year=year, later=True) for g in main)}</div>')
    if rest:
        over = max(last_day(g, today, year) for g in rest)
        out.append(f'<section data-until="{over}"><h2>Between Christmas and New Year</h2><div class="board">{"".join(card(g, today=today, year=year, later=True) for g in rest)}</div></section>')
    out.append("</div>")
    return top + _until_epiphany(year, "".join(out)) + f'<p class="from"><a href="/dioceses/{slug}/">All {html.escape(name)} newsletters</a></p>'


def new_year_ireland_page(dioceses: list[tuple[str, str, list[dict]]], *, today: date, year: int) -> str:
    """dioceses: (name, slug, entries), A to Z."""
    total, links, every = 0, [], []
    for name, slug, entries in dioceses:
        main, rest = _later_groups(entries, today, year)
        n = how_many(main)
        total += n
        links.append(f'<li><a href="/new-year/{slug}/">{html.escape(name)} <small>{f"{n} parish" + ("" if n == 1 else "es") if n else "none yet"}</small></a></li>')
        cards = "".join(card(g, today=today, year=year, diocese=name, later=True) for g in [*main, *rest])
        if cards:
            every.append(f'<details id="{slug}"><summary>{html.escape(name)}</summary><div class="board">{cards}</div></details>')
    return "<h1>New Year and Epiphany Masses</h1>" + _until_epiphany(year, (
        f'<p class="lead">New Year\'s Eve, New Year\'s Day and Epiphany Masses from {total} parish{"" if total == 1 else "es"} across Ireland so far. '
        f'More are added as the parish newsletters come out.</p>{CARE_FIRST}'
        f'{_find("Your parish, church or town")}<div id="px-rest"><h2>Or choose a diocese</h2><ul class="dios">{"".join(links)}</ul>'
        f'<div class="top" style="margin-top:22px"><span id="pp-share-here"></span></div><p class="care">{CARE_MORE}</p>'
        f'<div class="every"><h2>The whole list on one page</h2>{"".join(every)}</div></div>'))


def ireland_page(dioceses: list[tuple[str, str, list[dict]]], *, today: date, year: int) -> str:
    """dioceses: (name, slug, entries), A to Z."""
    total = 0
    links, every = [], []
    for name, slug, entries in dioceses:
        groups = parishes(entries)
        cards = [c for g in groups if (c := card(g, today=today, year=year, diocese=name))]
        n = how_many([g for g in groups if has_masses(g)])
        total += n
        count = f"{n} parish{'' if n == 1 else 'es'}" if n else "notices"
        links.append(f'<li><a href="/christmas/{slug}/">{html.escape(name)} <small>{count}</small></a></li>')
        if cards:
            every.append(f'<details id="{slug}"><summary>{html.escape(name)}, {count}</summary><div class="board">{"".join(cards)}</div></details>')
    return (f'<h1>Christmas Mass times {year}</h1>{_over(year, "/new-year/")}<p class="lead">Christmas Eve and Christmas Day Masses from {total} parishes across Ireland.</p>{CARE_FIRST}'
            f'{_find("Your parish, church or town")}<div id="px-rest"><h2>Or choose a diocese</h2><ul class="dios">{"".join(links)}</ul>'
            f'<div class="top" style="margin-top:22px"><span id="pp-share-here"></span></div><p class="care">{CARE_MORE}</p>'
            f'<div class="every"><h2>The whole list on one page</h2>{"".join(every)}</div></div>')
