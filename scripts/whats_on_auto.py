"""PREVIEW, not live: the Raphoe "What's on" card list made from the newsletters by a free reader.

One reading per newsletter. The reader (Gemini, then Groq: scripts/whats_on.py)
answers only with line numbers and the type, day, time and place fields. Every
word shown is cut from the newsletter by this file, and every date, time, place
and lotto number must be printed in the chosen lines or it is dropped and noted.
A parish that could not be read gets no new cards, so the page shows it the
usual way; if its newsletter has not changed, its old cards are kept.

    python scripts/whats_on_auto.py OUT_DIR [--pages DIR] [--issues FILE]
        [--saved answers.json] [--previous raphoe_page.json]

With --two, Gemini and Groq each read every newsletter and OUT_DIR gets gemini_page.json,
groq_page.json, combined_page.json, agreed_page.json and disagreements.md.

Otherwise writes OUT_DIR/raphoe_page.json, answers.json and report.md. Nothing else is
written and nothing is published. No schedule runs this.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import whats_on as reader  # noqa: E402
import whats_on_page as page  # noqa: E402
from enrich_site import newsletter_date  # noqa: E402

KINDS = {"community": "community", "prayer": "church", "church": "church", "trip": "trips", "lotto": "lotto"}
WEEKDAYS = reader.WEEKDAYS
FAR = timedelta(days=330)  # a graveyard Sunday or pilgrimage can be most of a year off


# ── The question ─────────────────────────────────────────────────────────
def build_prompt(lines: list[str], issue: date, first: int = 1, last: int | None = None) -> str:
    return f"""This is an Irish parish newsletter dated {issue:%A %d %B %Y}, numbered one line each. English, Irish or both.
List everything for a "What's on" page, from that day forward. Read every line to the end.

kind "community": anything the public could attend or join: quizzes, bingo, coffee mornings, concerts, plays,
  fundraisers, courses, classes, clubs, walks, talks, groups starting back, weekly groups and weekly bingo.
kind "prayer": regular or dated adoration, rosary, morning prayer, prayer groups, Legion of Mary, devotions,
  relic veneration. One item for each church and each notice, also when it sits inside the Mass timetable.
kind "church": Holy Hours, vigils, cribs on display, plays in church, healing services, baptism courses and
  services, graveyard Masses or blessing of graves (one item for each date and graveyard).
kind "trip": pilgrimages and tours.
kind "lotto": a club lotto or draw that PRINTS its drawn numbers.

LEAVE OUT: Masses, confessions, Mass intentions, anniversaries, deaths, rotas, collections, donations, office
hours and closures, results without numbers, winners, thank-yous, job adverts, adverts for a business,
AA, Al-Anon and other support groups, parish group meetings (liturgy group, readers, ministers, pastoral
council), and anything already over.

Answer with JSON only:
{{"events":[
 {{"kind":"community","start":12,"end":15,"title":"Table Quiz Night","time":"9pm","place":"The Viking House",
   "date":"2027-01-06","until":null,"dates":[],"weekly":[],"monthly":null,"from":null}},
 {{"kind":"lotto","start":40,"end":43,"title":"St Naul's","numbers":"1-4-7-2","drawn":"13 Nollaig","jackpot":"jackpot €100"}}
]}}

Rules:
- start and end are the first and last line of the notice itself. Include its heading line, and the line that
  prints its day or date. Keep it tight: never more than 12 lines.
- title, time, place, numbers, drawn and jackpot must be copied letter for letter from those lines. Keep title
  short (the name of the thing). Use "" when it is not printed. Never translate or reword.
- date (YYYY-MM-DD): the day it happens. until: the last day of something that runs on. dates: several
  separate days. weekly: English weekday names, for something every week. monthly: ["first","saturday"].
  from: the day something weekly starts again after a break.
- A day or time printed for something else must not be borrowed.

NEWSLETTER
""" + "\n".join(f"{n} {text}" for n, text in enumerate(lines[first - 1:last], first))


# ── Checking ─────────────────────────────────────────────────────────────
def printed_span(phrase, lines: list[str]) -> str:
    """The newsletter's own characters for ``phrase`` (spaces and case aside), or ''."""
    wanted = [c for c in str(phrase or "") if not c.isspace()]
    if not wanted:
        return ""
    pattern = r"\s*".join("['’]" if c in "'’" else re.escape(c) for c in wanted)
    if wanted[0].isalnum():
        pattern = r"(?<!\w)" + (r"(?<!\d[.:])" if wanted[0].isdigit() else "") + pattern
    if wanted[-1].isalnum():
        pattern += r"(?!\w)"
    found = re.search(pattern, " ".join(lines), re.I)
    return found[0] if found else ""


_DAY_WORD = "|".join(WEEKDAYS)
_DAY_RANGE = re.compile(rf"\b({_DAY_WORD})s?\b[^.;]{{0,25}}?(?:\bto\b|-|–)\s*({_DAY_WORD})", re.I)
_EVERY_DAY = re.compile(r"\b(?:every ?day|daily|each day|gach l[áa])\b", re.I)


# Forms scripts/whats_on.py does not know: "Dé Luain" is there, "achan Luan" and "achan Mháirt" are not.
_IRISH_DAYS = (r"luan", r"mh[áa]irt", r"ch[ée]adaoine?|c[ée]adaoin", r"dh?[ée]ardaoin", r"haoine", r"tsatharn",
               r"dhomhnaigh")
_NAMED = ((r"christmas eve|oíche nollag", 12, 24), (r"christmas day|l[áa] nollag", 12, 25),
          (r"(?:st\.?|saint) stephen['’]?s day|boxing day", 12, 26), (r"new year['’]?s eve", 12, 31),
          (r"new year['’]?s day", 1, 1))


