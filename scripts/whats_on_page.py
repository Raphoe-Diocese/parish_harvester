"""PREVIEW: the card layout for the Raphoe "What's on" page (27/12/2026).

parishes/whats_on/raphoe_page.json holds one card per event. Its quoted words are
copied from the text versions of the newsletters by this file (by line number),
and each heading, time, place and club name must be printed in those words.

Rebuild the JSON (only while the newsletters are the ones SPEC was read from):
    python scripts/whats_on_page.py --build
The broadcast page and other dioceses do not use any of this.
"""
from __future__ import annotations

import html
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILE_NAME = "raphoe_page.json"
GROUPS = (("community", "Community"), ("church", "Church"), ("trips", "Trips"))
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
_SHORT = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_PARISH = {
    "an": "annagryparish", "ar": "ardara", "gl": "drive-14alaxt4mv", "tc": "drive-1hh7w-ew0v",
    "ra": "drive-1jmslbrliw", "km": "drive-1kna8f6t54", "im": "drive-1m6sogz3de", "br": "drive-1rjeey-ayy",
    "gc": "glencolmcille", "gf": "glenfin-parish", "go": "gort-a-choirce", "hc": "holy-cross-church",
    "in": "inverparish", "kb": "kilbarron", "kc": "kincasslagh", "fa": "naomhfionan",
    "nk": "newtownkilleaparish", "kl": "st-carthas-church-kilcar-f94-h2y5",
    "ky": "st-mary-of-the-visitation-church-killybegs", "se": "steunanscathedral",
    "st": "stranorlarparish", "tw": "tawnawillyparish",
}


# ── What goes on the page ────────────────────────────────────────────────
# (group, heading, time, place, when, sources). Sources: "code:lines;code:lines";
# the first one's words are shown first. Lines are those of the text version.
def _on(day: str, **more) -> dict:
    return {"date": day, **more}


def _each(*days: str, back: str = "", off: tuple = (), once: tuple = (), pdf_heading: str = "") -> dict:
    """``back``: the printed day it starts again. ``off``: printed days it is not on.
    ``once``: (day, note) when the printed time is for that one day only."""
    return {"weekly": list(days), **({"from": back} if back else {}), **({"off": list(off)} if off else {}),
            **({"time_on": {"date": once[0], "note": once[1]}} if once else {}),
            **({"pdf_heading": pdf_heading} if pdf_heading else {})}


