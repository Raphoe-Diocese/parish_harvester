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
_CLOCK = page._CLOCK
_A_CLOCK = re.sub(r"\(\?P<\w+>", "(?:", _CLOCK.pattern)
_CLOCKS = rf"(?:{_A_CLOCK})(?:\s*(?:,|&|and|or)\s*(?:{_A_CLOCK}))*"
_MASS = re.compile(r"\b(?:mass|masses|vigil|aifreann|aifrinn)\b", re.I)
# "No 10am Mass", "no Mass at 10am", "not 10am", "instead of 10am": those hours are off, the others of the sentence stand.
_TAKEN_AWAY = re.compile(rf"\bno\b[^,;]{{0,40}}?\b(?:mass|masses|vigil)\b(?:\s+(?:(?:at|in|on|for)\s+)?{_CLOCKS})?"
                         rf"|\b(?:no|not|instead\s+of|rather\s+than|in\s+place\s+of|replac(?:es|ing)|(?:changed|moved|brought\s+forward|put\s+back)\s+from)\s+"
                         rf"(?:(?:the|at|a|an|our|usual|normal|longer)\s+)*{_CLOCKS}", re.I)
# "The 10am Mass is cancelled": every hour of the sentence is off.
_ALL_OFF = re.compile(r"\bcancel+ed\b|\bwill\s+not\b|\bnot\s+(?:be|take)\b|\bwithout\s+mass\b|\bsuspended\b|\bn[ií]\s+bheidh\b|\bgan\s+aifreann\b", re.I)
_OTHER_BUSINESS = re.compile(r"\b(?:office|clos(?:e|es|ed|ing)|re-?open\w*|open|bingo|lotto|draw|meeting|class(?:es)?|concert|rosary|adoration"
                             r"|confessions?|walk|swim|shop|party|bookings?|deadline)\b", re.I)
# another day begins: "22nd December", or a weekday
_A_DATE = re.compile(r"\b\d{1,2}(?:st|nd|rd|th)?\s+(?:of\s+)?(?:dec|jan)[a-z]*|\b(?:dec|jan)[a-z]*\s+\d{1,2}(?:st|nd|rd|th)?\b", re.I)
_PRAYERS = re.compile(r"\b(?:rosary|adoration|confessions?)\b", re.I)  # they stand among the Masses of a day
_ASIDE = re.compile(r"\([^()]*\)")
_JOINED = re.compile(r"[\s,&/–-]*(?:and|agus|n?or|to)?(?:\s+(?:on|the))*[\s,]*", re.I)
_RANGE = re.compile(r"[\s,]*(?:[-–—]|to|until|till|through)[\s,]*(?:and\s+including\s+)?(?:the\s+)?", re.I)
# A church is named: "St Mary's", "Sacred Heart". Not the feasts "St Stephen's Day" and "Holy Mother of God", nor "Holy Day".
_CHURCH = re.compile(r"\b(?:St|Ss|SS|Saint)s?\.?\s+(?!Stephen['’]?s?['’]?\s+Day|Vincent\s+[Dd]e\s+Paul)[A-Z][\w'’]+|\bSacred Heart\b|\bImmaculate\b|\bAssumption\b|\bOur Lady\b(?!,? (?:the |Holy )*Mother of God)"
                     r"|\bCathedral\b|\bChrist the King\b|\bHoly (?:Cross|Family Church|Trinity|Rosary|Redeemer|Spirit)\b")
# "Epiphany: Vigil 7pm, 10am": the vigil is the evening before.
_VIGIL_BEFORE = {(1, 1), (1, 6)}
_COMMON = frozenset("church saint sts the and mass masses vigil holy our lady chapel cathedral parish st ss of in at".split())
_MAY_NAME = re.compile(r"\b(?:dec|jan|mon|tue|wed|thu|fri|sat|sun)|\d[/.]\d|epiphany|stephen|stiof|new\s+year|mother\s+of\s+god", re.I)


def _plain(line: str) -> str:
    """ "10 a.m." and "Fri. 1st Jan." without the stops that are no ends of sentences."""
    line = re.sub(r"\b([ap])\.\s?m\b\.?", r"\1m", " ".join(line.split()), flags=re.I)
    return re.sub(r"\b(St|Ss|Fr|Mon|Tues?|Wed|Thurs?|Fri|Sat|Sun|Dec|Jan)\.", r"\1", line)