def dates_printed(text: str, issue: date) -> set[date]:
    """Dates printed, counting "Wed 30, Thurs 31 December", "30th/Thursday 31st" and "St Stephen's Day"."""
    plain = re.sub(r"/(?=\s*[A-Za-z])|\b(?:mon|tues?|wed|thu(?:rs?)?|fri|sat|sun)\b\.?\s*(?=\d)", ", ", text, flags=re.I)
    plain = re.sub(r"(?:\s*,){2,}", ",", plain)
    found = reader.dates_in(text, issue) | reader.dates_in(plain, issue)
    for words, month, day in _NAMED:
        if re.search(rf"(?<!\w)(?:{words})(?!\w)", text, re.I):
            found.add(reader._resolve(day, month, issue))
    return found


def as_printed(value, printed: set[date]) -> date | None:
    """The reader's date. It often puts the wrong year on a day printed without one: the printed one counts."""
    day = reader._iso(value)
    if day is None or day in printed:
        return day
    return next((d for d in sorted(printed) if (d.month, d.day) == (day.month, day.day)), day)


def days_printed(text: str) -> set[str]:
    """Weekdays printed, counting "Monday to Friday" and "daily"."""
    if _EVERY_DAY.search(text):
        return set(WEEKDAYS)
    found = reader.weekdays_in(text)
    found |= {day for day, words in zip(WEEKDAYS, _IRISH_DAYS) if re.search(rf"(?<!\w)(?:{words})(?!\w)", text, re.I)}
    for m in _DAY_RANGE.finditer(text):
        first, last = WEEKDAYS.index(m[1].lower()), WEEKDAYS.index(m[2].lower())
        found |= {WEEKDAYS[(first + n) % 7] for n in range((last - first) % 7 + 1)}
    return found


# ── A weekday and a date that do not belong together ─────────────────────
_ANY_DAY = "|".join(f"(?P<d{n}>{reader._WD_RE[n].pattern[7:-6]}|{_IRISH_DAYS[n]})" for n in range(7))
_GAP = r"[\s,./'’()\[\]–-]{0,4}(?:(?:the|an)\s+)?"
_NUMBER = r"(?<![\d.:])(?P<num>\d{1,2})(?:st|nd|rd|th|ú|adh)?(?![\d:]|\.\d|\s*(?:[ap]\.?m\b|[ap]\.n|i\.n|r\.n|o['’]?clock))"
_MONTH_TOO = rf"(?:\s+(?:of\s+)?(?:mí\s+(?:na\s+)?)?(?P<month>{reader._MONTH})(?!\w))?"
_PAIRS = tuple(re.compile(p, re.I) for p in (
    # "Friday 4th January", "Wed 30", "Thursday the 31st"
    rf"(?<!\w)(?:{_ANY_DAY})(?!\w){_GAP}{_NUMBER}{_MONTH_TOO}",
    # "Friday, January 4th"
    rf"(?<!\w)(?:{_ANY_DAY})(?!\w){_GAP}(?P<month>{reader._MONTH})\.?\s+{_NUMBER}",
    # "4th January (Friday)"; not "... 28 December, Tuesday 29th", where the day belongs to what follows
    rf"{_NUMBER}\s+(?:of\s+)?(?P<month>{reader._MONTH})\s*[,(–-]?\s*(?:{_ANY_DAY})(?!\w)(?!{_GAP}\d)",
))


def weekday_pairs(text: str) -> tuple[list[tuple], str]:
    """([(weekday, day of month, month or None)], the text with those weekdays blanked out)."""
    pairs, blank = [], list(text)
    for pattern in _PAIRS:
        for m in pattern.finditer(text):
            name = next(k for k, v in m.groupdict().items() if v and re.fullmatch(r"d[0-6]", k))
            month = m.groupdict().get("month")
            pairs.append((WEEKDAYS[int(name[1])], int(m["num"]), reader._MONTH_NAMES[month.lower()] if month else None))
            blank[m.start(name):m.end(name)] = " " * (m.end(name) - m.start(name))
    return pairs, "".join(blank)


def weekday_clash(day: date, text: str) -> tuple[str, set[str]]:
    """('', set()) when ``day`` agrees with the weekdays printed, else (why, the weekdays printed for it).

    "printed": a weekday stands beside this very date and is another one.
    "free": the notice prints weekdays of its own, none of them this date's.
    """
    pairs, rest = weekday_pairs(text)
    own = WEEKDAYS[day.weekday()]
    beside = {w for w, number, month in pairs if number == day.day and month in (None, day.month)}
    if beside:
        return ("", set()) if own in beside else ("printed", beside)
    free = days_printed(rest)
    return ("", set()) if not free or own in free else ("free", free)


_REGULAR = re.compile(rf"\b(?:every|each|gach)\s+(?:{_DAY_WORD})|\b(?:{_DAY_WORD})s\b", re.I)


def _no_date(text: str, why: str, days: set[str]) -> dict:
    """What a card says when its date cannot be trusted: a printed weekday, or nothing."""
    names = [d for d in WEEKDAYS if d in days]
    if why == "free" and 0 < len(names) < 7 and _REGULAR.search(text):
        return {"weekly": names}
    return {"weekly": [], **({"weekday": names[0]} if len(names) == 1 and why == "printed" else {"undated": True})}


_ORDINALS = {"first": r"first|1st|ch[ée]ad", "second": r"second|2nd|dara", "third": r"third|3rd|tr[íi][úu]",
             "fourth": r"fourth|4th|ceathr[úu]", "last": r"last|deireanach|deiridh"}
_PRAYER_WORD = re.compile(
    r"holy hours?|vigil|adoration|adhradh|rosary|paidr[íi]n|healing|devotion|prayer|grave|cemetery|pilgrimage"
    r"|crib|bless|relic|exposition|legion|cenacle|bapti|carol", re.I)
_SERVICE_ONLY = re.compile(r"\b(?:mass|masses|aifreann|confessions?|faoistin)\b", re.I)


