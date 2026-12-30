"""Publish-time additions to the built site (run in deploy-pages.yml on _site).

1. Christmas pages: /christmas/ (all Ireland) and /christmas/<diocese>/ list
   Christmas Masses, services and events copied from this week's parish
   newsletter text, each linked to its newsletter. Season only (22/11 to the
   Baptism of the Lord).
2. Search-friendly titles, descriptions and share previews (og:) on parish
   and diocese pages: "Ballybay Parish Newsletter – 29/11/2026 | Clogher".
3. A small Share button (WhatsApp, Facebook, copy link) on parish pages.
4. docs/assets/season.js on every page: Advent / Christmas touches by date.

Only parishes whose bulletin is current this week (parish_status.json
outcome "ok") feed the Christmas pages, so old notices never appear.

Usage: python scripts/enrich_site.py _site [parishes/parish_status.json] [YYYY-MM-DD]
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

try:
    from scripts.christmas_publisher_schedules import archive_path, publisher_schedules, review_text, reviewed_listing_identity, reviewed_venue
except ModuleNotFoundError:  # direct script invocation
    from christmas_publisher_schedules import archive_path, publisher_schedules, review_text, reviewed_listing_identity, reviewed_venue

try:
    from scripts import changed_days, mass_times_page, whats_on_cards, whats_on_page
except ModuleNotFoundError:  # direct script invocation
    import changed_days
    import mass_times_page
    import whats_on_cards
    import whats_on_page

try:
    from harvester.reader_notice import NOTICE, add_notice, notice_html
except ModuleNotFoundError:  # direct script invocation: put the repo root on the path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from harvester.reader_notice import NOTICE, add_notice, notice_html

BASE = "https://www.parishpress.ie"

# Parish page folders whose diocese page has a longer slug.
FOLDER_TO_DIOCESE_SLUG = {
    "galway": "galway-kilmacduagh-and-kilfenora",
    "ardagh": "ardagh-and-clonmacnoise",
}

# ── Christmas extraction ────────────────────────────────────────────────
_XMAS = re.compile(
    r"christmas|nollaig|midnight mass|\bcarols?\b|\bcrib\b|st\.? stephen|new year'?s? (?:eve|day)"
    r"|epiphany|advent (?:penitential|reconciliation|service|confession)",
    re.I,
)
_TIME = re.compile(
    r"\b\d{1,2}(?:[.:]\d{2})?\s?(?:a\.?m\.?|p\.?m\.?)(?![a-z])|\bmidnight\b|\bnoon\b", re.I
)
_SERVICE = re.compile(
    r"\bmass(?:es)?\b|vigil|liturgy|service|confession|reconciliation|penitential|adoration"
    r"|novena|blessing of|\bcrib\b|eucharist",
    re.I,
)
_EVENT = re.compile(
    r"fair|market|party|concert|coffee morning|bake|raffle|draw|santa|panto|dinner|lunch|quiz"
    r"|bingo|craft|sale|choir|hamper|appeal|collection|walk|swim|dip",
    re.I,
)
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])(?<!\bSt\.)(?<!\bDr\.)(?<!\bFr\.)(?<!\bMr\.)(?<!\bMrs\.)\s+(?=[A-Z0-9])")
MAX_ITEM_CHARS = 320
MAX_ITEMS_PER_PARISH = 6


def _baptism_of_the_lord(year: int) -> date:
    """Sunday after 6 January (Epiphany kept on 6 January in Ireland)."""
    epiphany = date(year, 1, 6)
    ahead = 6 - epiphany.weekday()  # Monday=0 … Sunday=6
    return date.fromordinal(epiphany.toordinal() + (ahead if ahead > 0 else 7))


def season_is_on(today: date) -> bool:
    """Christmas pages: from 22 November to the Baptism of the Lord."""
    return today >= date(today.year, 11, 22) or today <= _baptism_of_the_lord(today.year)


# OCR sometimes spaces out the digits of a time: "9 .3 0 am", "1 0 .0 0 a m" (Cookstown, 07/12/2026).
_SPACED_TIME = re.compile(r"(?<![\d.:])(\d)(?: ?(\d))? ?([.:]) ?([0-5]) ?(\d) ?([ap]) ?\.? ?m\b", re.I)


def _fix_spaced_times(text: str) -> str:
    """Repair digits split by OCR ("9 .3 0 am"). Times already readable as printed ("7.00 p.m.") are left alone."""
    def fix(m: re.Match) -> str:
        if re.fullmatch(r"\d{1,2}[.:]\d{2} ?[ap]\.? ?m\.?", m.group(0), re.I):
            return m.group(0)
        return f"{m.group(1)}{m.group(2) or ''}{m.group(3)}{m.group(4)}{m.group(5)}{m.group(6).lower()}m"
    return _SPACED_TIME.sub(fix, text)


_SOURCE_P = re.compile(r'<p(?: id="pp-source-(\d+)")?>(.*?)</p>', re.S)

def _paragraphs(page_html: str, fix: bool = True, *, keep_page_markers: bool = False) -> list[str]:
    """Source paragraphs. ``fix=False`` keeps spaced-out OCR times exactly as printed (for checking)."""
    out = []
    for _, raw in _SOURCE_P.findall(page_html):
        text = html.unescape(re.sub(r"<[^>]+>", " ", raw))
        text = re.sub(r"\s+", " ", text).strip()
        if fix:
            text = _fix_spaced_times(text)
        if text and (keep_page_markers or not re.fullmatch(r"Page \d+", text)):
            out.append(text)
    return out


def _window(text: str, start: int, end: int) -> str:
    """Cut ``text`` to whole words around [start, end), marking cuts with …."""
    left = max(0, start - 140)
    right = min(len(text), end + 220)
    if left > 0:
        space = text.find(" ", left)
        left = space + 1 if 0 <= space < start else left
    if right < len(text):
        space = text.rfind(" ", end, right)
        right = space if space > end else right
    piece = text[left:right].strip()
    return ("…" if left > 0 else "") + piece + ("…" if right < len(text) else "")


_XMAS_JUNK = re.compile(
    r"intention|anniversar|month'?s mind|\bR\.?I\.?P\b|mass cards?|bouquet|opening times|ministers?\b|\brota\b|readers?\b"
    r"|practi[cs]es?|rehears|bulletin|deadline|office (?:is )?(?:closed|open)|\bfuneral|funeral mass"
    r"|baptism|pilgrimage|lough derg|\bfrom christmas\b|holy souls|donation box|generously|deceased|\bdied\b", re.I)


def _dates_all_past(text: str, today: date) -> bool:
    """True when ``text`` names dates and every one of them is before ``today`` (an old notice)."""
    found = []
    for rx in (_DATE_DM, _DATE_MD):
        for m in rx.finditer(text):
            g = m.groupdict()
            try:
                mo = g["m"][:3].lower()
                mo = _MONTHS[mo]
                yr = int(g["y"]) if g.get("y") else (today.year if mo >= today.month or today.month < 11 else today.year + 1)
                if today.month == 12 and mo <= 2 and not g.get("y"):
                    yr = today.year + 1
                found.append(date(yr, mo, int(g["d"])))
            except (KeyError, ValueError):
                continue
    return bool(found) and all(d < today for d in found)


def christmas_items(page_html: str, today: date | None = None) -> list[tuple[str, str]]:
    """[(kind, text)] with kind 'service' or 'event', from OCR page HTML.

    One item per Christmas mention that has a time near it. OCR text often
    has no full stops, so the item is a window around the Christmas word
    (or its sentence when short), never a whole run-on paragraph.
    """
    found: list[tuple[str, str]] = []
    seen: set[str] = set()
    for para in _paragraphs(page_html):
        sentences = _SENTENCE_SPLIT.split(para)
        used: set[int] = set()
        for i, sentence in enumerate(sentences):
            if i in used or not _XMAS.search(sentence):
                continue
            text = sentence
            if not _TIME.search(text) and i + 1 < len(sentences) and _TIME.search(sentences[i + 1]):
                text = text + " " + sentences[i + 1]
                used.add(i + 1)
            if len(text) > MAX_ITEM_CHARS:
                kw = _XMAS.search(text)
                times = [m for m in _TIME.finditer(text)]
                if not times:
                    continue
                near = min(times, key=lambda m: abs(m.start() - kw.start()))
                if abs(near.start() - kw.start()) > 200:
                    continue
                text = _window(text, min(kw.start(), near.start()), max(kw.end(), near.end()))
            if not _TIME.search(text):
                continue
            if _XMAS_JUNK.search(text) or (today and _dates_all_past(text, today)):
                continue
            if re.match(
                r"\s*(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*\.?\s+\d{1,2}(?:st|nd|rd|th)?\s+\d{1,2}[.:]?\d{0,2}\s?[ap]m", text, re.I
            ):
                continue  # a Mass timetable row ("Sunday 13th Dec 11:00am ... Christmas Carol Service")
            key = re.sub(r"\W+", " ", text.lower()).strip()
            if any(key in old or old in key for old in seen):
                continue
            seen.add(key)
            if _SERVICE.search(text):
                kind = "service"
            elif _EVENT.search(text):
                kind = "event"
            else:
                kind = "service" if re.search(r"\bmass\b|midnight", text, re.I) else "event"
            found.append((kind, text))
            if len(found) >= MAX_ITEMS_PER_PARISH:
                return found
    return found


# ── Christmas Eve / Christmas Day Mass times (the table) ──────────────
_DAY_MARK = re.compile(
    r"(?P<eve>christmas\s+eve\b|oíche\s+nollag|vigil\s+mass\s+of\s+christmas(?:\s+eve)?|midnight\s+mass"
    r"|(?:thu(?:rs?(?:day)?)?,?\s+)?24(?:th)?\s+dec(?:ember|\.)?\b|(?:thu(?:rs?(?:day)?)?,?\s+)?dec(?:ember|\.)?\s+24(?:th)?\b"
    r"|thu(?:rs?(?:day)?)?,?\s+24(?:th)?\b)"
    r"|(?P<day>christmas\s+(?:day|morning)\b|lá\s+(?:na\s+)?nollag|dawn\s+mass"
    r"|(?:fri(?:day)?,?\s+)?25(?:th)?\s+dec(?:ember|\.)?\b|(?:fri(?:day)?,?\s+)?dec(?:ember|\.)?\s+25(?:th)?\b"
    r"|fri(?:day)?,?\s+25(?:th)?\b)"
    r"|(?P<stop>st\.?\s+stephen|stephen'?s\s+day|new\s+year|weekend\s+(?:of|mass)|masses\s+as\s+usual"
    r"|holy\s+family|epiphany|\b(?:26|27|31)(?:st|th)?\s+dec|\bdec(?:ember|\.)?\s+(?:26|27|31)(?:st|th)?\b|\bjanuary\b|\bconfessions?\b|\bpenitential\b"
    r"|\bchoir\s+practi[cs]e|\breaders?\b|\bministers?\b|\brota\b|\bcarols?\b|\bconcert\b|\breconciliation\b)",
    re.I,
)
# A clock time in a timetable; bare "7.30" counts here (not after £/€).
_CLOCK = re.compile(
    r"(?<![£€\d.,:])\b(?:12(?:[.:]00)?\s?noon\b|\d{1,2}(?:[.:]\d{2})?\s?(?:a\.?m\.?|p\.?m\.?)(?![a-z])"
    r"|(?:1[0-2]|[1-9])[.:][0-5]\d(?![\d%])|(?:12\s+)?midnight\b(?!\s+mass)|\bnoon\b)",
    re.I,
)
# An explicit venue-led sentence, sometimes split by OCR just before the date.
_NEXT_MASS = re.compile(
    r"(?P<venue>[A-ZÀ-Þ][\w’'-]*(?:\s+[A-ZÀ-Þ][\w’'-]*){0,4})"
    r":\s*(?i:next mass will take place on)\s+"
    r"(?:(?i:Thursday|Friday)\s+)?(?P<date>24|25)(?i:th)?\s+(?i:December)\s+"
    r"(?i:at)\s+(?P<time>" + _CLOCK.pattern + r")"
)


def _with_printed_venue(paras: list[str], day: str, line: str) -> str:
    if not re.match(r"^at\s+", line, re.I) or not _CLOCK.fullmatch(line.split(maxsplit=1)[-1]):
        return line
    date_number = "24" if day == "eve" else "25"
    expected = line.split(maxsplit=1)[1]
    matches = [
        m.group() for m in _NEXT_MASS.finditer(" ".join(paras))
        if m["date"] == date_number and m["time"] == expected
    ]
    return matches[0] if len(matches) == 1 else line

# Words that show a mention is not the Mass timetable itself.
_NOT_TIMETABLE = re.compile(
    r"practi[cs]e|rehears|collection|envelope|bouquet|office|closed|deadline|book(?:ing)?"
    r"|registration|from\s+christmas|after\s+christmas|until\s+christmas|before\s+christmas"
    r"|dinner|lunch|party|held|draw|event|repose|anniversary|month'?s\s+mind|\brip\b"
    r"|january|february|march|april|\bmay\b|june|july|august|september|october|november"
    r"|in\s+preparation|excluding|\bnew\s+(?:weekend\s+)?mass\s+schedule|£|€",
    re.I,
)
MAX_TIMES_CELL = 220


def _cut_after_last_time(segment: str) -> str:
    """Keep the segment up to its last time plus a church name after it."""
    times = list(_CLOCK.finditer(segment))
    if not times:
        return ""
    end = times[-1].end()
    if segment[end - 1] == ".":  # "11am." ends the sentence, unless a church follows
        church = re.match(r"\s+(?:St\.?|Saint|Church|Cathedral|Our\s+Lady)\s[^.;!?:]{0,40}", segment[end:])
        return (segment[:end] + (church.group(0) if church else "")).strip(" ,–—-:&")
    tail = re.match(r"(?:St\.|[^.;!?\n“”\"])*?(?=[.;!?“”\"]|\s[-–—]\s|$|\s(?:[A-Z][A-Z]+\b))", segment[end:end + 45])
    tail_text = tail.group(0) if tail else ""
    tail_text = re.split(
        r"\s(?:Please|All|Everyone|There|This|We|Our|Parish|Reconciliation|Confessions?|Due|Synodal|Note|Update"
        r"|The\s+(?!Cathedral|Church))\b",
        tail_text,
    )[0]
    if len(tail_text) >= 44:  # cut by the length limit: drop the broken word
        tail_text = tail_text.rsplit(" ", 1)[0]
    tail_text = re.sub(r"\s*\([^)]*$", "", tail_text)  # "(with" with no closing bracket
    if ":" in tail_text:  # "…11:30am Purgatory Is A Bridal Veil: An article" is the next article, not a church
        tail_text = ""
    return (segment[:end] + tail_text).strip(" ,–—-:&")


# A structured Mass schedule can be grouped by venue or by day. Parse its
# labels and times together rather than inferring a venue from the tail of
# a time span. Only take this path under an explicit Christmas Mass heading.
_MASS_SCHEDULE = re.compile(
    r"\bchristmas(?:\s+20\d{2})?\s+mass(?:es)?\s+(?:times|schedule)\b\s*[:–—-]?", re.I
)
_SCHEDULE_DAY = re.compile(r"christmas\s+(eve|day|morning)\s*:", re.I)
_VENUE_WORD = r"(?:[A-ZÀ-Þ][^\W\d_]*(?:[’'’-][^\W\d_]+)*|of|the|and)"
_VENUE = re.compile(rf"(?P<name>{_VENUE_WORD}\.?(?:(?:, ?| ){_VENUE_WORD}){{0,8}})\s*:")
_TIME_JOIN = re.compile(r"\s*(?:&|and|,)\s*", re.I)
_MASS_NOTE = re.compile(r"\s*[-–—]\s*(?:children[’']s|vigil|family)\s+mass\b", re.I)


def _labelled_schedule(paras: list[str]) -> dict[str, list[str]] | None:
    for i, para in enumerate(paras):
        heading = _MASS_SCHEDULE.search(para)
        if not heading:
            continue
        # OCR sometimes starts a new paragraph mid-schedule. Only consume
        # consecutive timetable tokens; a notice or sentence ends the block.
        rest = " ".join([para[heading.end():], *paras[i + 1:i + 9]]).lstrip()
        venue_first = _SCHEDULE_DAY.match(rest) is None
        out: dict[str, list[str]] = {"eve": [], "day": []}
        venues: set[str] = set()
        venue = day = None
        while rest:
            mark = _SCHEDULE_DAY.match(rest)
            if mark:
                day = "eve" if mark[1].lower() == "eve" else "day"
                rest = rest[mark.end():].lstrip()
                if not venue_first:
                    venue = None
            else:
                label = _VENUE.match(rest)
                if not label:
                    break
                name = label["name"]
                if _NOT_TIMETABLE.search(name) or _DAY_MARK.search(name):
                    break
                venue = name
                rest = rest[label.end():].lstrip()
                if venue_first:
                    day = None
                    continue
            if not (venue and day):
                if mark and not venue_first:
                    continue
                break
            first = _CLOCK.match(rest)
            if not first:
                break
            end = first.end()
            while (join := _TIME_JOIN.match(rest, end)) and (time := _CLOCK.match(rest, join.end())):
                end = time.end()
            clocks = rest[:end].rstrip(".")
            rest = rest[end:]
            if note := _MASS_NOTE.match(rest):
                rest = rest[note.end():]
            rest = rest.lstrip(" .;")
            entry = f"{venue}: {clocks}"
            if entry not in out[day]:
                out[day].append(entry)
            venues.add(venue)
            if not venue_first:
                venue = None
        if len(venues) >= 2 and out["eve"] and out["day"]:
            return out
    return None


_VF_MARK = re.compile(r"christmas\s+(eve|day)\s*:\s*(?=\d|midnight|noon)", re.I)


def _venue_first_schedule(paras: list[str]) -> dict[str, list[str]] | None:
    """"St Columba's Church, Termon Christmas Eve: 9pm Christmas Day: 9am St Brigid's Church, Golan Christmas Day: 9:30am":
    the church is printed BEFORE its day labels (Gartan/Termon, 07/12/2026)."""
    for para in paras:
        if len(_VF_MARK.findall(para)) < 3:
            continue
        out: dict[str, list[str]] = {"eve": [], "day": []}
        venues: set[str] = set()
        pos = 0
        venue = ""
        for m in _VF_MARK.finditer(para):
            gap = para[pos:m.start()]
            if pos == 0:
                gap = re.split(r"[.!?]\s+", gap)[-1]
            gap = gap.strip(" ,;:-–&")
            if gap:
                if len(gap) > 70 or _CLOCK.search(gap) or not gap[0].isupper():
                    break
                venue = gap
            if not venue:
                break
            first = _CLOCK.match(para, m.end())
            if not first:
                break
            end = first.end()
            while (join := _TIME_JOIN.match(para, end)) and (time := _CLOCK.match(para, join.end())):
                end = time.end()
            kind = "eve" if m.group(1).lower() == "eve" else "day"
            out[kind].append(f"{venue}: {para[m.end():end].rstrip('.')}")
            venues.add(venue)
            pos = end
        else:
            if len(venues) >= 2 and out["eve"] and out["day"]:
                return out
    return None


_PLAIN_DAY = re.compile(r"christmas\s+(eve|day)\b\s*[:–—-]?\s*", re.I)


def _churches_after_day_heading(paras: list[str]) -> dict[str, list[str]] | None:
    """One clock per full church name; paragraph boundaries may fall between churches."""
    for i, para in enumerate(paras):
        heading = _MASS_SCHEDULE.search(para)
        if not heading:
            continue
        rest = " ".join((para[heading.end():], *paras[i + 1:i + 5])).strip()
        rest = re.sub(r"^20\d{2}\s*", "", rest).lstrip(" :–—-")
        out: dict[str, list[str]] = {"eve": [], "day": []}
        churches = set()
        day = None
        while rest:
            if mark := _PLAIN_DAY.match(rest):
                day = mark[1].lower()
                rest = rest[mark.end():]
            clock = _CLOCK.search(rest)
            if day is None or clock is None or clock.start() > 75:
                break
            name = rest[:clock.start()].strip(" :–—-.")
            if (
                not re.fullmatch(r"[A-ZÀ-Þ][\w .,'’&-]{2,72}", name)
                or not re.search(r"\b(church|cathedral|chapel)\b", name, re.I)
                or _NOT_TIMETABLE.search(name) or _DAY_MARK.search(name)
            ):
                break
            churches.add(name)
            out[day].append(f"{name}: {clock.group().rstrip('.')}")
            rest = rest[clock.end():].lstrip(" .;")
        if len(churches) > 1 and all(out.values()):
            return out
    return None


def _times_before_printed_day(paras: list[str]) -> dict[str, list[str]] | None:
    """Parse 'at 6pm & 9pm on Christmas Eve ... at 10.30 on Christmas Day'."""
    for para in paras:
        if not re.search(r"\bchristmas\b.{0,30}\bmass(?:es)?\b", para, re.I):
            continue
        out: dict[str, list[str]] = {"eve": [], "day": []}
        for at in re.finditer(r"\bat\s+", para, re.I):
            first = _CLOCK.match(para, at.end())
            if not first:
                continue
            end = first.end()
            while (join := _TIME_JOIN.match(para, end)) and (time := _CLOCK.match(para, join.end())):
                end = time.end()
            anchor = re.match(r"\s+on\s+christmas\s+(eve|day)\b", para[end:], re.I)
            if anchor:
                out[anchor[1].lower()].append(para[at.end():end].rstrip("."))
        if all(out.values()):
            return out
    return None


def _split_mass_table(paras: list[str]) -> dict[str, list[str]] | None:
    """Read consecutive OCR cells only when both days have explicit headings."""
    rows = {"eve": [], "day": []}
    day = None
    clock = re.compile(rf"(?:{_CLOCK.pattern})\.?", re.I)
    venue = re.compile(rf"{_VENUE_WORD}\.?(?:(?:, ?| ){_VENUE_WORD}){{0,8}}")
    for i, line in enumerate(paras):
        if line.lower() in ("christmas eve", "christmas eve 24th"):
            if not any(_MASS_SCHEDULE.search(h) for h in paras[max(0, i - 6):i]):
                continue
            rows = {"eve": [], "day": []}
            day = "eve"
        elif day == "eve" and line.lower() in ("christmas day", "christmas day 25th"):
            day = "day"
        elif day == "eve" and re.fullmatch(r"(?:\w+ )?25th December", line, re.I):
            continue
        elif day:
            if clock.fullmatch(line) and venue.fullmatch(paras[i-1]):
                continue
            name, _, tm = line.rpartition(" ")
            if venue.fullmatch(line) and i+1 < len(paras) and clock.fullmatch(paras[i+1]):
                name, tm = line, paras[i+1]
            if (not (venue.fullmatch(name) and clock.fullmatch(tm)) or _NOT_TIMETABLE.search(name)
                    or _DAY_MARK.search(name)):
                break
            rows[day].append(f"{name}: {tm}")
    if all(rows.values()) and len(rows["eve"]) >= 2:
        return rows
    return None


_VENUE_CLOCK_ROW = re.compile(
    rf"(?P<venue>{_VENUE_WORD}\.?(?:(?:, ?| ){_VENUE_WORD}){{0,7}})\s*:\s*(?P<times>.+)"
)
_EXPLICIT_VIGIL_HEADING = re.compile(
    r"christmas\s+eve\s+(?:vigil\s+)?mass(?:es)?(?:\s+times)?\s*:?", re.I
)
_EXPLICIT_DAY_HEADING = re.compile(r"christmas\s+day(?:\s+mass(?:es)?(?:\s+times)?)?\s*:?", re.I)
_MASS_VENUE_CUE = re.compile(r"\b(?:cathedral|church|chapel|st\.?\s+\w+)\b", re.I)
_MASS_ADJACENT_NOTICE = re.compile(r"\b(?:crib|carols?|concert|confessions?|penitential|reconciliation|choir|novena)\b", re.I)


def _known_mass_venue(venue: str, masthead: list[str]) -> bool:
    if _MASS_ADJACENT_NOTICE.search(venue):
        return False
    # All place labels are only supported when the source masthead
    # names them alongside explicit churches, not from prose or other notices.
    for i, line in enumerate(masthead):
        if not _MASS_VENUE_CUE.search(line) or ":" in line or _CLOCK.search(line):
            continue
        header = line
        if line.endswith((",", "&")) and i + 1 < len(masthead):
            header += " " + masthead[i + 1]
        aliases = re.split(r"\s*(?:,|&)\s*", header.rstrip("."))
        allowed = {label.casefold() for label in aliases}
        if any(label.startswith("cathedral of ") for label in allowed):
            allowed.add("cathedral")
        if venue.casefold() in allowed:
            return True
    return False



def _headed_christmas_venue_rows(paras: list[str]) -> dict[str, list[str]] | None:
    """Read consecutive, explicitly headed church rows without crossing another notice."""
    matches = []
    for i, heading in enumerate(paras):
        if not _EXPLICIT_VIGIL_HEADING.fullmatch(heading):
            continue
        out: dict[str, list[str]] = {"eve": [], "day": []}
        day = "eve"
        closed = False
        for line in paras[i+1:i+1+2*RAW_LINE_LIMIT]:
            if day == "day" and re.fullmatch(r"following days of (?:the )?christmas octave\s*:?", line, re.I):
                closed = True
                break
            if day == "eve" and _EXPLICIT_DAY_HEADING.fullmatch(line):
                day = "day"
                continue
            row = _VENUE_CLOCK_ROW.fullmatch(line)
            if not row or _NOT_TIMETABLE.search(row["venue"]) or _DAY_MARK.search(row["venue"]):
                break
            if not _known_mass_venue(row["venue"], paras[:min(i, 8)]):
                break
            tail = row["times"]
            clock = _CLOCK.match(tail)
            if not clock:
                break
            end = clock.end()
            while (join := _TIME_JOIN.match(tail, end)) and (clock := _CLOCK.match(tail, join.end())):
                end = clock.end()
            if tail[end:].strip(" ."):
                break
            out[day].append(line.rstrip("."))
        if closed and all(2 <= len(rows) < RAW_LINE_LIMIT for rows in out.values()):
            matches.append(out)
    return matches[0] if len(matches) == 1 else None


def christmas_mass_times(page_html: str, limit: int = 2) -> dict[str, list[str]]:
    """{"eve": [...], "day": [...]}: the printed Christmas Eve and Christmas
    Day Mass time lines of one newsletter, as printed (churches kept).

    Only text right after a Christmas Eve / Christmas Day / 24th / 25th
    December heading, up to the next day heading, and only when a time comes
    within a few words of it. Choir practice, collections and the like are left out.
    """
    out: dict[str, list[str]] = {"eve": [], "day": []}
    seen: set[str] = set()
    paras = _paragraphs(page_html)
    if headed := _headed_christmas_venue_rows(paras):
        return headed
    if table := _split_mass_table(paras):
        return table
    # A church name and its day labels may each occupy a separate OCR line.
    for i, line in enumerate(paras[:-1]):
        if i and _VF_MARK.match(paras[i-1]):
            continue
        if not (re.search(r"\bchurch\b", line, re.I) and len(line) <= 70
                and _VF_MARK.match(paras[i+1]) and not _CLOCK.search(line)):
            continue
        block = []
        for j in range(i, min(i+32, len(paras))):
            cell = paras[j]
            if not (_VF_MARK.match(cell) or (j+1 < len(paras) and _VF_MARK.match(paras[j+1])
                    and re.search(r"\bchurch\b", cell, re.I) and len(cell) <= 70)):
                break
            block.append(cell.rstrip(".:"))
        if result := _venue_first_schedule([" ".join(block)]):
            return result
    if labelled := _labelled_schedule(paras):
        return labelled
    if venue_first := _venue_first_schedule(paras):
        return venue_first
    if church_list := _churches_after_day_heading(paras):
        return church_list
    if clock_first := _times_before_printed_day(paras):
        return clock_first
    merged: list[str] = []
    i = 0
    while i < len(paras):
        para = paras[i]
        # A heading on its own ("CHRISTMAS EVE", "VIGIL MASSES [Thurs 24th Dec]")
        # takes the times printed in the paragraph under it.
        if (len(para) < 70 and not _CLOCK.search(para) and i + 1 < len(paras)
                and re.search(r"christmas\s+(?:eve|day|morning)|24(?:th)?\s+dec|25(?:th)?\s+dec", para, re.I)):
            para = para + " " + paras[i + 1]
            i += 1
        merged.append(para)
        i += 1
    for para in merged:
        marks = list(_DAY_MARK.finditer(para))
        covered = -1
        for i, m in enumerate(marks):
            kind = "eve" if m.group("eve") else "day" if m.group("day") else None
            if not kind or m.start() < covered:
                continue
            # "Thursday 24th December Christmas Eve" is one heading, not two.
            first_mark = i
            while i + 1 < len(marks) and marks[i + 1].lastgroup == kind and marks[i + 1].start() - marks[i].end() <= 3:
                i += 1
            start = marks[i].end()
            # Runs to the next heading for another day ("Christmas Morning
            # Mass in Holy Cross" inside the Christmas Day list stays in it).
            nxt = next((j for j in range(i + 1, len(marks)) if marks[j].lastgroup != kind), len(marks))
            end = marks[nxt].start() if nxt < len(marks) else len(para)
            covered = end
            m = marks[first_mark]
            segment = para[start:end]
            # "11am St John’s Primary School – Carol Service": the school
            # belongs to the following labelled notice, not the Mass venue.
            if nxt < len(marks) and marks[nxt].group().lower().startswith("carol"):
                segment = re.sub(r"\s+(?:St\.?\s+)?(?:[A-Z][\w’'-]*\s+){1,5}Primary School\s*[-–—:]\s*$", "", segment)
            first = _CLOCK.search(segment)
            if not first or first.start() > 70:
                continue
            before = para[max(0, m.start() - 40): m.start()]
            if _NOT_TIMETABLE.search(segment[: first.start()]) or _NOT_TIMETABLE.search(before):
                continue
            if re.search(r"\b(?:from|until|till|finishing\s+on|starting\s+on|concludes\s+on|begins\s+on)\s*$", before, re.I):
                continue
            # "11am – 12noon & 2pm – 3pm" is opening hours (confessions), not Masses.
            if _CLOCK.match(re.sub(r"^\s*[-–—]\s*", "", segment[first.end():], count=1)) and re.match(
                    r"\s*[-–—]", segment[first.end():]):
                continue
            if re.search(r"midnight\s+mass", m.group(0), re.I):
                segment = m.group(0) + segment  # the heading is itself the time
            text = _cut_after_last_time(segment.strip(" :–—-,. "))
            text = re.sub(r"\s+", " ", text).strip()
            text = re.sub(r"^(?:(?:24|25)(?:th)?\b|dec(?:ember)?\b|20\d\d\b|masses\b|[\[\];:),.\-–—\s])+", "", text, flags=re.I)
            # OCR garbage ("70pm", "&30am") is worse than leaving the parish out.
            if re.search(r"(?<![.:\d])\b(?:1[3-9]|[2-9]\d)\s?[ap]\.?m\b|&\d|[a-z]{2}pm\b", text, re.I):
                continue
            # A rota of readers ("7pm – Eamon Murphy & Roisin Murphy") is not a timetable.
            if re.search(r"[ap]m\s*[-–—]?\s*[A-Z][a-z]+ [A-Z][a-z]+ (?:&|and) [A-Z][a-z]+ [A-Z][a-z]+", text):
                continue
            if not text or len(text) > MAX_TIMES_CELL:
                continue
            # Same notice printed twice (or OCR'd with different spacing): keep one.
            key = re.sub(r"\W+", "", text.lower())
            if key in seen:
                continue
            seen.add(key)
            if len(out[kind]) < limit:
                out[kind].append(_with_printed_venue(paras, kind, text))
    return out


# ── Accuracy rules (Frank 08/12/2026): what may be shown on the public lists ──
# Christmas Mass times and events can be read out on air, so a line is shown only
# when it is clearly a Mass/service time for 24 or 25 December of this year, from a
# recent newsletter, and every time in it is printed verbatim in the source.
# Anything less certain goes to a review list instead of the public page.
ACCURACY_NOTE = NOTICE  # one shared wording: harvester/reader_notice.py
RECENT_SUNDAYS = 2
RAW_LINE_LIMIT = 8  # more lines than this for one day: the list may be cut, so none is shown


def recent_cutoff(today: date) -> date:
    """The Sunday before the latest Sunday: newsletters dated before it are stale."""
    last_sunday = today - timedelta(days=(today.weekday() + 1) % 7)
    return last_sunday - timedelta(days=7 * (RECENT_SUNDAYS - 1))


def newsletter_date(row: dict) -> date | None:
    uk = _date_uk(row)
    m = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", uk)
    if not m:
        return None
    try:
        return date(int(m[3]), int(m[2]), int(m[1]))
    except ValueError:
        return None


def newsletter_problem(row: dict, today: date) -> str:
    """'' when the newsletter is recent enough to quote, else why not."""
    d = newsletter_date(row)
    if d is None:
        return "newsletter date unknown"
    if d < recent_cutoff(today):
        return f"newsletter dated {d.strftime('%d/%m/%Y')} is older than the last {RECENT_SUNDAYS} Sundays"
    if d > date.fromordinal(today.toordinal() + 7):
        return f"newsletter date {d.strftime('%d/%m/%Y')} is in the future (check the year)"
    return ""


def _raw_plain(page_html: str) -> str:
    """The newsletter text as printed (spaced-out OCR times NOT repaired)."""
    return " ".join(_paragraphs(page_html, fix=False))


def _body_fingerprint(page_html: str, name: str) -> str:
    import hashlib
    text = _raw_plain(page_html).lower()
    if name:
        text = text.replace(name.lower(), " ")
    text = re.sub(r"[^a-z0-9]+", "", text)
    return hashlib.sha1(text.encode()).hexdigest() if len(text) > 200 else ""


_WD_ANY = (r"(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday"
           r"|mon|tues?|wed|thu(?:rs?)?|fri|sat|sun)")
_WD_DATE_A = re.compile(rf"\b(?P<wd>{_WD_ANY})\b\.?,?\s*(?:dec(?:ember|\.)?\s*)?(?P<d>\d{{1,2}})(?:st|nd|rd|th)?\b(?!\s*[:.]\s*\d|\s*[ap]\.?m)", re.I)
_WD_DATE_B = re.compile(rf"\b(?P<wd>{_WD_ANY})\b\.?,?\s*(?P<d>\d{{1,2}})(?:st|nd|rd|th)?\s*(?:of\s+)?dec", re.I)
_DEC_DATE = re.compile(r"\b(?P<d>\d{1,2})(?:st|nd|rd|th)?\s*(?:of\s+)?dec(?:ember|\.)?\b|\bdec(?:ember|\.)?\s*(?P<d2>\d{1,2})(?:st|nd|rd|th)?\b", re.I)
_YEAR = re.compile(r"\b(20\d\d)\b")
_BAD_IN_LINE = re.compile(
    r"confession|reconciliation|penance|penitential|rehears|practi[cs]e|intention|\brota\b|reader|collection"
    r"|choir|anniversar|funeral|adoration|exposition|no mass|cancel|office|bouquet|raffle|draw\b|lotto"
    r"|free |counsell|retreat|booking|meeting|school mass|\brip\b|month'?s mind", re.I)
_BAD_BEFORE = re.compile(r"confession|reconciliation|penance|penitential|rehears|practi[cs]e|intention|adoration|exposition", re.I)
_MASS_WORD = re.compile(r"\bmass(?:es)?\b|\bvigil|liturgy|eucharist|\bservice", re.I)
_CHURCH_WORD = re.compile(r"\b(?:church|chapel|cathedral|basilica)\b", re.I)
_RANGE = re.compile(r"[ap]\.?m\.?\s*(?:[-–—]|to)\s*\d|(?:12\s?)?noon\s*(?:[-–—]|to)\s*\d|\d\s*(?:[-–—]|to)\s*\d{1,2}[.:]?\d{0,2}\s?[ap]\.?m", re.I)
_OK_LOWER = {
    "and", "or", "at", "in", "of", "the", "mass", "masses", "church", "chapel", "cathedral", "noon", "midnight",
    "am", "pm", "with", "de", "na", "an", "children’s", "children's", "childrens", "childrens’", "vigil", "family",
    "night", "morning", "dawn", "day", "eve", "christmas", "irish", "language", "through", "carol", "carols",
    "service", "liturgy", "all", "other", "evening", "first", "second", "special", "anticipated", "x-mas", "a.m", "p.m",
    "a.m.", "p.m.", "for", "children", "young", "families",
}
_CONNECTORS = {"and", "or", "at", "in", "of", "the", "with", "de", "na", "an", "for", "through", "&", "-", "–", "—", "/", "+"}
_TOKEN_STRIP = "()[]{}:;,.–—-/&+\"'’“”*•"
_UPPER_START = "ÀÁÂÃÄÅÉÍÓÚ"


def _grammar_problem(day: str, line: str) -> str:
    """Reject lines that are not a plain 'times + churches' list (trailing sentences, rotas, notes)."""
    tokens = line.replace("/", " / ").split()
    last_clock = -1
    for i, tok in enumerate(tokens):
        t = tok.strip(_TOKEN_STRIP)
        if not t:
            continue
        low = t.lower()
        if re.fullmatch(r"\d{1,2}[.:]\d{2}(?:am|pm|a\.m|p\.m)?|\d{1,2}(?:am|pm|a\.m|p\.m)", low) or low in {"noon", "midnight", "12noon"}:
            last_clock = i
            continue
        if low in {"am", "pm", "a.m", "p.m"} and i > 0 and re.fullmatch(r"\d{1,2}(?:[.:]\d{2})?", tokens[i - 1].strip(_TOKEN_STRIP)):
            last_clock = i
            continue
        if re.fullmatch(r"\d{1,2}(?:[.:]\d{2})?", low) and i + 1 < len(tokens) and tokens[i + 1].strip(_TOKEN_STRIP).lower() in {"am", "pm", "a.m", "p.m", "noon"}:
            continue
        if re.fullmatch(r"(?:24|25)(?:th)?", low):
            continue
        if any(ch.isdigit() for ch in t):
            return f"stray number '{t}'"
        if low in _OK_LOWER or t[0].isupper() or t[0] in _UPPER_START:
            continue
        return f"unexpected word '{t}'"
    if last_clock < 0:
        return "no clear time"
    if tokens[-1].strip(_TOKEN_STRIP).lower() in _CONNECTORS or tokens[-1].strip().lower() in _CONNECTORS:
        return "line ends mid-sentence"
    tail = tokens[last_clock + 1:]
    if len(tail) > 5:
        return "long text after the last time (probably another notice)"
    if any(re.fullmatch(_WD_ANY, w.strip(_TOKEN_STRIP), re.I) for w in tail):
        return "weekday after the last time"
    if re.search(r"\b(?:thu\w*|fri\w*)\.?\s+\d{1,2}(?:[.:]\d{2})?\s?(?:[ap]\.?m|noon)", line, re.I):
        return "a weekday straight before a time: a weekday timetable, not Christmas"
    if "," in " ".join(tail).strip(", ") and len(tail) > 3 and not re.search(r"church|chapel|cathedral|oratory", " ".join(tail), re.I):
        return "names after the last time"
    if re.search(r"\b(?:advent|resources?|annual|welcome|happy|peaceful|merry|interested|churchgate|society|vincent|appeal|newsletter|notices?)\b",
                 " ".join(tail), re.I):
        return "words after the last time that belong to another notice"
    if re.search(r"school|hall\b|centre|\bcentre\b", " ".join(tail), re.I):
        return "a school or hall after the last time: not a church Mass line"
    first = tokens[0].strip(_TOKEN_STRIP) if tokens else ""
    if first and first[0].islower() and first not in {"at", "in", "mass", "masses", "vigil", "and", "children’s", "children's"}:
        return f"starts mid-sentence ('{first}')"
    return ""


def _date_problem(text: str, year: int, *, strict_days: bool = True) -> str:
    """Wrong year, weekday that does not match the date, or a date outside 24-26 December."""
    for y in _YEAR.findall(text):
        if int(y) != year:
            return f"printed year {y}, not {year}"
    for rx in (_WD_DATE_A, _WD_DATE_B):
        for m in rx.finditer(text):
            d = int(m.group("d"))
            wd = m.group("wd").lower()[:3]
            if not 1 <= d <= 31:
                continue
            if rx is _WD_DATE_A and "dec" not in m.group(0).lower() and d not in (24, 25, 26):
                continue
            try:
                real = date(year, 12, d).weekday()
            except ValueError:
                continue
            if wd in _WDS and _WDS[wd] != real:
                return (f"'{m.group(0).strip()}' does not match {year} "
                        f"(that date is a {_WEEKDAY_NAMES[real]}): last year's wording?")
    if strict_days:
        for m in _DEC_DATE.finditer(text):
            d = int(m.group("d") or m.group("d2"))
            if d not in (24, 25, 26):
                return f"date {d} December is outside 24-26 December"
    return ""


def vet_christmas_line(day: str, line: str, before: str, year: int, cue_before: str = "") -> str:
    """'' when a Christmas Eve/Day Mass line is safe to show, else the reason to hold it back."""
    clocks = list(_CLOCK.finditer(line))
    if not clocks:
        return "no time in the line"
    if not all(_printed_clock_is_clear(m) for m in clocks):
        return "time without a clear am/pm"
    if _RANGE.search(line):
        return "a time range (opening hours?), not a Mass time"
    if _BAD_IN_LINE.search(line):
        return "line mentions confession/rehearsal/intention/other notice"
    if _BAD_BEFORE.search(before[-60:]):
        return "follows a confession/rehearsal/intention heading"
    if not (_MASS_WORD.search(before[-260:] + " " + cue_before[-260:] + " " + line) or _CHURCH_WORD.search(line)):
        return "not clearly a Mass or service"
    ctx = before[-40:] + " " + line
    low = line.lower()
    if day == "eve" and re.search(r"christmas\s+day|dawn|\b25(?:th)?\b", low):
        return "Christmas Eve line mentions Christmas Day"
    if day == "day" and re.search(r"christmas\s+eve|\bvigil|midnight|\b24(?:th)?\b|x-mas eve", low):
        return "Christmas Day line mentions Christmas Eve/vigil"
    if problem := _date_problem(ctx, year, strict_days=False):
        return problem
    if problem := _date_problem(line, year):
        return problem
    for m in clocks:
        key = _clock_key(m.group())
        hour = re.match(r"\d{1,2}", key)
        if day == "day" and key.endswith("pm") and hour and 5 <= int(hour.group()) <= 11:
            return "evening time on Christmas Day (possible OCR error for am)"
        if re.match(r"12[.:]?[0-5]\d(?:am)$", key) and key != "1200am":
            return "12.xx am: possible OCR error"
    wds = {w.lower()[:3] for w in re.findall(rf"\b{_WD_ANY}\b", line, re.I)}
    if wds - ({"thu"} if day == "eve" else {"fri"}):
        return "a weekday that is not Christmas Eve/Day"
    if explicit := _NEXT_MASS.fullmatch(line):
        return "" if explicit["date"] == ("24" if day == "eve" else "25") else "venue-led Mass is on the other day"
    if re.match(r"^at\s+", line, re.I) and not _has_venue(line):
        return "bare time without a verified venue"
    return _grammar_problem(day, line)


_DAY_CUE = {
    "eve": re.compile(r"christmas\s+eve|\b24(?:th)?\b|vigil|midnight|x-mas eve|oíche", re.I),
    "day": re.compile(r"christmas\s+(?:day|morning)|\b25(?:th)?\b|dawn|x-mas day|lá\s+(?:na\s+)?nollag", re.I),
}


def _locate_source(plain: str, line: str, day: str = "") -> tuple[int, str]:
    """(position, source snippet) where ``line`` is printed in the raw newsletter text, or (-1, '').

    Every time in the line must be printed exactly so in the snippet. When the line occurs more than
    once the occurrence that follows a Christmas Eve/Day cue for ``day`` wins.
    """
    clocks = [m.group(0) for m in _CLOCK.finditer(line)]
    if not clocks:
        return -1, ""
    candidates: list[int] = []
    pos = plain.find(line)
    while pos != -1:
        candidates.append(pos)
        pos = plain.find(line, pos + 1)
    if not candidates:
        snippet = find_snippet(plain, line)
        low, snip = plain.lower(), snippet.lower()
        pos = low.find(snip) if snippet else -1
        while pos != -1:
            window = plain[pos: pos + len(line) + 160]
            at, ok = 0, True
            for c in clocks:
                i = window.find(c, at)
                if i < 0:
                    ok = False
                    break
                at = i + len(c)
            if ok:
                candidates.append(pos)
            pos = low.find(snip, pos + 1)
    if not candidates:
        return -1, ""
    cue = _DAY_CUE.get(day)
    if cue:
        candidates.sort(key=lambda p: not cue.search(plain[max(0, p - 160): p + len(line)]))
    pos = candidates[0]
    return pos, plain[pos: pos + len(line) + 160]


def held_day(held: list[dict], day: str) -> bool:
    return any(h["day"] == day for h in held)


_NOT_VENUE = {"christmas", "eve", "day", "mass", "masses", "vigil", "family", "children’s", "children's", "childrens", "midnight",
              "night", "morning", "dawn", "irish", "language", "through", "x-mas", "am", "pm", "noon", "of", "in", "the", "and",
              "at", "children", "evening", "solemn", "during", "carol", "service", "candlelight", "anticipated", "first", "second"}


def _has_venue(line: str) -> bool:
    for tok in line.replace("/", " ").split():
        t = tok.strip(_TOKEN_STRIP)
        if t and not any(c.isdigit() for c in t) and t.lower() not in _NOT_VENUE and (t[0].isupper() or t[0] in _UPPER_START):
            return True
    return False


def vet_times(page_html: str, times: dict[str, list[str]], year: int):
    """Split the extractor's Christmas lines into (shown, held-back with reasons, source snippet per shown line)."""
    plain = _raw_plain(page_html)
    whole = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page_html)))
    shown: dict[str, list[str]] = {"eve": [], "day": []}
    sources: dict[str, list[str]] = {"eve": [], "day": []}
    held: list[dict] = []
    for day in ("eve", "day"):
        for line in times.get(day, []):
            pos, window = _locate_source(plain, line, day)
            if pos < 0:
                reason = "could not find this line, with every time exactly as printed, in the newsletter text"
            else:
                # Words like "Mass Times for" can sit outside the numbered paragraphs: use the page text as a cue.
                wp = whole.find(line)
                reason = vet_christmas_line(day, line, plain[max(0, pos - 260):pos], year,
                                            whole[max(0, wp - 260):wp] if wp >= 0 else "")
            if reason:
                held.append({"day": day, "line": line, "reason": reason, "source": window or ""})
            else:
                shown[day].append(line)
                sources[day].append(window)
        raw_n = len(times.get(day, []))
        why = ""
        if raw_n >= RAW_LINE_LIMIT:
            why = "very long list: it may have been cut"
        elif held_day(held, day) and shown[day]:
            why = "another line for the same day was held back; showing only part of the day could mislead"
        elif len(shown[day]) > 1 and any(not _has_venue(x) for x in shown[day]):
            why = "several lines for one day, some without a church name: could not tell which is which"
        if why:
            for line in shown[day]:
                held.append({"day": day, "line": line, "reason": why, "source": ""})
            shown[day], sources[day] = [], []
    return shown, held, sources


