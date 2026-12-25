"""The days after Christmas, when a newer newsletter is here that nobody has read yet.

The Mass times on the New Year pages are read from the newsletters by hand. Between Sunday's harvest and that reading a parish can
have a newer newsletter than the one its times come from. An older time then stays only if the newer newsletter does not speak
against it:

* it prints the same hour for that day (and not for another church): the line stays;
* it does not name the day: the line stays, and the card says that a newer newsletter is out;
* it names the day with another hour, or says that there is no Mass: the line goes.

When in doubt the line goes. A missing time is on the newsletter, one tap away; a wrong one sends somebody to a locked church.
"""
from __future__ import annotations

import re
from datetime import date, timedelta

try:
    from scripts import mass_times_page as page
except ImportError:
    import mass_times_page as page

_FEASTS = {
    (12, 26): r"stephen['’]?s?['’]?\s+day|f[hé]+ile\s+stiof[aá]in",
    (12, 31): r"new\s+year['’]?s?['’]?\s+eve",
    (1, 1): r"new\s+year['’]?s?['’]?\s+day|mary,?\s+(?:the\s+)?(?:holy\s+)?mother\s+of\s+god",
    (1, 5): r"(?:vigil|eve)\s+(?:mass(?:es)?\s+)?(?:of|for)\s+(?:the\s+)?(?:feast\s+of\s+(?:the\s+)?)?epiphany|epiphany\s+(?:vigil|eve)",
    (1, 6): r"epiphany",
}
_MASS = re.compile(r"\b(?:mass|masses|vigil|aifreann|aifrinn)\b", re.I)
_NO_MASS = re.compile(r"\bno\b[^,;]{0,40}?\b(?:mass|masses|vigil)\b|\bcancel+ed\b|\bwill\s+not\b|\bnot\s+(?:be|take)\b|\bwithout\s+mass\b|\bsuspended\b"
                      r"|\bn[ií]\s+bheidh\b|\bgan\s+aifreann\b", re.I)
_OTHER_BUSINESS = re.compile(r"\b(?:office|clos(?:e|es|ed|ing)|re-?open\w*|open|bingo|lotto|draw|meeting|class(?:es)?|concert|rosary|adoration"
                             r"|confessions?|walk|swim|shop|party|bookings?|deadline)\b", re.I)
_JOINED = re.compile(r"[\s,&/–-]*(?:and|agus|to)?[\s,]*")
_RANGE = re.compile(r"[\s,]*(?:[-–—]|to|until|till|through)[\s,]*(?:and\s+including\s+)?(?:the\s+)?", re.I)
# A church is named: "St Mary's", "Sacred Heart". Not the feasts "St Stephen's Day" and "Holy Mother of God", nor "Holy Day".
_CHURCH = re.compile(r"\b(?:St|Ss|SS|Saint)s?\.?\s+(?!Stephen['’]?s?['’]?\s+Day)[A-Z][\w'’]+|\bSacred Heart\b|\bImmaculate\b|\bAssumption\b|\bOur Lady\b(?!,? (?:the |Holy )*Mother of God)"
                     r"|\bCathedral\b|\bChrist the King\b|\bHoly (?:Cross|Family Church|Trinity|Rosary|Redeemer|Spirit)\b")
# "Epiphany: Vigil 7pm, 10am": the vigil is the evening before.
_VIGIL_BEFORE = {(1, 1), (1, 6)}
_COMMON = frozenset("church saint sts the and mass masses vigil holy our lady chapel cathedral parish st ss of in at".split())


def _plain(line: str) -> str:
    """ "10 a.m." and "Fri. 1st Jan." without the stops that are no ends of sentences."""
    line = re.sub(r"\b([ap])\.\s?m\b\.?", r"\1m", " ".join(line.split()), flags=re.I)
    return re.sub(r"\b(St|Ss|Fr|Mon|Tues?|Wed|Thurs?|Fri|Sat|Sun|Dec|Jan)\.", r"\1", line)


def days_named(line: str, year: int) -> list[tuple[int, int, date]]:
    """Where a line names one of the days from St Stephen's Day to the Epiphany: (start, end, day), in order."""
    found: list[tuple[int, int, date]] = []
    for n in range(12):
        d = date(year, 12, 26) + timedelta(days=n)
        said = (rf"\b{d:%a}[a-z]*,?\s+(?:the\s+)?{d.day}(?:st|nd|rd|th)?\b(?![.:]\d)(?:\s+(?:of\s+)?{d:%b}[a-z]*)?|\b{d.day}(?:st|nd|rd|th)?\s+(?:of\s+)?{d:%b}[a-z]*"
                rf"|\b{d:%b}[a-z]*\s+{d.day}(?:st|nd|rd|th)?\b(?![.:]\d)|(?<![\d/.])0?{d.day}[/.]0?{d.month}(?:[/.](?:20)?\d\d\b|(?![\d/.]|\s*[ap]m))")
        feast = _FEASTS.get((d.month, d.day))
        found += [(m.start(), m.end(), d) for m in re.finditer(said + (f"|{feast}" if feast else ""), line, re.I)]
    # "the vigil of the Epiphany" is 5 January, although the feast's own name stands in it
    found = sorted(x for x in found if not any(y is not x and y[0] <= x[0] and x[1] <= y[1] and y[1] - y[0] > x[1] - x[0] for y in found))
    # "Monday 28th December to Saturday 2nd January": the days between are named too
    for (a, end, first), (start, b, last) in zip(found, found[1:]):
        if first < last and _RANGE.fullmatch(line[end:start]):
            found += [(a, b, first + timedelta(days=n)) for n in range((last - first).days + 1)]
    return sorted(set(found))