def left_out(kind: str, title: str, lines: list[str], issue: date) -> str:
    """The owner's rules (scripts/whats_on.py), except that this page has its own prayer list."""
    text = " \n".join(lines)
    why = reader.owner_leaves_out(text, issue)
    if why.startswith("devotional"):
        why = ""  # devotions are listed here; owner_leaves_out reports them before the choir rule
        if not (issue.month == 12 and issue.day <= 25) and reader._CHOIR_FOR_CHRISTMAS.search(text):
            why = "choir practice for past Christmas Masses"
    if not why and _SERVICE_ONLY.search(title) and not _PRAYER_WORD.search(title):
        why = "Mass or confession"
    if not why and re.search(r"reconciliation|penitential", title, re.I) and not re.search(r"adoration|exposition", title, re.I):
        why = "Mass or confession"
    if not why and re.search(r"liturgy of the word|choir practice", title, re.I):
        why = "parish group meeting"
    if not why and re.search(r"\bappeal\b|\bcollection\b|mary['’]?s meals|envelopes", title, re.I):
        why = "collection or appeal"
    if not why and kind in ("community", "church") and reader._SUPPORT_GROUP.search(title):
        why = "support group"
    return why


def _day_heading(lines: list[str], start: int) -> int | None:
    """The day heading above a line in a timetable ("Monday 28", or "Wednesday" over "23rd December")."""
    for number in range(start - 1, max(0, start - 13), -1):
        text = lines[number - 1]
        if len(text) <= 40 and days_printed(text):
            return number
    return None


def _heading_above(phrase: str, lines: list[str], start: int) -> int | None:
    """A heading line a little above the notice that is little more than ``phrase``."""
    for number in range(start - 1, max(0, start - 9), -1):
        text = lines[number - 1]
        if len(text) <= len(phrase) + 20 and printed_span(phrase, [text]):
            return number
    return None


def _clip(line: str) -> str:
    line = line.strip()
    return line if len(line) <= 60 else line[:60].rsplit(" ", 1)[0]


def when_of(item: dict, lines: list[str], issue: date) -> tuple[dict | None, str]:
    """(the card's day fields, '') or (None, why). Only what is printed in ``lines``."""
    text = " \n".join(lines)
    printed = dates_printed(text, issue)
    days = days_printed(text)
    horizon = issue + FAR

    monthly = item.get("monthly")
    if monthly:
        try:
            which, weekday = str(monthly[0]).lower(), str(monthly[1]).lower()
        except (IndexError, KeyError, TypeError):
            return None, "monthly not understood"
        which = {"1st": "first", "2nd": "second", "3rd": "third", "4th": "fourth"}.get(which, which)
        irish = {"satharn": "saturday", "sathairn": "saturday"}
        weekday = irish.get(weekday, weekday)
        if which in _ORDINALS and weekday in days and re.search(rf"(?<!\w)(?:{_ORDINALS[which]})(?!\w)", text, re.I):
            return {"monthly": [which, weekday]}, ""
        return None, f"monthly {which} {weekday} not printed there"

    weekly = [str(w).strip().lower().removesuffix("s") for w in item.get("weekly") or []]
    back = as_printed(item.get("from"), printed)
    back = back if back in printed and weekday_clash(back, text)[0] != "printed" else None
    # "beginning on Wednesday 13th January and will run for several weeks" has not started yet.
    starts = sorted(d for d in printed if issue < d <= horizon)
    if weekly and len(starts) == 1 and re.search(r"\b(?:begin\w*|commenc\w*)\b", text, re.I) \
            and not weekday_clash(starts[0], text)[0]:
        return {"date": starts[0].isoformat()}, ""
    if weekly or item.get("from"):
        single = sorted(d for d in printed if issue <= d <= horizon)
        if weekly and single and not reader._RECURS.search(text) and not reader._UNTIL.search(text) \
                and not _DAY_RANGE.search(text) and not back \
                and all(WEEKDAYS[d.weekday()] in weekly and not weekday_clash(d, text)[0] for d in single):
            found = {"date": single[0].isoformat()}
            return ({**found, "dates": [d.isoformat() for d in single]} if len(single) > 1 else found), ""
        keep = [d for d in WEEKDAYS if d in weekly and d in days]
        if keep or back:
            return {"weekly": keep, **({"from": back.isoformat()} if back and back > issue else {})}, ""
        if weekly:
            return None, f"weekly day not printed there: {weekly}"

    several = sorted({d for v in item.get("dates") or [] if (d := as_printed(v, printed)) in printed
                      and issue <= d <= horizon})
    if len(several) > 1 and not any(weekday_clash(d, text)[0] == "printed" for d in several):
        return {"date": several[0].isoformat(), "dates": [d.isoformat() for d in several]}, ""
    when, until = as_printed(item.get("date"), printed), as_printed(item.get("until"), printed)
    ends = {d for m in reader._UNTIL.finditer(text) for d in dates_printed(m[1], issue)}
    if ends:
        until = max(ends)
    if until:
        if until not in printed:
            return None, f"end date {until} not printed there"
        if until < issue:
            return None, f"over ({until})"
        if weekday_clash(until, text)[0] == "printed":
            why, names = weekday_clash(until, text)
            return _no_date(text, why, names), ""
        first = when if when in printed and issue <= when < until else issue
        return {"date": first.isoformat(), "until": until.isoformat()}, ""
    if not when:
        when = several[0] if several else None
    if not when:
        return None, "no date, end date or weekly day"
    # A weekday alone ("this Tuesday") means the one in the week after the newsletter.
    # A timetable's day heading, "Monday 28": the weekday and the day of the month are both printed.
    headed = re.search(rf"(?<!\w){WEEKDAYS[when.weekday()]}\s+{when.day}(?:st|nd|rd|th)?(?![\w:.])", text, re.I)
    if headed and issue <= when <= issue + timedelta(14):
        return {"date": when.isoformat()}, ""
    by_weekday = (not printed and WEEKDAYS[when.weekday()] in days and timedelta(0) <= when - issue <= timedelta(7))
    if not (when in printed or by_weekday):
        return None, f"date {when} not printed there"
    if not issue <= when <= horizon:
        return None, f"over or too far off ({when})"
    clash, names = weekday_clash(when, text)
    if clash:
        return _no_date(text, clash, names), ""
    # "Every Tuesday ... closing date 5th January": the date is not the day of a weekly thing.
    if not weekday_pairs(text)[0] and (regular := days_printed(text)) and len(regular) < 7 \
            and _REGULAR.search(text) \
            and not re.search(r"\b(?:begin\w*|commenc\w*|start\w*|resum\w*)\b", text, re.I):
        return {"weekly": [d for d in WEEKDAYS if d in regular]}, ""
    found = {"date": when.isoformat()}
    if re.search(r"week (?:beginning|commencing|of)", text, re.I):
        found["week"] = True
    return found, ""


