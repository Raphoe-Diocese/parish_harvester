"""Report-only comparison of final diocesan listings with original bulletin PDFs.

This is a second discovery pass, not a publisher or proof of full coverage.
Reports belong outside the public site tree. Uses Poppler's layout-preserving
pdftotext, and marks scans and unreadable/missing inputs rather than passing them.
"""
from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta
import html
import json
from pathlib import Path
import re
import subprocess
import unicodedata
from urllib.parse import urlsplit

try:
    from scripts.christmas_publisher_schedules import publisher_schedules, reviewed_venue
    from scripts.enrich_site import EVENT_WINDOW_DAYS, _citation_source, _raw_plain, _reviewed_event_rows
except ModuleNotFoundError:  # direct script invocation
    from christmas_publisher_schedules import publisher_schedules, reviewed_venue
    from enrich_site import EVENT_WINDOW_DAYS, _citation_source, _raw_plain, _reviewed_event_rows

CONFIG = Path(__file__).resolve().parents[1] / "parishes/dioceses.json"
INVENTORY = CONFIG.with_name("parish_status.json")
REVIEWED_EVENTS = CONFIG.with_name("events_reviewed.json")
SLUGS = {"ardagh": "ardagh-and-clonmacnoise", "galway": "galway-kilmacduagh-and-kilfenora"}
CLOCK = re.compile(r"(?<![\d:.])(?:(1[0-2]|0?[1-9])\s*(?:[.:]\s*([0-5]\d))?\s*([ap])\.?\s*m\.?\b|(?:12\s*)?(midnight|noon)\b)", re.I)
DAY = re.compile(r"\bchristmas\s+(eve|day)\b|\b(24|25)(?:\s*(?:th))?\s+dec(?:ember)?\b", re.I)
MONTHS = "January February March April May June July August September October November December".split()
MONTH = "|".join(m if len(m) == 3 else f"{m}|{m[:3]}" for m in MONTHS)
DATE = re.compile(rf"\b(?:(?P<d>\d{{1,2}})(?:\s*(?:st|nd|rd|th))?\s+(?P<m>{MONTH})|(?P<m2>{MONTH})\s+(?P<d2>\d{{1,2}})(?:st|nd|rd|th)?)\b", re.I)
UK_DATE = re.compile(r"\b(\d{2})/(\d{2})/(\d{4})\b")
WEEKDAY = re.compile(r"\b(?:Mon(?:day)?|Tue(?:sday)?|Wed(?:nesday)?|Thu(?:rsday)?|Fri(?:day)?|Sat(?:urday)?|Sun(?:day)?)\s+(\d{1,2})(?:\s*(?:st|nd|rd|th))?\b", re.I)
EVENT = re.compile(r"\b(carol(?:s| singing)?|reconciliation|confessions?|penitential|concert|recital|pantomime|panto|fair|market|bingo|coffee morning|craft|fundrais(?:er|ing)|quiz|dance|dinner|walk|swim|party|nativity|tractor run|light switch.on)\b", re.I)
MASS_HEADING = re.compile(r"\bchristmas\s+(?:(?:eve(?:\s+vigil)?|day|vigil)\s+)?mass(?:es)?(?:\s+times)?\b", re.I)
OTHER_DAY = re.compile(r"^\s*(?:Thu(?:rsday)?|Fri(?:day)?|Sat(?:urday)?|Sun(?:day)?|Mon(?:day)?|Tue(?:sday)?|Wed(?:nesday)?)\s+\d{1,2}", re.I)
TABLE_DAY = re.compile(r"^\s*(?:Thursday|Friday|Saturday|Sunday|Monday|Tuesday|Wednesday)\s+(24|25)(?:th)?(?:\s+Dec(?:ember)?)?\s*$", re.I)
AFTER_MASS = re.compile(r"\bafter\s+(?:the\s+)?(?:[0-9][0-9.: ]*\s*[ap]\.?m\.?\s+)?mass\b", re.I)
STOP_CHRISTMAS = re.compile(r"^\W*(?:(?:services? of )?reconciliation|(?:(?:christmas|weekly) )?confessions?|collections?|notices|st\.? stephen|new year|epiphany|week(?:end|day))\b", re.I)
STOP = set("a an and are as at be by church date dec december eve for from had has have in is it mass masses of on or our parish pm am s ss service st take the their to was we will with xmas christmas vigil day venue".split())
PARISH_PATH = re.compile(r"/parishes/([a-z0-9_-]+)/([a-z0-9_-]+?)(?:-ocr|-pdf)?\.(?:html|pdf)$")
SAFE_KEY = re.compile(r"[a-z0-9][a-z0-9_-]*\Z")


def plain(raw: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]*>", " ", raw)).split())


def words(raw: str) -> set[str]:
    value = unicodedata.normalize("NFKD", raw.casefold())
    value = "".join(c for c in value if not unicodedata.combining(c))
    return {w for w in re.findall(r"[^\W\d_]+", value) if len(w) > 2 and w not in STOP}


def clocks(text: str):
    for m in CLOCK.finditer(text):
        h, minute, suffix, named = m.groups()
        normalized = ("00:00" if named.lower() == "midnight" else "12:00") if named else (
            f"{int(h) % 12 + 12 * (suffix.lower() == 'p'):02d}:{int(minute or 0):02d}")
        yield m, normalized


def uk_date(text: str) -> date | None:
    m = UK_DATE.search(text)
    if m:
        try:
            return date(int(m[3]), int(m[2]), int(m[1]))
        except ValueError:
            pass
    return None


@dataclass(frozen=True)
class Notice:
    kind: str
    day: str
    clock: str
    clue: tuple[str, ...]
    page: int
    excerpt: str
    after_mass: bool = False