SPEC = [
    ("community", "Tae agus Comhrá", "11.30-1", "Teach a'Cheoil", _on("2026-12-27"), "go:@Tae agus+2"),
    ("community", "Live Animal Nativity", "10am to 10pm", "Giblin’s, Lisnenan, Letterkenny",
     _on("2026-12-27", until="2027-01-06"), "tw:170-174"),
    ("community", "Quiz night", "9pm", "Highlands Hotel", _on("2026-12-29"), "gl:@are hosting a quiz+2"),
    ("community", "Table Quiz Night", "9.00 o'clock", "The Viking House, Kincasslagh",
     _on("2026-12-29"), "kc:@Table Quiz+1;tc:@TABLE QUIZ+1"),
    ("community", "Inver Rowing Club are holding a quiz night", "9.30pm", "The Rising Tide", _on("2026-12-29"), "in:110-111"),
    ("community", "Pro-life witness", "1-2pm", "Letterkenny Hospital roundabout", _on("2027-01-01"), "in:108-109"),
    ("community", "Bingo", "8:30pm", "The Bluestack Centre, Drimarone", _on("2027-01-06"), "in:@BLUESTACK+3"),
    ("community", "Quiz", "", "", _on("2027-01-08"), "gf:100-101"),
    ("community", "All groups will start back", "", "Pobail Le Chéile", _on("2027-01-11", week=True), "fa:95-98"),
    ("community", "ALPHA series", "7pm", "Columban Hall, Newtown", _on("2027-01-13"),
     "nk:80-85;im:7-8,@@It is suitable;se:18-21"),
    ("community", "Patient Moving and Handling Training Course", "9.30am – 4pm", "Letterkenny",
     _on("2027-01-19"), "nk:@Family Carers+1"),
    ("community", "Bingo", "8.30PM", "Market Hall", _each("tuesday"), "gl:@Bingo every+1"),
    ("community", "Bingo", "8:30pm", "Halla Mhuire", _each("tuesday"), "gc:@Bingo Tuesday"),
    ("community", "Club Track", "7:00pm to 9:00pm", "", _each("monday", "wednesday"), "gf:80-81"),
    ("community", "Kilmacrenan Men’s Shed", "7:30pm", "Kilmacrenan", _each("tuesday"), "km:119-125"),

    ("church", "Cribs on display", "", "St Eunan’s Church, Raphoe", _on("2026-12-27", until="2027-01-06"),
     "ra:@seventy Cribs+3;fa:@@seventy Cribs-1+2;tw:109;gf:116-117"),
    ("church", "Divine Mercy Holy Hour", "7pm", "Raphoe", _on("2026-12-28"), "ra:15,19-20"),
    ("church", "Holy Hour", "7.30pm", "St Eunan’s Church, Raphoe",
     {"dates": ["2026-12-30", "2026-12-31", "2027-01-01"]},
     "ra:58-61,78-82;tc:73;im:25-26;gf:114-115;fa:@@Thursday 31 December and Friday-1+2;kl:26-29;tw:110-113"),
    ("church", "New Year’s Vigil", "9pm till Midnight", "Ardaghey Chapel", _on("2026-12-31"), "in:60-62,120-121"),
    ("church", "Men’s Rosary", "1.00pm", "Market Square, Letterkenny", _on("2027-01-02"),
     "im:6;nk:25-26;se:16-17"),
    ("church", "EPIPHANY PLAY", "5 pm", "St. Eunan’s Cathedral", _on("2027-01-03"), "se:@EPIPHANY PLAY"),
    ("church", "Confession and Holy Hour", "7:30pm", "Mountcharles", _on("2027-01-08"), "in:83-84"),
    ("church", "Baptism Service", "3pm", "", _on("2027-01-10"), "st:26-27"),
    ("church", "Healing Service", "", "Franciscan Friary Rossnowlagh", _on("2027-02-07"), "kb:104-105"),
    ("church", "Graveyard Sunday", "1:00pm", "", _on("2027-07-04"), "tw:141-142"),
    ("church", "Graveyard Services", "4 pm", "Conwal Graveyard", _on("2027-07-04"), "se:80-81"),
    ("church", "Graveyard Services", "7 pm", "Aughaninshin Graveyard", _on("2027-07-05"), "se:80,82"),
    ("church", "Blessing of the Graves", "", "", _on("2027-07-10"), "nk:76"),
    ("church", "Graveyard Services", "3 pm", "Old Leck Graveyard", _on("2027-07-11"), "se:80,83"),
    ("church", "Graveyard Services", "4 pm", "New Leck Graveyard", _on("2027-07-11"), "se:80,84"),
    ("church", "Graveyard Sunday", "1: 00 pm", "", _on("2027-08-01"), "fa:104,107"),
    ("church", "An Chéad Satharn", "10.15-11.00", "", {"monthly": ["first", "saturday"]}, "go:27"),
    ("church", "Baptismal Preparation course", "", "Parish Centre", {"monthly": ["last", "tuesday"]}, "tw:82"),

    ("church", "Morning Prayer", "8am", "Raphoe", _each(*WEEKDAYS),
     "ra:15-17,21-23,28-30,34-36,39-41,44-46,51-53"),
    ("church", "Legion of Mary", "8pm", "Parochial House", _each("tuesday"), "ra:21,27"),
    ("church", "Legion of Mary Meeting", "10.30 am", "Pastoral Centre", _each("tuesday"), "se:90,93"),
    ("church", "Holy Face Prayer Group", "after 10 am Mass", "", _each("tuesday"), "se:90,92"),
    ("church", "Youth 2000 Prayer Group", "8 pm", "Cathedral", _each("wednesday"), "se:94,96"),
    ("church", "Charismatic Prayer Group", "8 pm", "Conference Room", _each("thursday"), "se:97,99"),
    ("church", "Cenacle", "7:00pm", "Bruckless", _each("sunday"), "br:24,26,@@Church of St Joseph & St Conal, Bruckless"),
    ("church", "ST. ANTHONY’S DEVOTIONS", "7:00pm", "St. Mary’s Church Kincasslagh", _each("wednesday"), "kc:77-80"),
    ("church", "Relic of St Peregrine", "10am", "", _each("friday"), "kl:20-21"),
    ("church", "Paidrín", "6.20 - 6.40 i.n.", "Teach Pobail", _each("tuesday"), "go:51-52"),
    ("church", "PAIDRÍN (CHAPLET) THRÓCAIRE DÉ", "7.00 i.n.", "", _each("tuesday"), "go:54"),
    ("church", "PAIDRÍN NA NAOMHSHACRAIMINTE", "7.00 i.n.", "", _each("sunday"), "go:55"),
    ("church", "Adoration", "6.00pm-7.00pm", "", _each("friday"), "an:27"),
    ("church", "Exposition of the Blessed Sacrament", "10.30am-8pm", "St Crona’s", _each("monday"), "tc:37-38"),
    ("church", "ADHRADH NA NAOMHSHACRAIMINTE", "10.30 r.n - 7.00 i.n.", "", _each("tuesday"), "go:53"),
    # The heading is printed in the newsletter's PDF; the text version has no heading line.
    ("church", "Eucharistic Adoration", "7.30pm - 8.45pm", "Our Lady's Oratory",
     _each("tuesday", pdf_heading="Eucharistic Adoration"), "hc:24"),
    ("church", "Adoration of Blessed Sacrament", "10 am - 1 pm & 6 - 9 pm", "St. Barron’s Oratory",
     _each("wednesday"), "kb:51-53"),
    ("church", "Eucharistic Adoration", "after 10am Mass", "St. Columba’s", _each("monday"), "kc:76"),
    ("church", "Eucharistic Adoration", "11-12 noon", "St. Mary’s", _each("wednesday"), "kc:76"),
    ("church", "Eucharistic Adoration", "10am – 7pm", "Newtown", _each("wednesday", back="2027-01-06", once=("2027-01-06", "earlier finishing time that week")), "nk:56"),
    ("church", "Adoration", "", "Killea", _each("friday", back="2027-01-08"), "nk:57"),
    ("church", "Adoration", "1pm – 6pm", "St. Baithin’s in St. Johnston", _each(), "nk:61"),
    ("church", "Adoration", "10.30am - 10.00pm", "", _each("thursday"), "st:21"),
    ("church", "Eucharistic Adoration", "", "", _each("tuesday", "thursday", back="2027-01-05"), "tw:164-167"),
    ("church", "Adoration", "from 7 p.m. And finishing at 9 p.m.", "Oratory", _each(), "gf:31-34"),
    ("church", "Eucharistic Adoration", "", "Frosses",
     _each("tuesday", off=("2026-12-29",), pdf_heading="Eucharistic Adoration"), "in:97,79"),
    ("church", "Eucharistic Adoration", "", "Ardaghey",
     _each("thursday", back="2027-01-07", pdf_heading="Eucharistic Adoration"), "in:98"),
    ("church", "Eucharistic Adoration", "", "Mountcharles",
     _each("friday", off=("2027-01-01",), pdf_heading="Eucharistic Adoration"), "in:99"),
    ("church", "Adoration", "", "", _each("thursday", back="2027-01-07"), "fa:73-74"),
    ("church", "The Holy Rosary", "before Mass", "",
     _each("tuesday", "wednesday", "thursday", "friday", "sunday"), "an:26"),
    ("church", "The Children’s Rosary", "will resume in January", "", _each(), "tw:168-169"),
    ("church", "Adoration of the Blessed Sacrament", "", "",
     _each(back="2027-01-04"), "ky:48"),
    ("church", "ST. PIUS X ADORATION CHAPEL", "from Sunday 1 pm to Friday at 8 pm", "",
     _each(*WEEKDAYS[:5], "sunday"), "se:62-65"),

    ("trips", "Pilgrimage to Medjugorje", "", "Medjugorje", _on("2027-04-14"),
     "nk:77-79;im:27-29;gc:45-47"),
    ("trips", "Pilgrimage to Medjugorje", "", "Medjugorje", _on("2027-05-05", until_trip="2027-05-12"), "an:41-44"),
    ("trips", "Raphoe Diocesan Pilgrimage to Lourdes", "", "Lourdes", _on("2027-05-24"), "gl:54-65;st:35-40"),
    ("trips", "SAN GIOVANNI AND ALBA ADRIATIC", "", "", _on("2027-05-24"), "tw:120-124"),
    ("trips", "Totus Tuus Pilgrimage to Fatima", "", "Fatima", _on("2027-08-26"),
     "br:80-84;se:28-30;tw:125-126"),
]