def _chosen(item: dict, lines: list[str]) -> tuple[list[str] | None, int, int]:
    try:
        start, end = int(item["start"]), int(item["end"])
    except (KeyError, TypeError, ValueError):
        return None, 0, 0
    if not 1 <= start <= end <= len(lines) or end - start >= reader.LONGEST:
        return None, start, end
    start, end = reader._whole_sentences(lines, start, end)
    return lines[start - 1:end], start, end


def check_item(item: dict, lines: list[str], issue: date, parish: str) -> tuple[dict | None, list[str]]:
    """(card or lotto row, or None; notes on what was dropped)."""
    if not isinstance(item, dict):
        return None, ["not an item"]
    chosen, start, end = _chosen(item, lines)
    if chosen is None:
        return None, [f"bad or over-long line range {start}-{end}"]
    kind = str(item.get("kind", "")).lower()
    if kind not in KINDS:
        return None, [f"unknown kind {kind!r} at {start}"]
    where = f"{parish} {start}-{end}"
    source = {"parish": parish, "newsletter": issue.isoformat(), "lines": chosen}
    notes: list[str] = []

    # A club, place or title that is a heading just above the chosen lines: quote that heading too.
    headings = {_heading_above(value, lines, start) for name in ("title", "place")
                if (value := str(item.get(name) or "").strip()) and not printed_span(value, chosen)}
    if headings := sorted(n for n in headings if n):
        chosen = [lines[n - 1] for n in headings] + chosen
        source["lines"] = chosen

    def field(name: str) -> str:
        value = str(item.get(name) or "").strip()
        found = printed_span(value, chosen)
        if value and not found:
            notes.append(f"{where}: {name} {value!r} not printed there, dropped")
        return found

    title = field("title")
    if not title or len(title) > 80:
        title = _clip(chosen[0])

    if kind == "lotto":
        numbers = field("numbers")
        if len(re.findall(r"\d+", numbers)) < 3:
            return None, [*notes, f"{where}: lotto with no printed numbers"]
        row = {"club": title, "numbers": numbers, "drawn": field("drawn"), "jackpot": field("jackpot"),
               "sources": [source]}
        if drawn := sorted(reader.dates_in(row["drawn"], issue)):
            row["drawn_on"] = drawn[0].isoformat()
        return row, notes

    # The reader's own name for it counts too: "Confessions" may be a picture heading we cannot quote.
    if why := left_out(kind, title, chosen, issue) or left_out(kind, str(item.get("title") or ""), chosen, issue):
        return None, [f"{where}: left out ({why}): {title}"]
    when, why = when_of(item, chosen, issue)
    if when is None and why.startswith(("no date", "date ", "weekly day", "end date")):
        above = _day_heading(lines, start)
        if above:
            with_day = [lines[above - 1], *chosen]
            if above < start - 1 and len(lines[above]) <= 40 and dates_printed(lines[above], issue):
                with_day = [lines[above - 1], lines[above], *chosen]
            again, _ = when_of(item, with_day, issue)
            if again is not None:
                when, chosen = again, with_day
                source["lines"] = chosen
    if when is None and kind == "prayer" and why.startswith("weekly day"):
        # The prayer time is real, the day is not printed beside it: list it and say so.
        notes.append(f"{where}: {why}; listed with no day: {title}")
        when = {"weekly": []}
    if when is None:
        return None, [*notes, f"{where}: {why}: {title}"]
    if kind == "prayer" and "date" in when and "dates" not in when and "until" not in when \
            and not days_printed(" ".join(chosen)) and (above := _day_heading(lines, start)) and start - above <= 6:
        headed = days_printed(lines[above - 1])
        if WEEKDAYS[date.fromisoformat(when["date"]).weekday()] not in headed:
            when, chosen = _no_date(" ".join(chosen), "printed", headed), [lines[above - 1], *chosen]
            source["lines"] = chosen
    if "weekday" in when or "undated" in when:
        notes.append(f"{where}: weekday and date do not agree, date not shown: {title}")
    time_ = field("time")
    if time_ and not re.search(r"\d|noon|midnight|mass|aifreann", time_, re.I):
        time_ = ""
    card = {"group": KINDS[kind], "heading": title, "time": time_, "place": field("place"), **when,
            "sources": [source]}
    if card["group"] == "church" and ("weekly" in card or "monthly" in card) and not re.search("course", title, re.I):
        card["prayer"] = True
    if re.search(r"grave|cemetery|reilig", title, re.I):
        card["graves"] = True
    return card, notes


# ── Cancellations ────────────────────────────────────────────────────────
_SUBJECTS = (r"adoration|adhradh|bingo|rosary|paidr[íi]n|holy hour|devotions?|quiz|morning prayer|prayer group"
             r"|legion of mary|men['’]?s shed|class(?:es)?|cenacle|exposition")