@dataclass(frozen=True)
class Row:
    kind: str
    day: str
    text: str
    keys: frozenset[str]
    names: frozenset[str]
    urls: frozenset[str] = frozenset()


def source_urls(raw: str) -> frozenset[str]:
    return frozenset(html.unescape(href) for href in re.findall(r'href=["\']([^"\']+)["\']', raw, re.I))


def parish_keys(raw: str, folder: str) -> frozenset[str]:
    result = set()
    for href in source_urls(raw):
        match = PARISH_PATH.fullmatch(urlsplit(href).path)
        if match and match[1] == folder:
            result.add(match[2])
    return frozenset(result)


def card_rows(raw: str):
    """(day heading, line, card, parish names, proof) for each service on the readers' cards (scripts/mass_times_page.card).

    The line is put back together as "Church: Mass, 6pm (note)" from what the reader sees: the time on the left, the church
    beside it, or once under the parish's name when every Mass is in the same church."""
    for tag, card in re.findall(r'<article class="px"([^>]*)>(.*?)</article>', raw, re.S):
        title = re.search(r"<h3>(.*?)</h3>", card, re.S)
        only = re.search(r'data-c="([^"]*)"', tag)
        for heading, rows in re.findall(r'<h4 class="day">(.*?)</h4>((?:<p class="(?:miss|near)">[^<]*</p>|<ul class="rows">.*?</ul>)+)', card, re.S):
            for li in re.findall(r"<li\b[^>]*>(.*?)</li>", rows, re.S):
                time = re.search(r'<span class="t[^"]*">(.*?)</span>', li, re.S)
                where = re.search(r'<span class="w( k)?">(.*?)(?:<small>(.*?)</small>)?</span></li>', li + "</li>", re.S)
                if not time or not where:
                    yield plain(heading), li, card, title[1] if title else "", li
                    continue
                kind, _, note = (where[3] or "").partition('<span class="n">')
                church = "" if where[1] else where[2]
                if where[1]:
                    kind, church = where[2], only[1] if only else ""
                line = (f"{church}: " if church else "") + f"{kind or 'Mass'}, {time[1]}"
                yield plain(heading), line + (f" ({plain(note).strip(' ,')})" if note else ""), card, title[1] if title else "", li


def formatted_rows(raw: str, folder: str, kind: str, mode: str) -> list[Row]:
    """Read listing units, never match times in boilerplate, links or another row."""
    out = []
    def add(day, text, source, *names, proof=None):
        if day:
            out.append(Row(kind, day, plain(text), parish_keys(source, folder),
                           frozenset(" ".join(sorted(words(name))) for name in names if name),
                           source_urls(source if proof is None else proof)))
    if kind == "mass" and mode == "reader":
        for heading, line, card, title, proof in card_rows(raw):
            day = "eve" if heading.startswith("Christmas Eve") else "day" if heading.startswith("Christmas Day") else None
            names = [plain(name) for name in re.findall(r"<a\b[^>]*>(.*?)</a>", title, re.S)] or [plain(title)]
            add(day, line, card, *names, proof=proof)  # neighbours that print one timetable share a card
    elif kind == "mass":
        for block in re.findall(r'<div class="bp">(.*?)</div>', raw, re.S):
            heading = re.search(r"<h2>(.*?)</h2>", block, re.S)
            if not heading:
                continue
            for para in re.findall(r"<p>(.*?)</p>", block, re.S):
                marker = re.match(r"\s*<strong>Christmas (Eve|Day):</strong>", para, re.I)
                if marker:
                    for line in re.split(r"<br\s*/?>", para[marker.end():]):
                        add(marker[1].lower(), line, block, plain(heading[1]), proof=line)
    else:
        heading = r'<h2\b[^>]*>([^<]*\d{2}/\d{2}/\d{4})</h2>' if mode == "reader" else r'<h3 class="day">([^<]+)</h3>'
        sections = re.split(heading, raw, flags=re.I)
        for label, section in zip(sections[1::2], sections[2::2]):
            parsed = uk_date(label)
            if not parsed:
                continue
            if mode == "reader":
                for li in re.findall(r"<li\b[^>]*>(.*?)</li>", section, re.S):
                    if 'class="from-line"' not in li:
                        continue
                    description = li.split("<details", 1)[0].split(" — ", 1)[0]
                    add(parsed.isoformat(), description, li)
            else:
                for ev in re.findall(r'<div class="ev">(.*?)</div>', section, re.S):
                    description = ev.split("</p>", 1)[0].split("<strong>(", 1)[0]
                    add(parsed.isoformat(), description, ev)
    return out


def copy_rows(raw: str, folder: str, kind: str) -> list[Row]:
    """Inspect the actual copy textarea separately from the visible print draft."""
    m = re.search(r'<textarea\b[^>]*class="plain"[^>]*>(.*?)</textarea>', raw, re.S)
    if not m:
        return []
    out, current, previous = [], None, ""
    lines = html.unescape(m[1]).splitlines()
    if kind == "mass":
        groups = re.split(r"\n\s*\n", "\n".join(lines))
        for group in groups:
            heading, _, body = group.partition("\n")
            if not heading or not body:
                continue
            entries = body.splitlines()
            other_sources = re.findall(r"^Also printed in .*?: (https://[^\s]+)$", body, re.M)
            other_keys = parish_keys(" ".join(f'href="{html.escape(u)}"' for u in other_sources), folder)
            for i, line in enumerate(entries):
                match = re.match(r"Christmas (Eve|Day):\s*(.*)", line, re.I)
                if match:
                    following = entries[i+1] if i+1 < len(entries) else ""
                    href = following.partition("Source: ")[2]
                    out.append(Row("mass", match[1].lower(), match[2],
                                   parish_keys(f'href="{html.escape(href)}"', folder) | other_keys,
                                   frozenset({" ".join(sorted(words(heading)))}),
                                   frozenset({href}) if href else frozenset()))
        return out
    for line in lines:
        if line.startswith("- "):
            previous = line[2:]
        elif line.startswith("  From ") and current and previous:
            sources = " ".join(f'href="{html.escape(url)}"' for url in re.findall(r"https?://[^\s;]+", line))
            out.append(Row("event", current.isoformat(), previous, parish_keys(sources, folder), frozenset(), source_urls(sources)))
            previous = ""
        elif line and line[0].isalpha():
            parsed = uk_date(line)
            if parsed:
                current = parsed
    return out