def days_named(line: str, year: int) -> list[tuple[int, int, date]]:
    """Where a line names one of the days from St Stephen's Day to the Epiphany: (start, end, day), in order."""
    found: list[tuple[int, int, date]] = []
    if not _MAY_NAME.search(line):
        return found
    for n in range(12):
        d = date(year, 12, 26) + timedelta(days=n)
        said = (rf"\b{d:%a}[a-z]*,?\s+(?:the\s+)?{d.day}(?:st|nd|rd|th)?\b(?![.:]\d|\s*[ap]m)(?:\s+(?:of\s+)?{d:%b}[a-z]*)?|\b{d.day}(?:st|nd|rd|th)?\s+(?:of\s+)?{d:%b}[a-z]*"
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


_STOP = re.compile(r"[;•|]|\.(?=\s|$)|\bbut\b|\bhowever\b")


def _clauses(text: str) -> list[str]:
    return [c for c in _STOP.split(text) if c.strip()]


def _asides_out(text: str) -> str:
    """Without "(Adoration at 7pm)"."""
    return _ASIDE.sub(lambda m: " " if _OTHER_BUSINESS.search(m[0]) and not _MASS.search(m[0]) else m[0], text)


def _other_business(text: str) -> bool:
    return bool(_OTHER_BUSINESS.search(_asides_out(text)) and not _MASS.search(text))


def _names(text: str) -> set[str]:
    return {re.sub(r"s$", "", w) for w in page.key_words(text).split() if len(w) > 2 and not w.isdigit()} - _COMMON


def _says_no(text: str) -> bool:
    return bool(_TAKEN_AWAY.search(text) or _ALL_OFF.search(text))


def _words_of(lines: list[str], named: list, n: int, start: int, end: int, d: date) -> tuple[str, list[str], bool]:
    """What a newsletter says of the day that it names at lines[n][start:end]: (the words before the day, the pieces with its Masses,
    whether the words before take the Mass away: "No Mass on ...")."""
    line = lines[n]
    others = [x for x in named[n] if x[2] != d and not (x[0] < end and start < x[1])]
    # "No Mass on 31st December or 1st January": days that are joined share the words before the first and after the last
    for x in reversed(others):
        if x[1] <= start and _JOINED.fullmatch(line[x[1]:start]):
            start = x[0]
    for x in others:
        if x[0] >= end and _JOINED.fullmatch(line[end:x[0]]):
            end = x[1]
    before = line[max((x[1] for x in others if x[1] <= start), default=0):start]
    later = [x[0] for x in others if x[0] >= end]
    pieces = [line[end:later[0] if later else len(line)]]
    if _CLOCK.search(before) and _hour_first(line, named[n]):
        pieces = [before] if later else [before, *pieces]  # "Mass at 11am on New Year's Day."
    elif not later:
        another_day = re.compile("|".join(rf"\b{date(2027, 1, 4) + timedelta(days=i):%A}s?\b" for i in range(7) if i != d.weekday()), re.I)
        for m in range(n + 1, min(n + 9, len(lines))):
            if named[m] or _A_DATE.search(lines[m]) or (another_day.search(lines[m]) and not re.search(r"\bvigil\b", lines[m], re.I)):  # "Tuesday Vigil: 7pm; Wednesday: 11am"
                break
            if _other_business(lines[m]) and not _PRAYERS.search(lines[m]):
                break
            if not _other_business(lines[m]):
                pieces.append(lines[m])
    last = _STOP.split(before)[-1]
    off = not _CLOCK.search(last) and _says_no(last)
    if not off and not any(_CLOCK.search(p) or _says_no(p) for p in pieces):
        pieces = [before]
    return before, pieces, off


def _evening(clock: re.Match) -> bool:
    minutes = page._minutes(clock[0], eve=True)
    return minutes >= 14 * 60 and not re.search(r"a\.?\s?m", clock[0], re.I)


def _churches(words: str, places: frozenset[str]) -> list[str]:
    """The churches named in *words*; those joined by "and" or a comma ("Dromiskin, Kilkerley and Knockbridge") are one group."""
    marks = sorted({(m.start(), m.end()) for m in _CHURCH.finditer(words)} | {(m.start(), m.end()) for m in re.finditer(r"[^\W\d_][\w'’]+", words) if places & _names(m[0])})
    groups: list[list[int]] = []
    for start, end in marks:
        if groups and re.fullmatch(r"(?:[\s,&/()-]|and|agus|of|the|Church|Parish|Chapel|Cathedral)*", words[groups[-1][1]:start]):
            groups[-1][1] = max(end, groups[-1][1])
        elif not groups or start >= groups[-1][1]:
            groups.append([start, end])
    ends = [g[0] for g in groups[1:]] + [len(words)]
    return [re.split(r"[;¶.]", words[g[0]:until])[0] for g, until in zip(groups, ends)]  # with "of Lourdes" after "Our Lady"


def _with_churches(text: str, places: frozenset[str], over: str) -> list[tuple[int, tuple[str, ...]]]:
    """Each hour of *text* and the church it stands beside: "St Mary's 10am, St Brigid's 12 noon" or "10am St Mary's, 12 noon St Brigid's";
    two when it may be either, none when no church is named. *over*: the church that the whole list stands under. ¶ parts the lines."""
    clocks = list(_CLOCK.finditer(text))
    if not clocks:
        return []
    ends = [0, *(c.end() for c in clocks)]
    between = [text[a:b] for a, b in zip(ends, [*(c.start() for c in clocks), len(text)])]
    named = [_churches(words, places) for words in between]
    # a new line that begins with a church and has its own hour: "12 noon ¶ St Brigid's, 10am"
    own = [_churches(words.rpartition("¶")[2], places) if "¶" in words and i < len(clocks) else [] for i, words in enumerate(between)]
    after = [names[:len(names) - len(theirs)] for names, theirs in zip(named, own)]
    below = [i for i, words in enumerate(between) if i and after[i] and "¶" in words[:words.find(after[i][0])]]  # an hour, and a church on the next line
    out = []
    for i, clock in enumerate(clocks):
        told = re.match(r"\s*(?:(?:mass|vigil)\s*)?(?:in|at)\s+(?:the\s+)?", between[i + 1], re.I)  # "10am in St Brigid's"
        beside: tuple[str, ...] = (over,)
        if told and after[i + 1] and between[i + 1].find(after[i + 1][0]) <= told.end() + 12:
            beside = (after[i + 1][0],)
        elif named[0]:  # the church stands before its hours
            beside = (next(x[-1] for x in reversed(named[:i + 1]) if x),)
        elif after[i + 1] and i + 1 not in below:
            beside = (after[i + 1][0],)
        elif i and own[i]:
            beside = (own[i][-1],)
        elif after[i + 1]:
            # one list after another: that church may be the heading of the next one
            beside = (after[i + 1][0],) if len(below) > 1 else (over, after[i + 1][0]) if over else ()
        elif len(named[i]) > 1:
            beside = (named[i][-1],)
        out.append((page._minutes(clock[0]) % 720, beside))
    # "10am and 12 noon St Mary's": the first hour is said of the same church
    for i in range(len(out) - 2, -1, -1):
        if not named[0] and not named[i + 1] and re.fullmatch(r"(?:[\s,&/-]|and|or)*", between[i + 1]):
            out[i] = (out[i][0], out[i + 1][1])
    return [(hour, tuple(x for x in beside if _names(x))) for hour, beside in out]


def said_of_the_day(lines: list[str], day: date, year: int, sunday: date | None = None, places: frozenset[str] = frozenset(), named: list | None = None) -> tuple[list[tuple[int, tuple[str, ...]]], bool]:
    """([(hour in minutes, the churches it may stand beside)], whether the newsletter speaks of Mass that day at all).

    An hour that a sentence takes away ("No 10am Mass", "12 noon instead of 10am") does not count, but the sentence speaks of the day.
    *places*: the words of this parish's own church names. *sunday*: the newsletter's own date, for "Friday: No Mass".
    """
    if named is None:
        lines = [_plain(line) for line in lines]
        named = [days_named(line, year) for line in lines]
    hours: list[tuple[int, tuple[str, ...]]] = []
    speaks = False

    def a_church(text: str) -> bool:
        return bool(_CHURCH.search(text) or places & _names(text))

    for n, line in enumerate(lines):
        for start, end, d in named[n]:
            eve = d == day + timedelta(days=1) and (d.month, d.day) in _VIGIL_BEFORE
            if d != day and not eve:
                continue
            before, pieces, off = _words_of(lines, named, n, start, end, d)
            if not _MASS.search(" ".join([before, *pieces])) and _other_business(line):
                continue  # "The office opens again on Wednesday 6 January at 9.30am"
            feast = (d.month, d.day) in _VIGIL_BEFORE
            if off and not eve:
                speaks = True
                pieces[0] = pieces[0].partition(",")[2]  # "No Mass on Friday 1st January at 10am"
            stands = []
            for piece in pieces:
                stands.append([])
                for clause in _clauses(_asides_out(piece)):
                    vigil = feast and bool(re.search(r"\bvigil\b", clause, re.I))
                    if eve and not vigil:
                        continue
                    if _says_no(clause):
                        speaks = speaks or not vigil or eve
                        clause = "" if _ALL_OFF.search(clause) else _TAKEN_AWAY.sub(" ", clause)
                    if vigil:  # "Vigil 7pm, 10am": the evening before, and the morning of the feast
                        clause = _CLOCK.sub(lambda c: c[0] if _evening(c) == eve else " ", clause)
                    if not _other_business(clause):
                        stands[-1].append(clause)
            text = " ¶ ".join(" ; ".join(x) for x in stands)
            above = before if a_church(before) and not _CLOCK.search(before) else ""
            over = above or next(
                (x for x in reversed(lines[max(0, n - 12):n]) if len(x.split()) < 9 and a_church(x) and not _CLOCK.search(x) and not _MAY_NAME.search(x)), "")
            clock = _CLOCK.search(text)
            if above and clock and not a_church(text[:clock.start()]):
                text = f"{above} {text}"  # "St Mary's: Friday 1st January 10am"
            hours += _with_churches(text, places, over)
    speaks = speaks or bool(hours)
    if not speaks and sunday and sunday <= day <= sunday + timedelta(days=6):
        by_name = re.compile(rf"\b{day:%A}s?\b", re.I)
        speaks = any(by_name.search(c) and _says_no(c) for line in lines for c in _clauses(line))
    return hours, speaks


def _hour_first(line: str, named: list) -> bool:
    clock = _CLOCK.search(line)
    return bool(clock and named and clock.start() < named[0][0])


def without_changed_days(parts: dict, lines: list[str], year: int, sunday: date | None = None) -> dict:
    """An older newsletter's checked times, less those after Christmas Day that the newer one (its *lines*) speaks against."""
    dated = [(page.other_days({"items": [item]}, year)[0] or [None])[0] for item in parts["items"]]
    rows = [page.split_line(d[2]) if d else [] for d in dated]
    # "patrick" of "St Patrick's" is a church only behind "St": it is a man's name too
    places = frozenset(w for r in rows for row in r for w in _names(re.sub(r"\bS(?:t|s|aint)s?\.?\s+[\w'’]+", " ", row.get("place") or "")))
    lines = re.sub(r"\b(St|Ss|SS|Saint|Sacred|Our)\n", r"\1 ", "\n".join(_plain(line) for line in lines)).split("\n")  # "Vigil Mass St" / "Senan's 7pm"
    named = [days_named(line, year) for line in lines]
    said: dict[date, tuple] = {}
    keep = []
    for n, d in enumerate(dated):
        if d and d[0] > date(year, 12, 25):
            if d[0] not in said:
                said[d[0]] = said_of_the_day(lines, d[0], year, sunday, places, named)
            hours, speaks = said[d[0]]
            if speaks and not any(_same(row, hours) for row in rows[n]):
                continue
        keep.append(n)
    return {**parts, **{name: [parts[name][n] for n in keep] for name in ("items", "item_urls", "extra")}}


def _same(row: dict, hours: list[tuple[int, tuple[str, ...]]]) -> bool:
    """The newer newsletter prints this Mass: its hour, and beside it this church or none."""
    mine = _names(row.get("place") or "")
    return any(row["sort"] % 720 == hour and (not mine or not beside or any(mine & _names(x) for x in beside)) for hour, beside in hours)