_PDF_SCHEDULE_HEADINGS = {
    "eve": re.compile(r"christmas\s+eve\s*[-–—:]\s*(?:vigil\s+)?mass(?:es)?\s*:?\s*", re.I),
    "day": re.compile(r"christmas\s+day\s*[-–—:]\s*mass(?:es)?\s*:?\s*", re.I),
}
_RECOVERY_CLOCK = re.compile(r"(?P<h>1[0-2]|[1-9])(?:[.:](?P<m>[0-5]\d))?(?:\s*(?P<mer>[ap]\.?m\.?|noon))?", re.I)


def _clock_list_for_pdf_proof(text):
    if len(text) > 140:
        return ()
    result = []
    end = 0
    for m in _RECOVERY_CLOCK.finditer(text):
        gap = text[end:m.start()]
        if (result and not gap) or not re.fullmatch(r"[\s,&;]*", gap):
            return ()
        hour, minute = int(m["h"]), int(m["m"] or "0")
        meridiem = (m["mer"] or "").lower().replace(".", "")
        if not meridiem and not m["m"]:
            return ()
        if meridiem == "noon" and (hour != 12 or minute):
            return ()
        result.append((hour, minute, meridiem))
        end = m.end()
    return tuple(result) if 2 <= len(result) <= 6 and not text[end:].strip(" .") else ()


def _printed_day_clock_recovery(pages, day, ocr_line, year):
    """Match one exact printed same-column schedule, never infer an AM/PM suffix."""
    raw = _clock_list_for_pdf_proof(ocr_line)
    if not raw or all(mer for _, _, mer in raw) or not any(mer for _, _, mer in raw):
        return None
    heading = _PDF_SCHEDULE_HEADINGS[day]
    matches = []
    for page, page_text in enumerate(pages, 1):
        lines = [line.rstrip() for line in page_text.splitlines() if line.strip()]
        for before, after in zip(lines, lines[1:]):
            if not heading.fullmatch(before.strip()):
                continue
            if abs((len(before) - len(before.lstrip())) - (len(after) - len(after.lstrip()))) > 3:
                continue
            printed = after.strip()
            proof = _clock_list_for_pdf_proof(printed)
            if (len(raw) != len(proof) or not all(
                    ph == oh and pm == om and ps and (not os or os == ps)
                    for (oh, om, os), (ph, pm, ps) in zip(raw, proof))
                    or vet_christmas_line(day, printed, before, year)):
                continue
            matches.append((page, printed))
    return matches[0] if len(matches) == 1 else None


def _recover_held_mass_clocks(pdf: Path, row: dict, times: dict, held: list, year: int):
    candidate = {}
    for day in ("eve", "day"):
        omitted = [h for h in held if h["day"] == day]
        if (not times[day] and len(omitted) == 1
                and omitted[0]["reason"] == "time without a clear am/pm"
                and _clock_list_for_pdf_proof(omitted[0]["line"])):
            candidate[day] = omitted[0]["line"]
    digest = row.get("last_pdf_sha256") or ""
    if not candidate or row.get("outcome") != "ok" or not re.fullmatch(r"[a-f0-9]{64}", digest):
        return {}
    try:
        # Exact staged original; no web requests and no recovery from a stale or
        # differently attributed PDF. Only candidate parishes incur PDF parsing.
        with pdf.open("rb") as f:
            original = f.read(8 * 1024 * 1024 + 1)
        if len(original) > 8 * 1024 * 1024 or hashlib.sha256(original).hexdigest() != digest:
            return {}
        printed = subprocess.run(
            ["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
            input=original, capture_output=True, timeout=4, check=True,
        ).stdout.decode("utf-8")
    except (OSError, UnicodeError, subprocess.SubprocessError):
        return {}
    pages = printed.split("\f")
    if len(pages) > 9:
        return {}
    return {day: hit for day, line in candidate.items()
            if (hit := _printed_day_clock_recovery(pages, day, line, year))}


def christmas_notice_ok(text: str, plain: str, year: int) -> str:
    """'' when a Christmas notice (carols, services) may be shown; Mass times only come through the strict table."""
    if re.search(r"\bmass(?:es)?\b|\bvigil", text, re.I) and _CLOCK.search(text):
        return "a Mass time: only shown through the checked Mass table"
    if problem := _date_problem(text, year, strict_days=False):
        return problem
    words = lambda t: " ".join(x.group().lower() for x in _WORD.finditer(t))
    if words(text.strip("…")) not in words(plain):
        return "text not found exactly as printed (OCR spacing repaired?)"
    return ""


def duplicate_groups(status: dict, pages: dict[str, Path]) -> dict[str, list[str]]:
    """{key: [all keys sharing the same newsletter text]} for parishes whose OCR text is identical.

    One parish's bulletin saved under several parishes would put the wrong times under a name.
    """
    by_hash: dict[str, list[str]] = {}
    for key, row in (status.get("parishes") or {}).items():
        if row.get("outcome") != "ok" or key not in pages:
            continue
        fp = _body_fingerprint(pages[key].read_text(encoding="utf-8", errors="replace"), row.get("display_name") or key)
        if fp:
            by_hash.setdefault(fp, []).append(key)
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from harvester.shared_bulletins import is_declared_shared

    out: dict[str, list[str]] = {}
    for members in by_hash.values():
        if len(members) < 2:
            continue
        for k in members:
            # A genuine joint bulletin (recipes' shared_bulletin_with) is not a wrong copy.
            if all(is_declared_shared(k, o) for o in members if o != k):
                continue
            out[k] = members
    return out


def _highlight_times(text: str) -> str:
    safe = html.escape(text)
    return _TIME.sub(lambda m: f"<strong>{m.group(0)}</strong>", safe)


def _date_uk(row: dict) -> str:
    """Printed bulletin date, else the harvest week it was found for."""
    # The ordinal in 3rd-Sunday-in-Advent is not the day of December.
    # Correction restricted to the verified edition, including its citations.
    if (row.get("url") == "https://www.narraghmoreandmoone.ie/wp-content/uploads/2026/12/Newsletter-3rd-Sunday-in-Advent-2026.pdf"
            and row.get("bulletin_date") == "2026-12-03" and row.get("last_pdf_week") == "2026-12-13"):
        return "13/12/2026"
    if row.get("bulletin_date_uk"):
        return str(row["bulletin_date_uk"])
    week = str(row.get("last_pdf_week") or "")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", week):
        y, m, d = week.split("-")
        return f"{d}/{m}/{y}"
    return ""


def _diocese_short(name: str) -> str:
    return re.sub(r"\s+(?:Arch)?[Dd]iocese$", "", name or "").strip()


def _status_diocese_folder(row: dict) -> str:
    """Canonical parish folder for a status row, independent of its parish slug."""
    name = _diocese_short(row.get("diocese") or "")
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower().replace("&", " and ")).strip("-")
    return next((folder for folder, route in FOLDER_TO_DIOCESE_SLUG.items() if route == slug),
                slug.replace("-", "_"))


def bulletin_withheld(page_html: str) -> bool:
    """A generated no-bulletin page overrides stale success metadata."""
    return bool(re.search(r"""<[^>]+\sdata-no-bulletin\s*=\s*["']1["']""", page_html, re.I))


def _scoped_ocr_pages(site: Path, parishes: dict) -> dict[str, Path]:
    """Never take another diocese's OCR just because its filename matches."""
    by_key: dict[str, list[Path]] = {}
    for page in site.glob("parishes/*/*-ocr.html"):
        by_key.setdefault(page.stem.removesuffix("-ocr"), []).append(page)
    matched = {}
    for key, row in parishes.items():
        locations = by_key.get(key, [])
        folder = _status_diocese_folder(row)
        candidates = [p for p in locations if not folder or p.parent.name == folder]
        if len(candidates) == 1:
            matched[key] = candidates[0]
    return matched