_CANCELLED = re.compile(
    rf"\b(?:no|ní bheidh|níl)\b\s+(?:\w+\s+){{0,3}}?(?P<a>{_SUBJECTS})\b"
    rf"|\b(?P<b>{_SUBJECTS})\b[^.!?]{{0,80}}?\b(?:cancelled|will not (?:take place|be held)|not be held|will not be on)\b",
    re.I)


def _next_day(weekday: str, issue: date) -> date:
    return issue + timedelta((WEEKDAYS.index(weekday) - issue.weekday()) % 7)


def apply_cancellations(cards: list[dict], lines: list[str], issue: date, parish: str) -> tuple[list[dict], list[str]]:
    """Take "No adoration on ..." off this parish's cards. The line is quoted on the card it changes."""
    notes = []
    for number, line in enumerate(lines, 1):
        found = _CANCELLED.search(line)
        if not found or re.search(r"\bif\b|\bm[áa]\b", line, re.I):
            continue  # "if there is a funeral there will be no adoration" cancels nothing by itself
        subject = (found["a"] or found["b"]).lower().rstrip("s")
        sentence = line
        if not re.search(r"[.!?]\W*$", line) and number < len(lines) and lines[number][:1].islower():
            sentence += " " + lines[number]
        about = [c for c in cards if subject in " ".join([c["heading"], *c["sources"][0]["lines"]]).lower()]
        places = [c for c in about if c["place"] and printed_span(c["place"], [sentence])]
        about = places or about
        until = {d for m in reader._UNTIL.finditer(sentence) for d in reader.dates_in(m[1], issue)}
        named = reader.dates_in(sentence, issue)
        for card in about:
            before = json.dumps(card, sort_keys=True)
            off = named or {_next_day(d, issue) for d in reader.weekdays_in(sentence)}
            if "weekly" in card:
                if until:
                    card["from"] = (max(until) + timedelta(1)).isoformat()
                else:
                    if not off and re.search(r"this week", sentence, re.I):
                        off = {_next_day(d, issue) for d in card["weekly"]}
                    off = {d for d in off if WEEKDAYS[d.weekday()] in card["weekly"]}
                    if off:
                        card["off"] = sorted({*card.get("off", []), *(d.isoformat() for d in off)})
                    elif re.search(r"further notice", sentence, re.I):
                        cards = [c for c in cards if c is not card]
                        notes.append(f"{parish} {number}: cancelled, removed: {card['heading']}")
                        continue
            elif "monthly" not in card:
                left = [d for d in card.get("dates") or [card["date"]] if date.fromisoformat(d) not in off]
                if not left:
                    cards = [c for c in cards if c is not card]
                    notes.append(f"{parish} {number}: cancelled, removed: {card['heading']}")
                    continue
                if "dates" in card:
                    card["dates"], card["date"] = left, left[0]
            if json.dumps(card, sort_keys=True) != before:
                notes.append(f"{parish} {number}: cancellation applied to {card['heading']}")
                if line not in card["sources"][0]["lines"]:
                    card["sources"][0]["lines"] = [*card["sources"][0]["lines"], line]
    return cards, notes


def check_answer(answer: dict, lines: list[str], issue: date, parish: str) -> tuple[list[dict], list[dict], list[str]]:
    cards, lotto, notes = [], [], []
    for item in answer.get("events") or []:
        made, said = check_item(item, lines, issue, parish)
        notes += said
        if made:
            (lotto if "numbers" in made else cards).append(made)
    cards, said = apply_cancellations(cards, lines, issue, parish)
    return cards, lotto, notes + said


# ── Repeats ──────────────────────────────────────────────────────────────
_FILLER = {"the", "and", "for", "of", "in", "at", "st", "with", "will", "are", "a", "an", "na", "agus"}


def _words(text: str) -> set[str]:
    return {w.removesuffix("s") for w in re.findall(r"[^\W\d_]{2,}", text.lower().replace("’", "'"))} - _FILLER


def _clock(time_: str) -> str:
    found = re.search(r"(\d{1,2})(?:\s*[.:]\s*(\d\d))?", time_ or "")
    return f"{int(found[1]) % 12}:{found[2] or '00'}" if found else ""


def _days(card: dict) -> tuple:
    if "weekly" in card:
        return ("weekly", tuple(card["weekly"]), card.get("from"), card.get("weekday"))
    if "monthly" in card:
        return ("monthly", tuple(card["monthly"]))
    return ("dated", card.get("until") or "", card.get("date") if not card.get("until") else "")


def _same_occasion(a: dict, b: dict) -> bool:
    """One dated thing under two names or in two groups: a bus to a vigil, a choir's Christmas concert."""
    if "date" not in a or "date" not in b or _days(a) != _days(b) or a.get("prayer") or b.get("prayer"):
        return False
    one_time, two_time = _clock(a["time"]), _clock(b["time"])
    if one_time and two_time and one_time != two_time:
        return False
    at_one_time = bool(one_time) and one_time == two_time
    place_a, place_b = _words(a["place"]), _words(b["place"])
    if place_a and place_b and not place_a & place_b:
        return False
    same_place = bool(place_a & place_b) and len(place_a & place_b) * 2 >= min(len(place_a), len(place_b))
    title_a, title_b = _words(a["heading"]), _words(b["heading"])
    # The very same name, with the time or the place to back it.
    if title_a == title_b and len(title_a) > 1 and (at_one_time or same_place):
        return True
    if not at_one_time:
        return False
    text = lambda c: {"lines": [line for s in c["sources"][:1] for line in s["lines"]]}  # noqa: E731
    shared = len(reader._keywords(text(a)) & reader._keywords(text(b)))
    if len(title_a & title_b) > 1 and len(title_a & title_b) == min(len(title_a), len(title_b)):
        return True
    return same_place and shared >= 2