# (club, source, numbers, draw date, jackpot): the last three exactly as printed, '' when not printed.
# Clubs that print no numbers are left out. DRAWN_ON is the printed draw date, where one is needed.
LOTTO = [
    ("CLG Ghleann Fhinne", "gf:71-72", "6-4-7-5-1-2-3-8", "Tuesday 8th December",
     "The jackpot next week is €10,000"),
    ("St Naul's", "in:104-105", "1-4-7-2-5-6-3", "13 Nollaig", "jackpot €13,360"),
    ("CLG Chloich Cheann Fhaola", "fa:91-93", "16,8,18,6,21,12", "", "The jackpot is now €3,900"),
    ("Cloughaneely Junior Band", "fa:100-103", "4-7-9-13-14-19", "", "This weeks jackpot €4400"),
]
LOTTO_PRINTED = ("numbers", "drawn", "jackpot")
DRAWN_ON = {"Tuesday 8th December": "2026-12-08"}


def _norm(text: str) -> str:
    return " ".join(text.replace("’", "'").casefold().split())


def printed(phrase: str, card_or_row: dict) -> bool:
    """Is ``phrase`` printed, as one run of words, in one of the quoted newsletters?"""
    return any(_norm(phrase) in _norm(" ".join(s["lines"])) for s in card_or_row["sources"])