def segments(line: str):
    return [(m.start(), m.end(), m[0]) for m in re.finditer(r"\S(?:[ ]{0,3}\S)*", line)]


def lanes(page: str):
    # Split across the white space between columns, not ordinary word gaps.
    tracks = []
    for line_no, line in enumerate(page.splitlines()):
        for x, _, part in segments(line):
            near = [t for t in tracks if abs(t[0] - x) <= 10 and t[1][-1][0] != line_no]
            track = min(near, key=lambda t: abs(t[0] - x)) if near else None
            if track is None:
                track = (x, [])
                tracks.append(track)
            track[1].append((line_no, part))
    return [t[1] for t in tracks]


INLINE_MASS_HEADING = re.compile(
    r"^\s*(?:(?:schedule of )?mass(?:es| times) for christmas|christmas mass(?:es| times))\s*[:.]?\s*",
    re.I,
)
INLINE_MASS_DAY = re.compile(r"\bchristmas\s+(eve|day|morning)\b", re.I)
INLINE_CHURCH = re.compile(r"^[^\d:]{2,45}\bchurch[. –-]*$", re.I)
INLINE_VENUE = re.compile(r"[A-Z][\w’'-]*(?:[ ]+[A-Z][\w’'-]*){0,3}\.?$")
BETWEEN_CLOCKS = re.compile(r"\s*(?:[,/&+]|\band\b)\s*(?:and\s+)?", re.I)


def inline_mass_rows(page: str, page_no: int):
    """Read explicit dated entries in a printed Christmas Mass schedule.

    Only join consecutive times and keep the latest nearby church label. A
    separate sentence (even a Vigil notice) cannot inherit the earlier day.
    """
    headings = {}
    venues = {}
    church_columns = {}
    for n, raw in enumerate(page.splitlines()):
        cells = segments(raw)
        for j, (x, _, cell) in enumerate(cells):
            heading = INLINE_MASS_HEADING.match(cell)
            if heading:
                headings[x] = n
            if STOP_CHRISTMAS.search(cell):
                headings = {left: line for left, line in headings.items() if abs(left-x) > 12}
                venues = {left: venue for left, venue in venues.items() if abs(left-x) > 12}
                continue
            markers = list(INLINE_MASS_DAY.finditer(cell))
            if not markers:
                continue
            if markers[0].start() != (heading.end() if heading else 0):
                continue
            heading_near = any(-8 <= x-left <= 22 and 0 <= n-line <= 8
                               for left, line in headings.items())
            # A church cell immediately left of a dated entry can be the
            # middle column of a three-column Christmas schedule.
            adjacent_church = j > 0 and INLINE_CHURCH.fullmatch(cells[j-1][2])
            if adjacent_church:
                established = x in church_columns and n-church_columns[x] <= 5
                same_heading = j > 1 and INLINE_MASS_HEADING.match(cells[j-2][2])
                heading_near = heading_near or established or bool(same_heading)
                if heading_near:
                    venues[x] = cells[j-1][2], n
                    church_columns[x] = n
            recent_venue = venues.get(x)
            if not heading_near and not (recent_venue and n-recent_venue[1] <= 5):
                continue
            for i, marker in enumerate(markers):
                tail = cell[marker.end():markers[i+1].start() if i+1 < len(markers) else len(cell)]
                found = list(clocks(tail))
                if not found or EVENT.search(tail[:found[0][0].start()]):
                    continue
                group = found[:1]
                for match, clock in found[1:]:
                    if not BETWEEN_CLOCKS.fullmatch(tail[group[-1][0].end():match.start()]):
                        break
                    group.append((match, clock))
                suffix = tail[group[-1][0].end():].strip()
                venue = recent_venue[0] if recent_venue and n-recent_venue[1] <= 5 else ""
                if not venue and INLINE_VENUE.fullmatch(suffix):
                    venue = suffix
                day = "eve" if marker[1].casefold() == "eve" else "day"
                for _, clock in group:
                    yield Notice("mass", day, clock, tuple(sorted(words(venue))), page_no,
                                 " ".join(raw.split())[:220])