def same_card(a: dict, b: dict) -> bool:
    if _same_occasion(a, b):
        return True
    if a["group"] != b["group"] or _days(a) != _days(b):
        return False
    one_time, two_time = _clock(a["time"]), _clock(b["time"])
    if one_time and two_time and one_time != two_time:
        return False
    text = lambda c: {"lines": [line for s in c["sources"][:1] for line in s["lines"]]}  # noqa: E731
    one, two = reader._keywords(text(a)), reader._keywords(text(b))
    shared = len(one & two)
    title_a, title_b = _words(a["heading"]), _words(b["heading"])
    place_a, place_b = _words(a["place"]), _words(b["place"])
    same_title = bool(title_a & title_b) and len(title_a & title_b) * 2 >= min(len(title_a), len(title_b))
    if place_a and place_b and not place_a & place_b:
        return False
    if same_title and one_time and one_time == two_time and place_a & place_b:
        return True
    return same_title and shared >= 3 and shared / min(len(one), len(two)) >= 0.5


def fold_days(cards: list[dict]) -> list[dict]:
    """A timetable's "Morning Prayer" under seven day headings is one card with seven days."""
    seen: dict[tuple, dict] = {}
    out = []
    for card in cards:
        # Only the church timetable repeats a thing under day headings. Two pilgrimages are two pilgrimages.
        # Without a printed place, two churches' services could pass for one: leave them apart.
        if card["group"] != "church" or "date" not in card or "until" in card or "week" in card or not card["place"]:
            out.append(card)
            continue
        key = (card["sources"][0]["parish"], card["group"], _norm_title(card["heading"]), _clock(card["time"]), card["place"].lower())
        first = seen.setdefault(key, card)
        if first is card:
            out.append(card)
            continue
        days = sorted({*first.get("dates", [first["date"]]), *card.get("dates", [card["date"]])})
        first["date"] = days[0]
        if len(days) > 1:
            first["dates"] = days
        have = first["sources"][0]["lines"]
        have += [line for line in card["sources"][0]["lines"] if line not in have]
    return out


def _norm_title(text: str) -> str:
    return " ".join(sorted(_words(text)))


def merge(cards: list[dict]) -> list[dict]:
    """One card per thing; the fullest newsletter's words first, the others behind them."""
    merged: list[dict] = []
    for card in sorted(cards, key=lambda c: -sum(map(len, c["sources"][0]["lines"]))):
        for kept in merged:
            if same_card(kept, card):
                for source in card["sources"]:
                    have = next((s for s in kept["sources"] if s["parish"] == source["parish"]), None)
                    if have:
                        have["lines"] += [line for line in source["lines"] if line not in have["lines"]]
                    else:
                        kept["sources"].append(source)
                for name in ("time", "place"):
                    kept[name] = kept[name] or card[name]
                if card.get("dates"):
                    kept["dates"] = sorted({*kept.get("dates", [kept["date"]]), *card["dates"]})
                break
        else:
            merged.append(card)
    order = list(page.GROUPS)
    return sorted(merged, key=lambda c: ([g for g, _ in order].index(c["group"]),
                                         c.get("date") or "9", c["sources"][0]["parish"], c["heading"]))


# ── The list ─────────────────────────────────────────────────────────────
def make_list(answers: dict, newsletters: dict, previous: dict | None = None) -> tuple[dict, list[str]]:
    """``newsletters``: {parish: (lines, issue date)}. ``answers``: {parish: answer or None}."""
    cards, lotto, notes = [], [], []
    for parish, (lines, issue) in sorted(newsletters.items()):
        answer = answers.get(parish)
        if answer is None:
            kept = 0
            if previous and previous.get("newsletters", {}).get(parish) == issue.isoformat():
                for rows, into in ((previous["cards"], cards), (previous["lotto"], lotto)):
                    for row in rows:
                        if own := [s for s in row["sources"] if s["parish"] == parish]:
                            into.append({**row, "sources": own})
                            kept += 1
            notes.append(f"{parish}: NOT READ; {kept} old cards kept, otherwise shown the usual way")
            continue
        found, draws, said = check_answer(answer, lines, issue, parish)
        cards += found
        lotto += draws
        notes += said
    lotto = list({(re.sub(r"\D+", "-", row["numbers"])): row for row in lotto}.values())
    cards = merge(fold_days(cards))
    used = {s["parish"] for row in cards + lotto for s in row["sources"]}
    return {"schema_version": 1, "diocese": "raphoe",
            "newsletters": {k: newsletters[k][1].isoformat() for k in sorted(used)},
            "cards": cards, "lotto": lotto}, notes


# ── Two readers ──────────────────────────────────────────────────────────
# Gemini and Groq each read every newsletter alone. Both go through the same checks; what they
# do not agree on is listed for a person. The combined list is everything either one found;
# where they give one notice different days or times, the first reader's card is shown.
GROQ_ROOM = 12000  # characters in one question: Groq's free minute holds 8,000 tokens, answer included
OVERLAP = 12


def parts(lines: list[str], issue: date) -> list[tuple[int, int]]:
    """Line ranges, each small enough for one Groq question, overlapping by a whole notice."""
    out, first = [], 1
    while True:
        last = len(lines)
        while last - first > 2 * OVERLAP and len(build_prompt(lines, issue, first, last)) > GROQ_ROOM:
            last -= 1
        out.append((first, last))
        if last == len(lines):
            return out
        first = last - OVERLAP + 1


def join_parts(answers: list[dict], ranges: list[tuple[int, int]]) -> dict:
    """One answer from several. An item in an overlap is taken from one side only."""
    events = []
    for n, (answer, (first, last)) in enumerate(zip(answers, ranges)):
        low = 0 if n == 0 else ranges[n - 1][1] - OVERLAP // 2
        high = 10**9 if n == len(ranges) - 1 else last - OVERLAP // 2
        for item in answer.get("events") or []:
            try:
                start = int(item["start"])
            except (KeyError, TypeError, ValueError):
                start = high
            if low < start <= high:
                events.append(item)
    return {"events": events}