def _pick(lines: list[str], spec: str) -> list[str]:
    """"12-14,20" are line numbers. "@words" is the first line holding the words,
    "@words+3" adds the three after it, "@@words-1+2" starts one before and ends two after."""
    out = []
    for part in re.split(r",(?=\d|@)", spec):
        if part.startswith("@"):
            m = re.fullmatch(r"@@?(.*?)(?:-(\d))?(?:\+(\d))?", part)
            at = next((i for i, line in enumerate(lines) if _norm(m[1]) in _norm(line)), None)
            if at is None:
                raise ValueError(f"not found: {m[1]}")
            out += lines[at - int(m[2] or 0):at + int(m[3] or 0) + 1]
        else:
            first, _, last = part.partition("-")
            out += lines[int(first) - 1:int(last or first)]
    return out


def build() -> dict:
    sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
    from enrich_site import WHATS_ON_DIR, _paragraphs

    dates = json.loads((WHATS_ON_DIR / "raphoe.json").read_text(encoding="utf-8"))["newsletters"]
    cache: dict[str, list[str]] = {}
    skipped: set[str] = set()

    def sources(spec: str) -> list[dict]:
        out = []
        for item in spec.split(";"):
            code, lines_spec = item.split(":", 1)
            key = _PARISH[code]
            if key not in cache:
                page = ROOT / "docs" / "parishes" / "raphoe" / f"{key}-ocr.html"
                cache[key] = _paragraphs(page.read_text(encoding="utf-8"), fix=False)
            out.append({"parish": key, "newsletter": dates[key], "lines": _pick(cache[key], lines_spec)})
        return out

    cards, lotto = [], []
    for group, heading, time_, place, when, spec in SPEC:
        card = {"group": group, "heading": heading, "time": time_, "place": place, **when,
                "sources": sources(spec)}
        if group == "church" and ("weekly" in when or "monthly" in when) and "course" not in heading:
            card["prayer"] = True
        if "Grave" in heading:
            card["graves"] = True
        cards.append(card)
    for club, spec, *printed_bits in LOTTO:
        row = {"club": club, **dict(zip(LOTTO_PRINTED, printed_bits)), "sources": sources(spec)}
        if row["drawn"] in DRAWN_ON:
            row["drawn_on"] = DRAWN_ON[row["drawn"]]
        lotto.append(row)
    for row in cards + lotto:
        for field in ("heading", "time", "place", "club", *LOTTO_PRINTED):
            if row.get(field) and row[field] != row.get("pdf_heading") and not printed(row[field], row):
                skipped.add(f"{field} not printed: {row[field]!r}")
    if skipped:
        raise ValueError("\n".join(sorted(skipped)))
    used = {s["parish"] for row in cards + lotto for s in row["sources"]}
    return {"schema_version": 1, "diocese": "raphoe",
            "newsletters": {k: v for k, v in dates.items() if k in used}, "cards": cards, "lotto": lotto}