def mass_rows(page: str, page_no: int):
    inline = list(inline_mass_rows(page, page_no))
    yield from inline
    known = {(n.day, n.clock, n.excerpt) for n in inline}
    # A clock can sit in a separate aligned table cell (Baldoyle, Melmount).
    # Attach it to the nearest explicit Christmas schedule to its left, and
    # never cross the next independently headed column.
    headings, active = [], {}
    lines = page.splitlines()
    for n, raw in enumerate(lines):
        cells = segments(raw)
        for x, _, part in cells:
            if MASS_HEADING.search(part):
                headings.append((x, n))
            if STOP_CHRISTMAS.search(part):
                for left in [v for v in active if abs(v-x) <= 12]:
                    del active[left]
                headings = [(v, when) for v, when in headings if abs(v-x) > 12]
                continue
            marker = DAY.search(part)
            table_day = TABLE_DAY.fullmatch(part)
            next_parts = segments(lines[n+1]) if n+1 < len(lines) else []
            split_day = next((re.fullmatch(r"(24|25)(?:th)?", t) for lx, _, t in next_parts
                              if abs(x-lx) <= 5 and re.fullmatch(r"(24|25)(?:th)?", t)), None)
            if not table_day and re.fullmatch(r"(?:Thursday|Friday|Saturday|Sunday|Monday|Tuesday|Wednesday)", part, re.I):
                table_day = split_day
            if (OTHER_DAY.match(part) and not marker and not table_day) or re.fullmatch(r"[*─_]{4,}", part):
                for left in [v for v in active if abs(v-x) <= 18]:
                    del active[left]
            nearby = [v for v, when in headings if -24 <= x-v <= 35 and n-when <= 30]
            if ((marker or table_day) and
                (nearby or (marker and re.fullmatch(r"Christmas (?:Eve|Day)\s*[:–-]?", part, re.I)))):
                token = (marker[1] or marker[2]) if marker else table_day[1]
                for left in [v for v in active if abs(v-x) <= 22]:
                    del active[left]
                active[x] = ("eve" if token.lower() in {"eve", "24"} else "day", n)
        for j, (x, finish, part) in enumerate(cells):
            # A bare weekday followed by a clock is usually the next
            # column's ordinary intentions, not a Christmas schedule row.
            if not DAY.search(part) and re.match(
                r"^(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)(?:day|sday|nesday|rsday|urday)?\s*:", part, re.I
            ):
                continue
            for m, clock in clocks(part):
                possible = [(v, day, when) for v, (day, when) in active.items()
                            if -12 <= x-v <= 44 and n-when <= 11]
                if not possible:
                    continue
                left, day, _ = max(possible)
                prefix = part[:m.start()]
                if not (words(prefix) - {"thursday", "friday", "saturday", "sunday", "wednesday", "monday", "tuesday"}) and j > 0 and cells[j-1][0] >= left-14 and x-cells[j-1][1] <= 25:
                    prefix = cells[j-1][2]
                if not (words(prefix) - {"thursday", "friday", "saturday", "sunday", "wednesday", "monday", "tuesday"}) and j+1 < len(cells) and cells[j+1][0]-finish <= 25:
                    prefix = cells[j+1][2]
                cue = tuple(sorted(words(prefix) - {"thursday", "friday", "saturday", "sunday", "wednesday", "monday", "tuesday"}))
                if (day, clock, " ".join(raw.split())[:220]) not in known:
                    yield Notice("mass", day, clock, cue, page_no,
                                 " ".join(raw[max(0, left-3):finish+26].split())[:220])


def event_day(text: str, issue: date, today: date) -> date | None:
    dates = set()
    for m in DATE.finditer(text):
        month = next(i for i, n in enumerate(MONTHS, 1) if n[:3].lower() == (m["m"] or m["m2"])[:3].lower())
        year = issue.year + (1 if issue.month == 12 and month == 1 else 0)
        try:
            dates.add(date(year, month, int(m["d"] or m["d2"])))
        except ValueError:
            return None
    if not dates:
        for m in WEEKDAY.finditer(text):
            dates.update(d for offset in range(31) if (d := issue + timedelta(days=offset)).day == int(m[1])
                         and d.strftime("%A").lower().startswith(m[0][:3].lower()))
    return next(iter(dates)) if len(dates) == 1 and today <= next(iter(dates)) <= today + timedelta(days=30) else None


def event_class(text: str):
    match = EVENT.search(text)
    if not match:
        return None
    kind = match[1].lower()
    if kind.startswith(("penitential", "reconcil", "confess")):
        return "reconciliation"
    if kind.startswith("carol"):
        return "carol"
    return kind


def candidate_rows(page: str, page_no: int, issue: date, today: date, christmas: bool):
    if christmas:
        yield from mass_rows(page, page_no)
    for lane in lanes(page):
        seen = set()
        for i, (n, line) in enumerate(lane):
            kind = event_class(line)
            # "After Mass" is not a Mass candidate. It can be a service only
            # within the explicitly labelled reconciliation notice nearby.
            relative = bool(AFTER_MASS.search(line)) and any(
                n-j <= 9 and event_class(t) == "reconciliation" for j, t in lane[max(0, i-7):i])
            if not kind and not relative:
                continue
            if re.match(r"^\s*(?:no|cancelled|there (?:is|are) no)\s+", line, re.I):
                continue
            if DAY.search(line) and kind not in {"dinner", "party", "carol", "concert", "reconciliation"}:
                continue
            context = [(n, line)]
            for j, following in lane[i+1:i+5]:
                if j - context[-1][0] > 1:
                    break
                if (DATE.search(following) or WEEKDAY.search(following)) and CLOCK.search(line) and re.match(
                    r"^\s*(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\w*\s+\d", following, re.I
                ):
                    break  # Don't borrow the next day's timetable heading.
                context.append((j, following))
            for end in range(1, len(context)+1):
                excerpt = " ".join(t for _, t in context[:end])
                on = event_day(excerpt, issue, today)
                found = list(clocks(excerpt))
                if on and found:
                    k = "reconciliation" if relative else kind
                    clue = tuple(sorted(words(excerpt)))
                    # Two services of the same kind at the same time can be
                    # different events, even within a single parish bulletin.
                    identity = (k, on, found[0][1], clue)
                    if identity in seen:
                        break
                    seen.add(identity)
                    if relative:
                        excerpt = f"Reconciliation (after Mass): {excerpt}"
                    yield Notice("event", on.isoformat(), found[0][1], clue, page_no, excerpt[:440], relative)
                    break


