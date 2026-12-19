"""More printed confession date forms, and the confession lines they allow (19 Dec 2026)."""
from datetime import date
import json
from pathlib import Path

import pytest

from scripts import christmas_publisher_schedules as cps

ROOT = Path(__file__).parents[1]
NOW = date(2026, 12, 19)
ALL = {r["key"]: r for r in json.loads((ROOT / "parishes/christmas_publisher_schedules.json").read_text(encoding="utf-8"))}

# Pinned from the sharp pages (200 dpi): (date, venue as printed, clocks) of the confessions added here.
# Not added: holycrossballycahill "Confessions 2-4pm" (only the end time carries pm; the first clock cannot be
# read exactly); tuamparish "December 22nd & 23rd" / "December 24th" (no weekday); carlingfordandomeath and
# stjohnskerry (weekday + day, but no December in the same box).
EXPECTED = {
    "duleek": {("2026-12-24", "St. Cianan's, Duleek", ("10:00", "13:00"))},
    "portarlington": {("2026-12-24", "St. Michael's Church, Portarlington", ("10:30", "11:30"))},
    "oughteragh": {("2026-12-24", "Ballinamore", ("12:00",))},
    "newportburrishoole": {("2026-12-21", "Parish Church, Newport", ("20:00",))},
    "ballinasloe": {("2026-12-21", "St. Michael's Church", ("19:00",))},
    "castlebar": {("2026-12-24", "Parish Church", ("12:00", "15:00"))},
}
PAGE = {"newportburrishoole": 1, "ballinasloe": 1, "castlebar": 2, "duleek": 1, "portarlington": 1, "oughteragh": 2}


def test_added_confessions_are_exactly_the_printed_ones():
    accepted = {r["key"]: r for r in cps.publisher_schedules(NOW, 2026)}
    for key, expected in EXPECTED.items():
        got = {(n["date"], n["venue"], tuple(n["clocks"])) for n in accepted[key]["confessions"]}
        assert expected <= got, key
        for n in accepted[key]["confessions"]:
            assert n["url"].startswith("https://www.parishpress.ie/archive/christmas-2026/"), key
            assert n["url"].endswith(f"{key}-2026-12-13.pdf#page={PAGE[key]}") or n["date"] < "2026-12-21", key
    for key in ("tuamparish", "carlingfordandomeath", "stjohnskerry", "holycrossballycahill"):
        assert "confessions" not in ALL[key]


ACCEPT = [
    ("Monday, Dec 21st at 8pm", "2026-12-21"), ("Monday December 21st", "2026-12-21"), ("Mon. Dec 21", "2026-12-21"),
    ("Penitential Rite (Confessions): Monday, Dec 21st @ 7p.m.", "2026-12-21"),
    ("Monday 21st December", "2026-12-21"), ("Mon 21 Dec", "2026-12-21"), ("Thursday 24th December", "2026-12-24"),
    ("Thurs. Dec 24th", "2026-12-24"), ("Christmas Eve", "2026-12-24"), ("Christmas Eve, 24th December", "2026-12-24"),
    ("12noon on Christmas Eve, 24th December", "2026-12-24"),
    ("Wed 23rd Dec", "2026-12-23"), ("Tues 22nd of December", "2026-12-22"),
]
REJECT = [
    ("Tuesday, Dec 21st", "2026-12-21"), ("Dec 21st", "2026-12-21"), ("21st", "2026-12-21"),
    ("Monday Nov 21st", "2026-12-21"), ("Monday 21st Nov", "2026-12-21"), ("Monday Decade 21st", "2026-12-21"),
    ("Christmas Eve", "2026-12-23"), ("Christmas Eve", "2026-12-25"), ("Wed 23rd", "2026-12-23"),
    ("Tuesday 23rd December", "2026-12-23"), ("Monasterboice Dec 21st", "2026-12-21"),
    ("Monday, Dec 211", "2026-12-21"), ("Thursday 24th", "2026-12-24"),
]


@pytest.mark.parametrize("excerpt,when", ACCEPT)
def test_accepts_printed_forms(excerpt, when):
    assert cps.printed_date_ok(excerpt, date.fromisoformat(when), 2026)


@pytest.mark.parametrize("excerpt,when", REJECT)
def test_rejects_unsafe_forms(excerpt, when):
    assert not cps.printed_date_ok(excerpt, date.fromisoformat(when), 2026)


def test_weekday_and_day_without_month_needs_december_from_the_page():
    wed = date(2026, 12, 23)
    quote = {"quote": "Christmas Schedule December 2026", "page": 1}
    text = "Header. Christmas Schedule December 2026. Wed 23rd"  # the page text the quote must come from
    assert cps.printed_date_ok("Wed 23rd", wed, 2026, quote, 1, text)
    assert not cps.printed_date_ok("Wed 23rd", wed, 2026, quote, 1)  # no page text to check the quote against
    assert not cps.printed_date_ok("Wed 23rd", wed, 2026, quote, 2, text)  # another page
    assert not cps.printed_date_ok("Wed 23rd", wed, 2026, {"quote": "Christmas Schedule 2026", "page": 1}, 1)
    assert not cps.printed_date_ok("Wed 23rd", wed, 2026, {"quote": "A cold Decade", "page": 1}, 1)
    assert not cps.printed_date_ok("Tues 23rd", wed, 2026, quote, 1)  # weekday mismatch
    assert not cps.printed_date_ok("23rd", wed, 2026, quote, 1)  # bare day number
    assert not cps.printed_date_ok("Wed 23rd", wed, 2026, "December", 1)
