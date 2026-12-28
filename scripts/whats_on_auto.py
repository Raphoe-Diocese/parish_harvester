"""PREVIEW, not live: the Raphoe "What's on" card list made from the newsletters by a free reader.

One reading per newsletter. The reader (Gemini, then Groq: scripts/whats_on.py)
answers only with line numbers and the type, day, time and place fields. Every
word shown is cut from the newsletter by this file, and every date, time, place
and lotto number must be printed in the chosen lines or it is dropped and noted.
A parish that could not be read gets no new cards, so the page shows it the
usual way; if its newsletter has not changed, its old cards are kept.

    python scripts/whats_on_auto.py OUT_DIR [--pages DIR] [--issues FILE]
        [--saved answers.json] [--previous raphoe_page.json]

Writes OUT_DIR/raphoe_page.json, answers.json and report.md. Nothing else is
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
def build_prompt(lines: list[str], issue: date) -> str:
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
""" + "\n".join(f"{n} {text}" for n, text in enumerate(lines, 1))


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


def days_printed(text: str) -> set[str]:
    """Weekdays printed, counting "Monday to Friday" and "daily"."""
    if _EVERY_DAY.search(text):
        return set(WEEKDAYS)
    found = reader.weekdays_in(text)
    for m in _DAY_RANGE.finditer(text):
        first, last = WEEKDAYS.index(m[1].lower()), WEEKDAYS.index(m[2].lower())
        found |= {WEEKDAYS[(first + n) % 7] for n in range((last - first) % 7 + 1)}
    return found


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
    if not why and kind in ("community", "church") and reader._SUPPORT_GROUP.search(title):
        why = "support group"
    return why


def _day_heading(lines: list[str], start: int) -> int | None:
    """The day heading above a line in a timetable ("Monday 28")."""
    for number in range(start - 1, max(0, start - 13), -1):
        text = lines[number - 1]
        if len(text) <= 40 and reader.weekdays_in(text):
            return number
    return None


def _clip(line: str) -> str:
    line = line.strip()
    return line if len(line) <= 60 else line[:60].rsplit(" ", 1)[0]


def _iso_in(values, printed: set[date]) -> list[date]:
    return sorted({d for d in map(reader._iso, values or []) if d in printed})


def when_of(item: dict, lines: list[str], issue: date) -> tuple[dict | None, str]:
    """(the card's day fields, '') or (None, why). Only what is printed in ``lines``."""
    text = " \n".join(lines)
    printed = reader.dates_in(text, issue)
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
    back = reader._iso(item.get("from"))
    back = back if back in printed else None
    if weekly or item.get("from"):
        single = sorted(d for d in printed if issue <= d <= horizon)
        if weekly and single and not reader._RECURS.search(text) and not reader._UNTIL.search(text) \
                and not _DAY_RANGE.search(text) and not back:
            found = {"date": single[0].isoformat()}
            return ({**found, "dates": [d.isoformat() for d in single]} if len(single) > 1 else found), ""
        keep = [d for d in WEEKDAYS if d in weekly and d in days]
        if keep or back:
            return {"weekly": keep, **({"from": back.isoformat()} if back and back > issue else {})}, ""
        if weekly:
            return None, f"weekly day not printed there: {weekly}"

    several = [d for d in _iso_in(item.get("dates"), printed) if issue <= d <= horizon]
    if len(several) > 1:
        return {"date": several[0].isoformat(), "dates": [d.isoformat() for d in several]}, ""
    when, until = reader._iso(item.get("date")), reader._iso(item.get("until"))
    ends = {d for m in reader._UNTIL.finditer(text) for d in reader.dates_in(m[1], issue)}
    if ends:
        until = max(ends)
    if until:
        if until not in printed:
            return None, f"end date {until} not printed there"
        if until < issue:
            return None, f"over ({until})"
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

    if why := left_out(kind, title, chosen, issue):
        return None, [f"{where}: left out ({why}): {title}"]
    when, why = when_of(item, chosen, issue)
    if when is None and why.startswith(("no date", "date ", "weekly day", "end date")):
        above = _day_heading(lines, start)
        if above:
            with_day = [lines[above - 1], *chosen]
            again, _ = when_of(item, with_day, issue)
            if again is not None:
                when, chosen = again, with_day
                source["lines"] = chosen
    if when is None:
        return None, [*notes, f"{where}: {why}: {title}"]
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
        if not found:
            continue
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
        return ("weekly", tuple(card["weekly"]), card.get("from"))
    if "monthly" in card:
        return ("monthly", tuple(card["monthly"]))
    return ("dated", card.get("until") or "", card.get("date") if not card.get("until") else "")


def same_card(a: dict, b: dict) -> bool:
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
    cards = merge(cards)
    used = {s["parish"] for row in cards + lotto for s in row["sources"]}
    return {"schema_version": 1, "diocese": "raphoe",
            "newsletters": {k: newsletters[k][1].isoformat() for k in sorted(used)},
            "cards": cards, "lotto": lotto}, notes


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
    ap.add_argument("--saved", help="answers.json from an earlier run: check again, call nothing")
    ap.add_argument("--previous", default=str(ROOT / "parishes/whats_on" / page.FILE_NAME))
    args = ap.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    issues = json.loads(Path(args.issues).read_text(encoding="utf-8")) if args.issues else status_issues()
    newsletters = read_newsletters(Path(args.pages), issues)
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