def compare(notice: Notice, rows: list[Row], key: str, label: str) -> str:
    name = " ".join(sorted(words(label)))
    relevant = [r for r in rows if r.kind == notice.kind and r.day == notice.day and
                (key in r.keys or (name and name in r.names))]
    cue = set(notice.clue)
    def compatible(r):
        same = cue & words(r.text)
        if notice.kind == "mass":
            return not cue or cue <= words(r.text) or (len(cue) >= 3 and len(same) >= len(cue) - 1 and len(same) >= 2)
        return (event_class(notice.excerpt) == event_class(r.text) and
                bool(same) and (len(same) >= 2 or len(cue) == 1))
    matching = [r for r in relevant if compatible(r) and notice.clock in {t for _, t in clocks(r.text)}
                and (not notice.after_mass or AFTER_MASS.search(r.text))]
    if len(matching) > 1:
        return "possible_duplicate"
    if matching:
        return "clock_match_needs_location_review" if notice.kind == "mass" and not cue else "matched_candidate"
    if any(compatible(r) for r in relevant):
        return "possible_wrong_or_missing_time"
    return "possible_missing_or_unproven"


def check_publisher_schedules(folder, today, modes):
    """Compare separately reviewed publisher evidence even when no bulletin was mapped."""
    year = today.year - (today.month == 1)
    results = []
    for review in publisher_schedules(today, year):
        if review["folder"] != folder:
            continue
        key = review["key"]
        name = " ".join(sorted(words(review.get("label") or key.replace("-", " "))))
        for entry in review["services"]:
            outcomes = {}
            venue = reviewed_venue(entry.get("venue", ""))
            for mode, rows in modes.items():
                matches = [r for r in rows if r.day == entry["day"] and
                           (key in r.keys or name in r.names) and
                           (not venue or (":" in r.text and reviewed_venue(r.text.split(":", 1)[0]) == venue)) and
                           entry["clock"] in {clock for _, clock in clocks(r.text)}]
                if not matches:
                    reason = "missing_or_wrong_time"
                elif len(matches) > 1:
                    reason = "duplicate_time"
                elif entry["url"] not in matches[0].urls:
                    reason = "wrong_or_missing_source"
                else:
                    reason = "matched_reviewed_source"
                outcomes[mode] = reason
            if set(outcomes.values()) != {"matched_reviewed_source"}:
                results.append({"parish": key, "kind": "mass", "day": entry["day"], "clock": entry["clock"],
                                "venue": entry.get("venue", ""), "publisher_url": entry["url"], "checks": outcomes})
    return results


def _diocese_label(text):
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", text.lower().replace("&", " and ")).split())


def inventory_groups(register, dioceses):
    """Use every registered parish; a failed/disabled scrape is not absence of a bulletin."""
    aliases = {_diocese_label(d["display_name"]): d["key"] for d in dioceses}
    aliases["galway kilmacduagh and kilfenora diocese"] = "galway"
    grouped = {d["key"]: {} for d in dioceses}
    unmapped = []
    for key, row in register.items():
        folder = aliases.get(_diocese_label(str(row.get("diocese", ""))))
        if folder in grouped and SAFE_KEY.fullmatch(key):
            grouped[folder][key] = row
        else:
            unmapped.append(key)
    return grouped, sorted(unmapped)


def _event_proof(site, folder, key, record, event, today):
    """Reuse the reviewed resolver, then require its target to exist in built HTML."""
    parish = site / "parishes" / folder
    ocr = parish / f"{key}-ocr.html"
    raw = ocr.read_text(encoding="utf-8") if ocr.is_file() else ""
    cite = _citation_source(ocr, raw, write=False)[1] if raw else None
    reviewed, _ = _reviewed_event_rows(dict(record, events=[event]), today, cite, _raw_plain(raw))
    result = set()
    # An independently reviewed publisher PDF may coexist with a correctly resolved OCR link.
    if url := event.get("pdf"):
        pdf = urlsplit(url)
        if pdf.scheme == "https" and pdf.netloc and re.fullmatch(r"page=[1-9]\d*", pdf.fragment):
            result.add(url)
    for _, _, url, _, _ in reviewed:
        parsed = urlsplit(url)
        if not re.fullmatch(r"pp-source-\d+", parsed.fragment):
            continue
        target = parish / Path(parsed.path).name
        if target.is_file() and re.search(
            rf"""\bid\s*=\s*["']{re.escape(parsed.fragment)}["']""",
            target.read_text(encoding="utf-8"),
        ):
            result.add(url)
            result.add("https://www.parishpress.ie" + url)
    return result