def _page_shell(title: str, description: str, canonical: str, body: str, head_extra: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description)}" />
  <meta property="og:title" content="{html.escape(title)}" />
  <meta property="og:description" content="{html.escape(description)}" />
  <meta property="og:type" content="website" />
  <meta property="og:url" content="{canonical}" />
  <link rel="canonical" href="{canonical}" />
  <link rel="icon" type="image/png" href="/favicon.png" />
{head_extra}  <style>
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
           background: #f5f8f8; color: #16202a; line-height: 1.5; }}
    a {{ color: #1a6b6b; }}
    .topbar {{ background: #0f2f2f; color: #eafaf7; padding: 12px 18px; }}
    .topbar a {{ color: #eafaf7; text-decoration: none; font-weight: 800; }}
    .wrap {{ max-width: 900px; margin: 0 auto; padding: 18px; }}
    h1 {{ font-size: 1.7rem; margin: 8px 0 4px; }}
    .lede {{ color: #44525e; margin: 0 0 14px; }}
    .note {{ background: #fff8e6; border: 1px solid #f0d58a; border-radius: 8px; padding: 10px 12px;
            font-size: .92rem; margin: 0 0 18px; }}
    .dioceses {{ display: flex; flex-wrap: wrap; gap: 6px; margin: 0 0 18px; padding: 0; list-style: none; }}
    .dioceses a {{ display: inline-block; background: #e3f0ee; border-radius: 999px; padding: 4px 10px;
                  text-decoration: none; font-size: .9rem; }}
    h2 {{ font-size: 1.25rem; margin: 26px 0 8px; border-bottom: 2px solid #d5e6e3; padding-bottom: 4px; }}
    .parish {{ background: #fff; border: 1px solid #dfe9e7; border-radius: 10px; padding: 12px 14px; margin: 0 0 10px; }}
    .parish h3 {{ font-size: 1.05rem; margin: 0 0 6px; }}
    .parish h3 small {{ font-weight: 400; color: #5b6a75; font-size: .85rem; }}
    .parish ul {{ margin: 0; padding-left: 1.1em; }}
    .parish li {{ margin: 3px 0; }}
    .tag {{ font-size: .72rem; text-transform: uppercase; letter-spacing: .04em; color: #7a5c00;
           background: #fff1c7; border-radius: 4px; padding: 0 5px; margin-right: 4px; }}
    .tag.service {{ color: #0d5a4f; background: #d8f1ea; }}
    .jump {{ font-size: .82rem; margin-left: 6px; white-space: nowrap; }}
    .empty {{ color: #5b6a75; font-style: italic; }}
    table.times {{ width: 100%; border-collapse: collapse; background: #fff; border: 1px solid #dfe9e7;
                  border-radius: 10px; overflow: hidden; margin: 0 0 8px; font-size: .95rem; }}
    table.times th, table.times td {{ text-align: left; vertical-align: top; padding: 8px 10px;
                                     border-bottom: 1px solid #e8efee; }}
    table.times th {{ background: #7a1f1f; color: #fff; font-weight: 700; }}
    table.times td:first-child {{ font-weight: 700; width: 24%; }}
    table.times .none {{ color: #8a979f; }}
    .times-note {{ color: #5b6a75; font-size: .88rem; margin: 0 0 16px; }}
    @media (max-width: 600px) {{
      table.times thead {{ display: none; }}
      table.times tr {{ display: block; border-bottom: 1px solid #dfe9e7; padding: 6px 0; }}
      table.times td {{ display: block; border: 0; padding: 2px 10px; width: auto !important; }}
      table.times td[data-label]::before {{ content: attr(data-label) ": "; font-weight: 700; color: #7a1f1f; }}
    }}
    .accuracy {{ background: #fff3cd; border: 2px solid #e0b400; border-radius: 8px; padding: 10px 14px;
                margin: 0 0 14px; font-size: 1rem; }}
    .from-line {{ margin: 2px 0 4px; font-size: .85rem; font-weight: 400; color: #44525e; }}
    .for-radio {{ font-size: .85rem; margin: 0 0 14px; }}
    footer {{ color: #5b6a75; font-size: .85rem; margin: 30px 0 10px; }}
  </style>
</head>
<body>
  <div class="topbar"><a href="/">Parish Press</a> · Irish Catholic Bulletins</div>
  <main class="wrap">
{body}
    <footer>Copied by machine from this week's parish newsletters. Times can change —
    please check your parish newsletter or contact the parish. <a href="/">All parish newsletters</a></footer>
  </main>
</body>
</html>
"""


# ── Links that jump to the item in the parish page's text version ─────────
_WORD = re.compile(r"[0-9A-Za-zÀ-ɏ]+")


def _page_plain(page_html: str) -> str:
    return " ".join(_paragraphs(page_html))


def find_snippet(plain: str, text: str, max_words: int = 9, prefer: str = "") -> str:
    """Words of the newsletter (as printed) where ``text`` starts, so a link can jump to them.

    ``text`` is what we show on the page; contact details, hyphen joins and spaced-out times were
    tidied, so try the longest run of its first words that still occurs in ``plain`` (3 words at least).
    """
    want = [m.group(0).lower() for m in _WORD.finditer(text.lstrip("…"))]
    have = list(_WORD.finditer(plain))
    low = [m.group(0).lower() for m in have]
    for skip in range(0, 4):
        for n in range(min(len(want) - skip, max_words), 2, -1):
            sub = want[skip:skip + n]
            hits = [j for j in range(len(low) - n + 1) if low[j:j + n] == sub]
            if prefer:  # e.g. the "Christmas Eve" line rather than the weekly Mass list with the same church name
                hits.sort(key=lambda j: prefer not in low[j:j + n + 12])
            if hits:
                j = hits[0]
                last = min(j + max(n, 5) - 1, len(have) - 1, j + max_words - 1)
                if prefer and prefer in low[j:j + n + 12] and prefer not in low[j:last + 1]:
                    last = min(j + low[j:].index(prefer) + 1, len(have) - 1)  # reach the word that tells the places apart
                return plain[have[j].start():have[last].end()]
    return ""


def jump_url(href: str, snippet: str, iso_date: str = "") -> str:
    """Parish page link that opens at the text version and highlights ``snippet`` (?find=, script below)."""
    if not snippet and not iso_date:
        return href
    from urllib.parse import quote
    qs = "?" + "&".join(
        part for part in (f"find={quote(snippet, safe='')}" if snippet else "", f"d={iso_date}" if iso_date else "") if part
    )
    return f"{href}{qs}#panel-ocr"


FIND_SCRIPT_ID = "pp-find-highlight"
FIND_SCRIPT = (
    '<script id="pp-find-highlight">(function(){try{'
    r"if(performance.getEntriesByType('navigation')[0]?.type==='reload')return;"
    r"var q=new URLSearchParams(location.search),f=q.get('find')||'',d=q.get('d')||'';if(/^#pp-source-\d+$/.test(location.hash)||(!f&&!d))return;"
    r"var A=/[0-9a-z\u00c0-\u024f]/;"
    r"function norm(s){var o='',sp=true;s=s.toLowerCase();for(var i=0;i<s.length;i++){if(A.test(s[i])){o+=s[i];sp=false}else if(!sp){o+=' ';sp=true}}return o.replace(/ $/,'')}"
    r"function run(){var root=document.getElementById('ocr-panel')||document.getElementById('ocr-text');"
    r"var panel=document.getElementById('panel-ocr')||root;if(!root)return;"
    r"if(root.querySelector('mark.pp-found')){return}"
    r"var w=document.createTreeWalker(root,NodeFilter.SHOW_TEXT,null),nodes=[],n='',map=[],sp=true,t;"
    r"while(t=w.nextNode()){var v=t.nodeValue,l=v.toLowerCase(),ni=nodes.length;nodes.push(t);"
    r"if(!sp&&n){n+=' ';map.push([ni,0]);sp=true}"
    r"for(var i=0;i<v.length;i++){if(A.test(l[i])){n+=l[i];map.push([ni,i]);sp=false}else if(!sp){n+=' ';map.push([ni,i]);sp=true}}}"
    r"var at=-1,len=0,words=norm(f).split(' ').filter(Boolean),k,cut;"
    r"for(k=Math.min(words.length,9);k>=3&&at<0;k--){cut=words.slice(0,k).join(' ');at=n.indexOf(cut);len=cut.length}"
    r"if(at<0&&words.length>=3){cut=words.slice(0,3).join(' ');at=n.indexOf(cut);len=cut.length}"
    r"if(at<0&&d){var m=/^(\d{4})-(\d\d)-(\d\d)$/.exec(d);if(m){var D=+m[3],M=['jan','feb','mar','apr','may','jun','jul','aug','sep','oct','nov','dec'][+m[2]-1];"
    r"var r=new RegExp('(?:^| )(?:'+D+'(?:st|nd|rd|th)?(?: of)? '+M+'[a-z]*|'+M+'[a-z]* '+D+'(?:st|nd|rd|th)?)(?= |$)').exec(n);if(r){at=r.index+(r[0].charAt(0)===' '?1:0);len=r[0].length-(r[0].charAt(0)===' '?1:0)}}}"
    r"var first=null,moved=false;['wheel','touchstart','keydown','mousedown'].forEach(function(ev){window.addEventListener(ev,function(){moved=true},{passive:true})});"
    r"if(at>=0){var segs=[],end=at+len-1;for(var c=at;c<=end;c++){var p=map[c];if(!p)continue;var s=segs[segs.length-1];"
    r"if(s&&s[0]===p[0]&&p[1]>=s[2]-1)s[2]=p[1]+1;else if(!s||s[0]!==p[0])segs.push([p[0],p[1],p[1]+1]);else s[2]=p[1]+1}"
    r"for(var i=segs.length-1;i>=0;i--){var sg=segs[i],tn=nodes[sg[0]],txt=tn.nodeValue,e=sg[2];"
    r"while(e<txt.length&&/[A-Za-z0-9\u00c0-\u024f]/.test(txt.charAt(e))&&/[A-Za-z0-9\u00c0-\u024f]/.test(txt.charAt(e-1)))e++;"
    r"var rg=document.createRange();rg.setStart(tn,sg[1]);rg.setEnd(tn,e);var mk=document.createElement('mark');mk.className='pp-found';"
    r"mk.setAttribute('style','background:#ffe58a;padding:0 2px');try{rg.surroundContents(mk);first=mk}catch(x){}}"
    r"var all=root.querySelectorAll('mark.pp-found');first=all[0]||first;"
    r"for(var a=first,det;a&&a!==document.body;a=a.parentNode){if(a.tagName==='DETAILS')a.open=true}}"
    r"function go(){if(moved)return;var el=first||panel;try{el.scrollIntoView({block:first?'center':'start'})}catch(x){el.scrollIntoView(!first?true:false)}}"
    r"go();window.addEventListener('load',function(){setTimeout(go,300)});setTimeout(go,1500);setTimeout(go,3000)}"
    r"if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',run);else run();"
    r"}catch(e){}})();</script>"
)


def add_find_script(site: Path) -> int:
    """Put the ?find= highlight script on every parish page that has a text version (idempotent)."""
    n = 0
    for f in (site / "parishes").rglob("*.html") if (site / "parishes").exists() else []:
        if f.name.endswith(("-ocr.html", "-pdf.html")):
            continue
        page = f.read_text(encoding="utf-8", errors="ignore")
        if "</body>" not in page or 'id="panel-ocr"' not in page:
            continue
        if f'id="{FIND_SCRIPT_ID}"' in page:
            new = re.sub(r'<script id="pp-find-highlight">.*?</script>', lambda m: FIND_SCRIPT, page, count=1, flags=re.S)
            if new != page:
                f.write_text(new, encoding="utf-8")
                n += 1
            continue
        f.write_text(page.replace("</body>", FIND_SCRIPT + "\n</body>", 1), encoding="utf-8")
        n += 1
    return n


_SOURCE_PANEL = re.compile(
    r'(<div id="ocr-panel">)(.*?)(</div>\s*<div class="note-box">)', re.S
)
_SOURCE_ASSETS = (
    '<link id="pp-source-assets" rel="stylesheet" href="/assets/parish-source-highlight.css?v=4">\n'
    '<script defer src="/assets/parish-source-highlight.js?v=5"></script>\n'
)
_PDF_SOURCE_ASSET = '<script id="pp-pdf-source-script" defer src="/assets/parish-pdf-source.js?v=3"></script>\n'



def _source_records(page: Path, page_html: str, *, embedded: bool = False, write: bool = True) -> list[tuple[str, str]]:
    """Number only the citation text, excluding parish-page headers and controls."""
    records: list[tuple[str, str]] = []

    def annotate(m: re.Match) -> str:
        paras = _paragraphs(m[0])
        if not paras:
            return m[0]
        anchor = f"pp-source-{len(records) + 1}"
        records.append((anchor, paras[0]))
        return f'<p id="{anchor}">{m[2]}</p>'

    if embedded:
        updated = _SOURCE_PANEL.sub(lambda m: m[1] + _SOURCE_P.sub(annotate, m[2]) + m[3],
                                   page_html, count=1)
    else:
        updated = _SOURCE_P.sub(annotate, page_html)
    if records and "</head>" in updated:
        updated = re.sub(
            r'<link id="pp-source-assets"[^>]+>\s*'
            r'<script defer src="/assets/parish-source-highlight\.js[^"]*"></script>\s*'
            r'(?:<script id="pp-pdf-source-script"[^>]+></script>\s*)?',
            "", updated, count=1,
        )
        updated = updated.replace("</head>", _SOURCE_ASSETS + (_PDF_SOURCE_ASSET if embedded else "") + "</head>", 1)
    if embedded and records and 'id="pp-original-pdf-link"' not in updated:
        updated = updated.replace(
            '<div id="ocr-panel">',
            '<p id="pp-original-pdf-link"><a href="#panel-pdf">Check the original PDF ↑</a></p>\n'
            '<div id="ocr-panel">', 1,
        )
    if embedded and records:
        # Keep the viewer's own dynamic fallback and its duplicate check in sync.
        updated = re.sub(r"pdf-inpage-viewer\.js\?v=[\w-]+",
                         "pdf-inpage-viewer.js?v=20261207-source", updated)
    if write and updated != page_html:
        page.write_text(updated, encoding="utf-8")
    return records


def _matching_span(source: str, phrase: str) -> tuple[int, int] | None:
    """Locate a unique printed phrase, allowing punctuation/spacing differences."""
    hay = list(_WORD.finditer(source))
    stored = [m.group().casefold() for m in hay]
    needle = [m.group().casefold() for m in _WORD.finditer(phrase)]
    if not needle:
        return None
    matches = [
        i for i in range(len(hay) - len(needle) + 1)
        if stored[i:i + len(needle)] == needle
    ]
    if len(matches) != 1:
        return None
    i = matches[0]
    return hay[i].start(), hay[i + len(needle) - 1].end()


def _printed_excerpt(source: str, listing: str, snippet: str) -> str:
    """Return real OCR words and clocks, never a reconstructed quote."""
    if span := _matching_span(source, listing):
        return source[span[0]:span[1]]
    want = list(_CLOCK.finditer(listing))
    have = list(_CLOCK.finditer(source))
    if want:
        keys = [_clock_key(m.group()) for m in want]
        clocks = [_clock_key(m.group()) for m in have]
        near = _matching_span(source, listing[:want[0].start()])
        candidates = [
            i for i in range(len(have) - len(want) + 1)
            if clocks[i:i + len(want)] == keys
            and (near is None or near[1] <= have[i].start() <= near[1] + 85)
        ]
        if len(candidates) == 1:
            i = candidates[0]
            start = near[0] if near else have[i].start()
            return source[start:have[i + len(want) - 1].end()].rstrip('.')
        # A partial phrase would visually confirm the wrong duplicate time.
        return ""
    return snippet if _matching_span(source, snippet) else ""


def _split_mass_anchors(records: list[tuple[str, str]], line: str) -> list[str]:
    """The unique Mass clause must cross two adjacent OCR paragraphs."""
    if not _NEXT_MASS.fullmatch(line):
        return []
    return [
        anchor for (_, previous), (anchor, current) in zip(records, records[1:])
        if not _matching_span(previous, line)
        and not _matching_span(current, line)
        and _matching_span(previous + " " + current, line)
    ]


def _source_link(href: str, records: list[tuple[str, str]], line: str = "", day: str = "") -> str:
    """Link to the actual paragraph only when the printed line can be located."""
    def words(text):
        return " ".join(x.group().lower() for x in _WORD.finditer(text))

    expected = {_clock_key(m.group()) for m in _CLOCK.finditer(line)}
    needle = words(line)
    candidates = []
    for pos, (anchor, para) in enumerate(records):
        if not needle:
            continue
        printed = words(para)
        clocks = {_clock_key(m.group()) for m in _CLOCK.finditer(para)}
        if not expected <= clocks:
            continue
        exact = f" {needle} " in f" {printed} "
        snippet = find_snippet(para, line) if not exact else line
        if not snippet:
            continue
        context = " ".join(text for _, text in records[max(0, pos - 1):pos + 1])
        same_day = bool(day and any(m.lastgroup == day for m in _DAY_MARK.finditer(context)))
        candidates.append(((exact, same_day, len(words(snippet))), anchor, _printed_excerpt(para, line, snippet)))
    if candidates:
        candidates.sort(reverse=True)
        if len(candidates) == 1 or candidates[0][0] > candidates[1][0]:
            _, anchor, excerpt = candidates[0]
            if excerpt and len(excerpt) <= 700:
                return f"{href}?find={quote(excerpt, safe='')}#{anchor}"
            return f"{href}#{anchor}"
    if len(anchors := _split_mass_anchors(records, line)) == 1:
        return f"{href}?find={quote(line, safe='')}#{anchors[0]}"
    # Don't link to a guessed passage. The exact OCR file is still the source.
    return href


def _contextual_source_focus(records: list[tuple[str, str]], context: str, focus: str) -> tuple[str, str] | None:
    """Locate one reviewed block, then one printed line within that block.

    A clock line may repeat under several churches. The longer, contiguous
    source quote disambiguates it; only the physical clock line is highlighted.
    """
    context_words = [w.group().casefold() for w in _WORD.finditer(context)]
    focus_words = [w.group().casefold() for w in _WORD.finditer(focus)]
    if not context_words or not focus_words:
        return None
    tokens = [(word.group().casefold(), anchor, text, word.start(), word.end())
              for anchor, text in records for word in _WORD.finditer(text)]
    words = [t[0] for t in tokens]
    hits = [i for i in range(len(words) - len(context_words) + 1)
            if words[i:i + len(context_words)] == context_words]
    if len(hits) != 1:
        return None
    start = hits[0]
    end = start + len(context_words)
    focus_hits = [i for i in range(start, end - len(focus_words) + 1)
                  if words[i:i + len(focus_words)] == focus_words]
    if len(focus_hits) != 1:
        return None
    a = tokens[focus_hits[0]]
    b = tokens[focus_hits[0] + len(focus_words) - 1]
    if a[1] != b[1]:
        return None
    return a[1], a[2][a[3]:b[4]]


def _citation_source(page: Path, page_html: str, *, write: bool = True):
    """Prefer the parish page only when the cited wording exists in its OCR."""
    standalone = _source_records(page, page_html, write=write)
    key = page.stem.removesuffix("-ocr")
    base = f"/parishes/{page.parent.name}/{key}"
    main = page.with_name(f"{key}.html")
    embedded = []
    if main.is_file():
        main_html = main.read_text(encoding="utf-8", errors="replace")
        if 'id="panel-pdf"' in main_html:
            embedded = _source_records(main, main_html, embedded=True, write=write)
    main_url = f"{base}.html"
    ocr_url = f"{base}-ocr.html"
    entry_url = f"{main_url}#panel-ocr" if embedded else ocr_url
    standalone_texts = dict(standalone)

    def cite(line: str, day: str = "", *, focus: str = "") -> str:
        if focus:
            if match := _contextual_source_focus(embedded, line, focus):
                anchor, excerpt = match
                context = f"&pdf_context={quote(line, safe='')}" if 0 < len(line) <= 700 else ""
                return f"{main_url}?find={quote(excerpt, safe='')}{context}#{anchor}"
            return ""  # The specifically reviewed line has no exact live target.
        link = _source_link(ocr_url, standalone, line, day)
        if not embedded:
            return link
        parsed = urlsplit(link)
        if not parsed.fragment:
            return entry_url
        excerpt = parse_qs(parsed.query).get("find", [""])[0]
        paragraph = standalone_texts[parsed.fragment]
        if excerpt:
            matches = [anchor for anchor, text in embedded if _matching_span(text, excerpt)]
            if not matches:
                matches = _split_mass_anchors(embedded, excerpt)
        else:
            matches = [anchor for anchor, text in embedded if text == paragraph]
        if len(matches) == 1:
            query = f"?{parsed.query}" if parsed.query else ""
            return f"{main_url}{query}#{matches[0]}"
        # Don't point at a different edition, a repeated quote, or the wrong clock.
        return link

    return entry_url, cite


def _clock_key(time: str) -> str:
    return re.sub(r"[^a-z0-9]", "", time.lower())


def _printed_clock_is_clear(m: re.Match) -> bool:
    time = _clock_key(m.group())
    if time.endswith(("noon", "midnight")):
        return True
    # Do not infer morning/evening from a bare "7.30".
    return bool(re.fullmatch(r"(?:[1-9]|0[1-9]|1[0-2])(?:[0-5]\d)?[ap]m", time))


def _event_source_text(kind: str, text: str) -> str:
    # Services with an unclear clock still expose their exact source, not a
    # potentially guessed time. Community notices keep their original wording.
    if kind == "service" and any(not _printed_clock_is_clear(m) for m in _CLOCK.finditer(text)):
        return "Service time unclear in the text. Check the original newsletter."
    return text


def _text_version_url(entry: dict) -> str:
    """Link to the text version of the newsletter, at the first printed Christmas line when there is one."""
    for urls in (entry.get("time_urls", {}).get("eve"), entry.get("time_urls", {}).get("day"), entry.get("item_urls")):
        if urls:
            return urls[0]
    return entry.get("ocr_href") or entry.get("href", "")


# Independently reviewed diocesan document; never accept an arbitrary external
# override or make the diocesan schedule look like a parish newsletter.
_LIMERICK_CATHEDRAL_DIOCESAN_PDF = (
    "https://www.limerickdiocese.org/sites/ldo/assets/File/2026/"
    "2026%20Christmas%20Mass%20Times%20%283%29.pdf"
)


def _publisher_document(source, date_uk):
    if source == _LIMERICK_CATHEDRAL_DIOCESAN_PDF:
        return "official diocesan Christmas timetable", "Diocesan Christmas timetable PDF"
    if urlsplit(source).path.endswith(".pdf"):
        return f"newsletter dated {date_uk}", "Original bulletin PDF"
    return "official Christmas timetable", "Parish timetable"


def _christmas_source_label(url: str, *, check: bool = False) -> str:
    if url.partition("#")[0] == _LIMERICK_CATHEDRAL_DIOCESAN_PDF:
        return "Diocesan Christmas timetable PDF"
    if urlsplit(url).netloc == "drive.google.com":
        return "Original newsletter (archive)"
    if urlsplit(url).path.endswith(".pdf"):
        return "Original bulletin PDF"
    if urlsplit(url).scheme == "https" and urlsplit(url).fragment.startswith(":~:text="):
        return "Official parish timetable"
    return "Check source text" if check else "Source text"


def _from_line(entry: dict) -> str:
    """'From the <Parish> newsletter dated DD/MM/YYYY' linked to that newsletter's text version."""
    note = (f' · <a class="newer" href="{html.escape(entry.get("href") or "")}">{NEWER_NEWSLETTER_NOTE}</a>'
            if entry.get("newer_note") and entry.get("newer_here", True) else "")
    if shared := entry.get("shared_mass_proof"):
        note += " · Also printed in " + ", ".join(
            f'<a href="{html.escape(url)}">{html.escape(label)}</a>' for label, url in shared
        )
    if label := entry.get("source_label"):  # the diocese's list, the parish's website or its webcam timetable
        source = next(url for day in ("eve", "day") for url in entry["time_urls"][day])
        return f'<span class="from">From the <a href="{html.escape(source)}">{html.escape(label)}</a>{note}</span>'
    if source := entry.get("publisher_schedule"):
        document, label = _publisher_document(source, entry["date_uk"])
        return (f'<span class="from">From the {html.escape(entry["name"])} {html.escape(document)} · '
                f'<a href="{html.escape(source)}">{html.escape(label)}</a>{note}</span>')
    return (
        f'<span class="from">From the {html.escape((entry.get("printed_in") or [entry["name"]])[0])} newsletter dated {html.escape(entry["date_uk"])} · '
        f'<a href="{html.escape(_text_version_url(entry))}">{_christmas_source_label(_text_version_url(entry))}</a>{note}</span>'
    )


def _times_cell(lines: list[str], urls: list[str]) -> str:
    items = [
        f'{_highlight_clock(mass_times_page.clean_line(line))} <a class="jump" href="{html.escape(url)}">{_christmas_source_label(url)}</a>'
        for line, url in zip(lines, urls, strict=True)
    ]
    return "<br>".join(items) or '<span class="none">not shown</span>'


def _highlight_clock(text: str) -> str:
    safe = html.escape(text)
    return _CLOCK.sub(lambda m: f"<strong>{m.group(0)}</strong>", safe)


def _accuracy_box() -> str:
    return notice_html(extra_class="accuracy", styled=False)


def _broadcast_link(path: str) -> str:
    return (f'<p class="for-radio"><a href="{path}">For radio and newspapers: plain printable page</a></p>')


# ── Broadcast pages: plain, large, printable, for radio and newspapers ──
_BROADCAST_HEAD = """  <meta name="robots" content="noindex, nofollow" />
  <style>
    body { background: #fff; font-size: 20px; line-height: 1.45; }
    .wrap { max-width: 860px; }
    h1 { font-size: 1.9rem; line-height: 1.2; }
    h2 { font-size: 1.5rem; border: 0; margin: 0 0 4px; padding: 0; }
    h3.day { font-size: 1.5rem; border-bottom: 3px solid #16202a; margin: 28px 0 8px; padding-bottom: 2px; }
    .bp { border-top: 1px solid #b9c4c2; padding: 12px 0; break-inside: avoid; }
    .bp p { margin: 2px 0; }
    .bp .src, .ev .src { font-size: .78rem; color: #44525e; }
    .bp .src a, .ev .src a { font-size: .72rem; font-weight: 400; }
    .ev { padding: 8px 0; border-top: 1px solid #b9c4c2; break-inside: avoid; }
    .ev p { margin: 0; }
    button.copy { font-size: 1.1rem; font-weight: 700; padding: 10px 18px; border-radius: 8px; border: 2px solid #0f2f2f;
                  background: #0f2f2f; color: #fff; cursor: pointer; margin: 0 0 6px; }
    #copy-status { margin-left: 10px; font-weight: 700; color: #0d5a4f; }
    .accuracy { font-size: 1.05rem; }
    textarea.plain { position: absolute; left: -9999px; }
    @media print {
      .topbar, .noprint, footer { display: none !important; }
      body { font-size: 12pt; }
      .wrap { max-width: none; padding: 0; }
      a { color: #000; text-decoration: none; }
    }
  </style>
"""
_COPY_SCRIPT = """<script>
function ppCopy() {
  var t = document.getElementById('pp-plain').value, s = document.getElementById('copy-status');
  function done(ok) { s.textContent = ok ? 'Copied. Paste it into your script or email.' : 'Could not copy: select the text and copy it.'; }
  if (navigator.clipboard && window.isSecureContext) { navigator.clipboard.writeText(t).then(function () { done(true); }, function () { done(false); }); return; }
  var a = document.getElementById('pp-plain'); a.style.position = 'static'; a.select();
  try { done(document.execCommand('copy')); } catch (e) { done(false); }
  a.style.position = 'absolute';
}
</script>"""


_BROADCAST_DRAFT = (
    "Draft for checking, not for broadcast or print. This list may miss notices. "
    "Check every item against the original parish bulletin before sharing."
)


def _broadcast_source_url(url: str) -> str:
    return url if urlsplit(url).scheme == "https" else BASE + url


def _broadcast_page(title: str, url: str, heading: str, back: str, intro: str, content: str, plain: str) -> str:
    draft = f"{_BROADCAST_DRAFT}\n\n{plain}"
    body = (
        f'<p class="pp-back noprint" style="margin:0 0 12px">{back}</p>'
        f"<h1>{html.escape(heading)}</h1>"
        f'{_accuracy_box()}<p class="accuracy"><strong>{html.escape(_BROADCAST_DRAFT)}</strong></p>{intro}'
        '<p class="noprint"><button type="button" class="copy" onclick="ppCopy()">Copy all as plain text (draft)</button>'
        '<span id="copy-status" role="status"></span></p>'
        f"{content}"
        f'<textarea id="pp-plain" class="plain" readonly aria-hidden="true">{html.escape(draft)}</textarea>'
        f"{_COPY_SCRIPT}"
    )
    return _page_shell(title, heading, url, body, _BROADCAST_HEAD)


def _christmas_plain(heading: str, entries: list[dict]) -> str:
    out = [heading.upper(), ACCURACY_NOTE, ""]
    for e in entries:
        out.append(e["name"])
        for day, label in (("eve", "Christmas Eve"), ("day", "Christmas Day")):
            if not e["times"][day] and not e.get("curated"):
                out.append(f"{label}: not shown here; not confirmed, check the parish bulletin")
            for line, url in zip(e["times"][day], e["time_urls"][day], strict=True):
                out.extend((f"{label}: {mass_times_page.clean_line(line)}", f"Source: {_broadcast_source_url(url)}"))
        for heading, line, url in e.get("extra", []):
            out.extend((line if heading == "Confessions" else f"{heading}: {line}", f"Source: {_broadcast_source_url(url)}"))
        if e.get("source_label"):
            out.append(f"From the {e['source_label']}")
        elif source := e.get("publisher_schedule"):
            document, _ = _publisher_document(source, e["date_uk"])
            out.append(f"From the {e['name']} {document}: {source}")
        else:
            out.append(f"From the {(e.get('printed_in') or [e['name']])[0]} newsletter dated {e['date_uk']}")
        for label, url in e.get("shared_mass_proof", []):
            out.append(f"Also printed in {label}: {_broadcast_source_url(url)}")
        if e.get("newer_note") and e.get("newer_here", True):
            out.append(f"{NEWER_NEWSLETTER_NOTE}: {BASE}{e['href']}")
        out.append("")
    return "\n".join(out).strip() + "\n"


def _own_masses_only(entry: dict) -> dict:
    """For the printable page: a neighbour's Masses that this newsletter prints stand there under the neighbour's own name."""
    guests = tuple(f"{church}: " for church in entry.get("guests") or ())
    if not guests:
        return entry
    mine = {day: [i for i, line in enumerate(lines) if not line.startswith(guests)] for day, lines in entry["times"].items()}
    return {**entry, "times": {day: [entry["times"][day][i] for i in at] for day, at in mine.items()},
            "time_urls": {day: [entry["time_urls"][day][i] for i in at] for day, at in mine.items()},
            "extra": [x for x in entry.get("extra") or [] if not x[1].startswith(guests) and not x[1].split(": ", 1)[-1].startswith(guests)]}


def _write_christmas_broadcast(site: Path, diocese: str, slug: str, year: int, entries: list[dict]) -> None:
    rows = [e for e in entries if any(e["times"].values()) or e.get("extra")]
    heading = f"Christmas Mass times — {diocese} — for broadcast and print"
    blocks = []
    for e in rows:
        lines = "".join(
            f'<p><strong>{label}:</strong> '
            + (_times_cell(e["times"][day], e["time_urls"][day]) if e["times"][day]
               else '<span class="none">not shown here; not confirmed, check the parish bulletin</span>')
            + "</p>"
            for day, label in (("eve", "Christmas Eve"), ("day", "Christmas Day"))
            if e["times"][day] or not e.get("curated")
        ) + "".join(
            f'<p>{"" if h == "Confessions" else "<strong>" + html.escape(h) + ":</strong> "}'
            f'{_highlight_clock(ln)} <a class="jump" href="{html.escape(u)}">{_christmas_source_label(u)}</a></p>'
            for h, ln, u in e.get("extra", [])
        )
        blocks.append(f'<div class="bp"><h2>{html.escape(e["name"])}</h2>{lines}<p class="src">{_from_line(e)}</p></div>')
    intro = (f'<p class="lede">{len(rows)} parishes listed, A to Z. A parish missing from this list, or '
             f'with no time shown, is not confirmed either way: check its own bulletin.</p>')
    back = f'<a href="/christmas/{slug}/">← Back to Christmas in {html.escape(diocese)}</a>'
    page = _broadcast_page(f"{heading} | Parish Press", f"{BASE}/christmas/{slug}/broadcast/", heading, back, intro,
                           "".join(blocks), _christmas_plain(heading, rows))
    out = site / "christmas" / slug / "broadcast" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")


CURATED_DIR = Path(__file__).resolve().parent.parent / "parishes" / "christmas_2026"
_CUR_DAYS = (("Christmas Eve", "eve"), ("Christmas Day", "day"))
# Keep the already-harvested status label from reintroducing the unrelated
# Kilkeel name before the next harvest refreshes the parish metadata.
_CHRISTMAS_PARISH_NAMES = {
    ("raphoe", "milfordrathmullanparishes", "Milford Kilkeel"): "Milford, Rathmullan & Kerrykeel",
    ("down_and_connor", "carryduffsaintfield", "Carryduff and Saintfield"): "Saintfield and Carrickmannon"
}


def load_curated(curated_dir: Path | None = None) -> dict[str, dict]:
    """{diocese_folder: {parish_key: curated parish dict}} from parishes/christmas_2026/*.json."""
    out: dict[str, dict] = {}
    d = CURATED_DIR if curated_dir is None else Path(curated_dir)
    if not d.is_dir():
        return out
    for f in sorted(d.glob("*.json")):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and isinstance(data.get("parishes"), dict):
            out[str(data.get("diocese") or f.stem)] = data["parishes"]
    return out


NEW_YEAR_DIR = Path(__file__).resolve().parent.parent / "parishes" / "new_year_2027"
_CHURCH_FILLER = {"church", "saint", "st", "sts", "the", "of", "our", "lady", "chapel", "parish", "s"}


def _church_words(svc: dict) -> set[str]:
    return set(re.findall(r"[a-záéíóú]+", (svc.get("church") or "").lower())) - _CHURCH_FILLER


def without_repeats(cur: dict, extra: dict) -> dict:
    """An earlier entry less the services a newer newsletter prints again: same day, same hour, same church or none named.

    Everything else stays, so adding the newer lines can never take a time off the site."""
    def again(old: dict) -> bool:
        mine = _church_words(old)
        return any(_same_slot(old, new) and (not mine or mine & _church_words(new)) for new in extra.get("services") or [])

    return {**cur, "services": [s for s in cur.get("services") or [] if not again(s)]}


def _same_slot(old: dict, new: dict) -> bool:
    return old.get("date") == new.get("date") and old.get("time_24") == new.get("time_24")


def only_new(extra: dict, cur: dict) -> dict:
    """The newer lines, less any naming no church where the earlier entry already names one for that day and hour."""
    kept = [new for new in extra.get("services") or [] if _church_words(new)
            or not any(_same_slot(old, new) and _church_words(old) for old in cur.get("services") or [])]
    return {**extra, "services": kept}


def _by_day(parts: dict) -> dict:
    """Items in calendar order, December before January; lines of one day keep their order."""
    def key(n: int) -> tuple:
        m = re.search(r"(\d{1,2}) (Dec|Jan)", parts["extra"][n][0])
        return (1, m[2] == "Jan", int(m[1])) if m else (0, False, 0)

    order = sorted(range(len(parts["extra"])), key=key)
    return {**parts, **{name: [parts[name][n] for n in order] for name in ("items", "item_urls", "extra")}}


def _issue_uk(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}" if re.fullmatch(r"\d{4}-\d{2}-\d{2}", iso or "") else ""


_FULL_CLOCK = re.compile(r"\d{1,2}(?:[.:]\d\d)?\s?[ap]\.?\s?m\.?", re.I)
_LONE_CLOCK = re.compile(r"(\d{1,2}?)(?:\s?[.:]?\s?(\d\d))?\s?(?:[ap]\.?\s?m\.?)?", re.I)


def _cur_time(svc: dict) -> str:
    """The time as the newsletter prints it; a bare "7.30", "11 00" or "8 00pm" is written out from the checked 24-hour time.
    The printed time always wins: when the two are not the same clock, it is shown as it stands."""
    printed = (svc.get("time") or "").strip()
    clock = re.fullmatch(r"([01]\d|2[0-3]):([0-5]\d)", svc.get("time_24") or "")
    lone = _LONE_CLOCK.fullmatch(printed)
    if not clock or _FULL_CLOCK.fullmatch(printed) or not lone:
        return printed
    hour, minute = int(clock[1]), clock[2]
    if (int(lone[1]) % 12, lone[2] or "00") != (hour % 12, minute):
        return printed
    if minute == "00" and hour in (0, 12):
        return "12 noon" if hour else "midnight"
    return f"{(hour - 1) % 12 + 1}{':' + minute if minute != '00' else ''}{'am' if hour < 12 else 'pm'}"


def _cur_line(svc: dict, issue: str = "") -> str:
    church, kind, time = (svc.get("church") or "").strip(), svc.get("kind") or "Service", _cur_time(svc)
    line = f"{church}: {kind}, {time}" if church else f"{kind}, {time}"
    if svc.get("note"):
        line += f" ({svc['note'].strip()})"
    if issue:
        line += f" (from the {_issue_uk(issue)} newsletter)"
    return line


def _cur_date(svc: dict) -> str:
    try:
        return date.fromisoformat(svc.get("date") or "").strftime("%a %-d %b")
    except ValueError:
        return svc.get("date") or ""



# Source-only exception for one verified native HTML bulletin. No fallback to
# a stale/failed parish OCR, and no publishing with a partial evidence section.
_STAMULLEN_NATIVE_SOURCE = "https://sjparish.ie/newsletter/second-sunday-of-advent-6th-december-2026/"


def _native_christmas_source(page: Path, folder: str, key: str, cur: dict, today: date, year: int) -> dict[str, str]:
    if (folder, key) != ("meath", "stamullen") or cur.get("native_source_url") != _STAMULLEN_NATIVE_SOURCE:
        return {}
    if cur.get("status") != "complete" or cur.get("newsletter_date") != "2026-12-06" or year != 2026:
        return {}
    issue = date(2026, 12, 6)
    if not recent_cutoff(today) <= issue <= today:
        return {}
    try:
        page_html = page.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return {}
    sections = re.findall(r'<section\s+id="pp-native-bulletin-source"\s+data-issue="2026-12-06"\s*>(.*?)</section>',
                          page_html, re.S)
    if len(sections) != 1 or f'href="{_STAMULLEN_NATIVE_SOURCE}"' not in sections[0]:
        return {}
    source_records = [(i, body) for i, body in _SOURCE_P.findall(sections[0]) if i]
    if len(source_records) != 7 or {i for i, _ in source_records} != set("1234567"):
        return {}
    paragraphs = {f"pp-source-{i}": html.unescape(re.sub(r"<[^>]+>", "", text)).strip()
                  for i, text in source_records}
    services, confs = cur.get("services"), cur.get("confessions")
    if not isinstance(services, list) or len(services) != 6 or not isinstance(confs, list) or len(confs) != 1:
        return {}
    links = {}
    for i, svc in enumerate(services + confs, 1):
        if not isinstance(svc, dict):
            return {}
        target = f"pp-source-{i}"
        if (svc.get("source_anchor") != target or not svc.get("source") or
                svc.get("source") != paragraphs[target] or page_html.count(f'id="{target}"') != 1 or
                any(svc.get(k) for k in ("from_issue", "pdf_verified", "source_focus", "note"))):
            return {}
        if i <= 6:
            day = "Christmas Eve" if i <= 4 else "Christmas Day"
            part = r"(?P<hour>1[0-2]|[1-9])(?::(?P<minute>[0-5]\d))?(?P<ampm>am|pm)"
            clock = re.fullmatch(part, svc.get("time") or "")
            name = svc.get("church")
            kind = svc.get("kind")
            if (not clock or svc.get("day") != day or
                    svc.get("date") != ("2026-12-24" if i <= 4 else "2026-12-25") or
                    name not in ("St Mary’s, Julianstown", "St Patrick’s, Stamullen") or
                    kind not in ("Family Mass", "Vigil Mass", "Mass") or
                    svc["source"] != f"{day}, {svc['time']}: {kind}, {name}."):
                return {}
            hour = int(clock["hour"]) % 12 + (12 if clock["ampm"] == "pm" else 0)
            if svc.get("time_24") != f"{hour:02d}:{clock['minute'] or '00'}":
                return {}
        elif (svc.get("source") != "19–20 December: Confessions after all Masses." or
              svc.get("date") != "2026-12-19" or svc.get("end_date") != "2026-12-20" or
              svc.get("day") != "other" or svc.get("church") != "" or svc.get("time_24") != "" or
              svc.get("kind") != "Confession" or svc.get("time") != "after all Masses"):
            return {}
        links[target] = f"/parishes/{folder}/{key}.html?find={quote(svc['source'], safe='')}#{target}"
    return links


def _cur_sort(svc: dict) -> tuple:
    return (svc.get("time_24") or "99:99", (svc.get("church") or "").lower())


_DRIVE_FOLDERS_PATH = Path(__file__).resolve().parent.parent / "parishes" / "drive_archive_folders.json"


def drive_archive_url(folder: str, key: str, path: Path | None = None) -> str:
    """The parish's public Google Drive archive folder (a dated copy of each issue), or ''."""
    try:
        data = json.loads((path or _DRIVE_FOLDERS_PATH).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    row = data.get(folder) or {}
    fid = ((row.get("parishes") or {}).get(key) or {}).get("folder_id")
    return f"https://drive.google.com/drive/folders/{fid}" if row.get("public") and fid else ""


def curated_entry_parts(cur: dict, cite, folder: str = "", key: str = "", *, native_links: dict | None = None,
                        issue_available=None, archive_url: str = "") -> dict:
    """times/time_urls/time_sources/items/extra for one curated parish (curated data only)."""
    main = f"/parishes/{folder}/{key}.html"

    def issue_of(svc: dict) -> str:
        return svc.get("from_issue") or cur.get("from_issue") or ""

    def link(svc: dict) -> str:
        if native_links is not None:
            return native_links.get(svc.get("source_anchor"), "")
        if issue_of(svc):  # earlier issue: its own PDF, at the page when known
            if issue_available is not None and not issue_available(issue_of(svc)):
                return archive_url or main  # not on the site: the parish's Drive archive, else its page
            pg = f"#page={svc['pdf_page']}" if isinstance(svc.get("pdf_page"), int) else ""
            return f"/parishes/{folder}/{key}-issue-{issue_of(svc)}.pdf{pg}"
        if svc.get("pdf_verified") and isinstance(svc.get("pdf_page"), int):
            return f"/parishes/{folder}/{key}.pdf#page={svc['pdf_page']}"
        focus = svc.get("source_focus")
        source = svc.get("source") or ""
        url = cite(source, "", focus=focus) if focus else cite(source, "")
        if url.split("#")[0].split("?")[0].endswith("-ocr.html"):  # never the standalone OCR page
            q = f"?find={quote(svc['source'], safe='')}" if svc.get("source") else ""
            return f"{main}{q}#panel-ocr"
        return url

    times: dict[str, list[str]] = {"eve": [], "day": []}
    urls: dict[str, list[str]] = {"eve": [], "day": []}
    sources: dict[str, list[str]] = {"eve": [], "day": []}
    items: list[tuple[str, str]] = []
    item_urls: list[str] = []
    extra: list[tuple[str, str, str]] = []  # (heading, line, url)
    for svc in sorted(cur.get("services") or [], key=lambda s: (s.get("date") or "", *_cur_sort(s))):
        line, url = _cur_line(svc, issue_of(svc)), link(svc)
        if not url:
            continue
        dk = next((k for lbl, k in _CUR_DAYS if svc.get("day") == lbl), None)
        if dk:
            times[dk].append(line)
            urls[dk].append(url)
            sources[dk].append(svc.get("source") or svc.get("pdf_quote") or "")
        else:
            label = svc.get("day") if svc.get("day") != "other" else _cur_date(svc)
            items.append(("cservice", f"{label}: {line}"))
            item_urls.append(url)
            extra.append((str(label), line, url))
    conf = sorted(cur.get("confessions") or [], key=lambda s: (s.get("date") or "", *_cur_sort(s)))
    for svc in conf:
        if native_links is not None:
            line = "Confessions, 19–20 December: after all Masses."
        else:
            line = f"Confessions, {_cur_date(svc)}: {_cur_line(svc, issue_of(svc))}"
        if url := link(svc):
            items.append(("cconf", line))
            item_urls.append(url)
            extra.append(("Confessions", line, url))
    return {"times": times, "time_urls": urls, "time_sources": sources, "items": items,
            "item_urls": item_urls, "extra": extra}


def christmas_year(today: date) -> int:
    return today.year if today.month >= 11 else today.year - 1


def _curated_issue_problem(cur: dict, row: dict, today: date, year: int) -> str:
    """A review applies only to the issue actually read, never the next one."""
    try:
        reviewed = date.fromisoformat(cur.get("newsletter_date") or "")
    except (TypeError, ValueError):
        return "review has no valid newsletter date"
    if reviewed.year != year:
        return f"review is for Christmas {reviewed.year}, not {year}"
    published = newsletter_date(row)
    # Some sources have a filename/upload date that differs from the date
    # printed on their masthead. An independently checked PDF hash can pin
    # the review to those exact source bytes despite the metadata date.
    reviewed_hash = cur.get("source_pdf_sha256") or ""
    if reviewed_hash and (not isinstance(reviewed_hash, str) or
                          not re.fullmatch(r"[a-f0-9]{64}", reviewed_hash) or
                          reviewed_hash != row.get("last_pdf_sha256")):
        return "reviewed PDF no longer matches the harvested original"
    same_pdf = bool(reviewed_hash and reviewed.isoformat() == row.get("last_pdf_week"))
    if published is None and same_pdf and recent_cutoff(today) <= reviewed <= today:
        return ""  # a newsletter without a date of its own: the review of exactly these bytes gives it
    if reviewed != published and not same_pdf:
        return (
            f"review was for {_issue_uk(reviewed.isoformat())}; "
            f"published newsletter is {_date_uk(row) or 'undated'}"
        )
    return newsletter_problem(row, today)


CARRYOVER_MIN_ISSUE = date(2026, 11, 22)  # same floor as check_christmas_curated.MIN_ISSUE
NEWER_NEWSLETTER_NOTE = "This week's newsletter may have changes"


def _curated_carryover(cur: dict, row: dict, today: date, year: int) -> dict | None:
    """Checked times from an EARLIER issue of this Christmas season, labelled with that issue.

    Frank 12/12/2026: "I don't want to lose times that have proof." Only when the review is for this
    Christmas year, the published newsletter is current and strictly newer than the reviewed issue, and
    any PDF hash pin still matches. Wrong year, a hash that no longer matches, undated reviews and
    "none-printed" reviews are never carried over. Returns a copy whose items all name their issue.
    """
    try:
        reviewed = date.fromisoformat(cur.get("newsletter_date") or "")
    except (TypeError, ValueError):
        return None
    published = newsletter_date(row)
    reviewed_hash = cur.get("source_pdf_sha256") or ""
    if (reviewed.year != year or reviewed < CARRYOVER_MIN_ISSUE or reviewed > today
            or published is None or published <= reviewed or newsletter_problem(row, today)
            or cur.get("status") == "none-printed"
            or (reviewed_hash and reviewed_hash != row.get("last_pdf_sha256"))):
        return None
    out = dict(cur)
    for lst in ("services", "confessions"):
        out[lst] = [{**it, "from_issue": it.get("from_issue") or cur.get("from_issue") or reviewed.isoformat()}
                    for it in cur.get(lst) or []]
    out.pop("from_issue", None)
    return out


def _curated_display_issue(cur: dict) -> str:
    """The date next to the link must identify the original it opens."""
    items = [*(cur.get("services") or []), *(cur.get("confessions") or [])]
    issues = {item.get("from_issue") or cur.get("from_issue") or cur.get("newsletter_date") for item in items}
    if len(issues) == 1:
        return _issue_uk(issues.pop())
    return _issue_uk(cur.get("newsletter_date"))


def kept_times_entry(cur: dict, today: date, year: int, *, automatic: bool = False) -> dict | None:
    """The curated parish entry with every item naming its issue, or None when it may not be kept.

    Frank 14/12/2026: "keep Christmas Mass times that have been published, as they will be correct unless
    a newer newsletter updates them." A parish entry flagged ``keep_until_newer`` (with an ``evidence`` block,
    checked by scripts/check_christmas_curated.py) stays until a newer newsletter of that parish has Christmas
    times. A newer newsletter WITHOUT times, an older-issue label, a withheld file or a wrong/undated file
    never removes it. Wrong Christmas year, an issue before CARRYOVER_MIN_ISSUE or after today, and
    "none-printed" are never kept.

    ``automatic`` applies Frank's rule to checked entries nobody flagged (see _add_kept_times): the flag and
    the evidence block are not needed, every other limit is the same, and confessions already past are left out.
    """
    try:
        issue = date.fromisoformat(cur.get("newsletter_date") or "")
    except (TypeError, ValueError):
        return None
    ev = cur.get("evidence")
    flagged = (cur.get("keep_until_newer") is True and isinstance(ev, dict) and ev.get("issue") == issue.isoformat())
    if ((not flagged and not automatic) or cur.get("status") == "none-printed" or cur.get("native_source_url")
            or issue.year != year or issue < CARRYOVER_MIN_ISSUE or issue > today):
        return None
    out = dict(cur)
    for lst in ("services", "confessions"):
        out[lst] = [{**it, "from_issue": it.get("from_issue") or issue.isoformat()} for it in cur.get(lst) or []]
    if automatic:
        out["confessions"] = [it for it in out["confessions"]
                              if (it.get("end_date") or it.get("date") or "") >= today.isoformat()]
    out.pop("from_issue", None)
    return out


_OWN_NOT_MASS = re.compile(r"carols?|liturgy|concert|bouquet|penitential|nativity|\bservices?\b|crib|pageant", re.I)
_OWN_MASS_WORD = re.compile(r"\b(?:mass|masses|vigil|eucharist)\b", re.I)
_OWN_NEGATED = re.compile(r"\bno\s+(?:\w+\s+)?(?:mass|masses|vigil)|there will be no|cancel+ed|"
                          r"\bnot\s+(?:be\s+)?(?:a\s+)?(?:mass|vigil)|without\s+mass", re.I)


def _is_own_mass_line(line: str) -> bool:
    """Only for deciding whether a newer bulletin replaces reviewed lines (display is unchanged).

    The line itself must say Mass (or Vigil / Eucharist) and must not be negated ("No Mass on Christmas Eve").
    The part that names the Mass must not be a carol, children's liturgy, service, concert, bouquet, penitential
    or nativity item; a carol add-on after a dash or bracket ("Mass 4pm - carol singing from 3.30") is fine.
    A bare "7pm" is not a Mass time."""
    if _OWN_NEGATED.search(line):
        return False
    segments = re.split(r"\s[-\u2013\u2014]\s|[;(]", line)
    return any(_OWN_MASS_WORD.search(seg) and not _OWN_NOT_MASS.search(seg) for seg in segments)


def _own_mass_days(entry: dict) -> set[str]:
    return {day for day in ("eve", "day") if any(_is_own_mass_line(line) for line in entry["times"][day])}


def _entry_issue_date(entry: dict) -> date | None:
    m = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", entry.get("date_uk") or "")
    try:
        return date(int(m[3]), int(m[2]), int(m[1])) if m else None
    except ValueError:
        return None


def _add_kept_times(site: Path, parishes: dict, curated: dict, by_diocese: dict, slug_for: dict,
                    current_by_diocese: dict, counted: set, today: date, year: int) -> None:
    """Add kept times (see kept_times_entry) unless a newsletter as new as the kept issue has its own Mass times.

    A newer or same-date entry made only of notices (carol service, confessions) does not replace them: both are
    shown, each block labelled with its own newsletter date. Entries from an older issue give way to the kept ones.

    A checked entry nobody flagged is kept too (21/12/2026: a late, replaced or wrong file made checked times of
    29 parishes vanish). That automatic rule only fills a gap: never where the page already shows any Mass time for
    the parish, where a reviewed publisher schedule covers it, where its bulletin is withheld, or where ``keep_until_newer`` is set to false."""
    scheduled = {(r["folder"], r["key"]) for r in publisher_schedules(today, year)}
    for folder, cur_parishes in curated.items():
        for key, cur in cur_parishes.items():
            if not isinstance(cur, dict):
                continue
            automatic = not cur.get("keep_until_newer")
            if automatic and (
                    cur.get("keep_until_newer") is False or (folder, key) in scheduled
                    or not any(s.get("day") in ("Christmas Eve", "Christmas Day") for s in cur.get("services") or [])
                    or any(any(e["times"].values()) for entries in by_diocese.values() for e in entries if e["key"] == key)):
                continue
            row = parishes.get(key)
            kept = kept_times_entry(cur, today, year, automatic=automatic)
            page = site / "parishes" / folder / f"{key}.html"
            ocr_page = page.with_name(f"{key}-ocr.html")
            if automatic and ocr_page.is_file() and bulletin_withheld(ocr_page.read_text(encoding="utf-8", errors="replace")):
                continue  # held back on purpose: only a parish flagged with its own evidence overrides that
            if kept is None or not row or _status_diocese_folder(row) != folder or not page.is_file():
                continue
            issue = date.fromisoformat(kept["newsletter_date"])
            diocese = _diocese_short(row.get("diocese") or folder.replace("_", " ").title())
            existing = [(d, e) for d, entries in by_diocese.items() for e in entries if e["key"] == key]
            # Per day: a newsletter as new as the kept one replaces the kept lines of a day only when it has its
            # own real Mass line for that SAME day; the other day's kept lines stay.
            newer_days = {day for _, e in existing if (_entry_issue_date(e) or date.min) >= issue
                          for day in _own_mass_days(e)}
            if newer_days == {"eve", "day"}:
                continue
            parts = curated_entry_parts(
                kept, lambda line, day="", **kw: f"/parishes/{folder}/{key}.html", folder, key,
                issue_available=lambda iss, f=folder, k=key: (site / "parishes" / f / f"{k}-issue-{iss}.pdf").is_file(),
                archive_url=drive_archive_url(folder, key))
            for day in newer_days:
                parts["times"][day], parts["time_urls"][day], parts["time_sources"][day] = [], [], []
            published = newsletter_date(row)
            newer = automatic or bool(published and published > issue and row.get("outcome") == "ok"
                                      and not newsletter_problem(row, today))
            if newer and ocr_page.is_file():
                parts = changed_days.without_changed_days(parts, _paragraphs(ocr_page.read_text(encoding="utf-8", errors="replace")), year, published)
            if not (any(parts["times"].values()) or parts["items"]):
                continue
            for d, e in existing:  # an even earlier issue gives way; newer notices-only entries stay beside the kept times
                if (_entry_issue_date(e) or date.min) >= issue:
                    continue
                by_diocese[d].remove(e)
                if not by_diocese[d]:
                    del by_diocese[d]
            name = html.unescape(row.get("display_name") or key)
            name = _CHRISTMAS_PARISH_NAMES.get((folder, key, name), name)
            slug_for[diocese] = FOLDER_TO_DIOCESE_SLUG.get(folder, folder.replace("_", "-"))
            if key not in counted:
                current_by_diocese[diocese] = current_by_diocese.get(diocese, 0) + 1
            here = row.get("outcome") == "ok" and not (published and published <= issue)
            by_diocese.setdefault(diocese, []).append({
                "key": key, "name": name, "folder": folder, "href": f"/parishes/{folder}/{key}.html",
                "ocr_href": f"/parishes/{folder}/{key}.html", "date_uk": _curated_display_issue(kept),
                "curated": True, "kept": True, "newer_here": here, **({"newer_note": True} if newer else {}), **parts})


def _past_or_superseded_confession(text, reviewed, today):
    """Match only explicitly dated confessions, and require the printed venue."""
    date_label = re.match(r"^Confessions, \w{3} (\d{1,2}) Dec:", text)
    if not date_label:
        return False
    try:
        shown = date(today.year, 12, int(date_label[1]))
    except ValueError:
        return False
    if shown < today:
        return True
    normalized = f" {_words(text)} "
    return any(rec["date"] == shown.isoformat() and rec.get("venue") and
               f" {_words(rec['venue'])} " in normalized for rec in reviewed)


def _keep_older_independent_notices(entry, reviewed, today, *, superseded_mass_fragments=(), keep_all_confessions=False):
    """Retain an earlier notice with its own dates and citations, not its superseded Masses."""
    before = entry.get("items") or []
    links = entry.get("item_urls") or []
    kept = [i for i, (kind, text) in enumerate(before)
            if (kind != "cconf" or keep_all_confessions or not _past_or_superseded_confession(text, reviewed, today))
            and (kind != "cservice" or review_text(text) not in superseded_mass_fragments)]
    extras = [(heading, text, url) for heading, text, url in entry.get("extra", [])
              if heading != "Confessions" or keep_all_confessions or not _past_or_superseded_confession(text, reviewed, today)]
    if not (kept or extras):
        return None
    return {**entry, "times": {"eve": [], "day": []}, "time_urls": {"eve": [], "day": []},
            "time_sources": {"eve": [], "day": []}, "curated": True, "extra": extras,
            "items": [before[i] for i in kept], "item_urls": [links[i] if i < len(links) else "" for i in kept]}


def _add_publisher_schedules(site, parishes, by_diocese, slug_for, current, counted, today, year):
    """Use reviewed evidence; replace incomplete same-edition OCR only for a digest-pinned original."""
    for review in publisher_schedules(today, year):
        folder, key = review["folder"], review["key"]
        row = parishes.get(key)
        href = f"/parishes/{folder}/{key}.html"
        if not row or _status_diocese_folder(row) != folder or not (site / href[1:]).is_file():
            continue
        # The host must also be the one already attributed to this parish.
        publisher = urlsplit(review["schedule_url"]).hostname
        mirrored = review.get("register_mirror") is True
        register_host = urlsplit(row.get("url") or "").hostname
        diocesan_source = (
            (folder, key, register_host) == ("limerick", "stjohnscathedral", "www.limerickcathedral.com")
            and review["schedule_url"] == _LIMERICK_CATHEDRAL_DIOCESAN_PDF
            and review.get("register_pdf_sha256")
        )
        if not mirrored and (register_host or "").removeprefix("www.") != (publisher or "").removeprefix("www.") and not diocesan_source:
            continue
        diocese = _diocese_short(row["diocese"])
        entries = by_diocese.setdefault(diocese, [])
        existing = [entry for entry in entries if entry["key"] == key]
        # The reviewed lines no longer depend on the parish's CURRENT PDF: the next harvest
        # replaces it, but the lines stay (labelled with their issue) until a newer bulletin
        # prints its own Mass times, or 25 Dec.  "same_file" is only used below to decide
        # whether OCR of this very file may be replaced.
        digest = review.get("register_pdf_sha256")
        same_file = (not digest or (row.get("last_pdf_sha256") == digest
                                    and row.get("last_pdf_week") == review["bulletin_date"]))
        if mirror_hash := review.get("mirror_pdf_sha256"):
            # Pinned to the permanent archive copy of the exact bulletin, not the live mirror.
            captured = site / archive_path(folder, key, review["bulletin_date"], year).lstrip("/")
            try:
                if captured.stat().st_size > 32 * 1024 * 1024 or hashlib.sha256(captured.read_bytes()).hexdigest() != mirror_hash:
                    continue
            except OSError:
                continue
        # Reviewed month-labelled seasonal timetables are not weekly issues.
        issue = date.fromisoformat(review["bulletin_date"]) if "bulletin_date" in review else None
        shared = review.get("shared_bulletin")
        alternate_entries = []
        # (day, venue) lines the other parish's NEWER bulletin now speaks for.
        newer_alternate_venues: set[tuple[str, str]] = set()
        shared_venues: set[str] = set()
        if shared:
            alternate_key = shared["key"]
            alternate = parishes.get(alternate_key) or {}
            # Only the other parish's page must exist.  Its own harvest (new hash, week or
            # weekly file name) must not drop THIS parish's reviewed lines, which are pinned
            # to this parish's own file.  A newer entry of the other parish is simply left alone.
            every_alternate = [entry for entry in entries if entry["key"] == alternate_key]
            alternate_entries = [entry for entry in every_alternate
                                 if (_entry_issue_date(entry) or date.max) <= issue]
            if (_status_diocese_folder(alternate) != folder
                    or not (site / f"parishes/{folder}/{alternate_key}.html").is_file()
                    # An undated Mass entry is ambiguous: it might be older or newer than this issue.
                    or any(_entry_issue_date(entry) is None and any(entry["times"].values())
                           for entry in every_alternate)):
                continue
            shared_venues = {reviewed_venue(v) for v in shared.get("venues", [])}
            newer_alternate_venues = {
                (day, venue) for entry in every_alternate
                if (_entry_issue_date(entry) or date.max) > issue
                for day in ("eve", "day") if entry["times"][day] for venue in shared_venues}
            signatures = {(r["day"], (reviewed_venue(r["venue"]), r["clock"])) for r in review["services"]}
            def _differs(entry):
                return any((day, reviewed_listing_identity(
                    line.removesuffix(f" (from the {entry['date_uk']} newsletter)")
                )) not in signatures for day, lines in entry["times"].items() for line in lines)

            # An older carry-over that disagrees means this is not the common timetable: skip.  The other parish's
            # own re-upload of THIS issue that prints different lines is simply left alone, not hidden.
            if any(_differs(entry) for entry in alternate_entries if _entry_issue_date(entry) != issue):
                continue
            alternate_entries = [entry for entry in alternate_entries if not _differs(entry)]
            # Hide only older/current alternate Masses included in the complete,
            # separately reviewed common timetable. Leave other notices alone.
        replace = []
        if mirrored or review.get("replace_same_issue_bulletin") is True:
            # The reviewed complete schedule may replace OCR for this exact issue
            # or an older carry-over, but never a newer or undated Mass schedule.
            replace = [entry for entry in existing if (_entry_issue_date(entry) or date.max) <= issue]
        elif review.get("replace_older") and review.get("register_pdf_sha256"):
            replace = [entry for entry in existing if (_entry_issue_date(entry) or date.max) < issue]
        if not same_file:
            # The parish published a DIFFERENT file whose printed date may still be this issue (a re-upload,
            # even in a later week).  If its OCR prints Mass times, that file wins; one without Mass times,
            # or an older issue's carry-over, still gives way to the reviewed lines.  A bulletin printed
            # with a later date is always newer and is judged by the rule below.
            replace = [entry for entry in replace
                       if (_entry_issue_date(entry) or date.max) < issue or not _own_mass_days(entry)]
        # Frank: reviewed lines go ONLY when the parish's newer bulletin has its own read Mass times for
        # the SAME day.  A newer bulletin with only Christmas Eve times leaves the reviewed Christmas Day
        # lines in place (labelled with their issue), and vice versa.
        # An undated entry with Mass times is ambiguous, so it blocks both days.
        newer_days = {day for entry in existing if entry not in replace
                      for day in (("eve", "day") if _entry_issue_date(entry) is None and any(entry["times"].values())
                                  else _own_mass_days(entry))}
        if shared and newer_days:
            # This parish's newer bulletin speaks for its own venues: the other parish's older list must not
            # keep showing them (it would contradict the new times).  Its own church's lines stay.
            for alt in alternate_entries:
                for day in newer_days:
                    keep = [i for i, line in enumerate(alt["times"][day])
                            if reviewed_venue(line.split(":", 1)[0]) in shared_venues]
                    for slot in ("times", "time_urls", "time_sources"):
                        if isinstance(alt.get(slot), dict) and day in alt[slot]:
                            alt[slot][day] = [alt[slot][day][i] for i in keep if i < len(alt[slot][day])]
                if not any(alt["times"].values()) and not alt.get("items") and not alt.get("extra"):
                    entries.remove(alt)
        if newer_days == {"eve", "day"}:
            continue
        same_issue_notices = []
        for entry in replace:
            entries.remove(entry)
            same_issue = _entry_issue_date(entry) == issue
            fragments = {review_text(service["superseded_ocr_fragment"])
                         for service in review["services"] if service.get("superseded_ocr_fragment")} if same_issue else ()
            if notices := _keep_older_independent_notices(
                entry, review.get("confessions", []), today, superseded_mass_fragments=fragments,
                keep_all_confessions=bool(shared),
            ):
                if same_issue:
                    same_issue_notices.append(notices)
                else:
                    entries.append(notices)
        times, urls, sources = ({day: [] for day in ("eve", "day")} for _ in range(3))
        for service in sorted(review["services"], key=lambda r: (
            "24:00" if r["day"] == "eve" and r["clock"] == "00:00" else r["clock"]
        )):
            day = service["day"]
            if day in newer_days or (day, reviewed_venue(service.get("venue", ""))) in newer_alternate_venues:
                continue
            venue = f"{service['venue']}: " if service.get("venue") else ""
            # A printed role (Cantor, Folk Group, Choir) stays with its Mass in every
            # output; the loader only allows a note that the quoted excerpt prints.
            note = f" ({service['note'].strip()})" if service.get("note") else ""
            times[day].append(f"{venue}{service.get('kind', 'Mass')}, {service['time']}{note}")
            urls[day].append(service["url"])
            sources[day].append(service["excerpt"])
        if not any(times.values()):
            continue
        name = review.get("label") or html.unescape(row.get("display_name") or key)
        extras = [("Confessions", rec["text"], rec["url"]) for rec in review.get("confessions", [])
                  if today <= date.fromisoformat(rec["date"])]
        item_urls = [url for _, _, url in extras]
        items = [("cconf", text) for _, text, _ in extras]
        for notices in same_issue_notices:
            extras.extend(notices["extra"])
            items.extend(notices["items"])
            item_urls.extend(notices["item_urls"])
        for entry in alternate_entries:
            entries.remove(entry)
            if notices := _keep_older_independent_notices(entry, [], today, keep_all_confessions=True):
                entries.append(notices)
        published = newsletter_date(row)
        newer = bool(issue and published and published > issue and row.get("outcome") == "ok"
                     and not newsletter_problem(row, today))
        entries.append({
            "key": key, "folder": folder, "name": name, "href": href, "ocr_href": href,
            **({"newer_note": True} if newer else {}),
            "shared_mass_proof": [(shared["label"], shared["url"])] if shared else [],
            "extra": extras, "item_urls": item_urls, "items": items,
            "date_uk": issue.strftime("%d/%m/%Y") if issue else "", "times": times,
            **({"curated": True} if newer_days or newer_alternate_venues else {}),
            "time_sources": sources, "time_urls": urls, "publisher_schedule": review["schedule_url"],
        })
        slug_for[diocese] = FOLDER_TO_DIOCESE_SLUG.get(folder, folder.replace("_", "-"))
        if key not in counted:
            current[diocese] = current.get(diocese, 0) + 1
            counted.add(key)


# Only an independently checked partnership. Identical times elsewhere do
# not prove identical Masses, especially at different churches.
_SHARED_CHRISTMAS_PARTNERSHIPS = (
    ("derry", "bellaghyparish", "greenlough", "13/12/2026",
     {"eve": {("bellaghy", "16:00"), ("greenlough", "18:00"), ("ballyscullion", "20:00")},
      "day": {("greenlough", "08:00"), ("ballyscullion", "09:30"), ("bellaghy", "11:00")}}),
)


def _shared_christmas_clocks(lines):
    pieces = re.split(r"[,;]", " ".join(lines))
    result = []
    for piece in pieces:
        match = re.fullmatch(r"\s*([A-Za-z]+)(?:\s+at\s+|:\s*)"
                             r"(1[0-2]|[1-9])(?:[.:]([0-5]\d))?\s*([ap])m\.?", piece.strip(), re.I)
        if not match:
            return set()
        venue, hour, minute, suffix = match.groups()
        result.append((venue.lower(), f"{int(hour) % 12 + 12 * (suffix.lower() == 'p'):02d}:{int(minute or 0):02d}"))
    return set(result) if len(result) == len(set(result)) else set()


def _consolidate_shared_christmas(by_diocese):
    for entries in by_diocese.values():
        for folder, canonical, alternate, issue, expected in _SHARED_CHRISTMAS_PARTNERSHIPS:
            pair = [[e for e in entries if e["key"] == k and e["folder"] == folder and e["date_uk"] == issue]
                    for k in (canonical, alternate)]
            if any(len(part) != 1 for part in pair):
                continue
            primary, duplicate = (part[0] for part in pair)
            if not all(_shared_christmas_clocks(e["times"][day]) == expected[day]
                       for e in (primary, duplicate) for day in ("eve", "day")):
                continue
            def linked(e, day):
                if not e["time_urls"].get(day):
                    return False
                link = urlsplit(e["time_urls"][day][0])
                return (not link.scheme and not link.netloc and
                        link.path == f"/parishes/{folder}/{e['key']}.html" and
                        re.fullmatch(r"pp-source-\d+", link.fragment))

            if not all(linked(e, day) for e in (primary, duplicate) for day in ("eve", "day")):
                continue
            # Keep both independently printed sources. Do not lose other notices
            # from either parish when hiding the repeated Mass timetable.
            primary["shared_mass_proof"] = [
                (f"{duplicate['name']} Christmas Eve source", duplicate["time_urls"]["eve"][0]),
                (f"{duplicate['name']} Christmas Day source", duplicate["time_urls"]["day"][0]),
            ]
            if duplicate["items"] or duplicate.get("extra"):
                for slot in ("times", "time_urls", "time_sources"):
                    duplicate[slot] = {"eve": [], "day": []}
                duplicate["curated"] = True
            else:
                entries.remove(duplicate)


def christmas_entries(site: Path, status: dict, today: date, *, link: bool = True,
                      curated_dir: Path | None = None) -> dict:
    """Everything the Christmas pages and the audit need, applying the accuracy rules.

    {"by_diocese": {name: [entry]}, "slug_for": {...}, "current": {name: n}, "review": [dict]}
    ``review`` lists every Christmas line or whole newsletter that was NOT shown, with the reason.
    ``link=False`` skips the ?find= links (those write anchors into the OCR pages).
    """
    parishes = status.get("parishes") or {}
    pages = _scoped_ocr_pages(site, parishes)
    dupes = duplicate_groups(status, pages)
    year = christmas_year(today)
    by_diocese: dict[str, list[dict]] = {}
    slug_for: dict[str, str] = {}
    current_by_diocese: dict[str, int] = {}
    review: list[dict] = []
    counted: set[str] = set()
    curated = load_curated(curated_dir)
    # Laid over the standard lists only: a caller that brings its own lists gets exactly those.
    new_year = load_curated(NEW_YEAR_DIR) if curated_dir is None else {}
    for key, row in parishes.items():
        if key == "stamullen" and _status_diocese_folder(row) == "meath":
            native = curated.get("meath", {}).get(key, {})
            main = site / "parishes" / "meath" / f"{key}.html"
            if links := _native_christmas_source(main, "meath", key, native, today, year):
                diocese = _diocese_short(row["diocese"])
                href = "/parishes/meath/stamullen.html"
                slug_for[diocese] = "meath"
                current_by_diocese[diocese] = current_by_diocese.get(diocese, 0) + 1
                by_diocese.setdefault(diocese, []).append({
                    "key": key, "name": "Stamullen & Julianstown", "folder": "meath", "href": href,
                    "ocr_href": href, "date_uk": _curated_display_issue(native), "curated": True,
                    **curated_entry_parts(native, None, "meath", key, native_links=links)})
                continue
            if native.get("native_source_url") == _STAMULLEN_NATIVE_SOURCE and (
                row.get("outcome") != "ok" or key not in pages
            ):
                issue = date(2026, 12, 6)
                if issue < recent_cutoff(today):
                    reason = ("original web issue is older than the last two Sundays; "
                              "recheck the parish’s latest published Christmas schedule")
                elif year != issue.year or today < issue:
                    reason = "original web issue is outside the current Christmas review dates"
                else:
                    reason = "original web issue or its exact source notes did not pass verification"
                review.append({"key": key, "name": "Stamullen & Julianstown",
                               "diocese": "Meath", "slug": "meath",
                               "date_uk": _issue_uk(issue.isoformat()),
                               "whole": reason, "held": [], "held_items": []})
        if row.get("outcome") != "ok" or key not in pages:
            continue
        ocr_page = pages[key]
        page_html = ocr_page.read_text(encoding="utf-8", errors="replace")
        if bulletin_withheld(page_html):
            continue
        folder = ocr_page.parent.name
        diocese = _diocese_short(row.get("diocese") or folder.replace("_", " ").title())
        name = html.unescape(row.get("display_name") or key)
        name = _CHRISTMAS_PARISH_NAMES.get((folder, key, name), name)
        current_by_diocese[diocese] = current_by_diocese.get(diocese, 0) + 1
        counted.add(key)
        slug = FOLDER_TO_DIOCESE_SLUG.get(folder, folder.replace("_", "-"))
        cur = curated.get(folder, {}).get(key)
        if cur and cur.get("native_source_url"):
            cur = None  # native reviews cannot supply unsupported OCR or PDF citations
        if cur and cur.get("keep_until_newer"):
            cur = None  # kept times are added after this loop, only where nothing newer has times
        carried = False
        carried_days_only: set[str] | None = None
        if cur is not None and (problem := _curated_issue_problem(cur, row, today, year)):
            kept = None if cur.get("reviewed_mass_schedule_only") else _curated_carryover(cur, row, today, year)
            if kept is not None:
                cur, carried = kept, True  # checked times stay, labelled with the issue they came from
            else:
                review.append({"key": key, "name": name, "diocese": diocese, "slug": slug,
                               "date_uk": _date_uk(row), "whole": problem, "held": [], "held_items": []})
                cur = None  # The older review cannot override new, conservatively checked OCR.
        later = new_year.get(folder, {}).get(key)
        if later and _curated_issue_problem(later, row, today, year):
            later = None
        if later and (cur is None or cur.get("status") == "none-printed"):
            cur, carried = {"newsletter_date": later["newsletter_date"], "services": [], "confessions": []}, False
        if cur is not None and not cur.get("reviewed_mass_schedule_only"):  # curated data replaces the regex output for the reviewed issue
            if cur.get("status") == "none-printed":
                continue
            ocr_href, cite = (f"/parishes/{folder}/{key}.html", lambda line, day="", **kwargs: f"/parishes/{folder}/{key}.html")
            if link:
                _, cite = _citation_source(ocr_page, page_html)
                ocr_href = f"/parishes/{folder}/{key}.html"
            parts = curated_entry_parts(
                without_repeats(cur, later) if later else cur, cite, folder, key,
                issue_available=(lambda iss, f=folder, k=key: (site / "parishes" / f / f"{k}-issue-{iss}.pdf").is_file())
                if carried else None,
                archive_url=drive_archive_url(folder, key) if carried else "")
            own_days: set[str] = set()
            if carried:
                parts = changed_days.without_changed_days(parts, _paragraphs(page_html), year, newsletter_date(row))
                # Frank: an older review's Mass lines go ONLY when the newer bulletin has its own read
                # Mass times for the SAME day. Those days fall through to the normal path below.
                own, _, _ = vet_times(page_html, christmas_mass_times(page_html, limit=RAW_LINE_LIMIT), year)
                own_days = {d for d in ("eve", "day") if any(_is_own_mass_line(x) for x in own[d])}
                for d in own_days:
                    parts["times"][d], parts["time_urls"][d], parts["time_sources"][d] = [], [], []
            older_lines = bool(parts["items"])
            if later:  # added after the filter above: a newsletter's own lines are never judged against itself
                added = curated_entry_parts(only_new(later, cur), cite, folder, key)
                parts = _by_day({**parts, **{n: parts[n] + added[n] for n in ("items", "item_urls", "extra")}})
            if any(parts["times"].values()) or parts["items"]:
                slug_for[diocese] = slug
                date_uk = _curated_display_issue(later or cur) or _date_uk(row)
                by_diocese.setdefault(diocese, []).append({
                    "key": key, "name": name, "folder": folder, "href": f"/parishes/{folder}/{key}.html",
                    "ocr_href": ocr_href, "date_uk": date_uk, "curated": True,
                    **({"newer_note": True} if carried and (older_lines or not later) else {}), **parts})
            if not own_days:
                continue
            cur, carried, carried_days_only = None, False, own_days
        raw_times = christmas_mass_times(page_html, limit=RAW_LINE_LIMIT)
        items = christmas_items(page_html, today)
        has_candidates = bool(raw_times["eve"] or raw_times["day"] or items)
        whole = newsletter_problem(row, today)
        if not whole and key in dupes:
            others = ", ".join(sorted(k for k in dupes if k != key and dupes[k] == dupes[key]))
            whole = f"same newsletter text as other parishes ({others}): possibly the wrong bulletin was saved"
        if whole:
            if has_candidates:
                lines = [{"day": d, "line": ln, "reason": whole, "source": ""} for d in ("eve", "day") for ln in raw_times[d]]
                review.append({"key": key, "name": name, "diocese": diocese, "slug": slug, "date_uk": _date_uk(row),
                               "whole": whole, "held": lines, "held_items": [t for _, t in items]})
            continue
        if raw_times["eve"] or raw_times["day"]:  # Mass times only through the checked table
            items = [
                it for it in items
                if re.search(r"\b(confessions?|reconciliation|penitential)\b", it[1], re.I)
                or not (_CLOCK.search(it[1]) and any(m.lastgroup in {"eve", "day"} for m in _DAY_MARK.finditer(it[1])))
            ]
        times, held, sources = vet_times(page_html, raw_times, year)
        if carried_days_only is not None:  # the other day's reviewed lines stay; do not add loose lines beside them
            for d in ("eve", "day"):
                if d not in carried_days_only:
                    times[d], sources[d] = [], []
        reviewed_pdf = site / "parishes" / folder / f"{key}.pdf"
        recovered = {} if cur and cur.get("reviewed_mass_schedule_only") else _recover_held_mass_clocks(
            reviewed_pdf, row, times, held, year)
        for day, (_, printed) in recovered.items():
            times[day], sources[day] = [printed], [printed]
        held = [item for item in held if item["day"] not in recovered]
        plain = _raw_plain(page_html)
        kept_items, held_items = [], []
        for it in items:
            why = christmas_notice_ok(it[1], plain, year)
            (held_items if why else kept_items).append((it, why))
        items = [it for it, _ in kept_items]
        if held or held_items:
            review.append({"key": key, "name": name, "diocese": diocese, "slug": slug, "date_uk": _date_uk(row),
                           "whole": "", "held": held,
                           "held_items": [f"{t[1]}  [{why}]" for t, why in held_items if "Mass time" not in why]})
        if not items and not (times["eve"] or times["day"]) and cur is None:
            continue
        slug_for[diocese] = slug
        time_urls: dict[str, list[str]] = {"eve": [], "day": []}
        ocr_href = f"/parishes/{folder}/{key}-ocr.html"
        cite = None
        if link:
            ocr_href, cite = _citation_source(ocr_page, page_html)
            for day, lines in times.items():
                time_urls[day] = [cite(line, day) for line in lines]
        for day, (page, _) in recovered.items():
            time_urls[day] = [f"/parishes/{folder}/{key}.pdf#page={page}"]
        pdf_reviewed_times = False
        if cur and cur.get("reviewed_mass_schedule_only") and reviewed_pdf.is_file():
            # A PDF-reviewed same-edition Mass schedule replaces the automatic
            # Mass rows, not unrelated carols, confessions or parish notices.
            parts = curated_entry_parts(cur, cite, folder, key)
            if any(parts["times"].values()):
                times, time_urls, sources = parts["times"], parts["time_urls"], parts["time_sources"]
                pdf_reviewed_times = True
        if not items and not (times["eve"] or times["day"]):
            continue
        by_diocese.setdefault(diocese, []).append({
            "key": key,
            "name": name,
            "folder": folder,
            "href": f"/parishes/{folder}/{key}.html",
            "ocr_href": ocr_href,
            "date_uk": _date_uk(row),
            "items": items,
            "times": times,
            "time_sources": sources,
            "pdf_reviewed_times": pdf_reviewed_times,
            "pdf_recovered_days": sorted(recovered),
            "item_urls": [cite(text) for _, text in items] if cite else [],
            "time_urls": time_urls,
        })
    _add_kept_times(site, parishes, curated, by_diocese, slug_for, current_by_diocese, counted, today, year)
    _add_publisher_schedules(site, parishes, by_diocese, slug_for, current_by_diocese, counted, today, year)
    _consolidate_shared_christmas(by_diocese)
    return {"by_diocese": by_diocese, "slug_for": slug_for, "current": current_by_diocese, "review": review}


def write_christmas_review(review: list[dict], path: Path) -> None:
    """Plain-text list of what was held back from the public Christmas pages, and why."""
    out = ["# Christmas lines NOT shown publicly (held for review)", ""]
    for r in sorted(review, key=lambda r: (r["diocese"], r["name"].lower())):
        out.append(f"## {r['name']} ({r['diocese']}), newsletter dated {r['date_uk'] or 'unknown'}")
        if r["whole"]:
            out.append(f"- WHOLE NEWSLETTER HELD: {r['whole']}")
        for h in r["held"]:
            out.append(f"- [{h['day']}] {h['line']}   <- {h['reason']}")
        for t in r.get("held_items", []):
            out.append(f"- [notice] {t}")
        out.append("")
    path.write_text("\n".join(out), encoding="utf-8")


def _mass_page(title: str, description: str, canonical: str, body: str) -> str:
    """A page in the shared look (docs/assets/pp.css). The site header, season strip and Share button are added later."""
    esc = html.escape
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}" />
  <meta property="og:title" content="{esc(title)}" />
  <meta property="og:description" content="{esc(description)}" />
  <meta property="og:type" content="website" />
  <meta property="og:url" content="{canonical}" />
  <link rel="canonical" href="{canonical}" />
  <link rel="icon" type="image/png" href="/favicon.png" />
  {mass_times_page.CSS_LINK}
  {mass_times_page.SCRIPT}
</head>
<body class="pp">
  <div class="topbar"><a href="/">Parish Press</a> · Irish Catholic Bulletins</div>
  <main class="wrap">
{body}
  </main>
</body>
</html>
"""


def _parishes_without_times(site: Path, parishes: dict, slug: str, have: set[str]) -> list[tuple[str, str]]:
    """(name, page) of every parish of a diocese that has its own page here but no Christmas times yet."""
    out = {}
    for key, row in parishes.items():
        folder = _status_diocese_folder(row)
        if key in have or FOLDER_TO_DIOCESE_SLUG.get(folder, folder.replace("_", "-")) != slug:
            continue
        if (site / "parishes" / folder / f"{key}.html").is_file():
            name = html.unescape(row.get("display_name") or key)
            name = _CHRISTMAS_PARISH_NAMES.get((folder, key, name), name)
            out.setdefault(name, f"/parishes/{folder}/{key}.html")
    return sorted(out.items(), key=lambda x: mass_times_page.key_words(x[0]))


NEIGHBOURS = Path(__file__).resolve().parents[1] / "parishes"


def _neighbour_table(table: Path) -> tuple[dict, dict]:
    """(parish -> where its Masses are printed, parish -> its own churches) from the checked table; a bad row is left out, never fatal."""
    try:
        data = json.loads(table.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}, {}
    data = data if isinstance(data, dict) else {}

    def names(value) -> list[str]:
        return [x for x in value if isinstance(x, str) and x.strip()] if isinstance(value, list) else []

    def place(value) -> bool:
        return isinstance(value, str) and value.count("/") == 1

    pairs, own = {}, {}
    for key, pair in (data.get("parishes") or {}).items() if isinstance(data.get("parishes"), dict) else ():
        if place(key) and isinstance(pair, dict) and place(pair.get("from")) and names(pair.get("churches")):
            pairs[key] = {**pair, "churches": names(pair["churches"])}
        else:
            print(f"  (Christmas neighbours: the row for {key!r} cannot be read, left out)", file=sys.stderr)
    for key, churches in (data.get("own") or {}).items() if isinstance(data.get("own"), dict) else ():
        if place(key) and names(churches):
            own[key] = names(churches)
    return pairs, own


def add_neighbours(site: Path, parishes: dict, data: dict, year: int, table: Path | None = None) -> int:
    """Masses of a parish that has no newsletter here, taken from the neighbour's newsletter that prints them.

    ``parishes/christmas_neighbours_YEAR.json`` names, for each such parish, the neighbour and the churches that are this parish's own
    (checked by hand).  Only lines the neighbour's entry already shows are copied, and never over times of the parish's own.
    The same table says which churches on a shared newsletter are the parish's own, so its card shows those first.
    """
    pairs, own_churches = _neighbour_table(table or NEIGHBOURS / f"christmas_neighbours_{year}.json")
    by_diocese = data["by_diocese"]
    entries = {(e["folder"], e["key"]): e for es in by_diocese.values() for e in es if any(e["times"].values()) and e.get("curated")}
    for (folder, key), entry in entries.items():
        if f"{folder}/{key}" in own_churches:
            entry["own"] = own_churches[f"{folder}/{key}"]
    added = 0
    for place, pair in pairs.items():
        folder, key = place.split("/")
        source = entries.get(tuple(pair["from"].split("/")))
        if source is None or key not in parishes:
            continue
        if not pair.get("whole"):
            source["guests"] = [*source.get("guests", []), *pair["churches"]]
        diocese = _diocese_short(parishes[key].get("diocese") or folder.replace("_", " ").title())
        ours = tuple(f"{church}: " for church in pair["churches"])
        here = [e for e in by_diocese.get(diocese, []) if e["key"] == key and any(e["times"].values())]
        # "beside": the parish's own newsletter prints only its neighbours' Masses. Its own are added until it prints them itself.
        # "newer": the last newsletter we have of the parish itself is older than the neighbour's, which then speaks for it.
        beside = pair.get("beside") and not any(line.startswith(ours) for e in here for lines in e["times"].values() for line in lines)
        newer = pair.get("newer") and all((_entry_issue_date(e) or date.min) < (_entry_issue_date(source) or date.min) for e in here)
        if here and not beside and not newer:
            continue
        times, urls, sources = {}, {}, {}
        for day, lines in source["times"].items():
            mine = [i for i, line in enumerate(lines) if line.startswith(ours)]
            times[day] = [lines[i] for i in mine]
            urls[day] = [u[i] for i in mine if i < len(u)] if (u := source["time_urls"].get(day)) else []
            sources[day] = [x[i] for i in mine if i < len(x)] if (x := (source.get("time_sources") or {}).get(day)) else []
        if not any(times.values()):
            continue
        if newer:
            by_diocese[diocese] = [e for e in by_diocese[diocese] if e not in here]
        notices = [(item, url) for item, url in zip(source.get("items") or [], source.get("item_urls") or [])
                   if item[1].split(": ", 1)[-1].startswith(ours)]
        name = re.sub(r"\s*\(bulletin with [^)]*\)", "", html.unescape(parishes[key].get("display_name") or key))
        # A parish that shares its newsletter all year round has no page of its own here: its name opens the shared one.
        own = f"/parishes/{folder}/{key}.html"
        href = own if (site / own.lstrip("/")).is_file() else source["href"]
        data["slug_for"].setdefault(diocese, FOLDER_TO_DIOCESE_SLUG.get(folder, folder.replace("_", "-")))
        by_diocese.setdefault(diocese, []).append({
            "key": key, "folder": folder, "name": here[0]["name"] if here else _CHRISTMAS_PARISH_NAMES.get((folder, key, name), name),
            "href": href, "ocr_href": href, "date_uk": source["date_uk"], "curated": True,
            **({} if pair.get("whole") else {"printed_in": (source["name"], source["href"])}), "times": times, "time_urls": urls, "time_sources": sources,
            "items": [item for item, _ in notices], "item_urls": [url for _, url in notices]})
        if pair.get("whole"):  # the file kept under the neighbour's name is this parish's newsletter
            for entries_there in by_diocese.values():
                if source in entries_there:
                    entries_there.remove(source)
        added += not here
    return added


# A webcam's timetable gives only what is shown online, and the camera comes on a little early.
WEBCAM_NOTE = "It lists the Masses shown online, so there may be others. The camera comes on a few minutes before each Mass."


def _list_table(table: Path) -> tuple[dict, dict]:
    """(source -> name, address and date; parish -> its Masses) from the checked file; a bad row is left out, never fatal."""
    try:
        data = json.loads(table.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}, {}
    data = data if isinstance(data, dict) else {}
    lists = {}
    for key, src in (data.get("lists") or {}).items() if isinstance(data.get("lists"), dict) else ():
        try:
            if str(src["url"]).startswith("https://") and src["name"].strip() and date.fromisoformat(src["dated"]):
                lists[key] = src
        except (KeyError, TypeError, ValueError, AttributeError):
            print(f"  (Christmas lists: the source {key!r} cannot be read, left out)", file=sys.stderr)
    rows = {}
    for place, row in (data.get("parishes") or {}).items() if isinstance(data.get("parishes"), dict) else ():
        services = [row.get("services"), row.get("confessions", [])] if isinstance(row, dict) else [None]
        good = (isinstance(place, str) and place.count("/") == 1 and all(isinstance(part, list) for part in services)
                and isinstance(row.get("from"), str) and row["from"] in lists and isinstance(row.get("name", ""), str)
                and all(isinstance(s, dict) and all(isinstance(s.get(f), str) for f in ("date", "time", "time_24", "church", "kind", "note"))
                        and re.fullmatch(r"\d{4}-\d\d-\d\d", s["date"]) for part in services for s in part))
        if good:
            rows[place] = row
        else:
            print(f"  (Christmas lists: the row for {place!r} cannot be read, left out)", file=sys.stderr)
    return lists, rows


_OUR_PAPER = re.compile(r"https://www\.parishpress\.ie/(parishes/[\w-]+/([\w-]+))\.pdf")


def _where_it_is_now(site: Path, parishes: dict, source: dict) -> str:
    """Two of the lists were read in a newsletter that stood on this site (Malahide's gives Kinsealy's Masses, Kilmichael's another
    parish's). When that parish has a newer one, or none, the link goes to the parish's page."""
    ours = _OUR_PAPER.fullmatch(source["url"])
    if not ours or (site / f"{ours[1]}.pdf").is_file() and (parishes.get(ours[2]) or {}).get("bulletin_date") == source["dated"]:
        return source["url"]
    return f"https://www.parishpress.ie/{ours[1]}.html" if (site / f"{ours[1]}.html").is_file() else "https://www.parishpress.ie/"


def add_lists(site: Path, parishes: dict, data: dict, year: int, table: Path | None = None) -> int:
    """Masses from the list a diocese publishes, the parish's own website or its webcam timetable, where no newsletter we have gives them.

    ``parishes/christmas_lists_YEAR.json`` holds them, checked by scripts/check_christmas_curated.py.  A parish's own checked
    newsletter speaks first, and so does any newsletter newer than the list: the list only fills the days they leave empty, and a
    Mass marked "add" (one the newsletter leaves out) stands beside the newsletter's.
    """
    lists, rows = _list_table(table or NEIGHBOURS / f"christmas_lists_{year}.json")
    for source in lists.values():
        source["url"] = _where_it_is_now(site, parishes, source)
    by_diocese = data["by_diocese"]
    folders = {}
    for row in parishes.values():
        folders.setdefault(_status_diocese_folder(row), _diocese_short(row.get("diocese") or ""))
    days = {"eve": f"{year}-12-24", "day": f"{year}-12-25"}
    added = 0
    for place, row in rows.items():
        folder, key = place.split("/")
        known, source, diocese = parishes.get(key) or {}, lists[row["from"]], folders.get(folder)
        if not diocese:  # a diocese this site does not cover
            continue
        if known and _status_diocese_folder(known) != folder:
            known = {}
        name = row.get("name") or re.sub(r"\s*\((?:bulletin with [^)]*|[^)]*\bamalgamated)\)", "", html.unescape(known.get("display_name") or ""))
        if not name:
            continue
        here = [e for e in by_diocese.get(diocese, []) if e["key"] == key]
        # Read by a person, or newer than the list: what the machine picks out of an older newsletter gives way.
        read = [e for e in here if e.get("curated") or e.get("publisher_schedule")
                or (_entry_issue_date(e) or date.min) > date.fromisoformat(source["dated"])]
        given = {slot for slot in days for e in read if mass_times_page.own_mass(e, slot)}
        services = sorted(row["services"], key=lambda s: (s["date"], *_cur_sort(s)))
        shown = {slot: [s for s in services if s["date"] == day and (slot not in given or s.get("add"))] for slot, day in days.items()}
        if not any(shown.values()):
            continue
        for e in here:
            if e not in read:
                for slot in days:
                    if shown[slot]:
                        for part in ("times", "time_urls", "time_sources"):
                            if isinstance(e.get(part), dict) and slot in e[part]:
                                e[part][slot] = []
        # Other days and confessions too: the card shows them for the days no newsletter speaks of (mass_times_page.card).
        later = [(what, s) for what, part in (("", services), ("Confessions, ", row.get("confessions") or []))
                 for s in sorted(part, key=lambda s: (s["date"], *_cur_sort(s))) if what or s["date"] not in days.values()]
        page = f"/parishes/{folder}/{row.get('page') or key}.html"
        href = page if (site / page.lstrip("/")).is_file() else source["url"]
        data["slug_for"].setdefault(diocese, FOLDER_TO_DIOCESE_SLUG.get(folder, folder.replace("_", "-")))
        by_diocese.setdefault(diocese, []).append({
            "key": key, "folder": folder, "name": here[0]["name"] if here else _CHRISTMAS_PARISH_NAMES.get((folder, key, name), name),
            "href": href, "ocr_href": href, "date_uk": _issue_uk(source["dated"]), "curated": True, "from_list": True, "adds": [slot for slot in given if shown[slot]],
            "source_label": f"{source['name']}, {_issue_uk(source['dated'])}", "source_note": WEBCAM_NOTE if source.get("webcam") else "",
            "times": {slot: [_cur_line(s) for s in lines] for slot, lines in shown.items()},
            "time_urls": {slot: [s.get("url") or source["url"] for s in lines] for slot, lines in shown.items()},
            "time_sources": {slot: [_cur_line(s) for s in lines] for slot, lines in shown.items()},
            "items": [("cconf" if what else "cservice", f"{what}{_cur_date(s)}: {_cur_line(s)}") for what, s in later],
            "item_urls": [s.get("url") or source["url"] for _, s in later]})
        added += not here
    return added


def _moved_page(out: Path, to: str) -> None:
    """Where a Christmas page was: an old link or search result goes on to *to*, and no times are shown (Frank, 30/12/2026)."""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <meta name="robots" content="noindex" />
  <meta http-equiv="refresh" content="0; url={to}" />
  <link rel="canonical" href="{BASE}{to}" />
  <title>Christmas is over | Parish Press</title>
</head>
<body>
  <p>The Christmas Masses are over. <a href="{to}">Go to the current Mass times</a>.</p>
</body>
</html>
""", encoding="utf-8")


def build_christmas(site: Path, status: dict, today: date) -> int:
    if not season_is_on(today):
        # old links and search results still arrive for months, so they are sent home rather than left to fail
        _moved_page(site / "christmas" / "index.html", "/")
        for diocese in sorted(p for p in (site / "dioceses").glob("*") if p.is_dir()):
            _moved_page(site / "christmas" / diocese.name / "index.html", "/")
        return 0
    data = christmas_entries(site, status, today)
    by_diocese, slug_for = data["by_diocese"], data["slug_for"]
    try:
        write_christmas_review(data["review"], site.parent / "christmas_review.md")
    except OSError:
        pass
    if not by_diocese:
        return 0
    year = christmas_year(today)
    beside = add_neighbours(site, status.get("parishes") or {}, data, year)
    listed = add_lists(site, status.get("parishes") or {}, data, year)
    order = sorted(by_diocese)
    over = today > date(year, 12, 25)  # the times are no use to anybody then, so they are not published at all
    timed = 0
    for entry in (e for entries in by_diocese.values() for e in entries if e.get("publisher_schedule")):
        links = [entry["publisher_schedule"], *(u for day in entry["time_urls"].values() for u in day)]
        labels = {_christmas_source_label(u) for u in links} & {"Official parish timetable", "Diocesan Christmas timetable PDF"}
        if labels:
            entry["source_label"] = labels.pop()
    for d in order:
        entries = sorted(by_diocese[d], key=lambda e: e["name"].lower())
        groups = mass_times_page.parishes(entries)
        have = {e["key"] for g in groups if mass_times_page.has_masses(g) for e in (g[0], *g[0].get("with", []))}
        timed += len(have)
        with_times = any(any(e["times"].values()) or e.get("extra") for e in entries)
        title = f"Christmas Mass times {year} – {d} parishes | Parish Press"
        desc = (f"Christmas Eve and Christmas Day Mass times {year} for {len(have)} parishes in the diocese of {d}, "
                "from parish newsletters, parish websites and diocese lists.")
        missing = _parishes_without_times(site, status.get("parishes") or {}, slug_for[d], have)
        out = site / "christmas" / slug_for[d] / "index.html"
        if over:
            _moved_page(out, f"/new-year/{slug_for[d]}/" if today <= date(year + 1, 1, 6) else "/")
            continue
        body = mass_times_page.diocese_page(d, slug_for[d], entries, missing, today=today, year=year, radio=with_times)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_mass_page(title, desc, f"{BASE}/christmas/{slug_for[d]}/", body), encoding="utf-8")
        if with_times:
            _write_christmas_broadcast(site, d, slug_for[d], year, [_own_masses_only(e) for e in entries])
    if over:
        _moved_page(site / "christmas" / "index.html", "/new-year/" if today <= date(year + 1, 1, 6) else "/")
    title = f"Christmas Mass times {year} – Irish parishes | Parish Press"
    desc = f"Find Christmas Eve and Christmas Day Mass times {year} for {timed} parishes across Ireland, from parish newsletters, parish websites and diocese lists."
    body = mass_times_page.ireland_page(
        [(d, slug_for[d], sorted(by_diocese[d], key=lambda e: e["name"].lower())) for d in order], today=today, year=year)
    if not over:
        (site / "christmas").mkdir(parents=True, exist_ok=True)
        (site / "christmas" / "index.html").write_text(_mass_page(title, desc, f"{BASE}/christmas/", body), encoding="utf-8")
    on_pages = add_christmas_to_parish_pages(site, [(d, slug_for[d], by_diocese[d]) for d in order], today=today, year=year)
    late = build_new_year(site, [(d, slug_for[d], sorted(by_diocese[d], key=lambda e: e["name"].lower())) for d in order], today=today, year=year)
    counts = {d: len({(e.get("folder"), e["key"]) for e in by_diocese[d]}) for d in order}
    total = sum(counts.values())
    _add_home_banner(site, year, total, sum(late.values()))
    _add_diocese_banners(site, year, {slug_for[d]: (d, counts[d]) for d in order}, late)
    print(f"Christmas pages: {total} parishes in {len(order)} dioceses; Mass times: {timed} parishes, {beside} of them from a neighbour's newsletter, {listed} from a diocese's list, the parish's website or its webcam timetable; shown on {on_pages} parish pages too.")
    return total


# Where the Christmas box goes: before the newsletter itself; on a page without one, before "Where to look instead".
_FIRST_SECTION = re.compile(r'<h2 class="section-heading">|<div id="panel-(?:pdf|ocr)"|<main class="holding">')


def build_new_year(site: Path, dioceses: list[tuple[str, str, list[dict]]], *, today: date, year: int) -> dict[str, int]:
    """/new-year/ and a page for each diocese, from the same checked times: the days after Christmas, up to the Epiphany.

    They are there before Christmas, and nothing leads to them until St Stephen's Day (docs/assets/season.js). Returns how many
    parishes of each diocese have a Mass for New Year or the Epiphany.
    """
    if today > date(year + 1, 1, 6):
        return {}
    counts = {}
    for name, slug, entries in dioceses:
        counts[slug] = mass_times_page.how_many(mass_times_page._later_groups(entries, today, year)[0])
        out = site / "new-year" / slug / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_mass_page(f"New Year and Epiphany Masses {year + 1} – {name} parishes | Parish Press",
                                  f"Mass times for New Year's Eve, New Year's Day and the Epiphany {year + 1} in the diocese of {name}, from parish newsletters, parish websites and diocese lists.",
                                  f"{BASE}/new-year/{slug}/", mass_times_page.new_year_diocese_page(name, slug, entries, today=today, year=year)), encoding="utf-8")
    (site / "new-year").mkdir(parents=True, exist_ok=True)
    (site / "new-year" / "index.html").write_text(
        _mass_page(f"New Year and Epiphany Masses {year + 1} – Irish parishes | Parish Press",
                   f"Find Mass times for New Year's Eve, New Year's Day and the Epiphany {year + 1} in parishes across Ireland.",
                   f"{BASE}/new-year/", mass_times_page.new_year_ireland_page(dioceses, today=today, year=year)), encoding="utf-8")
    on_pages = _put_on_parish_pages(site, dioceses, "pp-new-year", lambda group, name, slug: mass_times_page.later_on_parish_page(group, today=today, year=year, name=name, slug=slug))
    print(f"New Year pages: {sum(counts.values())} parishes with a Mass for New Year or the Epiphany; the days after Christmas on {on_pages} parish pages")
    return counts


def _put_on_parish_pages(site: Path, dioceses: list[tuple[str, str, list[dict]]], box_id: str, make) -> int:
    done = 0
    for name, slug, entries in dioceses:
        for group in mass_times_page.parishes(entries):
            box = make(group, name, slug)
            for e in (group[0], *group[0].get("with", [])) if box else ():
                page = site / "parishes" / str(e.get("folder") or "") / f"{e['key']}.html"
                if not page.is_file():
                    continue
                text = page.read_text(encoding="utf-8", errors="surrogateescape")
                at = _FIRST_SECTION.search(text)
                if not at or f'id="{box_id}"' in text or "<head>" not in text:
                    continue
                text = text[:at.start()] + box + "\n" + text[at.start():]
                if mass_times_page.CSS_LINK not in text:
                    text = text.replace("<head>", "<head>\n" + mass_times_page.CSS_LINK, 1)
                page.write_text(text, encoding="utf-8", errors="surrogateescape")
                done += 1
    return done


def add_christmas_to_parish_pages(site: Path, dioceses: list[tuple[str, str, list[dict]]], *, today: date, year: int) -> int:
    """dioceses: (name, slug, entries). Every parish with Christmas Masses has them near the top of its own page as well (Frank, 23/12/2026)."""
    if today > date(year, 12, 25):
        return 0
    return _put_on_parish_pages(site, dioceses, "pp-christmas", lambda group, name, slug: mass_times_page.on_parish_page(group, today=today, year=year, name=name, slug=slug))


def _banner_links(year: int, slug: str, long: str, short: str, late: int) -> str:
    """The Christmas link, and the New Year one that takes its place on St Stephen's Day (docs/assets/season.js)."""
    where, how_many = f"{slug}/" if slug else "", f": {late} {'parish' if late == 1 else 'parishes'}" if late else ""
    style = 'style="color:#fff;font-weight:700;"'
    return (f'<a href="/christmas/{where}" {style} data-until="{year}-12-25"><span class="pp-long">{long}</span><span class="pp-short">{short}</span></a>'
            f'<a href="/new-year/{where if late else ""}" {style} data-from="{year}-12-26" data-until="{year + 1}-01-06" hidden>'
            f'<span class="pp-long">New Year and Epiphany Masses{how_many} →</span><span class="pp-short">New Year and Epiphany Masses →</span></a>')


def _add_home_banner(site: Path, year: int, total: int, late: int = 0) -> None:
    home = site / "index.html"
    if not home.exists():
        return
    text = home.read_text(encoding="utf-8")
    if 'id="christmas-banner"' in text:
        return
    banner = (
        f'<div id="christmas-banner" data-until="{year + 1}-01-06" style="background:#7a1f1f;color:#fff;padding:10px 18px;text-align:center;">'
        + _banner_links(year, "", f"Christmas {year}: Mass times &amp; events from {total} parishes →", f"Christmas {year} times &amp; events: {total} parishes →", late) + "</div>"
    )
    text = re.sub(r'(<div class="topbar">.*?</div>\s*</div>)', lambda m: m.group(1) + "\n  " + banner, text, count=1, flags=re.S)
    home.write_text(text, encoding="utf-8")


def _insert_below_hero(text: str, block: str) -> str:
    """Put a line just below the hero photo, above the email sign-up box (Frank 07/12/2026:
    two lines above the photo was too much at the top)."""
    i = text.find('<section id="pp-signup"')
    if i >= 0:
        return text[:i] + block + "\n" + text[i:]
    h = text.find('<header class="header has-hero"')
    end = text.find("</header>", h) if h >= 0 else -1
    if end >= 0:
        end += len("</header>")
        return text[:end] + "\n" + block + text[end:]
    return re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + "\n  " + block, text, count=1)


_BELOW_HERO_STYLE = "color:#fff;padding:11px 18px;text-align:center;border-radius:8px;margin:18px 0 10px;"

# Diocese pages: the Christmas line sits on the photo at the top (near "Back to home") and the
# What's on line on the photo under the buttons (Frank, 07/12/2026). One style block, added once.
HERO_LINES_CSS = """<style id="pp-hero-lines-css">
.header.has-hero{padding-top:clamp(100px,12vw,140px);padding-bottom:14px}
.header.has-hero h1{margin-bottom:12px}
.header.has-hero>.hero-text{margin:0 auto 12px}
.header.has-hero>.meta{margin:0 0 22px}
.header.has-hero>.hero-line{position:relative;z-index:1;box-sizing:border-box;color:#fff;border-radius:10px;font-size:.85rem;line-height:1.35;box-shadow:0 2px 8px rgba(0,0,0,.35)}
.header.has-hero>.hero-line a{color:#fff;font-weight:700;text-decoration:none}
.header.has-hero>#christmas-banner{position:absolute;top:0;left:0;right:0;margin:0;width:auto;max-width:none;padding:9px 12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;text-align:center;background:#5b2a86;border-radius:0;box-shadow:none}
.header.has-hero>#events-banner{display:block;position:absolute;bottom:0;left:0;right:0;width:auto;margin:0;padding:11px 16px;text-align:center;background:#1a6b6b;border-radius:0;box-shadow:none}
.header.has-hero:has(>#events-banner){padding-bottom:70px}
.header.has-hero .pp-short{display:none}
@media (max-width:700px){
.header.has-hero{padding-top:100px;padding-bottom:14px}
.header.has-hero>#christmas-banner{font-size:.7rem;padding:8px 6px}
.header.has-hero .pp-long{display:none}
.header.has-hero .pp-short{display:inline}
}
</style>"""


def _has_hero(text: str) -> bool:
    return '<header class="header has-hero"' in text


def _add_hero_css(text: str) -> str:
    # Replace an older copy so CSS changes reach pages that already have it.
    text, n = re.subn(r'<style id="pp-hero-lines-css">.*?</style>', lambda m: HERO_LINES_CSS, text, count=1, flags=re.S)
    if n:
        return text
    return text.replace("</head>", HERO_LINES_CSS + "\n</head>", 1)


def _put_in_hero(text: str, block: str, *, top: bool) -> str | None:
    """Place a line inside the hero header: right after the back link (top) or at the end (bottom).
    None when the page has no hero photo."""
    h = text.find('<header class="header has-hero"')
    if h < 0:
        return None
    end = text.find("</header>", h)
    if end < 0:
        return None
    if top:
        m = re.compile(r'<a class="back-link"[^>]*>.*?</a>', re.S).search(text, h, end)
        at = m.end() if m else text.find(">", h) + 1
        text = text[:at] + "\n      " + block + text[at:]
    else:
        text = text[:end].rstrip() + "\n      " + block + "\n    " + text[end:]
    return _add_hero_css(text)


def _add_diocese_banners(site: Path, year: int, dioceses: dict[str, tuple[str, int]], late: dict[str, int] | None = None) -> int:
    """The home page's Christmas line on each diocese page, linking to that diocese's
    Christmas page (Frank, 07/12/2026). Only dioceses with Christmas notices this week."""
    added = 0
    for slug, (name, count) in dioceses.items():
        page = site / "dioceses" / slug / "index.html"
        if not page.exists():
            continue
        text = page.read_text(encoding="utf-8")
        if 'id="christmas-banner"' in text:
            continue
        parishes = "parish" if count == 1 else "parishes"
        link = _banner_links(year, slug, f"Christmas {year} in the diocese: Mass times &amp; events from {count} {parishes} →",
                             f"Christmas {year}: Mass times &amp; events from {count} {parishes} →", (late or {}).get(slug, 0)) + "</div>"
        new = _put_in_hero(text, f'<div id="christmas-banner" data-until="{year + 1}-01-06" class="hero-line">{link}', top=True)
        if new is None:
            new = _insert_below_hero(text, f'<div id="christmas-banner" data-until="{year + 1}-01-06" style="background:#7a1f1f;{_BELOW_HERO_STYLE}">{link}')
        if new != text:
            page.write_text(new, encoding="utf-8")
            added += 1
    return added


# ── What's on: community events (Frank, 07/12/2026) ─────────────────────
# Dioceses (page slugs) that get a /events/<slug>/ page. Turning more on later
# is one edit here.
EVENT_DIOCESES: set[str] | None = None  # None = every diocese with parish text pages; a set limits it (Frank 07/12/2026: all)
EVENT_WINDOW_DAYS = 42
EVENT_MAX_CHARS = 200
EVENTS_BANNER_COLOUR = "#1a6b6b"
REVIEWED_EVENTS_PATH = Path(__file__).resolve().parent.parent / "parishes" / "events_reviewed.json"

_WD = (r"(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday"
       r"|mon|tues?|wed|thu(?:rs?)?|fri|sat|sun)")
_MONTH = (r"(?:january|february|march|april|may|june|july|august|september|october|november|december"
          r"|jan|feb|mar|apr|jun|jul|aug|sept?|oct|nov|dec)")
_ORD = r"(?:st|nd|rd|th)?"
_DATE_DM = re.compile(
    rf"(?<![\w/])(?:(?P<wd>{_WD})\b\.?,?\s+)?(?:the\s+)?(?P<d>\d{{1,2}}){_ORD}"
    rf"(?:\s*(?:,|and|&|-|–|to)\s*(?:{_WD}\.?\s+)?\d{{1,2}}{_ORD})?\s*(?:of\s+)?(?P<m>{_MONTH})\b\.?"
    rf"(?:,?\s*(?P<y>20\d\d)\b)?",
    re.I,
)
_DATE_MD = re.compile(
    rf"(?<![\w/])(?:(?P<wd>{_WD})\b\.?,?\s+)?(?P<m>{_MONTH})\b\.?\s+(?P<d>\d{{1,2}}){_ORD}(?![\d:.]\d)\b"
    rf"(?:,?\s*(?P<y>20\d\d)\b)?",
    re.I,
)
_DATE_NUM = re.compile(
    rf"(?<![\w/€£.])(?:(?P<wd>{_WD})\b\.?,?\s+)?(?P<d>\d{{1,2}})/(?P<m>\d{{1,2}})(?:/(?P<y>\d{{2}}|20\d\d))?(?![\w/])",
    re.I,
)
# "Friday night the 11th", "Sun 20th": no month printed. Needs a weekday or "the" so a bare "5th" never counts.
_DATE_ORD = re.compile(
    rf"(?<![\w/])(?:(?P<wd>{_WD})\b\.?,?\s+(?:(?:night|evening|morning)\s+)?(?:the\s+)?|the\s+(?=\d{{1,2}}(?:st|nd|rd|th)\s*(?:at\b|@|from\b|[,.;:)]|$)))(?P<d>\d{{1,2}})(?:st|nd|rd|th)\b"
    rf"(?!\s*(?:of\s+)?{_MONTH}\b)(?!\s+(?:anniv|birthday|week|sunday|weekend|century))",
    re.I,
)
_MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
_WDS = {w: i for i, w in enumerate(["mon", "tue", "wed", "thu", "fri", "sat", "sun"])}
_WEEKDAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

_EV_BLOOD_DONATION = re.compile(r"\bblood donation (?:sessions?|clinics?)\b", re.I)
_CLINIC_CHANGE = re.compile(
    r"\b(?:postpon\w*|reschedul\w*|cancell?\w*|called off|moved to|defer(?:red|ral))\b|\bnot\s+(?:be\s+)?"
    r"(?:held|holding|taking place|take place|go(?:ing)? ahead|open)\b", re.I,
)
_CLINIC_VENUE = re.compile(r"(?=.{7,120}$)(?=.*\b(?:hall|cent(?:re|er)|clinic|hospital)\b)[\w ,.'’&()-]+", re.I)
_CLINIC_CLOCK = r"(?:1[0-2]|0?[1-9])(?:[.:][0-5]\d)?\s*[ap]\.?m\.?"
_CLINIC_SLOT = re.compile(
    r"(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s+\d{1,2}(?:st|nd|rd|th)?\s+"
    rf"(?:{'|'.join(_MONTHS)})[a-z]*[,]?\s+from\s+{_CLINIC_CLOCK}\s+to\s+{_CLINIC_CLOCK}\s*\.?",
    re.I,
)


def _increasing_clinic_range(slot: str) -> bool:
    def minutes(stamp):
        m = re.fullmatch(r"(\d{1,2})(?:[.:](\d{2}))?\s*([ap])\.?m\.?", stamp, re.I)
        return (int(m[1]) % 12 + 12 * (m[3].lower() == "p")) * 60 + int(m[2] or 0)
    clocks = re.findall(_CLINIC_CLOCK, slot, re.I)
    return len(clocks) == 2 and minutes(clocks[0]) < minutes(clocks[1])


def _bounded_clinics(lines: list[str]) -> set[str]:
    """Accept an exact heading, venue and timed line, never a neighbouring announcement."""
    return {
        " ".join((heading, venue, slot)) for i, (heading, venue, slot) in enumerate(zip(lines, lines[1:], lines[2:]))
        if _EV_BLOOD_DONATION.fullmatch(heading.rstrip(":"))
        and _CLINIC_VENUE.fullmatch(venue) and not _EV_KEEP.search(venue)
        and _CLINIC_SLOT.fullmatch(slot)
        and _increasing_clinic_range(slot)
        and not _CLINIC_CHANGE.search(" ".join(lines[max(0, i-1):i+5]))
    }


_EV_KEEP = re.compile(
    _EV_BLOOD_DONATION.pattern + "|"
    r"\bwill hold their AGM\b|\byoung at heart\b|"
    r"\bbingo\b|\bdances?\b|\bdancing\b|\bc[eé]il[ií]s?\b|\bfairs?\b|\bf[eê]te\b|\bmarkets?\b|\bsanta\b|\bclaus\b"
    r"|\bconcerts?\b|coffee morning|\bquiz\b|(?<!golf )\bcourses?\b|\bclasses\b|\bclass\b|\bclub\b|\bwalk\b"
    r"|fundrais|\braffles?\b|\bdraw\b|\bsocial\b|\bparty\b|\bcarols?\b|sale of work|\bsale\b|\btalk\b"
    r"|\bchristmas (?:lunch|dinner|party|tree|lights|craft|fair|market|concert|event)\b|\bdinner\b|\blunch\b"
    r"|\bbake\b|\bpanto|\bpantomime\b|\bworkshop\b|\bexhibition\b|\bfilm\b|\bcraft\b|\bretreat\b"
    r"|afternoon tea|guest tea|festive tea|tea dance|\bcards? night\b|\bsponsored\b|\bopen day\b|\bremembrance tree"
    r"|\b(?:christmas )?nativity(?: play)?\b|\bflower arranging\b|\bchristmas play\b|\bhooley\b|\bappreciation evening\b|\bevents?\b|\bpop[- ]up\b"
    r"|\bcursillo\b|\bultreya\b|\bstall\b|\bhamper"
    r"|\breflection\b|\b(?:30|thirty)\s*min(?:ute)?s?\s+adoration|time out to pray|prayer time for advent|\bpenitential|reconciliation|\bchristmas tree\b|\btractor run|\bbreakfast\b|\boutings?\b|\bbus trip"
    r"|information evening|support evening|\bbook (?:signing|launch)|service of remembrance|\bhooley|\bclaus\b"
    r"|\bchristmas (?:special|themed)\b|christmas-themed|\bcar ?boot|\bpresentation (?:party|night|evening)|\bevening of\b|\bguest tea\b|\bcake sale\b",
    re.I,
)
# Words too common to name an event on their own when read from a neighbouring sentence.
_EV_WEAK = re.compile(
    r"\bclub\b|\b(?:30|thirty)\s*min(?:ute)?s?\s+adoration|\bclass(?:es)?\b|\bevents?\b|\bwalk\b|\bfilm\b|\bsocial\b|\btalk\b|\bstall\b|\bcraft\b|\bdraw\b"
    r"|\bsale\b|\bhampers?\b|\bcourses?\b|\bworkshop\b|\bsponsored\b|\bdinner\b|\blunch\b|\bmarkets?\b", re.I)
_EV_NEW_HEADING = re.compile(r"[!?)][ ]+((?:[A-ZÀ-Þ]{3,} +){2,}[A-ZÀ-Þ]{3,}[^:;.!?]{0,100})$")
_EV_DANGLING = re.compile(r"\b(?:on|for|at|is|are|will be|takes? place|held|next|from|starts?|begins?|commences?|until)\s*$", re.I)
_EV_STRONG = re.compile(
    r"\bbingo\b|\bdances?\b|\bfairs?\b|\bf[eê]te\b|\bmarkets?\b|\bsanta\b|\bconcerts?\b|coffee morning|\bquiz\b"
    r"|\bparty\b|\bsocial\b|fundrais|sale of work|\bcarol",
    re.I,
)
_EV_MEETING = re.compile(r"\bmeeting\b|\bmeets\b", re.I)
_EV_PUBLIC = re.compile(r"all (?:are )?welcome|everyone|open to|public|new members|fáilte", re.I)
# Never an event: deaths, Mass intentions, devotions, collections / finance, safeguarding, adverts.
# Dotted calendar abbreviations are not sentence boundaries: "Sun 13th Dec.
# 3rd Sun. Advent, Carol Service" is a single dated notice.
_EVENT_SENTENCE_SPLIT = re.compile(
    _SENTENCE_SPLIT.pattern.replace(r"\s+", r"(?<!\b(?i:jan|feb|mar|apr|jun|jul|aug|sep|oct|nov|dec|mon|tue|wed|thu|fri|sat|sun)\.)\s+")
)
_EV_HARD = re.compile(
    r"\bfunerals?\b|\bdied\b|\bdeath|\bdeceased\b|\banniversar|month'?s mind|\bR\.?I\.?P\b"
    r"|\bburial|\bcemetery|\bgrave|\bremembered\b|(?<!retiring )\bcollection|\benvelope|\boffertory|standing order|\bsafeguarding"
    r"|\bconfessions?\b|\badoration\b|\brosary\b|\bnovena\b|\bbaptism|\bfor sale\b|\bto let\b|\bsolicitor"
    r"|\bpilgrimage\b|\bplumb|\belectric|\bgift to god|\boffer(?:ings?|tory)\b|\bpriest'?s intention"
    r"|\bintentions?\b|\bsympathy|\blast week|\bgenerosity\b|\bdonations?\b|\bexposition\b"
    r"|birthday remembrance|faithful departed|\bremembering\b|\bjackpot\b|\brota\b|cleaning team|\bteam [a-d]\b"
    r"|eucharistic ministers?|\breaders?\b|\b\d{1,2}(?:[.:]\d\d)?\s*[ap]m\s+(?:children.s\s+)?mass\b|\bmorning mass\b"
    r"|\b(?:next|weekly|monthly) (?:\w+ )?draw\b|\bdraw for (?:the month|december|january)|\bpromoters?\b|\bparish draw tickets|tickets in before|\bministers? of the (?:eucharist|word)|\brosaries\b|\bno (?:community )?(?:coffee morning|bingo|classes?)\b|\bsuspended\b|\bcancell?ed\b|christmas day(?! (?:dinner|lunch))|closing date|\bchristmas appeal|\bappeal\b|choir practi[cs]es?|first friday calls"
    r"|\bwill visit\b|\bcalls? to the sick|\bcleaning\b|deep clean|\bmasses\b",
    re.I,
)
_EV_MASS = re.compile(r"\bmass(?:es)?\b", re.I)
_EV_MASS_TIMES = re.compile(r"\bmass(?:es)?\s+(?:at|on|is|will|times?|for)\b", re.I)
_EV_PHONE = re.compile(r"(?<![\w€£])\+?\(?\d[\d ()\-./]{6,}\d(?![\w])")
_EV_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", re.I)
_EV_URL = re.compile(r"(?:https?://|www\.)\S+", re.I)
_EV_CONTACT = re.compile(
    r"(?:(?:for (?:more )?(?:info\w*|details|tickets|bookings?|enquiries)[ ,]*)?(?:please )?"
    r"(?:contact|call|ring|phone|text|e-?mail|tel\.?|telephone|enquiries to|bookings? (?:to|with)|tickets? (?:from|available from))"
    r"\b[^.]{0,60}?)$",
    re.I,
)


def _is_phone(m: re.Match) -> bool:
    digits = re.sub(r"\D", "", m.group(0))
    if len(digits) < 7:
        return False
    # dates like 11/12/2026 or times / ranges are not phone numbers
    return not re.fullmatch(r"\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}", m.group(0).strip())


def _strip_contact(text: str) -> str:
    """Remove phone numbers, emails and web addresses, and the 'contact …' words in front of them."""
    text = _EV_EMAIL.sub("\0", text)
    text = _EV_URL.sub("\0", text)
    text = _EV_PHONE.sub(lambda m: "\0" if _is_phone(m) else m.group(0), text)
    # cut "contact Mary on \0" (the lead-in words and the contact itself)
    text = re.sub(
        r"[,;(\- ]*(?:for (?:more )?(?:info\w*|details|tickets|bookings?|enquiries)[ ,]*)?(?:please )?"
        r"(?:contact|call|ring|phone|text|e-?mail|tel\.?|telephone|enquiries to|bookings? (?:to|with)|"
        r"tickets? (?:from|available from)|(?:more )?(?:info\w*|details) (?:from|at|on))\b[^.\0]{0,60}\0[\0 ,/&or and)]*",
        " ", text, flags=re.I)
    text = re.sub(r"[\0 ,/&]*\0[\0 ,/&]*", " ", text)
    text = re.sub(r"\s*\(\s*\)", "", text)
    text = re.sub(r"\s+([,.;:])", r"\1", text)
    text = re.sub(r"\b(?:on|at|to|from|by|or|and|call|tel|ph|phone|text|contact)\s*(?=[.,;:]|$)", "", text.strip(), flags=re.I)
    text = re.sub(r"[,;]?\s*(?:parish )?office$", "", text.strip(), flags=re.I)
    return re.sub(r"\s+", " ", text).strip(" ,;:-–")


def _parse_date(m: re.Match, today: date, base_year: int) -> date | None:
    """A date from a regex match, inside [today, today + window]; None otherwise."""
    g = m.groupdict()
    try:
        day = int(g["d"])
        if g.get("m") is None:  # no month printed: this month or the next one
            wd = _WDS[g["wd"][:3].lower()] if g.get("wd") else None
            for k in range(2):
                mo = (today.month - 1 + k) % 12 + 1
                yr = today.year + (1 if today.month - 1 + k > 11 else 0)
                try:
                    d = date(yr, mo, day)
                except ValueError:
                    continue
                if (wd is None or d.weekday() == wd) and today <= d <= date.fromordinal(today.toordinal() + EVENT_WINDOW_DAYS):
                    return d
            return None
        month = int(g["m"]) if g["m"].isdigit() else _MONTHS[g["m"][:3].lower()]
        if not 1 <= month <= 12 or not 1 <= day <= 31:
            return None
        wd = _WDS[g["wd"][:3].lower()] if g.get("wd") else None
        if g.get("y"):
            y = int(g["y"])
            years = [y + 2000 if y < 100 else y]
        else:
            years = [base_year, base_year + 1]
        for y in years:
            try:
                d = date(y, month, day)
            except ValueError:
                continue
            if wd is not None and d.weekday() != wd:
                continue
            if today <= d <= date.fromordinal(today.toordinal() + EVENT_WINDOW_DAYS):
                return d
    except (KeyError, ValueError):
        return None
    return None


def _event_dates(text: str, today: date, base_year: int) -> list[tuple[date, int, int]]:
    """[(date, start, end)] for every readable, in-window date in ``text``."""
    found = []
    for rx in (_DATE_DM, _DATE_MD, _DATE_NUM, _DATE_ORD):
        for m in rx.finditer(text):
            if rx is _DATE_ORD and any(a <= m.start() < b for _, a, b in found):
                continue  # already read as a full date
            if rx is _DATE_NUM and m.group("d") == "24" and m.group("m") == "7" and not m.group("wd"):
                continue
            d = _parse_date(m, today, base_year)
            if d:
                found.append((d, m.start(), m.end()))
    return sorted(found, key=lambda x: x[1])


def _trim(text: str, start: int, end: int, limit: int = EVENT_MAX_CHARS) -> str:
    if len(text) <= limit:
        return text
    left = max(0, start - 60)
    right = min(len(text), left + limit)
    if right < end + 20:
        right = min(len(text), end + 60)
        left = max(0, right - limit)
    if left > 0:
        sp = text.find(" ", left)
        left = sp + 1 if 0 <= sp < start else left
    if right < len(text):
        sp = text.rfind(" ", max(end, left), right)
        right = sp if sp > max(end, left) else right
    piece = text[left:right].strip(" ,;:-–")
    return ("…" if left > 0 else "") + piece + ("…" if right < len(text) else "")


_EV_RECON = re.compile(
    r"(?:advent\s+)?exposition\s*(?:&|and)\s*reconciliation|(?:advent\s+)?service\s+of\s+reconciliation"
    r"|penitential\s+services?|advent\s+reflection|\b(?:half\s+an\s+hour|an\s+hour|(?:30|thirty)\s*min(?:ute)?s?)\s+(?:of\s+)?adoration", re.I)


def _event_ok(text: str) -> bool:
    """True when ``text`` reads as a community event (not Mass times, deaths, money, adverts)."""
    # "Advent Exposition & Reconciliation" / "Penitential Service": a service people attend, not a devotion notice
    check = _EV_BLOOD_DONATION.sub(" ", _EV_RECON.sub(" ", text))
    if not _EV_KEEP.search(text) or _EV_HARD.search(check):
        return False
    if _EV_MASS.search(text) and (not _EV_STRONG.search(text) or _EV_MASS_TIMES.search(text)):
        return False
    if _EV_MEETING.search(text) and not _EV_KEEP.search(_EV_MEETING.sub("", text)) and not _EV_PUBLIC.search(text):
        return False
    return True


def _event_start_venue_continuation(previous: str, following: str) -> bool:
    """Recover a wrapped start only from a dated notice and a named venue."""
    tail = previous.rstrip(" ,@")
    if not (_event_ok(previous) and not _CLOCK.search(previous)
            and re.search(r"\b(?:takes? place|will (?:take place|be held)|to be held)\s+on\s+", previous, re.I)
            and any(m.end() == len(tail) for rx in (_DATE_DM, _DATE_MD) for m in rx.finditer(tail))):
        return False
    clock = _CLOCK.match(following)
    if not clock:
        return False
    venue = re.match(
        r",\s+((?:[A-Z][\wÀ-ÿ.’'’-]*\s+){1,6}(?:Cathedral|Church|Hall|Centre|Theatre|Library))"
        r"(?=\s*(?:$|[,.]|[-–—]\s))", following[clock.end():],
    )
    return bool(venue and not _CLOCK.search(venue[1]))


def _event_lines(lines: list[str]) -> list[str]:
    """Rejoin split words, dates and explicit continuations within a notice."""
    result = []
    for line in lines:
        if result:
            prev = result[-1]
            if _event_start_venue_continuation(prev, line):
                result[-1] += " " + line
                continue
            if re.search(r"[a-z]-$", prev) and line[0].islower():
                result[-1] = prev[:-1] + line
                continue
            if ((re.search(r"\b\d{1,2}(?:st|nd|rd|th)(?: of)?$", prev, re.I)
                    and re.match(rf"(?:{_MONTH})\b", line, re.I)
                    and not _DATE_MD.search(prev))
                    or (re.search(r"\bwill take place in$", prev, re.I) and line.endswith(","))
                    or (prev.endswith(",") and re.match(r"on (?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)", line)
                        and _EV_KEEP.search(prev))
                    or (re.search(r"\bcourse$", prev, re.I) and line.startswith("starts "))
                    or (re.search(r"\bgoing to$", prev) and re.search(r"\bon \w+day \d", line))
                    or (re.search(r"\b\w+day \d{1,2}(?:st|nd|rd|th)$", prev) and line.startswith("for lunch"))
                    or (re.search(r"\bAGM\b", prev) and line.startswith("Centre on "))
                    or (_EV_KEEP.search(prev) and _CLOCK.search(prev)
                        and re.search(rf"\b(?:next|this) (?:{_WD})$", prev, re.I)
                        and re.match(rf"(?:Evening|Morning|Afternoon),? +\d{{1,2}}{_ORD} +(?:{_MONTH})\b", line, re.I))):
                result[-1] += " " + line
                continue
        result.append(line)
    return result


def event_items(page_html: str, today: date, base_year: int | None = None) -> list[tuple[date, str]]:
    """[(date, short text)] community events with a readable in-window date, from OCR page HTML.

    The date sentence is the anchor. When it is only a date line ("Sat 12th Dec, 12 - 5pm."),
    the sentences before it supply the event name, even across an OCR paragraph break
    ("...Poultry and Carboot sale will be held in The Railway Inn carpark" / "Sunday 13th December 11am-2pm.").
    """
    base_year = base_year or today.year
    out: list[tuple[date, str]] = []
    seen: set[tuple[date, str]] = set()
    units: list[str] = []
    para_of: list[int] = []
    for pi, para in enumerate(_event_lines(_paragraphs(page_html))):
        for sent in _EVENT_SENTENCE_SPLIT.split(para):
            units.append(sent)
            para_of.append(pi)
    for i, sentence in enumerate(units):
        dates = _event_dates(sentence, today, base_year)
        if not dates:
            continue
        if _EV_MEETING.search(sentence) and not _EV_KEEP.search(_EV_MEETING.sub("", sentence)):
            continue
        # A bare date followed by a Mass rota can belong to the next row.
        if (dates[0][1] == 0 and not sentence[dates[0][2]:].strip(" .")
                and any(re.match(r"^(?:vigil mass|mass\b|\d{1,2}[:.]\d\d\s*[ap]m$)", u, re.I)
                        for u in units[i+1:i+3])):
            continue
        text = sentence
        starts_with_date = dates[0][1] <= 3
        if not _EV_KEEP.search(_EV_WEAK.sub(" ", text) if starts_with_date else text):
            for back in (1, 2, 3):
                if i - back < 0:
                    break
                prev = units[i - back]
                if re.match(r"^(?:Immaculate Conception|Solemnity of|Feast of)\b", sentence, re.I):
                    break
                if len(prev) > 400:
                    break
                dangling = bool(_EV_DANGLING.search(prev))
                if (any(rx.search(prev) for rx in (_DATE_DM, _DATE_MD, _DATE_NUM)) and not dangling
                        and not _event_dates(prev, today, base_year)):
                    break  # a past (or far-off) date line, such as a Mass timetable row
                prev_dates = _event_dates(prev, today, base_year)
                if prev_dates:
                    # An explicit list continuation can share the same heading:
                    # "Services ... on" / "Friday 11th December &" / "Friday 18th December".
                    if (back == 1 and i >= 2
                            and re.fullmatch(r"\s*(?:&|and)\s*", prev[prev_dates[-1][2]:], re.I)
                            and not prev[:prev_dates[0][1]].strip()
                            and not _event_dates(units[i - 2], today, base_year)
                            and _EV_DANGLING.search(units[i - 2])
                            and _EV_KEEP.search(units[i - 2])):
                        text = " ".join(units[i - 2:i + 1])
                    # Otherwise this is a dated notice, not a heading.
                    break
                if heading := _EV_NEW_HEADING.search(prev):
                    title = heading[1]
                    if _EV_KEEP.search(title) and not _CLOCK.search(title):
                        text = title + " " + sentence
                    break
                if _CLOCK.search(prev) and not dangling:
                    break
                if _EV_KEEP.search(prev if dangling else _EV_WEAK.sub(" ", prev)):
                    text = " ".join(units[i - back:i + 1])
                    break
            else:
                pass
            if text == sentence and not _EV_KEEP.search(text) and i + 1 < len(units) and para_of[i + 1] == para_of[i]:
                nxt = units[i + 1]  # "Sat 12th 7.30pm. Carol Service" : the name follows the date
                if len(nxt) < 60 and _EV_KEEP.search(nxt) and not _event_dates(nxt, today, base_year):
                    text = sentence + " " + nxt
        if not _EV_KEEP.search(text):
            continue
        all_dates = _event_dates(text, today, base_year)
        own = {d for d, _, _ in dates}
        picked: list[tuple[date, int, int]] = []
        for x in all_dates:
            if (text == sentence or x[0] in own) and x[0] not in [p[0] for p in picked]:
                picked.append(x)
        for d, s_, e_ in picked[:3]:
            kw = _EV_KEEP.search(text)
            anchor = min(s_, kw.start()) if kw and text != sentence and s_ - kw.start() < 200 else s_
            t = _trim(text, anchor, e_, EVENT_MAX_CHARS + (60 if anchor < s_ else 0))
            if (not any(rx.search(text[s_:e_]) for rx in (_DATE_DM, _DATE_MD, _DATE_NUM))
                    and not _EV_KEEP.search(_EV_WEAK.sub(" ", t))):
                continue  # "Monday 7th: Gardening Club": a weekly timetable line, not an event
            if not _event_ok(t) and (_EV_KEEP.search(t) or not _event_ok(text)):
                continue
            t = _strip_contact(t)
            t = re.sub(r"(?<=[a-z])- (?=[a-z])", "", t)
            t = re.sub(r"^(?:[\W_]+|(?:and|also|then|or|&)\s+)+", "", t)
            if len(t) < 15:
                continue
            key = (d, re.sub(r"\W+", " ", t.lower()).strip())
            if any(key[0] == old[0] and (key[1] in old[1] or old[1] in key[1]) for old in seen):
                continue
            seen.add(key)
            out.append((d, t))
    return out


# ── What's on: whole sentences only (Frank 12/12/2026) ───────────────────
EVENT_FULL_MAX_CHARS = 300
# A line ending in one of these is not the end of a sentence; the next line carries on.
_EV_JOINERS = frozenset(
    "to the for our and of with by in at on from more details will be is are a an that which who as their its "
    "his her has have was were or but this we you your hold held take takes place starts begins commences "
    "after before until between near next also not can may all any each st dr fr mr mrs please".split())
# A line break is a sentence break only when the sentence really ended; otherwise rejoin the lines.
_EV_ABBREV_END = re.compile(r"\b(?:St|Dr|Fr|Mr|Mrs|Ms|Rev|Sr|Br)\.$")
_EV_DROP = re.compile(
    r"\b(?:cancell?ed|cancellation|postpon\w*|called off|fully[- ]booked|sold[- ]out|no longer)\b", re.I)
_EV_DROP_NEXT = re.compile(r"^(?:This|It|The|Unfortunately|Sorry)\b", re.I)


_EV_ROW_START = re.compile(
    rf"(?:{_WD}|{_MONTH})\b|\d|[-–•*]|(?:the\s+)?\d{{1,2}}(?:st|nd|rd|th)\b", re.I)


# leftovers of tidied contact details, or an ALL-CAPS heading of the next notice stuck on the end
_EV_JUNK = re.compile(r"[-–—:]\s*\.|\.\s*:|[a-z]{2,}\s+(?:[A-Z]{3,}\s+){2,}[A-Z]{3,}\W*$")


def _line_continues(prev: str, nxt: str, wrap: int = 0) -> bool:
    """True when ``nxt`` carries on the sentence that ``prev`` started (``wrap``: the page's usual line width)."""
    prev, nxt = prev.rstrip(), nxt.lstrip()
    if not prev or not nxt:
        return False
    if (re.match(r"^(?:[A-ZÀ-Þ]{2,}[’'-]? +){2,}[A-ZÀ-Þ]{2,} *:", nxt)
            or re.fullmatch(r"(?:Church|Offertory|Parish) Envelopes(?: 20[0-9]{2})?[.:]?", nxt, re.I)):
        return False  # a separately labelled notice cannot extend the prior one
    if (_EV_KEEP.search(prev) and _CLOCK.search(prev)
            and re.search(rf"\b(?:next|this) (?:{_WD})$", prev, re.I)
            and re.match(rf"(?:Evening|Morning|Afternoon),? +\d{{1,2}}{_ORD} +(?:{_MONTH})\b", nxt, re.I)):
        return True
    if (re.search(rf"\b\d{{1,2}}{_ORD} +(?:Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)\.$", prev, re.I)
            and re.match(r"^at\s+", nxt, re.I)
            and (clock := _CLOCK.match(nxt[3:])) and _printed_clock_is_clear(clock)):
        return True
    if prev[-1] in ".!?":
        return bool(_EV_ABBREV_END.search(prev))
    if prev[-1] == ":":
        return False
    if nxt[0].islower() or prev[-1] in ",;-–—(":
        return True
    last = re.findall(r"[A-Za-zÀ-ɏ']+", prev)
    if last and last[-1].lower() in _EV_JOINERS:
        return True
    if re.match(r"(?:Hall|Centre|Center|Church|Chapel|Hotel|School|Club|Rooms?|Library|Theatre|House|Grounds"
                r"|Pavilion|Cathedral|Abbey|Community|Parish|Pastoral|Park|Bar|Inn|Arms|Lodge|Complex)\b", nxt):
        return True  # a venue name carried onto the next line
    # A full-width line with no full stop, followed by a capitalised word that is not a new
    # timetable row or heading, is a wrapped line of the same sentence.
    return bool(wrap and len(prev) >= 0.8 * wrap and nxt[0].isupper() and not prev.isupper()
                and not nxt.isupper() and not _EV_ROW_START.match(nxt) and not _CLOCK.search(prev[-12:])
                and not re.search(r"(?:/|\.(?:com|ie|org|tv|net|uk|live))\S*$", prev))


def _event_sentence_map(lines: list[str]) -> tuple[str, list[int]]:
    """(newsletter text, offsets where a sentence starts). Lines that carry on a sentence are joined."""
    plain = " ".join(lines)
    sizes = sorted(len(x) for x in lines if len(x) >= 20)
    wrap = sizes[int(len(sizes) * 0.9)] if len(sizes) >= 10 else 0
    pos = 0
    block_starts = [0]
    for i, line in enumerate(lines):
        if i:
            pos += 1  # the joining space
            if not _line_continues(lines[i - 1], line, wrap):
                block_starts.append(pos)
        pos += len(line)
    starts = set(block_starts)
    for a, b in zip(block_starts, block_starts[1:] + [len(plain)]):
        for m in _EVENT_SENTENCE_SPLIT.finditer(plain[a:b]):
            starts.add(a + m.end())
    return plain, sorted(starts)


def _event_complete(text: str) -> bool:
    """A whole notice: starts like a sentence and does not stop on a joining word or comma."""
    t = text.strip()
    if len(t) < 15 or not t[0].isupper() and not t[0].isdigit() and t[0] not in "\"'“‘(€£":
        return False
    if t[-1] in ".!?)\"'”’":
        return True
    if t[-1] in ",;:-–—…&":
        return False
    last = re.findall(r"[A-Za-zÀ-ɏ']+", t)
    return not last or last[-1].lower() not in _EV_JOINERS


def complete_event_items(items: list[tuple[date, str]], page_html: str,
                         dropped: list | None = None) -> list[tuple[date, str, str]]:
    """[(date, whole-sentence text, link text)]: each event widened to the full sentence(s) printed in
    the newsletter (back to the sentence start, forward to its end, OCR line breaks joined, at most
    ~300 characters). Anything that cannot be given as a complete sentence, and cancelled / postponed /
    fully-booked / sold-out notices, are left out. ``link text`` is the part on the sentence's first
    printed line, so the "Source text" link highlights where the notice starts. Left-out notices are
    appended to ``dropped`` as (date, text, reason) when given."""
    def drop(d, text, why):
        if dropped is not None:
            dropped.append((d, text, why))

    lines = _paragraphs(page_html, fix=False)
    plain, starts = _event_sentence_map(lines)
    toks = [(m.group().lower(), m.start(), m.end()) for m in _WORD.finditer(plain)]
    words = [t[0] for t in toks]
    line_ends, pos = [], 0
    for line in lines:
        pos += len(line)
        line_ends.append(pos)
        pos += 1
    out: list[tuple[date, str, str]] = []
    seen: set[tuple[date, str]] = set()
    clinics = (_bounded_clinics(_paragraphs(page_html, fix=False, keep_page_markers=True))
               if _EV_BLOOD_DONATION.search(plain) else set())
    for d, text in items:
        want = [m.group().lower() for m in _WORD.finditer(text.strip("…"))]
        span = None
        n = len(want)
        if n:
            hits = [i for i in range(len(words) - n + 1) if words[i:i + n] == want]
            if hits:
                span = (hits[0], hits[0] + n - 1)
            elif n >= 4:  # contact details or a hyphen join were tidied away: match both ends instead
                k = min(6, n)
                for i in (i for i in range(len(words) - k + 1) if words[i:i + k] == want[:k]):
                    tail = want[-k:]
                    j = next((j for j in range(i + n // 2, min(len(words) - k, i + n * 2 + 40) + 1)
                              if words[j:j + k] == tail), None)
                    if j is not None:
                        span = (i, j + k - 1)
                        break
        if span:
            a, b = toks[span[0]][1], toks[span[1]][2]
            first = max(x for x in starts if x <= a)
            after = [x for x in starts if x > b]
            last = after[0] if after else len(plain)
            full = plain[first:last].strip()
            nxt = plain[last:after[1] if len(after) > 1 else len(plain)].strip() if after else ""
            link = plain[first:min(last, next((e for e in line_ends if e > first), last))].strip()
        else:
            full, nxt, link = text, "", text
        if full.endswith("…") or full.startswith("…"):
            drop(d, text, "no complete sentence in the newsletter text")
            continue
        full = _strip_contact(full)
        full = re.sub(r"(?<=[a-z])- (?=[a-z])", "", full)
        full = re.sub(r"^(?:[\W_]+|(?:and|also|then|or|&)\s+)+", "", full).strip()
        if _EV_DROP.search(full) or (nxt and _EV_DROP_NEXT.match(nxt) and _EV_DROP.search(nxt) and len(nxt) < 160):
            drop(d, full, "cancelled, postponed, fully booked, sold out or no longer on")
            continue
        if len(full) > EVENT_FULL_MAX_CHARS:
            # Keep the whole dated event clause before a long performers list.
            # Do not shorten other notices or use this to bypass cancellation checks.
            parts = re.split(
                r"\s+[-–—]\s+(?:guest soloists|featuring|with performances by)\b",
                full, maxsplit=1, flags=re.I,
            )
            core = parts[0]
            date_ends = {m.end() for rx in (_DATE_DM, _DATE_MD) for m in rx.finditer(core)}
            proved = len(parts) == 2 and len(core) + 1 <= EVENT_FULL_MAX_CHARS and any(
                _event_start_venue_continuation(core[:end], core[end:].strip())
                for end in date_ends
            )
            if not proved:
                drop(d, full[:EVENT_FULL_MAX_CHARS] + "…", "whole sentence is longer than 300 characters")
                continue
            full = core.rstrip() + "."
        if not _event_complete(full) or _EV_JUNK.search(full):
            # contact details cut from a last sentence can leave it unfinished: keep the sentences before it
            parts = _EVENT_SENTENCE_SPLIT.split(full)
            full = next((c for k in range(len(parts) - 1, 0, -1)
                         if _event_complete(c := " ".join(parts[:k])) and not _EV_JUNK.search(c)
                         and any(rx.search(c) for rx in (_DATE_DM, _DATE_MD, _DATE_NUM, _DATE_ORD))), "")
            if not full:
                drop(d, text, "no complete sentence found (starts or stops mid-sentence)")
                continue
        if _EV_BLOOD_DONATION.search(full) and full not in clinics:
            drop(d, text, "blood donation time and venue are not one bounded printed notice")
            continue
        key = (d, re.sub(r"\W+", " ", full.lower()).strip())
        if key in seen:
            continue
        seen.add(key)
        out.append((d, full, link if link and link in plain else full))
    return out


def _tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]{3,}", text.lower()) if w not in {"the", "and", "will", "for", "this", "that", "with", "from", "all", "are"}}


def _same_event(a: str, b: str) -> bool:
    # This also suppresses redundant raw rows next to reviewed entries.
    # Similar titles alone must not hide a separate performance.
    ac, bc = _duplicate_event_clocks(a), _duplicate_event_clocks(b)
    if ac and bc and set(ac) != set(bc):
        return False
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return False
    inter = len(ta & tb)
    return inter / len(ta | tb) >= 0.5 or inter / min(len(ta), len(tb)) >= 0.75


_EVENT_COMMON_WORDS = frozenset("""
a an all also and are at be by everyone for from in is it join on of our
please take takes place taking the their there this to us welcome will with
would you your can had held come along some each more til until
advent annual charity christian christmas church chapel community concert
carol carols craft day evening event fair festive free hall local mass
morning music parish party service special st sunday talk
""".split())


def _duplicate_event_clocks(text: str) -> tuple[str, ...]:
    clocks = []
    for m in _CLOCK.finditer(text):
        clock = _clock_key(m.group())
        if clock.endswith("noon"):
            clock = "1200pm"
        elif clock.endswith("midnight"):
            clock = "1200am"
        else:
            parts = re.fullmatch(r"(\d{1,2})(\d{2})?([ap]m)", clock)
            if parts:
                clock = f"{int(parts[1]):02d}{parts[2] or '00'}{parts[3]}"
        clocks.append(clock)
    return tuple(dict.fromkeys(clocks))


def _duplicate_event_words(text: str) -> tuple[str, ...]:
    text = _CLOCK.sub(" ", text)
    # Optional directions and an audience call-out may be present only in
    # the longer copy. Keep the actual venue/title text for matching.
    text = re.sub(r"\((?:opposite|beside|near|across from)\s+[^()]+\)", " ", text, flags=re.I)
    text = re.split(r"\bcalling all\b", text, maxsplit=1, flags=re.I)[0]
    for rx in (_DATE_DM, _DATE_MD, _DATE_NUM, _DATE_ORD):
        text = rx.sub(" ", text)
    return tuple(w for w in _words(text).split()
                 if w not in _EVENT_COMMON_WORDS and (len(w) >= 3 or w.isalpha()))


def _event_has_reviewed_context(url: str) -> bool:
    return "pdf_context" in parse_qs(urlsplit(url).query)


def _cathedral_carol_venue(event: dict) -> str:
    """An explicit cathedral venue, not a performing choir or parish mention."""
    text = event["text"]
    if (not re.search(r"\bcarol service\b", text, re.I)
            or re.search(r"\b(?:normally|instead|rather than|moved|relocat\w*|not at|not in)\b", text, re.I)):
        return ""
    named = re.search(
        r"\bcarol service\s*:\s*(St\.?\s+[\w’' -]{2,45} Cathedral)\b"
        r"(?!\s+(?:Choir|Parish|Singers))", text, re.I)
    if named:
        return _words(named[1])
    if not re.search(r"\b(?:here in|here at) the Cathedral\b", text, re.I):
        return ""
    venues = {_words(p["name"]) for p in event.get("parishes", [])
               if re.fullmatch(r"St\.?\s+[\w’' -]{2,45} Cathedral", p.get("name", ""), re.I)}
    return next(iter(venues)) if len(venues) == 1 else ""


def _is_westport_concert(text: str) -> bool:
    return bool(
        re.search(r"\bthe Aughaval Union of Parishes\s+(?:warmly\s+)?invites\b", text, re.I)
        and re.search(r"\bChristmas concert\s+at Holy Trinity Church,\s*Westport\b", text, re.I)
        and not re.search(r"\b(?:normally|instead|rather than|moved|relocat\w*|not at|not in)\b", text, re.I)
    )


def _westport_concert_start(text: str) -> tuple[str, ...]:
    """Distinguish a printed start time from an explicit doors-only clock."""
    text = re.sub(r"\(doors open at\s+\d{1,2}(?:[:.]\d{2})?\s*[ap]\.?m\.?\)", "", text, flags=re.I)
    start = re.search(r"\bon\s+fri(?:day)?[,]?\s+\d{1,2}(?:st|nd|rd|th)?\s+dec(?:ember)?\s+at\s+", text, re.I)
    if not start or not _CLOCK.match(text, start.end()):
        return ()
    clocks = _duplicate_event_clocks(text)
    return clocks if len(clocks) == 1 else ()


def _same_published_notice(a: dict, b: dict) -> bool:
    if a["date"] != b["date"]:
        return False
    ta, tb = (x["text"] for x in (a, b))
    range_re = rf"\b(\d{{1,2}}){_ORD}\s*[-–—]\s*(\d{{1,2}}){_ORD}\s+{_MONTH}\b"
    days_a, days_b = (re.findall(range_re, text, flags=re.I) for text in (ta, tb))
    if days_a and days_b and days_a != days_b:
        return False
    if _is_westport_concert(ta) and _is_westport_concert(tb):
        wa, wb = (_westport_concert_start(t) for t in (ta, tb))
        return bool(wa and wa == wb)
    ca, cb = (_duplicate_event_clocks(t) for t in (ta, tb))
    if ca and cb and ca != cb:
        return False  # never merge sessions with different explicit times
    if _words(ta) == _words(tb):
        return True   # an identical notice may be syndicated unchanged
    if len(ca) == 1 and ca == cb:
        va, vb = _cathedral_carol_venue(a), _cathedral_carol_venue(b)
        if va and va == vb:
            return True  # same day, clock, service type and explicit venue
    # Admission wording can vary. Preserve event type, venue, audience
    # and prices. The general similarity check discounts words like
    # "party" and "concert", so do not fall through on conflicting titles.
    if ca and ca == cb and any(re.match(r"^tickets still available for\s+", t, re.I) for t in (ta, tb)):
        def ticket_words(text):
            text = re.sub(r"^tickets still available for\s+", "", text, flags=re.I)
            text = _CLOCK.sub(" ", text)
            for rx in (_DATE_DM, _DATE_MD, _DATE_NUM, _DATE_ORD):
                text = rx.sub(" ", text)
            text = re.sub(r"\bat the\b", " ", text, flags=re.I)
            omit = {"on", "from", _WEEKDAY_NAMES[a["date"].weekday()].lower()}
            words = tuple(w for w in _words(text).split() if w not in omit)
            return words[:-1] if words[-1:] == ("hotel",) else words

        words = ticket_words(ta)
        return len(set(words)) >= 5 and words == ticket_words(tb)
    if any(p.get("reviewed") and _event_has_reviewed_context(p.get("url", ""))
           for ev in (a, b) for p in ev.get("parishes", ())):
        # The review gives a known event identity, not permission to merge
        # a merely similar second venue or session with that identity.
        return False
    aw, bw = (_duplicate_event_words(t) for t in (ta, tb))
    ax, bx = set(aw), set(bw)
    common = ax & bx
    if len(common) < 2:
        return False  # generic titles such as "Christmas Carol Service" don't identify the event
    if not set(zip(aw, aw[1:])) & set(zip(bw, bw[1:])):
        return False
    if ax <= bx or bx <= ax:
        return (len(common) >= 3 or ca == cb) and len(common) / max(len(ax), len(bx)) >= 0.45
    return len(common) >= 3 and len(common) / len(ax | bx) >= 0.72


def _merge_published_notices(events: list[dict]) -> list[dict]:
    """Group independently sourced, same-session copies and retain each citation."""
    def preference(ev):
        p = ev["parishes"][0]
        venue = _cathedral_carol_venue(ev)
        named_venue = bool(venue and re.search(r"\bcarol service\s*:", ev["text"], re.I))
        return (-bool(p.get("reviewed")), -bool(urlsplit(p.get("url", "")).fragment),
                -bool(_duplicate_event_clocks(ev["text"])), -named_venue, -len(_duplicate_event_words(ev["text"])),
                p["key"], ev["text"].casefold())

    per_day = {}
    for ev in sorted(events, key=preference):
        groups = per_day.setdefault(ev["date"], [])
        groups_that_match = [g for g in groups if all(_same_published_notice(ev, copy) for copy in g)]
        if len(groups_that_match) == 1:
            groups_that_match[0].append(ev)
        else:
            groups.append([ev])  # not enough evidence to pick among conflicting sessions
    merged = []
    for groups in per_day.values():
        for copies in groups:
            sources = {}
            for copy in copies:
                for parish in copy["parishes"]:
                    sources.setdefault(parish["href"], dict(parish, notice=copy["text"]))
            merged.append(dict(copies[0], parishes=list(sources.values())))
    return merged


def _date_heading(d: date) -> str:
    return f"{_WEEKDAY_NAMES[d.weekday()]} {d.day:02d}/{d.month:02d}/{d.year}"


def _words(text: str) -> str:
    return " ".join(x.group().lower() for x in _WORD.finditer(text))


def _event_problem(text: str, plain: str, today: date | None = None) -> str:
    """'' when the event text is one contiguous quote of the newsletter, with its dates and times exactly as printed."""
    if re.search(r"\b(?:postpon(?:e|ed|ement|ing)|cancelled|cancellation|called off)\b", text, re.I):
        return "postponement or cancellation needs review"
    bare = text.strip("…").strip()
    if re.search(r"\b(?:after|before|followed by)\s*$", bare, re.I):
        return "incomplete event ending"
    if f" {_words(bare)} " not in f" {_words(plain)} ":
        return "text is not one exact quote of the newsletter (contact details cut, OCR spacing repaired or two notices joined)"
    if re.match(r"(?:in|at|followed|with|and|to|for|from|by|of|afterward|then)\b", bare, re.I):
        return "text starts mid-sentence (the start of the notice is missing)"
    for rx in (_DATE_DM, _DATE_MD, _DATE_NUM, _DATE_ORD):
        for m in rx.finditer(text):
            if m.group(0) not in plain:
                return f"date '{m.group(0)}' not found exactly as printed in the newsletter"
    for m in _CLOCK.finditer(text):
        if m.group(0) not in plain:
            return f"time '{m.group(0)}' not found exactly as printed in the newsletter"
    if today:
        candidates = _event_dates(bare, today, today.year)
        if len({day for day, _, _ in candidates}) > 1:
            return "text names more than one upcoming date: verify each notice separately"
        title = _EV_KEEP.search(bare)
        if title and candidates:
            before_title = {_clock_key(m.group()) for m in _CLOCK.finditer(bare[:title.start()])}
            after_date = {_clock_key(m.group()) for m in _CLOCK.finditer(bare[candidates[0][2]:])}
            if before_title and after_date and before_title.isdisjoint(after_date):
                return "different clocks before the event title and after its date: check neighbouring notices"
        for rx in (_DATE_DM, _DATE_MD):
            for m in rx.finditer(text):
                g = m.groupdict()
                try:
                    mo = _MONTHS[g["m"][:3].lower()]
                    d = date(int(g["y"]) if g.get("y") else today.year, mo, int(g["d"]))
                except (KeyError, ValueError, TypeError):
                    continue
                if d < today and mo >= 11 or (d < today and g.get("y")):
                    return f"text also names a past date ({m.group(0)}): probably a heading or an earlier notice"
    return ""


def event_source(plain: str, text: str) -> str:
    """The newsletter words around the event text, for the audit (side by side with what is shown)."""
    bare = text.strip("…")
    pos = plain.find(bare)
    if pos >= 0:
        return plain[max(0, pos - 60): pos + len(bare) + 60]
    # contact details were removed or a hyphen joined: show a wide window from the first words
    snippet = find_snippet(plain, text)
    pos = plain.lower().find(snippet.lower()) if snippet else -1
    return plain[max(0, pos - 100): pos + len(text) + 320] if pos >= 0 else ""


def _load_reviewed_events(path: Path) -> dict:
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or not isinstance(data.get("parishes"), dict):
        raise ValueError(f"Invalid reviewed event data: {path}")
    return data["parishes"]


def _reviewed_event_rows(record: dict, today: date, cite, plain: str) -> tuple[list, list]:
    """Use an exact OCR excerpt where possible, else the explicitly reviewed PDF page."""
    rows, held = [], []
    for event in record.get("events", []):
        day = date.fromisoformat(event["day"])
        if "until" in event:
            # An explicitly ongoing, reviewed event is grouped under the
            # first day still visible in the listing, not its closing date.
            # Do not infer inclusivity or generate daily duplicate entries.
            try:
                end = date.fromisoformat(event["until"])
            except (TypeError, ValueError):
                end = None
            if end is None or end <= day or not re.search(r"\bdaily\b", event["text"], re.I):
                held.append({"date": day, "text": event["text"],
                             "reason": "ongoing notice needs a later end date and explicit daily wording"})
                continue
            if today >= end:
                continue
            day = max(day, today)
        if not today <= day <= today + timedelta(days=EVENT_WINDOW_DAYS):
            continue
        excerpt = event.get("ocr_excerpt", "")
        focus = event.get("source_focus")
        url = ""
        if cite and excerpt and f" {_words(excerpt)} " in f" {_words(plain)} ":
            # A reviewed notice may span OCR lines after a rebuild. Match the
            # whole exact context, but highlight only one specific excerpt.
            url = (cite(excerpt, focus=focus) if focus else cite(excerpt))
        if re.fullmatch(r"pp-source-\d+", urlsplit(url).fragment):
            source_label = "Source text"
        else:
            url = event.get("pdf", "")
            if not url:  # the OCR no longer matches; don't guess a citation
                held.append({"date": day, "text": event["text"], "reason": "reviewed OCR citation not found"})
                continue
            parsed = urlsplit(url)
            if parsed.scheme != "https" or not parsed.netloc or not re.fullmatch(r"page=[1-9]\d*", parsed.fragment):
                raise ValueError(f"Reviewed event needs a page-specific original PDF: {event['text']}")
            source_label = "Original bulletin PDF"
        rows.append((day, event["text"], url, source_label, excerpt))
    return rows, held


def _reviewed_event_duplicate(day: date, text: str, reviewed_row: tuple) -> bool:
    reviewed_day, reviewed_text, url, _, excerpt = reviewed_row
    if day != reviewed_day:
        return False
    if not _event_has_reviewed_context(url):
        return _same_event(text, reviewed_text)
    # For a reviewed, context-linked notice only suppress an exact slice of
    # that notice. A similar title at a different venue or explicit time
    # must survive, even if the earlier fuzzy threshold would match it.
    normalized = _words(text)
    if not normalized or f" {normalized} " not in f" {_words(excerpt)} ":
        return False
    shown = set(_duplicate_event_clocks(text))
    reviewed = set(_duplicate_event_clocks(reviewed_text))
    return not shown or (bool(reviewed) and shown <= reviewed)


REVIEWED_WEB_EVENTS_PATH = REVIEWED_EVENTS_PATH.with_name("events_reviewed_web.json")
# An explicit publisher map, not an arbitrary URL or an extension of the OCR pipeline.
_WEB_EVENT_PUBLISHERS = {"stamullen": ("meath", "Meath", "sjparish.ie", "/newsletter/")}


_YOUGHAL_CAROL_NOTICE = "https://www.youghalcatholicparish.com/event-details/parish-church-choir-carol-service"


def _add_youghal_event(site: Path, parishes: dict, by_slug: dict, today: date, record: dict) -> None:
    # A standalone card supplies an occurrence date, not a newsletter date.
    if record != {
        "card": _YOUGHAL_CAROL_NOTICE,
        "title": "Parish Church Choir Carol Service",
        "printed_time_location": "20 Dec 2026, 16:00 – 17:00\nSt Marys Parish Church",
    }:
        raise ValueError("Youghal reviewed event no longer matches the original parish card")
    if _status_diocese_folder(parishes.get("youghal") or {}) != "cloyne":
        return
    if EVENT_DIOCESES is not None and "cloyne" not in EVENT_DIOCESES:
        return
    day = date(2026, 12, 20)
    if not today <= day <= today + timedelta(days=EVENT_WINDOW_DAYS):
        return
    link = "/parishes/cloyne/youghal.html"
    entry = by_slug.setdefault("cloyne", {"name": "Cloyne", "events": []})
    entry["events"].append({
        "date": day, "text": "Parish Church Choir Carol Service, 4pm–5pm at St Mary’s Parish Church.",
        "parishes": [{
            "name": "Youghal", "key": "youghal",
            "href": link if (site / link.lstrip("/")).is_file() else _YOUGHAL_CAROL_NOTICE,
            "url": _YOUGHAL_CAROL_NOTICE, "citation_label": "Original parish event notice",
            "official_event": True, "source": record["printed_time_location"], "reviewed": True, "date_uk": "",
        }],
    })


def _add_reviewed_web_events(site: Path, parishes: dict, by_slug: dict, today: date) -> None:
    for key, record in _load_reviewed_events(REVIEWED_WEB_EVENTS_PATH).items():
        if key == "youghal":
            _add_youghal_event(site, parishes, by_slug, today, record)
            continue
        if key not in _WEB_EVENT_PUBLISHERS:
            raise ValueError(f"Unverified reviewed event publisher: {key}")
        folder, diocese_name, hostname, prefix = _WEB_EVENT_PUBLISHERS[key]
        if _status_diocese_folder(parishes.get(key) or {}) != folder:
            continue
        publisher = record["article"]
        parsed = urlsplit(publisher)
        if (parsed.scheme != "https" or parsed.netloc != hostname or parsed.query or parsed.fragment
                or not re.fullmatch(re.escape(prefix) + r"[a-z0-9-]+/", parsed.path)):
            raise ValueError(f"Reviewed event needs a dated original parish article: {key}")
        issue = date.fromisoformat(record["issue"])
        slug = FOLDER_TO_DIOCESE_SLUG.get(folder, folder.replace("_", "-"))
        if EVENT_DIOCESES is not None and slug not in EVENT_DIOCESES:
            continue
        link = f"/parishes/{folder}/{key}.html"
        if not (site / link.lstrip("/")).is_file():
            link = publisher
        for event in record["events"]:
            day = date.fromisoformat(event["day"])
            if not today <= day <= today + timedelta(days=EVENT_WINDOW_DAYS):
                continue
            excerpt = event["excerpt"]
            if not issue <= day or day not in {d for d, *_ in _event_dates(excerpt, issue, issue.year)}:
                raise ValueError(f"Reviewed parish article does not state the event date: {key}")
            source = {
                "name": record["name"], "key": key, "href": link,
                "url": publisher + "#:~:text=" + quote(excerpt, safe=""),
                "citation_label": "Original parish newsletter (web)",
                "source": excerpt, "reviewed": True, "date_uk": _issue_uk(record["issue"]),
            }
            entry = by_slug.setdefault(slug, {"name": diocese_name, "events": []})
            entry["events"].append({"date": day, "text": excerpt, "parishes": [source]})


# A list picked by a reader and checked word for word (scripts/whats_on.py).
WHATS_ON_DIR = Path(__file__).resolve().parent.parent / "parishes" / "whats_on"
WHATS_ON_DIOCESES = ("raphoe",)
CARD_DIOCESES: tuple | None = None  # made straight from the newsletters (scripts/whats_on_cards.py): None = every diocese (Frank 28/12/2026)


def _load_picked_events(directory: Path) -> dict:
    """{folder: saved list}. A missing or unreadable list means the usual method."""
    picked = {}
    for folder in WHATS_ON_DIOCESES:
        try:
            data = json.loads((directory / f"{folder}.json").read_text(encoding="utf-8"))
        except FileNotFoundError:
            continue
        except (OSError, ValueError) as error:
            print(f"::warning::What's on list for {folder} not read: {type(error).__name__}")
            continue
        if data.get("schema_version") == 1:
            picked[folder] = data
    return picked


def _picked_covers(data: dict, key: str, row: dict, plain: str) -> bool:
    """The list was made from this very newsletter: same date, and its words are still on the page."""
    day = newsletter_date(row)
    return bool(day and data["newsletters"].get(key) == day.isoformat()
                and all(line in plain for event in data["events"]
                        for source in event["sources"] if source["parish"] == key
                        for line in source["lines"]))


def _picked_day(event: dict, today: date) -> date | None:
    """The day a dated item is listed under, or None once it is over (or too far off)."""
    if until := event.get("until"):
        day = max(date.fromisoformat(event["date"]), today)
        if today > date.fromisoformat(until):
            return None
    else:
        days = [date.fromisoformat(d) for d in event.get("dates") or [event["date"]]]
        day = next((d for d in days if d >= today), None)
    return day if day and day <= today + timedelta(days=EVENT_WINDOW_DAYS) else None


def _add_picked_events(picked: dict, covered: dict, by_slug: dict, today: date) -> None:
    for folder, data in picked.items():
        for event in data["events"]:
            sources, text = [], ""
            for source in event["sources"]:
                if source["parish"] not in covered.get(folder, {}):
                    continue  # that parish has a newer newsletter, or none that may be quoted
                parish, cite, plain = covered[folder][source["parish"]]
                words = " ".join(source["lines"])
                text = text or words
                dated = next((line for line in source["lines"]
                              if re.search(rf"\b(?:{_WD}|{_MONTH})\b", line, re.I)), source["lines"][0])
                sources.append(dict(parish, url=cite(dated) if cite else parish["href"],
                                    source=event_source(plain, words)))
            if not sources:
                continue
            slug = FOLDER_TO_DIOCESE_SLUG.get(folder, folder)
            if event.get("weekly"):
                by_slug[slug].setdefault("weekly", []).append({"text": text, "parishes": sources})
            elif day := _picked_day(event, today):
                by_slug[slug]["events"].append({"date": day, "text": text, "parishes": sources})


def event_entries(site: Path, status: dict, today: date, *, link: bool = True,
                  reviewed_path: Path | None = None, picked_dir: Path | None = None) -> dict:
    """{"by_slug": {slug: {"name", "events": [...]}}, "review": [...]} with the accuracy rules applied."""
    parishes = status.get("parishes") or {}
    pages = _scoped_ocr_pages(site, parishes)
    dupes = duplicate_groups(status, pages)
    by_slug: dict[str, dict] = {}
    review: list[dict] = []
    reviewed = _load_reviewed_events(REVIEWED_EVENTS_PATH if reviewed_path is None else reviewed_path)
    picked = _load_picked_events(WHATS_ON_DIR if picked_dir is None else picked_dir)
    covered: dict[str, dict] = {}
    parishes_read: dict[str, dict] = {}  # {folder: {key: (parish, newsletter date)}} fit to be quoted
    for key, row in parishes.items():
        record = reviewed.get(key)
        if not record or (record.get("issue") != row.get("last_pdf_week")
                          or not record.get("pdf_sha256")
                          or record["pdf_sha256"] != row.get("last_pdf_sha256")):
            record = {}
        if row.get("outcome") != "ok" or (key not in pages and not record):
            continue
        folder = pages[key].parent.name if key in pages else record["folder"]
        if (expected_folder := _status_diocese_folder(row)) and expected_folder != folder:
            continue
        if record and record.get("folder") != folder:
            record = {}
        slug = FOLDER_TO_DIOCESE_SLUG.get(folder, folder.replace("_", "-"))
        if EVENT_DIOCESES is not None and slug not in EVENT_DIOCESES:
            continue
        week = str(row.get("last_pdf_week") or row.get("bulletin_date") or "")
        base_year = int(week[:4]) if re.match(r"\d{4}-", week) else today.year
        page_html = pages[key].read_text(encoding="utf-8", errors="replace") if key in pages else ""
        if bulletin_withheld(page_html):
            continue
        unfinished: list = []
        items = complete_event_items(event_items(page_html, today, base_year), page_html, unfinished)
        name = html.unescape(row.get("display_name") or key)
        diocese = _diocese_short(row.get("diocese") or slug.title())
        whole = newsletter_problem(row, today)
        if not whole and key in dupes:
            others = ", ".join(sorted(k for k in dupes if k != key and dupes[k] == dupes[key]))
            whole = f"same newsletter text as other parishes ({others}): possibly the wrong bulletin was saved"
        if whole:
            if items:
                review.append({"key": key, "name": name, "diocese": diocese, "slug": slug, "date_uk": _date_uk(row),
                               "whole": whole, "held": [{"date": d, "text": t, "reason": whole} for d, t, _ in items]})
            continue
        plain = _raw_plain(page_html)
        cite = _citation_source(pages[key], page_html, write=link)[1] if key in pages and (link or record) else None
        entry = by_slug.setdefault(slug, {"name": diocese, "events": []})
        parish = {"name": name, "key": key, "href": f"/parishes/{folder}/{key}.html", "date_uk": _date_uk(row)}
        parishes_read.setdefault(folder, {})[key] = (parish, newsletter_date(row))
        if folder in picked and _picked_covers(picked[folder], key, row, plain):
            covered.setdefault(folder, {})[key] = (parish, cite, plain)
            continue
        reviewed_rows, held = _reviewed_event_rows(record, today, cite, plain)
        held += [{"date": d, "text": t, "reason": why} for d, t, why in unfinished if d >= today]
        for day, text, url, label, excerpt in reviewed_rows:
            source = dict(parish, url=url, citation_label=label, reviewed=True,
                          source=event_source(plain, excerpt) if excerpt and label == "Source text" else url,
                          date_uk=_issue_uk(record["issue"]))
            entry["events"].append({"date": day, "text": text, "parishes": [source]})
        for d, text, link_text in items:
            normal = _words(text)
            if any(f" {_words(needle)} " in f" {normal} " for needle in record.get("suppress", ())):
                held.append({"date": d, "text": text, "reason": "superseded by the reviewed bulletin notice"})
                continue
            if any(_reviewed_event_duplicate(d, text, candidate) for candidate in reviewed_rows):
                continue
            if d < today:
                held.append({"date": d, "text": text, "reason": "event date is in the past"})
                continue
            if why := _event_problem(text, plain, today):
                held.append({"date": d, "text": text, "reason": why})
                continue
            link_ = dict(parish, url=cite(link_text) if cite else parish["href"], source=event_source(plain, text))
            entry["events"].append({"date": d, "text": text, "parishes": [link_]})
        if held:
            review.append({"key": key, "name": name, "diocese": diocese, "slug": slug, "date_uk": _date_uk(row),
                           "whole": "", "held": held})
    _add_reviewed_web_events(site, parishes, by_slug, today)
    _add_picked_events(picked, covered, by_slug, today)
    for entry in by_slug.values():
        entry["events"] = _merge_published_notices(entry["events"])
    return {"by_slug": by_slug, "review": review, "parishes_read": parishes_read}


def _event_origin(p: dict) -> str:
    if p.get("official_event"):
        return f"From the {p['name']} official parish event notice"
    return f"From the {p['name']} newsletter dated {p['date_uk']}"


def _event_sources(ev: dict) -> str:
    return "; ".join(
        f'{html.escape(_event_origin(p))} · '
        f'<a href="{html.escape(p.get("url", p["href"]))}">{html.escape(p.get("citation_label", "Source text"))}</a>'
        for p in ev["parishes"]
    )


def _events_body(name: str, slug: str, groups: dict[date, list[dict]], weekly: list[dict] = ()) -> str:
    parts = []
    headed = [(_date_heading(d), groups[d]) for d in sorted(groups)]
    for heading, events in headed + ([("Every week", weekly)] if weekly else []):
        lis = "".join(
            f"<li>{html.escape(ev['text'])} — "
            + ", ".join(f'<a href="{html.escape(p["href"])}">{html.escape(p["name"])}</a>' for p in ev["parishes"])
            + f'<details class="from-line"><summary>View sources ({len(ev["parishes"])})</summary>{_event_sources(ev)}</details></li>'
            for ev in events
        )
        parts.append(f"<h2>{heading}</h2><div class=\"parish\"><ul>{lis}</ul></div>")
    return (
        f'<p class="pp-back" style="margin:0 0 12px"><a href="/dioceses/{slug}/" style="color:#1a6b6b;font-weight:600;text-decoration:none">← Back to {html.escape(name)}</a></p>'
        f"<h1>What's on in {html.escape(name)} parishes</h1>"
        f"{_accuracy_box()}"
        "<p class=\"lede\">Community events gathered from recent parish newsletters: fairs, Santa visits, "
        "bingo, dances, coffee mornings, courses, concerts and more. Please check the parish newsletter "
        'for the details. <a href="/events/">All dioceses</a></p>'
        + _broadcast_link(f"/events/{slug}/broadcast/")
        + "".join(parts)
    )


BROADCAST_EVENT_DAYS = 7


def _short_day(d: date) -> str:
    return f"{_WEEKDAY_NAMES[d.weekday()]} {d.day:02d}/{d.month:02d}/{d.year}"


def _write_events_broadcast(site: Path, name: str, slug: str, groups: dict[date, list[dict]], today: date,
                            weekly: list[dict] = ()) -> None:
    last = date.fromordinal(today.toordinal() + BROADCAST_EVENT_DAYS - 1)
    heading = f"What's on this week — {name} — for broadcast and print"
    plain = [heading.upper(), ACCURACY_NOTE, ""]
    parts = []
    headed = [(_short_day(d), groups[d]) for d in sorted(groups) if today <= d <= last]
    for day, events in headed + ([("Every week", weekly)] if weekly else []):
        plain.append(day)
        lis = []
        for ev in events:
            who = ", ".join(p["name"] for p in ev["parishes"])
            froms = "; ".join(
                f"{_event_origin(p)} · "
                f"{p.get('citation_label', 'Source text')}: {_broadcast_source_url(p['url'])}"
                for p in ev["parishes"]
            )
            plain += [f"- {ev['text']} ({who})", f"  {froms}"]
            lis.append(f'<div class="ev"><p>{html.escape(ev["text"])} <strong>({html.escape(who)})</strong></p>'
                       f'<p class="src">{_event_sources(ev)}</p></div>')
        plain.append("")
        parts.append(f'<h3 class="day">{day}</h3>{"".join(lis)}')
    if not parts:
        parts.append('<p>None shown here for the next 7 days (not confirmed). Please check the parish bulletins.</p>')
        plain.append("None shown here for the next 7 days (not confirmed). Please check the parish bulletins.")
    intro = (f'<p class="lede">{today.strftime("%d/%m/%Y")} to {last.strftime("%d/%m/%Y")}, grouped by day. '
             'Each event links to the newsletter it came from.</p>')
    back = f'<a href="/events/{slug}/">← Back to What\'s on in {html.escape(name)}</a>'
    page = _broadcast_page(f"{heading} | Parish Press", f"{BASE}/events/{slug}/broadcast/", heading, back, intro,
                           "".join(parts), "\n".join(plain).strip() + "\n")
    out = site / "events" / slug / "broadcast" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")


def write_events_review(review: list[dict], path: Path) -> None:
    out = ["# Events NOT shown publicly (held for review)", ""]
    for r in sorted(review, key=lambda r: (r["diocese"], r["name"].lower())):
        out.append(f"## {r['name']} ({r['diocese']}), newsletter dated {r['date_uk'] or 'unknown'}")
        if r["whole"]:
            out.append(f"- WHOLE NEWSLETTER HELD: {r['whole']}")
        for h in r["held"]:
            out.append(f"- [{h['date']}] {h['text']}   <- {h['reason']}")
        out.append("")
    path.write_text("\n".join(out), encoding="utf-8")


def _hand_checked(events: list[dict], cards: list[dict], today: date, hrefs: dict) -> tuple[list[dict], list[dict]]:
    """(coming events a person checked by hand in parishes/events_reviewed*.json, the cards without the same events again).

    ``hrefs``: {parish key: its page}. A card goes only when it is about that one day in that one parish: never another event with it."""
    checked = [ev for ev in events if ev["date"] >= today and any(p.get("reviewed") or p.get("official_event") for p in ev["parishes"])]

    def again(card: dict) -> bool:
        if not card["when"].get("date") or not card["when"].keys() <= {"date", "shown"}:
            return False  # several days, a run of days, a change or a cancellation: it may say more
        day = card["when"]["date"]
        homes = {hrefs.get(k) for k in (card["parish"], *(a["parish"] for a in card["also"]))}
        text = set(_words(" ".join(card["lines"])).split())
        return any(ev["date"].isoformat() == day and homes <= {p["href"] for p in ev["parishes"]} and len(w & text) >= 0.7 * len(w)
                   for ev in checked if (w := {x for x in _words(ev["text"]).split() if len(x) > 3}))
    return checked, [c for c in cards if not again(c)]


def _whats_on(site: Path, covered: dict, name: str, slug: str, today: date, known: list[dict] = ()) -> tuple[str, list, list] | None:
    """(page body, dated items, weekly items) made straight from the newsletters (scripts/whats_on_cards.py).

    None when nothing could be made: the usual page is then shown."""
    read, draws, unread = whats_on_cards.read_site(site, covered, _paragraphs)
    gated = slug != "raphoe"  # Raphoe was proven on five hand-read weeks without the gate and without the reader
    answers = {k: a for k, (issue, _) in read.items() if (a := whats_on_cards.reader_.saved(k, issue)) is not None} if gated else {}
    if gated:
        print(f"What's on in {name}: {len(answers)} of {len(read)} newsletters by the reader, the others by the rules")
    cards = whats_on_cards.build(read, today, gated=gated, answers=answers)
    checked, cards = _hand_checked(known, cards, today, {k: parish["href"] for k, (parish, _) in covered.items()})
    if not cards and not checked:
        return None
    top = (
        f'<p class="pp-back" style="margin:0 0 12px"><a href="/dioceses/{slug}/" style="color:#1a6b6b;font-weight:600;text-decoration:none">← Back to {html.escape(name)}</a></p>'
        f"<h1>What's on in {html.escape(name)} parishes</h1>"
        f"{_accuracy_box()}"
        '<p class="lede">From recent parish newsletters, in their own words. Tap one to read it. '
        '<a href="/events/">All dioceses</a></p>'
        + _broadcast_link(f"/events/{slug}/broadcast/")
    )
    parishes = {key: parish for key, (parish, _) in covered.items()}
    also = "".join(
        f'<li><strong>{_date_heading(ev["date"])}</strong>: {html.escape(ev["text"])} — '
        + ", ".join(f'<a href="{html.escape(p["href"])}">{html.escape(p["name"])}</a>' for p in ev["parishes"])
        + f'<details class="from-line"><summary>View sources ({len(ev["parishes"])})</summary>{_event_sources(ev)}</details></li>' for ev in checked)
    body = whats_on_page.body(cards, {k: (covered[k][1].isoformat(), words) for k, words in draws.items()}, parishes, today, top, unread,
                              f'<section class="wo-checked"><h2>Also coming up</h2><ul>{also}</ul></section>' if also else "")
    dated, weekly = whats_on_cards.as_events(cards, covered)
    return body, dated + checked, weekly


def build_events(site: Path, status: dict, today: date) -> int:
    """/events/<diocese>/ pages of dated community events (EVENT_DIOCESES), plus /events/."""
    data = event_entries(site, status, today)
    by_slug = data["by_slug"]
    try:
        write_events_review(data["review"], site.parent / "events_review.md")
    except OSError:
        pass
    made = {}
    for slug, entry in by_slug.items():
        own_page = ""
        if CARD_DIOCESES is None or slug in CARD_DIOCESES:
            covered = {key: row for folder, rows in data["parishes_read"].items()
                       if FOLDER_TO_DIOCESE_SLUG.get(folder, folder.replace("_", "-")) == slug for key, row in rows.items()}
            try:
                if found := _whats_on(site, covered, entry["name"], slug, today, entry["events"]):
                    own_page, entry["events"], entry["weekly"] = found
            except Exception as error:  # it must never stop the build: the usual page is shown
                print(f"::warning::What's on cards skipped: {type(error).__name__}: {error}")
        weekly = sorted(entry.get("weekly", []), key=lambda e: e["parishes"][0]["name"].lower())
        if not (own_page or entry["events"] or weekly):
            continue
        groups: dict[date, list[dict]] = {}
        for ev in sorted(entry["events"], key=lambda e: (e["date"], e["parishes"][0]["name"].lower())):
            groups.setdefault(ev["date"], []).append(ev)
        name = entry["name"]
        title = f"What's on in {name} parishes | Parish Press"
        desc = (f"Community events in {name} parishes from this week's newsletters: fairs, Santa visits, bingo, "
                "dances, coffee mornings, courses and concerts.")
        out = site / "events" / slug / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        page = _add_share(_page_shell(title, desc, f"{BASE}/events/{slug}/", own_page or _events_body(name, slug, groups, weekly),
                                      whats_on_page.STYLE if own_page else ""))
        out.write_text(whats_on_page.outside_links_in_new_tab(page) if own_page else page, encoding="utf-8")
        try:
            _write_events_broadcast(site, name, slug, groups, today, weekly)
        except Exception as error:
            if not own_page:
                raise
            print(f"::warning::What's on radio page skipped: {type(error).__name__}: {error}")
        made[slug] = (name, len(entry["events"]) + len(weekly))
    if not made:
        return 0
    chips = "".join(f'<li><a href="/events/{s}/">{html.escape(n)}</a></li>' for s, (n, _) in sorted(made.items(), key=lambda kv: kv[1][0]))
    body = ('<p class="pp-back" style="margin:0 0 12px"><a href="/" style="color:#1a6b6b;font-weight:600;text-decoration:none">← Back to home</a></p>'
            "<h1>What's on in Irish parishes</h1>"
            f"{_accuracy_box()}"
            "<p class=\"lede\">Community events gathered from recent parish newsletters. Choose a diocese.</p>"
            f'<ul class="dioceses">{chips}</ul>')
    title = "What's on in Irish parishes | Parish Press"
    desc = "Parish and community events from this week's newsletters, by diocese."
    (site / "events").mkdir(parents=True, exist_ok=True)
    (site / "events" / "index.html").write_text(_add_share(_page_shell(title, desc, f"{BASE}/events/", body)), encoding="utf-8")
    _add_events_banners(site, made)
    total = sum(c for _, c in made.values())
    print(f"Events pages: {total} events in {len(made)} dioceses.")
    return total


def _add_events_banners(site: Path, made: dict[str, tuple[str, int]]) -> int:
    """A teal line on the diocese page, inside the hero photo under the buttons."""
    added = 0
    for slug, (name, count) in made.items():
        page = site / "dioceses" / slug / "index.html"
        if not page.exists():
            continue
        text = page.read_text(encoding="utf-8")
        if 'id="events-banner"' in text:
            continue
        link = (
            f'<a href="/events/{slug}/" style="color:#fff;font-weight:700;">'
            f'<span class="pp-long">What\'s on in {html.escape(name)} parishes: {count} community {'event' if count == 1 else 'events'} from this week\'s newsletters →</span>'
            f'<span class="pp-short">What\'s on in {html.escape(name)}: {count} {'event' if count == 1 else 'events'} →</span></a></div>'
        )
        new = _put_in_hero(text, f'<div id="events-banner" class="hero-line">{link}', top=False)
        if new is None:
            new = _insert_below_hero(text, f'<div id="events-banner" style="background:{EVENTS_BANNER_COLOUR};{_BELOW_HERO_STYLE}">{link}')
        if new != text:
            page.write_text(new, encoding="utf-8")
            added += 1
    return added


# ── Titles, descriptions, share previews, share button ─────────────────
def _set_head(page_html: str, title: str, description: str, url: str) -> str:
    page_html = re.sub(r"<title>.*?</title>", f"<title>{html.escape(title)}</title>", page_html, count=1, flags=re.S)
    tags = []
    if 'name="description"' not in page_html:
        tags.append(f'<meta name="description" content="{html.escape(description)}" />')
    if 'property="og:title"' not in page_html:
        tags += [
            f'<meta property="og:title" content="{html.escape(title)}" />',
            f'<meta property="og:description" content="{html.escape(description)}" />',
            '<meta property="og:type" content="website" />',
            f'<meta property="og:url" content="{url}" />',
        ]
    if tags:
        page_html = re.sub(r"</head\s*>", lambda m: "\n".join(tags) + "\n" + m.group(0), page_html, count=1, flags=re.I)
    return page_html


def _share_version() -> str:
    import hashlib
    try:
        return hashlib.sha1((Path(__file__).resolve().parent.parent / "docs" / "assets" / "share.js").read_bytes()).hexdigest()[:8]
    except OSError:
        return "1"


_SHARE_VERSION = _share_version()


def _add_share(page_html: str) -> str:
    if "/assets/share.js" in page_html:
        return page_html
    return re.sub(
        r"</body\s*>",
        # ?v= changes with share.js so phones fetch the new button, not a cached old one.
        lambda m: f'<script src="/assets/share.js?v={_SHARE_VERSION}" defer></script>\n' + m.group(0),
        page_html,
        count=1,
        flags=re.I,
    )


def improve_pages(site: Path, status: dict) -> int:
    parishes = status.get("parishes") or {}
    diocese_names = {_status_diocese_folder(row): _diocese_short(row.get("diocese") or "")
                     for row in parishes.values() if row.get("diocese")}
    changed = 0
    try:
        last_sunday = (date.fromisoformat(str(status.get("target_date"))[:10]) - timedelta(days=7)).isoformat()
    except ValueError:
        last_sunday = ""
    for page in site.glob("parishes/*/*.html"):
        original = text = page.read_text(encoding="utf-8", errors="replace")
        # A compatibility redirect owns its title and canonical URL. Looking
        # up an old slug can pick a different parish with the same name.
        if re.search(r"""<meta\b[^>]*\bhttp-equiv\s*=\s*(['"])refresh\1""", text, re.I):
            continue
        stem = page.stem
        is_text = stem.endswith("-ocr")
        is_pdf = stem.endswith("-pdf")
        key = stem[:-4] if (is_text or is_pdf) else stem
        row = parishes.get(key) or {}
        folder = page.parent.name
        if (expected_folder := _status_diocese_folder(row)) and expected_folder != folder:
            # The route's own heading is safer than a same-slug status in another diocese.
            heading = re.search(r"<h1\b[^>]*>(.*?)</h1>", text, re.I | re.S)
            name = html.unescape(re.sub(r"<[^>]+>", "", heading[1])).strip() if heading else ""
            name = re.sub(r"\s+Parish Newsletter$", "", name, flags=re.I)
            row = {}
            diocese = diocese_names.get(folder, folder.replace("_", " ").title())
            text = re.sub(r'<meta\s+(?:name="description"|property="og:(?:title|description|type|url)")\s+[^>]*>\s*',
                          "", text)
        else:
            name = row.get("display_name")
            diocese = _diocese_short(row.get("diocese") or "")
        name = name or key.replace("-", " ").title()
        # A harvest status can say "ok" even when a staged split or the
        # publication safety checks withheld this reader. The visible page
        # must not advertise a current issue if it explicitly has neither copy.
        pdf_urls = re.findall(r'\bdata-pdf-(?:url|src)="([^"]*)"', text)
        withheld = 'data-no-bulletin="1"' in text and bool(pdf_urls) and not any(u.strip() for u in pdf_urls)
        if withheld:
            text = re.sub(r'<meta\s+(?:name="description"|property="og:(?:title|description|type|url)")\s+[^>]*>\s*',
                          "", text)
        current = row.get("outcome") == "ok" and not withheld
        when = f" – {_date_uk(row)}" if current and _date_uk(row) else ""
        where = f" | {diocese}" if diocese else ""
        kind = " (text)" if is_text else " (PDF)" if is_pdf else ""
        title = f"{name} Parish Newsletter{kind}{when}{where} | Parish Press"
        # A paper of last Sunday that is for this one too (the Christmas break) is the latest we have, not this week's.
        last = str(row.get("bulletin_date") or "")[:10] <= last_sunday if last_sunday and row.get("bulletin_date") else False
        description = (
            f"{'The latest' if last or not current else "This week's"} {name} parish newsletter we have found"
            f"{' (' + _date_uk(row) + ')' if when else ''}"
            f"{', ' + diocese if diocese else ''}: Mass times, notices and parish news. "
            "Read the PDF or the searchable text."
        )
        if withheld:
            description = f"{name} parish newsletters{', ' + diocese if diocese else ''}. No newsletter is available on this page."
        url = f"{BASE}/{page.relative_to(site).as_posix()}"
        new = _set_head(text, title, description, url)
        if not is_pdf:
            new = _add_share(new)
        if new != original:
            page.write_text(new, encoding="utf-8")
            changed += 1
    for page in site.glob("dioceses/*/index.html"):
        text = page.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"<title>\s*(.*?)\s+(?:Collated Bulletin|parish newsletters)\s*(?:[—–-]\s*([\d/]+))?[^<]*</title>", text, re.S)
        if not m:
            continue
        diocese, when = html.unescape(m.group(1)), m.group(2)
        title = f"{diocese} parish newsletters{' – ' + when if when else ''} | Mass times & notices | Parish Press"
        description = (
            f"The parish newsletters we have found for this week from the Diocese of {diocese}: "
            "Mass times, notices and parish news, as PDF and searchable text."
        )
        new = _set_head(text, title, description, f"{BASE}/{page.parent.relative_to(site).as_posix()}/")
        new = _add_share(new)
        if new != text:
            page.write_text(new, encoding="utf-8")
            changed += 1
    print(f"Titles, descriptions and share button: {changed} pages.")
    return changed


def add_reader_notices(site: Path) -> int:
    """The shared "picked out automatically, check the bulletin" notice on the pages that show Mass times.

    Home, diocese pages, parish pages (reader and text version, including 'no newsletter yet' pages) and the
    diocese bulletin viewers. The full-screen PDF frames (-pdf.html) are the bulletin itself and are left alone.
    Christmas and What's on pages get the same wording when they are built (_accuracy_box).
    """
    pages = [site / "index.html"]
    pages += sorted(site.glob("dioceses/*/index.html"))
    pages += [p for p in sorted(site.glob("parishes/*/*.html")) if not p.stem.endswith("-pdf")]
    pages += [p for p in sorted(site.glob("bulletins/*.html")) if not p.stem.endswith("-pdf")]
    changed = 0
    for page in pages:
        if not page.is_file():
            continue
        text = page.read_text(encoding="utf-8", errors="replace")
        if re.search(r"""<meta\b[^>]*\bhttp-equiv\s*=\s*(['"])refresh\1""", text, re.I):
            continue  # a redirect, not a page a reader sees
        new = add_notice(text)
        if new != text:
            page.write_text(new, encoding="utf-8")
            changed += 1
    print(f"Reader notice: {changed} pages.")
    return changed


def add_season_script(site: Path) -> int:
    """Quiet Advent/Christmas touches on every page (docs/assets/season.js
    decides by the visitor's date, so nothing shows out of season)."""
    tag = '<script src="/assets/season.js" defer></script>\n'
    changed = 0
    for page in site.rglob("*.html"):
        try:
            text = page.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if "/assets/season.js" in text or not re.search(r"</head\s*>", text, re.I):
            continue
        page.write_text(re.sub(r"</head\s*>", lambda m: tag + m.group(0), text, count=1, flags=re.I), encoding="utf-8")
        changed += 1
    print(f"Season script on {changed} pages.")
    return changed


# ── Archive links (05/12/2026, Frank) ───────────────────────────────────
# Every week is kept in the "Parish Press archive" on Google Drive, one
# folder per diocese and parish. parishes/drive_archive_folders.json is
# written by archive-to-drive.yml; only folders that open without signing in
# ("public") are linked, so no visitor lands on a Google sign-in page.
ARCHIVE_MARK = "<!-- pp-archive -->"


def _archive_section(heading: str, text: str, url: str, label: str) -> str:
    return (
        f'{ARCHIVE_MARK}<section class="parish-section archive-section" '
        'style="margin:24px 0;padding:16px 18px;border:1px solid #d7e3df;border-radius:10px;background:#f7faf9;">'
        f'<h2 class="section-heading" style="margin-top:0;">{html.escape(heading)}</h2>'
        f'<p style="margin:6px 0 12px;">{html.escape(text)}</p>'
        f'<a class="open-btn" href="{html.escape(url)}" target="_blank" rel="noopener noreferrer" '
        'style="display:inline-block;padding:8px 14px;border-radius:8px;background:#0f3d3d;color:#fff;'
        f'text-decoration:none;font-weight:600;">{html.escape(label)} →</a></section>\n'
    )


def _insert_before_parish_list(page_html: str, block: str) -> str:
    if ARCHIVE_MARK in page_html:
        return page_html
    anchor = page_html.find('<section class="parish-section">')
    if anchor < 0:
        anchor = page_html.find("<footer")
    if anchor < 0:
        return page_html
    return page_html[:anchor] + block + page_html[anchor:]


_TOP_DOWNLOAD_RE = re.compile(r'<a class="download-link-top[^"]*"[^>]*>.*?</a>', re.S)


def _add_top_button(page_html: str, url: str, label: str) -> str:
    """Put the archive button beside the top 'Download PDF' button."""
    if "archive-link-top" in page_html:
        return page_html
    m = _TOP_DOWNLOAD_RE.search(page_html)
    if not m:
        return page_html
    button = (
        f' <a class="download-link-top archive-link-top" href="{html.escape(url)}" '
        'target="_blank" rel="noopener noreferrer" style="margin-left:8px;" '
        f'title="Earlier weeks, to view or download">{html.escape(label)}</a>'
    )
    return page_html[: m.end()] + button + page_html[m.end():]


def add_archive_links(site: Path, folders: dict) -> int:
    """Link each diocese page and parish page to its archive folder."""
    url = "https://drive.google.com/drive/folders/{}"
    changed = 0
    for key, row in sorted(folders.items()):
        if not row.get("public") or not row.get("folder_id"):
            continue
        dname = str(row.get("name") or key)
        slug = FOLDER_TO_DIOCESE_SLUG.get(key, key.replace("_", "-"))
        dpage = site / "dioceses" / slug / "index.html"
        if dpage.exists():
            text = dpage.read_text(encoding="utf-8", errors="replace")
            new = _insert_before_parish_list(text, _archive_section(
                "Past weeks — the archive",
                f"Past newsletters we have collected for {dname} are kept in the Parish Press archive: "
                "a folder for each parish with its newsletter PDF and text, and the whole diocese "
                "in one PDF each Sunday. View online or download any week.",
                url.format(row["folder_id"]),
                f"Open the {dname} archive",
            ))
            new = _add_top_button(new, url.format(row["folder_id"]), "Past weeks (archive)")
            if new != text:
                dpage.write_text(new, encoding="utf-8")
                changed += 1
        for pkey, prow in (row.get("parishes") or {}).items():
            ppage = site / "parishes" / key / f"{pkey}.html"
            if not ppage.exists() or not prow.get("folder_id"):
                continue
            pname = str(prow.get("name") or pkey)
            text = ppage.read_text(encoding="utf-8", errors="replace")
            new = _insert_before_parish_list(text, _archive_section(
                "Past newsletters",
                f"Earlier weeks of the {pname} newsletter are kept in the Parish Press archive, "
                "newest at the bottom, with the text of each one. View them online or download any week.",
                url.format(prow["folder_id"]),
                f"Open {pname}'s past newsletters",
            ))
            new = _add_top_button(new, url.format(prow["folder_id"]), "Past newsletters (archive)")
            if new != text:
                ppage.write_text(new, encoding="utf-8")
                changed += 1
    print(f"Archive links: {changed} pages.")
    return changed


def main(argv: list[str]) -> int:
    site = Path(argv[1])
    status_path = Path(argv[2]) if len(argv) > 2 else Path("parishes/parish_status.json")
    today = date.fromisoformat(argv[3]) if len(argv) > 3 else date.today()
    try:
        status = json.loads(status_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        print(f"No parish status at {status_path}; skipping enrichment.")
        return 0
    build_christmas(site, status, today)
    build_events(site, status, today)
    add_find_script(site)
    improve_pages(site, status)
    add_reader_notices(site)
    add_season_script(site)
    try:
        folders = json.loads(Path("parishes/drive_archive_folders.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        folders = {}
    add_archive_links(site, folders)
    # The visitor counter was added before these pages (Christmas, events) existed.
    import importlib.util
    spec = importlib.util.spec_from_file_location("inject_site_stats", Path(__file__).with_name("inject_site_stats.py"))
    stats = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(stats)
    stats.inject_remembered(site)
    if (site / "assets" / "feedback-endpoint.txt").exists():
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        try:
            from scripts.reader_feedback import attach
            attach(site, status, _status_diocese_folder)
        except Exception as error:  # optional pilot: never fail the deploy
            print(f"::warning::Reader feedback skipped: {type(error).__name__}: {error}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