def read_alone(readers, lines: list[str], issue: date, split: bool) -> tuple[dict | None, list[dict]]:
    """One reader's answer; one retry for each question. A part not read means not read."""
    ranges = parts(lines, issue) if split else [(1, len(lines))]
    answers, calls = [], []
    for first, last in ranges:
        answer, made = readers.read(build_prompt(lines, issue, first, last), attempts=2)
        calls += made
        if answer is None:
            return None, calls
        answers.append(answer)
    return join_parts(answers, ranges), calls


def _title_match(a: dict, b: dict) -> float:
    one, two = _words(a["heading"]), _words(b["heading"])
    return len(one & two) / min(len(one), len(two)) if one and two else 0.0


def _line_match(a: dict, b: dict) -> float:
    one, two = set(a["sources"][0]["lines"]), set(b["sources"][0]["lines"])
    return len(one & two) / len(one | two)


def _facts(card: dict) -> dict:
    """What a reader would be misled by if it were wrong."""
    found = {"group": card["group"], "days": _days(card), "time": _clock(card["time"])}
    if "weekly" not in card and "monthly" not in card and "until" not in card:
        found["dates"] = card.get("dates") or [card["date"]]
    return found


def differences(a: dict, b: dict) -> list[str]:
    one, two = _facts(a), _facts(b)
    out = [name for name in ("group", "days") if one[name] != two[name]]
    if "days" not in out and one.get("dates") != two.get("dates"):
        out.append("days")
    if one["time"] and two["time"] and one["time"] != two["time"]:
        out.append("time")
    place_a, place_b = _words(a["place"]), _words(b["place"])
    if place_a and place_b and not place_a & place_b:
        out.append("place")
    return out


def pair(a: list[dict], b: list[dict]) -> tuple[list[tuple], list[dict], list[dict]]:
    """One parish's two lists: ([(a, b, what differs)], only in a, only in b)."""
    scored = []
    for i, one in enumerate(a):
        for j, two in enumerate(b):
            lines, title = _line_match(one, two), _title_match(one, two)
            if not lines or (title < 0.5 and lines < 0.5):
                continue
            differ = differences(one, two)
            if title < 0.5 and differ:
                continue  # two things printed close together, not one thing read two ways
            scored.append((-len(differ), title + lines, -i, -j, differ))
    pairs, used_a, used_b = [], set(), set()
    for _, _, i, j, differ in sorted(scored, reverse=True, key=lambda s: (s[0], s[1], s[2], s[3])):
        if -i not in used_a and -j not in used_b:
            used_a.add(-i)
            used_b.add(-j)
            pairs.append((a[-i], b[-j], differ))
    return (pairs, [c for i, c in enumerate(a) if i not in used_a], [c for j, c in enumerate(b) if j not in used_b])


def combine(first: dict, second: dict, newsletters: dict,
            names: tuple[str, str] = ("gemini", "groq")) -> tuple[dict, dict, list[dict]]:
    """(combined list, the same with only what both found, what a person would have to look at)."""
    both, either, lotto, agreed_lotto, check = [], [], [], [], []
    for parish, (lines, issue) in sorted(newsletters.items()):
        made = [check_answer(side.get(parish) or {}, lines, issue, parish) for side in (first, second)]
        one, two = (merge(fold_days(cards)) for cards, _, _ in made)
        pairs, only_one, only_two = pair(one, two)
        for a, b, differ in pairs:
            if differ:
                either.append(a)
                check.append({"parish": parish, "why": "differ on " + ", ".join(differ), names[0]: a, names[1]: b})
                continue
            card = {**a, "time": a["time"] or b["time"], "place": a["place"] or b["place"]}
            both.append(card)
            either.append(card)
        for name, cards in zip(names, (only_one, only_two)):
            either += cards
            check += [{"parish": parish, "why": f"only {name}", name: card} for card in cards]
        rows = [{re.sub(r"\D+", "-", row["numbers"]): row for row in draws} for _, draws, _ in made]
        for key in sorted(set(rows[0]) | set(rows[1])):
            lotto.append(rows[0].get(key) or rows[1][key])
            if key in rows[0] and key in rows[1]:
                agreed_lotto.append(rows[0][key])
            else:
                name = names[0] if key in rows[0] else names[1]
                check.append({"parish": parish, "why": f"only {name}", name: lotto[-1]})

    def as_list(cards: list[dict], draws: list[dict]) -> dict:
        cards = merge(fold_days([json.loads(json.dumps(card)) for card in cards]))
        draws = list({re.sub(r"\D+", "-", row["numbers"]): row for row in draws}.values())
        used = {s["parish"] for row in cards + draws for s in row["sources"]}
        return {"schema_version": 1, "diocese": "raphoe",
                "newsletters": {k: newsletters[k][1].isoformat() for k in sorted(used)},
                "cards": cards, "lotto": draws}

    return as_list(either, lotto), as_list(both, agreed_lotto), check


def _said(row: dict) -> str:
    if "numbers" in row:
        return f"lotto {row['club']} {row['numbers']}"
    day = _days(row)
    when = (", ".join(day[1]) if day[0] == "weekly" else " ".join(day[1]) if day[0] == "monthly"
            else ", ".join(row.get("dates") or [row["date"]]) + (f" until {row['until']}" if "until" in row else ""))
    return f"{row['heading']} | {row['group']} | {when or 'no day'} | {row['time'] or 'no time'} | {row['place'] or 'no place'}"