def check_reviewed_events(folder, today, window, modes, inventory, reviewed, *, site):
    """Check current issue/hash-bound notices independently of OCR discoveries."""
    result = []
    checked = 0

    def normalized(text):
        return " ".join(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", text.casefold())))

    for key, record in sorted(reviewed.items()):
        row = inventory.get(key, {})
        if (not SAFE_KEY.fullmatch(key) or record.get("folder") != folder or row.get("outcome") != "ok"
                or record.get("issue") != row.get("last_pdf_week")
                or not record.get("pdf_sha256")
                or record["pdf_sha256"] != row.get("last_pdf_sha256")):
            continue
        for event in record.get("events", []):
            day = date.fromisoformat(event["day"])
            if event.get("until"):
                if today >= date.fromisoformat(event["until"]):
                    continue
                day = max(day, today)
            if not today <= day <= today + timedelta(days=EVENT_WINDOW_DAYS):
                continue
            checked += 1
            proof = _event_proof(site, folder, key, record, event, today)
            checks = {}
            for mode in ("reader", "broadcast", "copy"):
                if mode != "reader" and not window[0] <= day <= window[1]:
                    continue
                same = [r for r in modes[mode] if r.day == day.isoformat() and
                        f' {normalized(event["text"])} ' in f" {normalized(r.text)} "]
                if not same:
                    checks[mode] = "missing_or_changed"
                elif len(same) > 1:
                    checks[mode] = "duplicate_notice"
                elif not proof:
                    checks[mode] = "expected_source_unresolved"
                elif not proof.intersection(same[0].urls):
                    checks[mode] = "wrong_or_missing_source"
                else:
                    checks[mode] = "matched_reviewed_source"
            if set(checks.values()) != {"matched_reviewed_source"}:
                result.append({"parish": key, "kind": "event", "day": day.isoformat(), "checks": checks})
    return checked, result


# A page with enough text can still carry a big picture (a flyer, a poster) that holds the Christmas
# or What's On notice. The text check cannot see inside it. A picture is "large" when the pictures
# on the page together cover this share of the page. A small logo or icon stays well under it.
LARGE_IMAGE_PAGE_FRACTION = 0.20


IMAGE_CHECK_ERRORS: list[str] = []  # set when the picture check could not run, so it is never silent


def large_image_pages(pdf: Path, wanted: set[int], fraction: float = LARGE_IMAGE_PAGE_FRACTION) -> set[int]:
    """Mega-PDF page numbers (1-based) among `wanted` that carry a large embedded picture."""
    if not wanted:
        return set()
    try:
        import pymupdf
        found = set()
        with pymupdf.open(pdf) as doc:
            for number in sorted(wanted):
                if not 1 <= number <= len(doc):
                    continue
                page = doc[number - 1]
                area = abs(page.rect.width * page.rect.height)
                if not area:
                    continue
                covered = 0.0
                for info in page.get_image_info():
                    box = pymupdf.Rect(info["bbox"]) & page.rect
                    covered += 0 if box.is_empty else box.width * box.height
                if covered / area >= fraction:
                    found.add(number)
        return found
    except Exception as exc:  # the text check still reports; the report must say the picture check did not run
        IMAGE_CHECK_ERRORS.append(f"{pdf.name}: {type(exc).__name__}")
        return set()


# An image-only page cannot be read by the text check. If the OCR text of that same page
# mentions Christmas, a Mass or Reconciliation, a person must look at the picture. This only
# raises a flag: nothing is ever published or counted from the (often garbled) OCR text.
VISUAL_CHECK_WORDS = re.compile(r"\b(christmas|xmas|nativity|masses|mass|reconciliation)\b", re.I)
_OCR_PAGE = re.compile(r'<p class="page-label">Page (\d+)</p>(.*?)(?=<p class="page-label">|\Z)', re.S)


def ocr_page_words(site: Path, folder: str, key: str, start: int, end: int, absolute: int) -> list[str]:
    """Wording that matters, found in the OCR text of one page of this parish's bulletin.

    The OCR page labels are not reliable: most parishes are labelled 1, 2, 3 from their own first
    page, some use the mega-PDF page number, some have one label for several pages. So the labels
    are used only when they clearly line up with the mapped pages; otherwise the whole OCR text of
    the parish is searched. A flag costs a look, a miss costs a Mass."""
    path = site / "parishes" / folder / f"{key}-ocr.html"
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError:
        return []
    found = _OCR_PAGE.findall(raw)
    labels = [int(n) for n, _ in found]
    texts = [text for _, text in found]
    if labels == list(range(start, end + 1)):          # labelled with the mega-PDF page numbers
        text = texts[absolute - start]
    elif labels == list(range(1, end - start + 2)):    # labelled from this parish's own page 1
        text = texts[absolute - start]
    else:                                              # cannot tell which text is this page
        text = raw
    return sorted({m.group(1).lower() for m in VISUAL_CHECK_WORDS.finditer(plain(text))})


def summarize(results, unmapped):
    # One count per state; these always add up to expected_parishes. No state here is a
    # pass: text_screened only means the text was read, and only a person can verify.
    by_state = Counter(state for r in results for state in r["coverage"]["by_parish"].values())
    if unmapped:
        by_state["unmapped_inventory"] = len(unmapped)
    return {
        "parishes_by_state": dict(sorted(by_state.items())),
        "parishes_person_verified": 0,
        "expected_parishes": sum(r["coverage"]["expected"] for r in results) + len(unmapped),
        "parishes_text_screened": sum(r["coverage"]["text_screened"] for r in results),
        "parishes_source_unverified": sum(r["coverage"]["source_unverified"] for r in results) + len(unmapped),
        "unmapped_inventory_parishes": unmapped,
        "reviewed_mass_differences": sum(len(r["publisher_differences"]) for r in results),
        "reviewed_event_differences": sum(len(r["reviewed_event_differences"]) for r in results),
        "candidate_differences": sum(len(r["review"]) for r in results),
        "visual_check_flags": sum(len(r["visual_check_flags"]) for r in results),
        "text_with_large_image_pages": sum(len(r["text_with_large_image"]) for r in results),
        "picture_check_failed": sorted(r["image_check_error"] for r in results if r.get("image_check_error")),
        "media_readiness": "blocked" if any(r["media_readiness"] == "blocked" for r in results) else "unverified",
    }


def check_diocese(site: Path, folder: str, today: date, pdftotext: str, *, inventory=None, reviewed=None):
    inventory = inventory or {}
    reviewed = reviewed or {}
    slug = SLUGS.get(folder, folder.replace("_", "-"))
    files = {}
    for kind, directory in (("mass", "christmas"), ("event", "events")):
        for mode, suffix in (("reader", ""), ("broadcast", "broadcast")):
            path = site / directory / slug / suffix / "index.html"
            if path.is_file():
                files[kind, mode] = path.read_text(encoding="utf-8")
    grid = {k: formatted_rows(v, folder, *k) for k, v in files.items()}
    copy = {k: copy_rows(files.get((k, "broadcast"), ""), folder, k) for k in ("mass", "event")}
    marker = re.search(r'(\d{2}/\d{2}/\d{4}) to (\d{2}/\d{2}/\d{4})', files.get(("event", "broadcast"), ""))
    window = tuple(uk_date(t) for t in marker.groups()) if marker else (today, today + timedelta(days=6))
    result = {"diocese": folder, "slug": slug, "listing_pages": sorted(f"{k}:{m}" for k, m in files),
              "source_state": "input_missing", "mapped_bulletins": 0, "source_gaps": [], "counts": {}, "review": [],
              "visual_check_flags": [], "text_with_large_image": []}
    result["publisher_differences"] = check_publisher_schedules(folder, today, {
        "reader": grid.get(("mass", "reader"), []), "broadcast": grid.get(("mass", "broadcast"), []),
        "copy": copy["mass"],
    })
    if None in window or window[1] < window[0]:
        window = (today, today + timedelta(days=6))
    result["reviewed_events_checked"], result["reviewed_event_differences"] = check_reviewed_events(
        folder, today, window, {
            "reader": grid.get(("event", "reader"), []), "broadcast": grid.get(("event", "broadcast"), []),
            "copy": copy["event"],
        }, inventory, reviewed, site=site)
    missing_outputs = [f"{kind}:{mode}" for kind in ("mass", "event") for mode in ("reader", "broadcast")
                       if (kind, mode) not in files]
    missing_outputs.extend(f"{kind}:copy" for kind in ("mass", "event") if ((kind, "broadcast") in files
                           and not re.search(r'<textarea\b[^>]*class="plain"', files[kind, "broadcast"])))
    result["missing_outputs"] = missing_outputs
    result["media_readiness"] = "blocked" if (
        missing_outputs or result["publisher_differences"] or result["reviewed_event_differences"]
    ) else "unverified"
    coverage = {key: ("no_mapped_source" if row.get("outcome") == "ok" else "no_mapped_source_not_ok")
                for key, row in sorted(inventory.items())}
    result["coverage"] = {"expected": len(coverage), "text_screened": 0, "source_unverified": len(coverage),
                          "by_parish": coverage}
    stem = site / "mega_pdf" / f"{folder}_mega_bulletin"
    pdf, mapped = stem.with_suffix(".pdf"), stem.with_suffix(".pages.json")
    def mark_ok_parishes(state):
        for key, row in inventory.items():
            if row.get("outcome") == "ok":
                coverage[key] = state

    if not (pdf.is_file() and mapped.is_file()):
        mark_ok_parishes("input_missing")
        return result
    try:
        index = json.loads(mapped.read_text(encoding="utf-8"))
        issue = date.fromisoformat(index["date"])
        if not isinstance(index["parishes"], dict) or index["pdf"] != pdf.name:
            raise ValueError("invalid map")
        result["issue"] = issue.isoformat()
        result["mapped_bulletins"] = len(index["parishes"])
        if not 0 <= (today - issue).days <= 13:
            result["source_state"] = "stale_or_future_issue"
            mark_ok_parishes("stale_or_future_issue")
            return result
        data = subprocess.run([pdftotext, "-layout", "-enc", "UTF-8", str(pdf), "-"], check=True,
                              capture_output=True, timeout=60).stdout.decode("utf-8")
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        result["source_state"] = f"unreadable:{type(exc).__name__}"
        mark_ok_parishes("unreadable")
        return result
    result["source_state"] = "scanned"
    pages = data.split("\f")
    if pages[-1] == "":
        pages.pop()
    year = today.year if today.month > 1 else today.year - 1
    christmas = date(year, 11, 22) <= today <= date(year+1, 1, 10)
    counts = Counter()
    # Which mapped pages carry a large picture, per parish. Only text pages matter (an image-only
    # page is already a gap), and only parishes that could otherwise count as text-screened.
    large_images: dict[str, list[int]] = {}
    spans = {}
    for key, entry in index["parishes"].items():
        if (isinstance(entry, dict) and type(entry.get("start_page")) is int and type(entry.get("end_page")) is int
                and 1 <= entry["start_page"] <= entry["end_page"] <= len(pages)):
            spans[key] = range(entry["start_page"], entry["end_page"] + 1)
    before = len(IMAGE_CHECK_ERRORS)
    big_pages = large_image_pages(pdf, {n for r in spans.values() for n in r if len(words(pages[n-1])) >= 12})
    if len(IMAGE_CHECK_ERRORS) > before:
        result["image_check_error"] = IMAGE_CHECK_ERRORS[-1]
    for key, r in spans.items():
        if hits := [n for n in r if n in big_pages]:
            large_images[key] = hits
    for key, entry in sorted(index["parishes"].items()):
        start, end = (entry.get("start_page"), entry.get("end_page")) if isinstance(entry, dict) else (None, None)
        if not SAFE_KEY.fullmatch(key) or type(start) is not int or type(end) is not int or not 1 <= start <= end <= len(pages):
            result["source_gaps"].append({"parish": key, "reason": "invalid_page_map"})
            if key in coverage:
                coverage[key] = "invalid_page_map"
            continue
        if key in coverage:
            # A mapping is not proof of date: do not count a mismatched issue or non-OK register entry.
            registered = inventory[key]
            if registered.get("outcome") == "ok" and registered.get("last_pdf_week") == issue.isoformat():
                text_pages = [n for n in range(start, end+1) if len(words(pages[n-1])) >= 12]
                if len(text_pages) != end - start + 1:
                    coverage[key] = "weak_text"
                elif big := large_images.get(key):
                    coverage[key] = "text_plus_image_needs_visual_check"
                    for n in big:
                        result["text_with_large_image"].append({
                            "parish": key, "label": entry.get("display_name", key), "page": n,
                            "staged_pdf_page": f"mega_pdf/{pdf.name}#page={n}",
                            "parish_reader": f"/parishes/{folder}/{key}.html"})
                else:
                    coverage[key] = "text_screened"
            else:
                coverage[key] = "issue_or_status_mismatch"
        label = entry.get("display_name", key)
        seen = set()
        for absolute in range(start, end+1):
            page = pages[absolute-1]
            if len(words(page)) < 12:
                result["source_gaps"].append({"parish": key, "page": absolute, "reason": "scan_or_short_text_needs_visual_review"})
                if found := ocr_page_words(site, folder, key, start, end, absolute):
                    result["visual_check_flags"].append({
                        "parish": key, "label": label, "page": absolute, "ocr_words": found,
                        "staged_pdf_page": f"mega_pdf/{pdf.name}#page={absolute}",
                        "parish_reader": f"/parishes/{folder}/{key}.html"})
                    if coverage.get(key) == "weak_text":
                        coverage[key] = "visual_check_needed"
                continue
            for notice in candidate_rows(page, absolute, issue, today, christmas):
                identity = notice.kind, notice.day, notice.clock, notice.clue
                if identity in seen:
                    continue
                seen.add(identity)
                counts[notice.kind] += 1
                modes = ["reader", "broadcast", "copy"]
                if notice.kind == "event":
                    start_day, last_day = window
                    modes = modes if start_day <= date.fromisoformat(notice.day) <= last_day else ["reader"]
                checks = {m: compare(notice, copy[notice.kind] if m == "copy" else grid.get((notice.kind, m), []), key, label) for m in modes}
                for verdict in checks.values():
                    counts[verdict] += 1
                if any(v != "matched_candidate" for v in checks.values()):
                    result["review"].append({"parish": key, "label": label, "staged_pdf_page": f"mega_pdf/{pdf.name}#page={absolute}",
                                             "parish_reader": f"/parishes/{folder}/{key}.html",
                                             "kind": notice.kind, "day": notice.day, "clock": notice.clock,
                                             "after_mass": notice.after_mass, "checks": checks})
    if result["visual_check_flags"]:
        result["media_readiness"] = "blocked"
    result["coverage"]["text_screened"] = sum(state == "text_screened" for state in coverage.values())
    result["coverage"]["source_unverified"] = len(coverage) - result["coverage"]["text_screened"]
    result["counts"] = dict(counts)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path)
    parser.add_argument("--as-of", type=date.fromisoformat, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--pdftotext", default="pdftotext")
    parser.add_argument("--inventory", type=Path, default=INVENTORY)
    opt = parser.parse_args()
    if opt.output.resolve().is_relative_to(opt.site.resolve()):
        parser.error("keep review evidence outside the public site directory")
    dioceses = json.loads(CONFIG.read_text(encoding="utf-8"))["dioceses"]
    register = json.loads(opt.inventory.read_text(encoding="utf-8"))["parishes"]
    reviewed = json.loads(REVIEWED_EVENTS.read_text(encoding="utf-8"))["parishes"]
    groups, unmapped = inventory_groups(register, dioceses)
    results = [check_diocese(opt.site, d["key"], opt.as_of, opt.pdftotext, inventory=groups[d["key"]],
                             reviewed=reviewed) for d in dioceses]
    coverage = summarize(results, unmapped)
    opt.output.write_text(json.dumps({"as_of": opt.as_of.isoformat(), "scope": "candidate triage only; not media clearance",
                                      "coverage": coverage, "dioceses": results}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Source inventory: {coverage['parishes_text_screened']}/{coverage['expected_parishes']} registered parishes text-screened; "
          f"{coverage['parishes_source_unverified']} source-unverified. "
          f"{coverage['reviewed_event_differences']} reviewed event differences. "
          f"Media readiness: {coverage['media_readiness']}.")
    print("Parishes by state (none is a pass; only a person can verify): "
          + ", ".join(f"{k} {v}" for k, v in coverage["parishes_by_state"].items()) + ".")
    if coverage["picture_check_failed"]:
        print("WARNING: the large-picture check could not run for: " + "; ".join(coverage["picture_check_failed"])
              + ". Those parishes may be counted text-screened wrongly.")
    print(f"Text pages that also carry a large picture, so not counted as text-screened: "
          f"{coverage['text_with_large_image_pages']} pages (needs a visual check).")
    print(f"Image-only pages with Christmas, Mass or Reconciliation wording that a person must look at: "
          f"{coverage['visual_check_flags']} (media readiness stays blocked while any is open).")
    print(f"Listing coverage: {sum(r['source_state'] == 'scanned' for r in results)}/{len(results)} diocesan PDF maps processed; "
          f"{sum(len(r['source_gaps']) for r in results)} source pages/entries need separate review; "
          f"{sum(len(r['review']) for r in results)} PDF candidate differences; "
          f"{sum(len(r['publisher_differences']) for r in results)} reviewed publisher differences. "
          "Not media clearance.")


if __name__ == "__main__":
    main()