def _clauses(text: str) -> list[str]:
    return [c for c in re.split(r"[;•|]|\.(?=\s|$)|\bbut\b|\bhowever\b", text) if c.strip()]


def _names(text: str) -> set[str]:
    return {re.sub(r"s$", "", w) for w in page.key_words(text).split() if len(w) > 2 and not w.isdigit()} - _COMMON


def said_of_the_day(lines: list[str], day: date, year: int, sunday: date | None = None, places: frozenset[str] = frozenset()) -> tuple[list[tuple[int, str]], bool]:
    """([(hour in minutes, the church it stands beside)], whether the newsletter speaks of Mass that day at all).

    A sentence that says there is no Mass speaks of the day, and its hour does not count. *places*: the words of this parish's own
    church names. *sunday*: the newsletter's own date, for "Friday: No Mass".
    """
    lines = [_plain(line) for line in lines]
    named = [days_named(line, year) for line in lines]
    hours: list[tuple[int, str]] = []
    speaks = False

    def church_in(clause: str) -> str:
        return clause if _CHURCH.search(clause) or places & _names(clause) else ""

    for n, line in enumerate(lines):
        for start, end, d in named[n]:
            eve = d == day + timedelta(days=1) and (d.month, d.day) in _VIGIL_BEFORE
            if d != day and not eve:
                continue
            others = [x for x in named[n] if x[2] != d and not (x[0] < end and start < x[1])]
            before = line[max([x[1] for x in others if x[1] <= start], default=0):start]
            later = [x for x in others if x[0] >= end and not _JOINED.fullmatch(line[end:x[0]])]
            pieces = [line[end:later[0][0] if later else len(line)]]
            if page._CLOCK.search(before) and _hour_first(line, named[n]):
                pieces = [before] if later else [before, *pieces]  # "Mass at 11am on New Year's Day."
            elif not later:
                for m in range(n + 1, min(n + 9, len(lines))):
                    if named[m] or (_OTHER_BUSINESS.search(lines[m]) and not _MASS.search(lines[m])):
                        break
                    pieces.append(lines[m])
            if not any(page._CLOCK.search(p) or _NO_MASS.search(p) for p in pieces):
                pieces = [before]
            if not _MASS.search(" ".join([before, *pieces])) and _OTHER_BUSINESS.search(line):
                continue  # "The office opens again on Wednesday 6 January at 9.30am"
            beside = church_in(before)
            for piece in pieces:
                for clause in _clauses(piece):
                    beside = church_in(clause) or beside
                    if eve != bool((d.month, d.day) in _VIGIL_BEFORE and re.search(r"\bvigil\b", clause, re.I)):
                        continue
                    if _NO_MASS.search(clause):
                        speaks = True
                    elif _MASS.search(clause) or not _OTHER_BUSINESS.search(clause):
                        hours += [(page._minutes(c.group(0)) % 720, beside) for c in page._CLOCK.finditer(clause)]
    speaks = speaks or bool(hours)
    if not speaks and sunday and sunday <= day <= sunday + timedelta(days=6):
        by_name = re.compile(rf"\b{day:%A}s?\b", re.I)
        speaks = any(by_name.search(c) and _NO_MASS.search(c) for line in lines for c in _clauses(line))
    return hours, speaks


def _hour_first(line: str, named: list) -> bool:
    clock = page._CLOCK.search(line)
    return bool(clock and named and clock.start() < named[0][0])


def without_changed_days(parts: dict, lines: list[str], year: int, sunday: date | None = None) -> dict:
    """An older newsletter's checked times, less those after Christmas Day that the newer one (its *lines*) speaks against."""
    dated = [(page.other_days({"items": [item]}, year)[0] or [None])[0] for item in parts["items"]]
    rows = [page.split_line(d[2]) if d else [] for d in dated]
    places = frozenset(w for r in rows for row in r for w in _names(row.get("place") or ""))
    said: dict[date, tuple] = {}
    keep = []
    for n, d in enumerate(dated):
        if d and d[0] > date(year, 12, 25):
            hours, speaks = said.setdefault(d[0], said_of_the_day(lines, d[0], year, sunday, places))
            if speaks and not any(_same(row, hours) for row in rows[n]):
                continue
        keep.append(n)
    return {**parts, **{name: [parts[name][n] for n in keep] for name in ("items", "item_urls", "extra")}}


def _same(row: dict, hours: list[tuple[int, str]]) -> bool:
    """The newer newsletter prints this Mass: its hour, and beside it this church or none."""
    mine = _names(row.get("place") or "")
    return any(row["sort"] % 720 == hour and (not mine or not beside or mine & _names(beside)) for hour, beside in hours)
