"""The "What's on" trial copies and checks; no reader is called here."""
from datetime import date

from scripts import whats_on as w

ISSUE = date(2026, 12, 27)
LINES = [
    "Table Quiz Night",
    "Table Quiz in The Viking House on Tuesday 29th December 2026 at 9.00.",
    "There are over seventy",
    "cribs on display in the church. The display will end on 6 January.",
    "Bingo Tuesday Halla Mhuire at 8:30pm",
    "Beidh tae agus comhrá Dé Domhnaigh 27ú Nollag ag 11.30-1",
    "Sunday 3rd January Mass 10am",
]


def test_words_are_copied_and_dates_must_be_printed():
    answer = {"events": [
        {"start": 1, "end": 2, "date": "2026-12-29", "title": "made up"},
        {"start": 4, "end": 4, "date": "2026-12-27"},
        {"start": 5, "end": 5, "weekly": ["tuesday"]},
        {"start": 6, "end": 6, "date": "2026-12-27"},
        {"start": 1, "end": 2, "date": "2027-01-15"},
    ]}
    good, held = w.verify(answer, LINES, ISSUE, "a")
    assert [e["lines"] for e in good] == [LINES[0:2], LINES[2:4], LINES[4:5], LINES[5:6]]
    assert good[1]["until"] == "2027-01-06"  # found by the code, and the cut sentence made whole
    assert "title" not in good[0]
    assert [h["why"] for h in held] == ["date 2027-01-15 not printed there"]


def test_unaccounted_dated_lines_are_listed():
    answer = {"rejected": [{"start": 7, "end": 7, "reason": "Mass"}]}
    good, _ = w.verify({"events": [{"start": 1, "end": 2, "date": "2026-12-29"}]}, LINES, ISSUE, "a")
    assert [n for n, _ in w.unaccounted(answer, LINES, ISSUE, good)] == [4, 5, 6]


def test_printed_date_forms():
    assert w.dates_in("Friday Jan 1st from 1-2pm", ISSUE) == {date(2027, 1, 1)}
    assert w.dates_in("Dé Luain 4.1.27: Cill Ulta", ISSUE) == {date(2027, 1, 4)}
    assert w.dates_in("the 29th of December at 11.30", ISSUE) == {date(2026, 12, 29)}
    assert w.weekdays_in("Dé Céadaoine agus Déardaoin") == {"wednesday", "thursday"}


def test_same_event_in_two_parishes_is_merged_but_two_quizzes_are_not():
    def event(parish, words):
        return {"parish": parish, "start": 1, "end": 1, "lines": [words], "date": "2026-12-29",
                "until": None, "weekly": []}
    merged = w.merge([
        event("a", "Table Quiz at the Viking House, Kincasslagh on Tuesday, supporting the RNLI."),
        event("b", "Table quiz night in The Viking House Kincasslagh in aid of the RNLI"),
        event("c", "Inver Rowing Club quiz night on Tuesday in The Rising Tide Bar"),
    ])
    assert sorted(len(e["parishes"]) for e in merged) == [1, 2]