def disagreements(check: list[dict], names: tuple[str, str] = ("gemini", "groq")) -> str:
    out = [f"# {len(check)} things the two readers do not agree on", ""]
    for item in check:
        out.append(f"- {item['parish']}: {item['why']}")
        out += [f"  - {name}: {_said(item[name])}" for name in names if name in item]
    return "\n".join(out) + "\n"


def read_twice(out: Path, newsletters: dict, saved: dict | None = None) -> dict:
    """{"gemini": {"answers", "calls"}, "groq": {...}}, saved as it goes.

    ``saved`` from a run that stopped: only what was not read is asked for.
    """
    saved = saved or {}
    for name in ("gemini", "groq"):
        readers = reader.Readers()
        setattr(readers, "groq" if name == "gemini" else "gemini", [])
        if not getattr(readers, name):
            raise SystemExit(f"No key for {name}: nothing made.")
        side = saved.setdefault(name, {"answers": {}, "calls": {}})
        for key, (lines, issue) in newsletters.items():
            if side["answers"].get(key) is not None:
                continue
            print(f"{name} {key}: {len(lines)} lines, {issue}", flush=True)
            side["answers"][key], side["calls"][key] = read_alone(readers, lines, issue, name == "groq")
            (out / "answers.json").write_text(json.dumps(saved, ensure_ascii=False, indent=1), encoding="utf-8")
    return saved


def two_readers(out: Path, newsletters: dict, saved: dict) -> int:
    lists = {}
    for name in ("gemini", "groq"):
        side = saved[name]
        lists[name], notes = make_list(side["answers"], newsletters)
        calls = [c for made in side["calls"].values() for c in made]
        report = [f"{name}: {len(lists[name]['cards'])} cards, {len(lists[name]['lotto'])} draws from "
                  f"{sum(a is not None for a in side['answers'].values())} of {len(newsletters)} newsletters; "
                  f"{len(calls)} calls, {sum(c['total'] for c in calls)} tokens", ""]
        report += [f"- {key}: {c['model']} {c['total']} tokens {c['error'][:200]}"
                   for key, made in side["calls"].items() for c in made]
        report += ["", "## Dropped, marked or changed by the checks", ""] + [f"- {note}" for note in notes]
        (out / f"{name}.md").write_text("\n".join(report) + "\n", encoding="utf-8")
        print(report[0])
    lists["combined"], lists["agreed"], check = combine(saved["gemini"]["answers"], saved["groq"]["answers"],
                                                        newsletters)
    for name, data in lists.items():
        page._check(data)
        (out / f"{name}_page.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (out / "disagreements.md").write_text(disagreements(check), encoding="utf-8")
    print(f"combined: {len(lists['combined']['cards'])} cards; both agree on {len(lists['agreed']['cards'])}; "
          f"{len(check)} to look at")
    read = all(any(a is not None for a in saved[n]["answers"].values()) for n in ("gemini", "groq"))
    return 0 if read else 1


def read_newsletters(pages: Path, issues: dict) -> dict:
    out = {}
    for path in sorted(pages.glob("*-ocr.html")):
        key = path.name.removesuffix("-ocr.html")
        if key in issues:
            out[key] = (reader.numbered_lines(path.read_text(encoding="utf-8")), date.fromisoformat(issues[key]))
    return out


def status_issues() -> dict:
    rows = json.loads((ROOT / "parishes/parish_status.json").read_text(encoding="utf-8"))["parishes"]
    return {key: day.isoformat() for key, row in rows.items()
            if row.get("outcome") == "ok" and (day := newsletter_date(row))}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--pages", default=str(ROOT / "docs/parishes/raphoe"))
    ap.add_argument("--issues", help="JSON {parish: YYYY-MM-DD}; default: parish_status.json")
    ap.add_argument("--two", action="store_true", help="Gemini and Groq each read every newsletter; combine")
    ap.add_argument("--resume", help="answers.json from a --two run that stopped: read only what is missing")
    ap.add_argument("--saved", help="answers.json from an earlier run: check again, call nothing")
    ap.add_argument("--previous", default=str(ROOT / "parishes/whats_on" / page.FILE_NAME))
    args = ap.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    issues = json.loads(Path(args.issues).read_text(encoding="utf-8")) if args.issues else status_issues()
    newsletters = read_newsletters(Path(args.pages), issues)
    if args.two:
        earlier = args.saved or args.resume
        saved = json.loads(Path(earlier).read_text(encoding="utf-8")) if earlier else None
        if not args.saved:
            saved = read_twice(out, newsletters, saved)
        return two_readers(out, newsletters, saved)
    calls: dict = {}
    if args.saved:
        saved = json.loads(Path(args.saved).read_text(encoding="utf-8"))
        answers, calls = saved["answers"], saved.get("calls", {})
    else:
        readers = reader.Readers()
        if not (readers.gemini or readers.groq):
            print("No GEMINI_API_KEY or GROQ_API_KEY: nothing made.")
            return 1
        answers = {}
        for key, (lines, issue) in newsletters.items():
            print(f"{key}: {len(lines)} lines, {issue}", flush=True)
            answers[key], calls[key] = readers.read(build_prompt(lines, issue))
            (out / "answers.json").write_text(
                json.dumps({"answers": answers, "calls": calls}, ensure_ascii=False, indent=1), encoding="utf-8")
    previous = page.load(Path(args.previous).parent) if args.previous else None
    data, notes = make_list(answers, newsletters, previous)
    page._check(data)
    (out / "raphoe_page.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    report = [f"{len(data['cards'])} cards, {len(data['lotto'])} draws from "
              f"{sum(a is not None for a in answers.values())} of {len(newsletters)} newsletters", ""]
    report += [f"- {key}: {call['model']} {call['total']} tokens {call['error'][:200]}"
               for key, made in calls.items() for call in made]
    report += ["", "## Dropped, marked or changed by the checks", ""] + [f"- {note}" for note in notes]
    (out / "report.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print(report[0])
    return 0 if any(a is not None for a in answers.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