def load(directory: Path) -> dict | None:
    try:
        data = json.loads((directory / FILE_NAME).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as error:
        print(f"::warning::What's on page list not read: {type(error).__name__}")
        return None
    try:
        _check(data)
    except Exception as error:
        print(f"::warning::What's on page list not read: not in the expected shape ({type(error).__name__}: {error})")
        return None
    return data


def _check(data: dict) -> None:
    """Raise unless every part the page reads is there and in the right form."""
    def need(ok: bool, what: str) -> None:
        if not ok:
            raise ValueError(what)

    need(isinstance(data, dict) and data.get("schema_version") == 1, "schema_version")
    for name, kind in (("newsletters", dict), ("cards", list), ("lotto", list)):
        need(isinstance(data.get(name), kind), name)
    for day in data["newsletters"].values():
        date.fromisoformat(day)
    for row, label in [(c, "heading") for c in data["cards"]] + [(r, "club") for r in data["lotto"]]:
        need(isinstance(row.get(label), str) and bool(row[label]), label)
        need(bool(row["sources"]), "sources")
        for source in row["sources"]:
            need(isinstance(source["parish"], str) and bool(source["lines"])
                 and all(isinstance(line, str) for line in source["lines"]), "source")
            date.fromisoformat(source["newsletter"])
    for card in data["cards"]:
        need(card.get("group") in dict(GROUPS), "group")
        if "weekly" in card:
            need(all(d in WEEKDAYS for d in card["weekly"]), "weekly")
            need(card.get("weekday") is None or card["weekday"] in WEEKDAYS, "weekday")
        elif "monthly" in card:
            need(len(card["monthly"]) == 2, "monthly")
        elif "dates" not in card:
            date.fromisoformat(card["date"])
        for day in [card.get(k) for k in ("date", "until", "until_trip", "from", "drawn_on")] + \
                (card.get("dates") or []) + (card.get("off") or []) + [(card.get("time_on") or {}).get("date")]:
            if day is not None:
                date.fromisoformat(day)
    for row in data["lotto"]:
        if row.get("drawn_on"):
            date.fromisoformat(row["drawn_on"])


# ── Dates ────────────────────────────────────────────────────────────────
def _short(d: date, today: date) -> str:
    year = f" {d.year}" if d.year > today.year + 1 else ""
    return f"{_SHORT[d.weekday()]} {d.day} {_MONTHS[d.month - 1]}{year}"


def _weekdays(days: list[str]) -> str:
    if not days:
        return ""
    if days == [*WEEKDAYS[1:5], "sunday"]:
        return "Tuesday to Friday and Sunday"
    if len(days) == 7:
        return "Every day"
    if days == [*WEEKDAYS[:5], "sunday"]:
        return "Sunday to Friday"
    names = [d.title() + "s" for d in days]
    return " and ".join([", ".join(names[:-1]), names[-1]] if len(names) > 1 else names)


def when(card: dict, today: date) -> tuple[date | None, str] | None:
    """(sort date, words for the day). Date None is a regular item; nothing at all means it is over."""
    if "weekly" in card:
        days = _weekdays(card["weekly"])
        back = card.get("from")
        if back and today < date.fromisoformat(back):
            start = _short(date.fromisoformat(back), today)
            return None, f"{days}, from {start}" if days else f"Resumes {start}"
        if not days:
            if card.get("weekday"):  # a printed weekday whose date could not be trusted
                return None, card["weekday"].title()
            if card.get("undated"):
                return None, ""
            if back:
                return None, f"Resumed {_short(date.fromisoformat(back), today)}"
            return None, "" if "resume" in card.get("time", "") else "Day not printed"
        if off := [_short(d, today) for d in map(date.fromisoformat, card.get("off") or []) if d >= today]:
            days += f", not {' or '.join(off)}"
        return None, days
    if "monthly" in card:
        which, weekday = card["monthly"]
        return None, f"{which.title()} {weekday.title()} of the month"
    if "dates" in card:
        left = [d for d in map(date.fromisoformat, card["dates"]) if d >= today]
        if not left:
            return None
        return left[0], " · ".join(_short(d, today) for d in left)
    first = date.fromisoformat(card["date"])
    if until := card.get("until"):
        end = date.fromisoformat(until)
        return None if today > end else (max(first, today), f"Until {_short(end, today)}")
    if trip := card.get("until_trip"):
        return None if first < today else (first, f"{_short(first, today)} to {_short(date.fromisoformat(trip), today)}")
    if card.get("week"):
        return None if today > first + timedelta(6) else (max(first, today), f"Week of {_short(first, today)}")
    return None if first < today else (first, _short(first, today))


# ── The page ─────────────────────────────────────────────────────────────
STYLE = """<style>
    .wo-filters { display: flex; flex-wrap: wrap; gap: 8px; margin: 0 0 14px; }
    .wo-filters[hidden], .wo-card[hidden], .wo-section[hidden] { display: none; }
    .wo-filters button { font: inherit; font-weight: 700; min-height: 44px; padding: 8px 14px; border-radius: 999px;
                         border: 1px solid #1a6b6b; background: #fff; color: #1a6b6b; cursor: pointer; }
    .wo-filters button[aria-pressed="true"] { background: #1a6b6b; color: #fff; }
    .wo-filters button:focus-visible, .wo-card summary:focus-visible { outline: 3px solid #e0b400; outline-offset: 2px; }
    .wo-card { background: #fff; border: 1px solid #dfe9e7; border-radius: 10px; margin: 0 0 8px; }
    .wo-card > summary { display: block; position: relative; padding: 10px 38px 10px 14px; cursor: pointer; list-style: none; }
    .wo-card > summary::-webkit-details-marker { display: none; }
    .wo-card > summary::after { content: "+"; position: absolute; right: 14px; top: 8px; font-size: 1.4rem; color: #1a6b6b; }
    .wo-card[open] > summary::after { content: "–"; }
    .wo-head { display: block; font-weight: 700; font-size: 1.05rem; line-height: 1.3; }
    .wo-when { display: block; color: #0d5a4f; font-weight: 600; font-size: .92rem; }
    .wo-where { display: block; color: #5b6a75; font-size: .86rem; }
    .wo-body { border-top: 1px solid #e8efee; padding: 4px 14px 10px; overflow-wrap: anywhere; }
    .wo-body blockquote { margin: 6px 0; padding: 0 0 0 10px; border-left: 3px solid #d5e6e3; }
    .wo-body blockquote p { margin: 2px 0; }
    .wo-from { margin: 10px 0 0; font-size: .86rem; color: #44525e; }
    .wo-more > summary { padding: 8px 0 2px; font-size: .88rem; color: #1a6b6b; cursor: pointer; }
    .wo-list { background: #fff; border: 1px solid #dfe9e7; border-radius: 10px; padding: 2px 14px 8px; }
    .wo-list .wo-card { border: 0; border-bottom: 1px solid #e8efee; border-radius: 0; margin: 0; }
    .wo-list .wo-card:last-child { border-bottom: 0; }
    .wo-list h3 { margin: 10px 0 0; font-size: .95rem; color: #0f2f2f; }
    .wo-list .wo-card > summary { padding: 6px 30px 6px 0; min-height: 44px; }
    .wo-list .wo-card > summary::after { right: 2px; top: 6px; }
    .wo-list .wo-head { font-size: .95rem; font-weight: 600; }
    .wo-list .wo-when { font-size: .84rem; font-weight: 400; }
    .wo-list .wo-body { padding: 0 0 8px; border: 0; }
    .wo-list div[hidden] { display: none; }
    .wo-services { display: block; font-size: .88rem; margin: 2px 0; }
    .wo-services span { display: block; padding: 1px 0; }
    #pp-share-here { margin: 18px 0 0; }
    .wo-lotto { background: #fff; border: 1px solid #dfe9e7; border-radius: 10px; padding: 8px 14px; margin: 26px 0 0;
                font-size: .9rem; }
    .wo-lotto h2 { margin: 0 0 4px; font-size: 1.05rem; }
    .wo-lotto ul { margin: 0; padding: 0; list-style: none; }
    .wo-lotto li { padding: 5px 0; border-bottom: 1px solid #e8efee; }
    .wo-lotto li:last-child { border: 0; }
    .wo-lotto li > span, .wo-lotto small { display: block; }
    .wo-lotto small { color: #5b6a75; }
    .wo-numbers { font-size: 1.15rem; font-weight: 700; letter-spacing: .03em; color: #0d5a4f; overflow-wrap: anywhere; }
  </style>
"""
SCRIPT = """<script>(function(){
var bar=document.querySelector('.wo-filters');if(!bar)return;bar.hidden=false;
bar.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;var g=b.dataset.group;
bar.querySelectorAll('button').forEach(function(x){x.setAttribute('aria-pressed',String(x===b))});
document.querySelectorAll('.wo-card').forEach(function(c){c.hidden=g!=='all'&&c.dataset.group!==g});
document.querySelectorAll('.wo-parish').forEach(function(s){s.hidden=!s.querySelector('.wo-card:not([hidden])')});
document.querySelectorAll('.wo-section').forEach(function(s){s.hidden=!s.querySelector('.wo-card:not([hidden])')});
var l=document.querySelector('.wo-lotto');if(l)l.hidden=g!=='all'&&g!=='community'});
})();</script>"""


def _uk(iso: str) -> str:
    return date.fromisoformat(iso).strftime("%d/%m/%Y")


def _quote(source: dict, parish: dict) -> str:
    lines = "".join(f"<p>{html.escape(line)}</p>" for line in source["lines"])
    return (f'<p class="wo-from"><a href="{html.escape(parish["href"])}">{html.escape(parish["name"])}</a> · '
            f'newsletter dated {html.escape(parish["date_uk"])} · <a href="{html.escape(source["url"])}">Source text</a></p>'
            f"<blockquote>{lines}</blockquote>")


def _title(heading: str) -> str:
    """A heading printed all in capitals, in ordinary letters."""
    if heading.isupper():
        heading = heading.capitalize()
        for word in ("st", "pius", "x", "mary", "anthony", "raphoe", "trócaire", "dé", "san", "giovanni", "alba", "adriatic"):
            heading = re.sub(rf"\b{word}(?!\w)", word.title(), heading)
    return heading


def _quotes(card: dict) -> str:
    body = _quote(*card["shown"][0])
    if rest := card["shown"][1:]:
        label = "1 more newsletter" if len(rest) == 1 else f"{len(rest)} more newsletters"
        body += f'<details class="wo-more"><summary>Also in {label}</summary>{"".join(_quote(*s) for s in rest)}</details>'
    if card.get("pdf_heading"):
        link = html.escape(card["shown"][0][1]["href"] + "#panel-pdf")
        body += (f'<p class="wo-from">Heading in the original newsletter: {html.escape(card["pdf_heading"])} · '
                 f'<a href="{link}">Original</a></p>')
    return body


def _time(card: dict, today: date) -> str:
    """The printed time. One printed for a single day says so, and goes once that day is past."""
    time_ = card.get("time") or ""
    if once := card.get("time_on"):
        day = date.fromisoformat(once["date"])
        return f"on {_short(day, today)} {time_} ({once['note']})" if day >= today else ""
    return time_


def _row(card: dict, day: str, today: date) -> str:
    """One line of the adoration and prayer list."""
    facts = " · ".join(x for x in (day, _time(card, today), card.get("place")) if x)
    return (f'<details class="wo-card" data-group="church"><summary><span class="wo-head">{html.escape(_title(card["heading"]))}</span> '
            f'<span class="wo-when">{html.escape(facts)}</span></summary><div class="wo-body">{_quotes(card)}</div></details>')


def _prayer_list(items: list[tuple], today: date) -> str:
    parishes: dict[str, list[str]] = {}
    for _, words, card in items:
        parishes.setdefault(card["shown"][0][1]["name"], []).append(_row(card, words, today))
    return ('<section class="wo-section"><h2>Adoration and prayer</h2><div class="wo-list">'
            + "".join(f'<div class="wo-parish"><h3>{html.escape(name)}</h3>{"".join(rows)}</div>'
                      for name, rows in sorted(parishes.items(), key=lambda kv: kv[0].casefold()))
            + "</div></section>")


def _graves(items: list[tuple], today: date) -> tuple:
    """The summer graveyard services, as one card that lists them."""
    shown: dict[str, tuple[dict, dict]] = {}
    lines = []
    for day, _, card in items:
        for source, parish in card["shown"]:
            have = shown.setdefault(parish["key"], (dict(source, lines=[]), parish))[0]["lines"]
            have += [line for line in source["lines"] if line not in have]
        what = card.get("place") or card["heading"]
        who = card["shown"][0][1]["name"]
        lines.append(f'<span>{html.escape(" · ".join(x for x in (_short(day, today), card.get("time"), what, who) if x))}</span>')
    first, last = items[0][0], items[-1][0]
    words = _short(first, today) + (f" to {_short(last, today)}" if last != first else "")
    return first, words, {"group": "church", "heading": "Graveyard Services", "shown": list(shown.values()),
                          "services": "".join(lines)}


def _card(card: dict, day: str) -> str:
    names = list(dict.fromkeys(p["name"] for _, p in card["shown"]))
    who = " and ".join(names) if len(names) <= 2 else f"{names[0]} and {len(names) - 1} more parishes"
    facts = " · ".join(x for x in (day, card.get("time")) if x)
    where = card.get("place") or ""
    where = f"{where} — {who}" if where and where != who else who
    if services := card.get("services"):  # each line of the list names its own place and parish
        extra = f'<span class="wo-services">{services}</span>'
    else:
        extra = f'<span class="wo-where">{html.escape(where)}</span>'
    return (f'<details class="wo-card" data-group="{card["group"]}"><summary>'
            f'<span class="wo-head">{html.escape(_title(card["heading"]))}</span> '
            + (f'<span class="wo-when">{html.escape(facts)}</span> ' if facts else "")
            + f'{extra}</summary><div class="wo-body">{_quotes(card)}</div></details>')


def _shown(row: dict, covered: dict) -> list[tuple[dict, dict]]:
    """(source with its link, parish) for each parish whose newsletter is still this one."""
    out = []
    for source in row["sources"]:
        if source["parish"] not in covered:
            continue
        parish, cite, _ = covered[source["parish"]]
        dated = next((line for line in source["lines"] if re.search(r"\d", line)), source["lines"][0])
        out.append((dict(source, url=cite(dated) if cite else parish["href"]), parish))
    return out


def _usual(event: dict, today: date) -> tuple[date | None, str, dict]:
    """A card for an item found the usual way (a parish whose newsletter is newer than the list)."""
    text = event["text"].strip("… ")
    heading = text if len(text) <= 60 else text[:60].rsplit(" ", 1)[0] + "…"
    shown = [({"lines": [event["text"]], "url": p.get("url", p["href"])}, p) for p in event["parishes"]]
    day = event.get("date")
    return day, _short(day, today) if day else "", {"group": "community", "heading": heading, "shown": shown}


def _jackpot(row: dict, newsletter: str, today: date) -> str:
    """The printed jackpot, unless it speaks of a week ("this week", "next week") that has passed."""
    jackpot = row.get("jackpot") or ""
    if week := re.search(r"\b(this|next) week", jackpot, re.I):
        start = date.fromisoformat(row.get("drawn_on") or newsletter)
        if today > start + timedelta(7 if week[1].lower() == "next" else 6):
            return ""
    return jackpot


def _lotto_row(row: dict, parish: dict, newsletter: str, today: date) -> str:
    """Numbers, draw date and jackpot as printed. No winners' names."""
    club = row["club"].title() if row["club"].isupper() else row["club"]
    bits = [f'<span class="wo-numbers">{html.escape(row["numbers"])}</span>']
    if row.get("drawn"):
        bits.append(f'<span>Draw: {html.escape(row["drawn"])}</span>')
    if jackpot := _jackpot(row, newsletter, today):
        bits.append(f'<span>{html.escape(jackpot[0].upper() + jackpot[1:])}</span>')
    return (f'<li><strong>{html.escape(club)}</strong>{"".join(bits)}'
            f'<small>newsletter dated {html.escape(parish["date_uk"])} · '
            f'<a href="{html.escape(parish["href"])}">{html.escape(parish["name"])}</a></small></li>')


_LINK = re.compile(r'<a\b[^>]*?\bhref="(?:https?:)?//([^/"?#:]+)[^"]*"[^>]*>', re.I)


def outside_links_in_new_tab(page_html: str) -> str:
    """Every link that leaves parishpress.ie opens in a new tab. Links within the site are left alone."""
    def fix(m: re.Match) -> str:
        host = m[1].lower()
        if host == "parishpress.ie" or host.endswith(".parishpress.ie"):
            return m[0]
        tag = re.sub(r'\s(?:target|rel)="[^"]*"', "", m[0])
        return tag[:-1] + ' target="_blank" rel="noopener">'
    return _LINK.sub(fix, page_html)


def body(data: dict, covered: dict, usual: list[dict], today: date, top: str) -> str:
    """The page under ``top`` (back link, heading and notices). ``usual`` are the other method's items."""
    dated, weekly = [], []
    for card in data["cards"]:
        if not (shown := _shown(card, covered)):
            continue
        if (found := when(card, today)) is None:
            continue
        day, words = found
        (weekly if day is None else dated).append((day, words, dict(card, shown=shown)))
    for event in usual:
        rest = [p for p in event["parishes"] if p["key"] not in covered]
        if not rest:
            continue
        event = dict(event, parishes=rest)  # shared with a parish on the list: the others still show
        day, words, card = _usual(event, today)
        (weekly if day is None else dated).append((day, words, card))
    dated.sort(key=lambda item: item[0])  # stable: the list's own order within a day
    if graves := [item for item in dated if item[2].get("graves")]:
        dated = [item for item in dated if not item[2].get("graves")]
        dated.append(_graves(graves, today))
        dated.sort(key=lambda item: item[0])
    order = {name: n for n, name in enumerate(WEEKDAYS)}
    weekly.sort(key=lambda item: ("monthly" in item[2], min((order[d] for d in item[2].get("weekly") or []), default=7)))
    have = {card["group"] for _, _, card in dated + weekly}
    buttons = "".join(
        f'<button type="button" data-group="{g}" aria-pressed="{str(g == "all").lower()}">{label}</button>'
        for g, label in (("all", "All"), *GROUPS) if g == "all" or g in have)
    out = [top, f'<div class="wo-filters" role="group" aria-label="Show" hidden>{buttons}</div>']
    prayer = [item for item in weekly if item[2].get("prayer")]
    weekly = [item for item in weekly if not item[2].get("prayer")]
    for title, items in (("Coming up", dated), ("Every week", weekly)):
        if items:
            out.append(f'<section class="wo-section"><h2>{title}</h2>'
                       + "".join(_card(card, words) for _, words, card in items) + "</section>")
    if prayer:
        out.append(_prayer_list(prayer, today))
    rows = []
    for row in data["lotto"]:
        for source, parish in _shown(row, covered)[:1]:
            if row.get("numbers"):
                rows.append(_lotto_row(row, parish, source["newsletter"], today))
    if rows:
        out.append(f'<aside class="wo-lotto"><h2>Lotto and club draws</h2><ul>{"".join(rows)}</ul></aside>')
    out.append('<div id="pp-share-here"></div>')  # share.js puts its button here, not floating over entries
    return "".join(out) + SCRIPT


if __name__ == "__main__":
    if "--build" in sys.argv:
        sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
        target = ROOT / "parishes" / "whats_on" / FILE_NAME
        made = build()
        target.write_text(json.dumps(made, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"{len(made['cards'])} cards, {len(made['lotto'])} draws -> {target}")
