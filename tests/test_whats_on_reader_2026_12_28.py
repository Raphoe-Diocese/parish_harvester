"""The small AI reader for "What's on": it only points, and nothing it says is shown unless the newsletter prints it (28/12/2026).

No test asks a real reader: its answers are written here by hand. All names are invented."""
import json
import os
import subprocess
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import whats_on_cards as cards
from scripts import whats_on_notices as notices
from scripts import whats_on_reader as reader

pymupdf = pytest.importorskip("pymupdf")

ISSUE = date(2026, 12, 27)  # a Sunday
TODAY = date(2026, 12, 28)


def _found(*boxes):
    """The notices of a PDF with these boxes of print."""
    doc = pymupdf.open()
    page = doc.new_page(width=900, height=1400)
    top = 40
    for box in boxes:
        for n, line in enumerate([box] if isinstance(box, str) else box):
            page.insert_text((30, top), line, fontsize=10, fontname="hebo" if n == 0 else "helv")
            top += 12
        top += 60
    with tempfile.TemporaryDirectory() as folder:
        doc.save(f"{folder}/a.pdf")
        return notices.pdf_notices(f"{folder}/a.pdf")


PAPER = [
    ["PARISH OFFICE", "Open Monday to Friday 10am to 1pm."],
    ["TABLE QUIZ", "In the Village Hall on Friday 8th January at 8pm. Tables of four, 40 euro."],
    ["VILLAGE HALL THIS WEEK", "Monday: Bowls 8pm", "Wednesday: Yoga with Quill 7pm", "Thursday: Whist 9pm"],
    ["ADORATION", "Every Tuesday from 10am to 6pm in the Oratory."],
    ["Mass Intentions", "Sunday 11am: John & Mary Plume (Anniversary)"],
]


def _box(found, word):
    return next(n for n, b in enumerate(reader.boxes(found), 1) if word in " ".join(b))


def _made(found, answer, issue=ISSUE, today=TODAY):
    return cards.build({"a": (issue, found)}, today, gated=True, answers={"a": answer})


def _when(made):
    return {c["heading"]: {k: v for k, v in c["when"].items() if k != "shown"} for c in made}


def test_each_thing_in_a_timetable_gets_its_own_card_and_day():
    found = _found(*PAPER)
    n, q, a = (_box(found, w) for w in ("Bowls", "TABLE QUIZ", "ADORATION"))
    made = _made(found, f"""{q} | TABLE QUIZ | Friday 8th January at 8pm | 2027-01-08
{n} | Bowls | Monday + 8pm | every monday
{n} | Yoga with Quill | Wednesday + 7pm | every wednesday
{n} | Whist | Thursday + 9pm | every thursday
{a} | ADORATION | Every Tuesday from 10am to 6pm | every tuesday""")
    assert _when(made) == {"TABLE QUIZ": {"date": "2027-01-08"}, "Bowls": {"weekly": ["monday"]}, "Yoga with Quill": {"weekly": ["wednesday"]},
                           "Whist": {"weekly": ["thursday"]}, "ADORATION": {"weekly": ["tuesday"]}}
    assert {c["heading"]: c["time"] for c in made}["Whist"] == "9pm"


def test_what_is_not_printed_is_never_shown():
    found = _found(*PAPER)
    q = _box(found, "TABLE QUIZ")
    made = _made(found, f"{q} | Tractor Run | Friday 8th January at 8pm | 2027-01-08\n{q} | TABLE QUIZ | Friday 8th January at 8pm | 2027-01-08")
    assert list(_when(made)) == ["TABLE QUIZ"]


@pytest.mark.parametrize("quote, day", [
    ("Friday 8th January at 8pm", "2027-01-15"),  # another Friday than the one printed
    ("Friday 8th January at 8pm", "2027-02-08"),
    ("Friday 15th January at 8pm", "2027-01-15"),  # words that are not in the newsletter
    ("Friday 8th January at 8pm", "every friday,saturday"),
    ("Friday 8th January at 8pm", "?"),
])
def test_a_day_the_print_does_not_bear_out_is_not_shown(quote, day):
    found = _found(*PAPER)
    made = _made(found, f"{_box(found, 'TABLE QUIZ')} | TABLE QUIZ | {quote} | {day}")
    assert [c["heading"] for c in made] == ["TABLE QUIZ"] and "note" in made[0]["when"] and not made[0]["time"]


def test_the_wrong_box_number_does_no_harm():
    found = _found(*PAPER)
    made = _made(found, "1 | TABLE QUIZ | Friday 8th January at 8pm | 2027-01-08")
    assert _when(made) == {"TABLE QUIZ": {"date": "2027-01-08"}} and "Village Hall" in " ".join(made[0]["lines"])


def test_a_day_is_not_borrowed_across_another_days_heading():
    found = _found(["Tuesday 29th December"], ["Legion of Mary meeting, 10.30am in the Centre"], ["Wednesday 30th December"], ["Prayer Group, 8pm in the Centre"])
    n = _box(found, "Prayer Group")
    assert "note" in _made(found, f"{n} | Prayer Group | Tuesday 29th December + 8pm | 2026-12-29")[0]["when"]
    assert _when(_made(found, f"{n} | Prayer Group | Wednesday 30th December + 8pm | 2026-12-30"))["Prayer Group"] == {"date": "2026-12-30"}


@pytest.mark.parametrize("say, quote, about, when", [
    ("2027-01-11..2027-01-13", "11th - 13th January", "", {"date": "2027-01-11", "until": "2027-01-13"}),
    ("2027-01-11,2027-01-12,2027-01-13", "11th-13th January 2027", "", {"date": "2027-01-11", "until": "2027-01-13"}),
    ("2027-03-26", "Good Friday + 3pm", "", {"date": "2027-03-26"}),
    ("2026-12-25", "Lá Nollag + 11.15 r.n.", "", None),
    ("monthly first friday", "first Friday of the month", "", {"monthly": "first friday"}),
    ("monthly first friday", "every Friday", "", {"note": reader.SEE}),
    ("every day", "Monday to Friday 10am", "", {"note": reader.SEE}),
    ("every monday,tuesday,wednesday,thursday,friday", "Monday to Friday 10am", "", {"weekly": ["monday", "tuesday", "wednesday", "thursday", "friday"]}),
    ("2027-06-11", "Friday 11th 7.30pm", "Cemetery Masses June 2027", {"date": "2027-06-11"}),
    ("2027-06-11", "Friday 11th 7.30pm", "Cemetery Masses", {"note": reader.SEE}),
    ("2026-12-26", "Saturday 26th December 10am", "", None),  # over
    ("2027-01-15", "Thursday 15th January", "", {"note": "the day and the date printed do not match"}),  # it is a Friday
    ("2027-01-05,2027-01-12,2027-01-19", "on three Tuesdays from 5th January", "", {"date": "2027-01-05"}),
    ("2027-02-31", "31st February", "", {"note": reader.SEE}),
    ("every tuesday", "first Tuesday of every month at 8pm", "", {"monthly": "first tuesday"}),
    ("every tuesday", "every second Tuesday at 8pm", "", {"note": reader.SEE}),
    ("every tuesday", "Tuesdays fortnightly", "", {"note": reader.SEE}),
    ("every tuesday", "Every Tuesday until 15th December", "", None),  # over
    ("every tuesday", "Tuesdays in February at 8pm", "", {"note": reader.SEE}),
    ("every sunday", "each Sunday in Advent", "", {"note": reader.SEE}),  # Advent is over
    ("every sunday", "9.05am", "Sunday 31st January, Mass 9.30am. Rosary 9.05am", {"note": reader.SEE}),  # one Sunday, not every one
    ("2027-01-01", "Friday week at 8pm", "", {"note": reader.SEE}),
    ("2027-01-08", "Friday week at 8pm", "", {"date": "2027-01-08"}),
    ("2027-01-04", "8pm", "Entries by 4th January. Doors open 8pm.", {"note": reader.SEE}),
    ("2027-01-08", "Friday 8th January. Names by Monday 4th January", "", {"date": "2027-01-08"}),
    ("2027-01-03", "before Sunday 9.30am Mass", "", {"date": "2027-01-03"}),
    ("2027-01-11", "week beginning 11th January", "", {"note": reader.SEE}),
    ("2026-12-31", "Wed 30 Thu 31 + 6.30pm", "", {"note": reader.SEE}),  # the head of two columns
    ("2026-12-31,2027-01-01", "11.30 on New Year's Eve and conclude at 12.05 on New Year's Day", "", {"date": "2026-12-31"}),
    ("2027-12-26", "St. Stephen's Day at 11am", "", None),  # the one just gone, not next year's
    ("2027-01-01", "12.30pm", "New Year's Day Swim, 12.30pm", {"date": "2027-01-01"}),  # the day is in its name
    ("2026-12-31", "11:30pm", "A ceremony will begin at 11:30pm on New Year's Eve and conclude at 12:05am on New Year's Day", {"date": "2026-12-31"}),
    ("2026-12-31", "8pm", "New Year's Eve dance. New Year's Day swim. 8pm", {"note": reader.SEE}),  # which of the two?
    ("2027-07-17", "Saturday 17th July at 5pm", "Graveyard Masses 2027", {"date": "2027-07-17"}),
    ("2026-12-31", "Thu 31 Dec 3pm", "", {"date": "2026-12-31"}),
    ("every wednesday,thursday", "Weds and Thu 7pm", "", {"weekly": ["wednesday", "thursday"]}),
])
def test_the_day(say, quote, about, when):
    assert reader.day_of(say, quote, about, ISSUE, TODAY) == when


def _one(boxes, word, line):
    """The day shown for one thing the reader pointed at; '?' when the card sends people to the notice."""
    found = _found(*boxes)
    made = _made(found, f"{_box(found, word)} | {line}")
    return next(iter(_when(made[:1]).values())) if made and "note" not in made[0]["when"] else "?"


def test_a_day_of_the_notice_above_is_not_borrowed():
    quiz = ["TABLE QUIZ", "In the Village Hall on Friday 8th January at 8pm. All welcome."]
    assert _one([quiz, ["BINGO IN THE HALL", "Thursday nights at 8.30pm. All welcome."]], "BINGO", "BINGO IN THE HALL | Friday 8th January at 8pm | 2027-01-08") == "?"
    assert _one([["YOGA CLASS", "Every Wednesday 7pm in the Centre."], quiz], "YOGA", "YOGA CLASS | Friday 8th January | 2027-01-08") == "?"


def test_a_column_of_days_beside_a_column_of_events_is_a_guess():
    boxes = [["1st January:", "4th January:", "7th January:"], ["Family fun day", "Wedding fair", "Adoration resumes in the Oratory"]]
    assert _one(boxes, "Adoration", "Adoration in the Oratory | 4th January | 2027-01-04") == "?"


def test_in_a_timetable_a_day_stands_over_its_things():
    week = [["Monday 4th January", "8 am", "Tuesday 5th January", "8 am", "Legion of Mary meeting 10.30 am in the Centre", "Wednesday 6th January", "8 am", "10 am"]]
    assert _one(week, "Legion", "Legion of Mary meeting | Wednesday 6th January + 10.30 am | 2027-01-06") == "?"
    assert _one(week, "Legion", "Legion of Mary meeting | Tuesday 5th January + 10.30 am | 2027-01-05") == {"date": "2027-01-05"}
    table = [["Sunday 3rd January"], ["11am Mass", "6pm Mass", "9.30am Mass", "5.45pm Adoration"]]  # the hours go down: other days have begun
    assert _one(table, "Adoration", "Adoration | Sunday 3rd January + 5.45pm | 2027-01-03") == "?"
    assert _one([["Sunday 9.30am", "Prayer Service", "Tuesday 10am"]], "Prayer", "Prayer Service | Sunday 9.30am | every sunday") == "?"


def test_an_hour_under_one_day_is_not_the_next_days():
    list_ = [["6th December", "7pm Evening Prayer", "13th December", "Children's Mass at noon", "7pm Advent Song, with the school choir", "20th December", "7pm Carols by candlelight"]]
    found = _found(*list_)
    made = _made(found, "1 | Advent Song | 7pm + 20th December | 2026-12-20", date(2026, 11, 29), date(2026, 11, 30))
    assert "note" in made[0]["when"] and "20th" not in " ".join(made[0]["lines"])  # nor is the day we turned down printed under its name
    made = _made(found, "1 | Advent Song | 13th December + 7pm | 2026-12-13", date(2026, 11, 29), date(2026, 11, 30))
    assert made[0]["when"]["date"] == "2026-12-13"


def test_a_line_that_names_the_church_settles_it():
    boxes = [["ADORATION", "OAKHILL: Monday 5pm to 6pm", "OAKHILL: Tuesday 8pm to 9pm", "ELMFIELD: Wednesday 8pm to 9pm"]]
    assert _one(boxes, "ADORATION", "Adoration, Elmfield | Wednesday 8pm to 9pm | every wednesday") == {"weekly": ["wednesday"]}


@pytest.mark.parametrize("notice, day, more", [
    (["YOGA WITH QUILL", "Tuesdays 7pm in the hall. Starting back on Tuesday 12th January."], "tuesday", {"from": "2027-01-12"}),
    (["CARD DRIVE", "Every Friday at 8.30pm. No cards on Friday 1st January."], "friday", {"but": True}),
    (["ADORATION", "Each Thursday from 10am to 12 noon in the Oratory. (Resumes February 2027)"], "thursday", {"but": True}),
    (["BINGO", "Every Friday at 8.30pm in the hall. New envelopes for 2027 from 3rd January."], "friday", {}),
])
def test_a_weekly_thing_says_when_it_begins_or_is_off(notice, day, more):
    from scripts import whats_on_page as page
    found = _found(notice)
    (card,) = _made(found, f"1 | {notice[0]} | {notice[1].split('.')[0]} | every {day}")
    assert card["when"] == {"weekly": [day], **more}
    words = page.day_words(card, TODAY)[1]
    assert words.startswith(f"{day.title()}s") and ("from" in words) == ("from" in more) and ("read the notice" in words) == ("but" in more)


def test_one_thing_on_several_days_is_one_card():
    found = _found(["ADORATION", "Monday 10am to 11am in the Oratory", "Friday 7pm to 8pm in the Oratory"])
    (card,) = _made(found, "1 | Adoration in the Oratory | Monday 10am to 11am | every monday\n1 | Adoration in the Oratory | Friday 7pm to 8pm | every friday")
    assert card["when"] == {"weekly": ["monday", "friday"]} and not card["time"] and "Friday 7pm" in " ".join(card["lines"])


def _words(boxes, word, line):
    found = _found(*boxes)
    (card,) = _made(found, f"{_box(found, word)} | {line}")
    return card["lines"]


def test_out_of_a_weeks_masses_only_its_own_line_is_shown():
    week = [["Sunday 27th December", "11am Quill Plume, Fern Road", "Monday 28th December", "10am Ivy Plume", "Thursday 31st December", "10am", "5pm New Year's Eve Sunset Service", "Friday 1st January", "12 noon Joe Plume"]]
    assert _words(week, "Sunset", "New Year's Eve Sunset Service | Thursday 31st December + 5pm | 2026-12-31") == ["Thursday 31st December", "5pm New Year's Eve Sunset Service"]


def test_a_day_that_stands_apart_is_shown_where_it_stands():
    cribs = [["NOVENA OF THE CRIBS", "3 pm each day"], ["Wed 30 Dec: Fernhill (St. Ivy's)", "Thu 31 Dec: Oakhill (St. Quill's)"], ["The office is closed on Thursday 31st December."]]
    assert _words(cribs, "CRIBS", "Novena of the Cribs, Oakhill | Thu 31 Dec + 3 pm each day | 2026-12-31") == ["NOVENA OF THE CRIBS", "3 pm each day", "Thu 31 Dec: Oakhill (St. Quill's)"]
    shows = [["LIVE MUSIC", "The Quill Band", "Friday 19 February 8pm"], ["The Plume Band sings the old songs.", "Saturday 20 March 8pm"]]
    assert "19 February" not in " ".join(_words(shows, "Plume", "The Plume Band | Saturday 20 March + 8pm | 2027-03-20"))


def test_who_reads_and_who_does_the_flowers_is_not_the_events():
    box = [["Liturgy Reader: Quill Plume", "Church Flower Rota: Ivy Plume", "NEW YEAR GATHERING", "Thursday 31st December at 11pm in the church. All welcome."]]
    assert _words(box, "GATHERING", "New Year Gathering | Thursday 31st December at 11pm | 2026-12-31") == ["NEW YEAR GATHERING", "Thursday 31st December at 11pm in the church. All welcome."]
    assert _words([["TUESDAY: Line Dance 5.45pm in the hall; Closed AA"]], "Line", "Line Dance | TUESDAY + 5.45pm | every tuesday") == ["TUESDAY: Line Dance 5.45pm in the hall"]


def test_a_card_with_no_day_that_only_says_its_heading_again_is_left_out():
    found = _found(["Painting for Wellness", "www.example.com"], ["Baking for Beginners", "Starts in the new year. Ring the centre to book a place."])
    made = _made(found, "1 | Painting for Wellness | ? | ?\n2 | Baking for Beginners | ? | ?")
    assert [c["heading"] for c in made] == ["Baking for Beginners"]


def test_easter_and_the_days_that_hang_on_it():
    assert [reader.easter(y).isoformat() for y in (2025, 2026, 2027, 2028)] == ["2025-04-20", "2026-04-05", "2027-03-28", "2028-04-16"]


def test_a_day_in_the_notice_itself_counts_when_the_reader_gives_no_words_for_it():
    found = _found(*PAPER)
    n = _box(found, "TABLE QUIZ")
    assert _when(_made(found, f"{n} | TABLE QUIZ | ? | 2027-01-08")) == {"TABLE QUIZ": {"date": "2027-01-08"}}
    assert "note" in _made(found, f"{n} | TABLE QUIZ | ? | 2027-01-09")[0]["when"]


@pytest.mark.parametrize("name, text", [
    ("Al Anon Family Group", "Al Anon Family Group meets every Monday"), ("GA meeting", "GA meeting every Monday 8pm"), ("AA Open Meeting", "AA Open Meeting, Friday 8pm"),
    ("Monday meeting", "Monday meeting of Gamblers Anonymous at 8pm."), ("Bereavement support group", "Bereavement support group, Tuesday 7pm"),
    ("Vigil Mass", "Vigil Mass Saturday 7pm"), ("Parish Pastoral Council", "Parish Pastoral Council, Tuesday 8pm"), ("Confessions", "Confessions Saturday 6pm"),
    ("Parish Council Meeting", "Parish Council Meeting Tuesday 8pm"), ("Finance Meeting", "Finance Meeting Tuesday 8pm"), ("Safety Committee Meeting", "Safety Committee Meeting"),
    ("Sacrament of Baptism", "Sacrament of Baptism, first Saturday 12 noon"), ("Dates for your Diary", "Dates for your Diary: 12th January"), ("Preparation meeting obligatory", "Preparation meeting obligatory for the parents"),
    ("New Servers", "New Servers Please be in the church at 10:30am. Quill Plume, Ivy Plume"), ("Altar Society", "Altar Society: January, Team 2"),
    ("Adoration for Quill Plume", "Adoration for Quill Plume, late of Fern Road, Friday 7pm."), ("Family programme", "Family programme for those affected by substance misuse."),
    ("Communion Service", "Communion Service Monday 10am"), ("Morning Prayer with Communion", "Morning Prayer with Communion, Tuesday 10am"),
])
def test_what_frank_wants_left_out(name, text):
    assert reader.owner_leaves_out(name, text)


@pytest.mark.parametrize("name, text", [
    ("Bingo", "Bingo on Monday 8pm in the hall. AA meeting next door."), ("Children's Mass and carols", "Children's Mass and carols, Thursday 5pm"),
    ("Service of Reconciliation", "Service of Reconciliation, Monday 7.30pm"), ("NA PIARSAIGH juvenile training", "NA PIARSAIGH juvenile training Friday 6pm"),
    ("Parish Pastoral Council", "Parish Pastoral Council, Tuesday 8pm. All are welcome."), ("Pilates, Fernhill Community Council", "Pilates, Fernhill Community Council, Tuesday"), ("Baptism information evening", "Baptism information evening, Tuesday 8pm"),
    ("Adoration for Vocations", "Adoration for Vocations, Friday 7pm."), ("Fundraising Committee Table Quiz", "Fundraising Committee Table Quiz, Friday"),
])
def test_what_stays(name, text):
    assert not reader.owner_leaves_out(name, text)


def test_owners_rules_hold_for_the_reader_too():
    found = _found(["AL-ANON meeting", "Every Monday at 8pm in the Centre"], ["Parish Draw", "Sunday 3rd January at 1pm"], ["New Year Mass", "Friday 1st January at 11am"],
                   ["Healing Mass", "Friday 8th January at 7.30pm. All welcome."])
    made = _made(found, "1 | AL-ANON meeting | Every Monday at 8pm | every monday\n2 | Parish Draw | Sunday 3rd January at 1pm | 2027-01-03\n"
                        "3 | New Year Mass | Friday 1st January at 11am | 2027-01-01\n4 | Healing Mass | Friday 8th January at 7.30pm | 2027-01-08")
    assert [c["heading"] for c in made] == ["Healing Mass"]


def test_no_names_of_the_dead_no_phone_numbers_and_no_emails_are_sent():
    found = _found(["COFFEE MORNING", "Tuesday 5th January 10am. Ring Quill on 087 000 0000 or quill@example.com"], ["Sunday 11am: John & Mary Plume (Anniversary)"])
    asked = reader.question(reader.boxes(found), ISSUE)
    assert "COFFEE MORNING" in asked and "Sunday 27 December 2026" in asked
    assert "Plume" not in asked and "000 0000" not in asked and "example.com" not in asked


def test_nobody_prayed_for_is_named_on_a_card():
    found = _found(["Monday 4th January", "10am Quill & Ivy Plume, Fern Road", "Tuesday 5th January", "7pm Novena, Joe & Mary Plume and his wife Ann"])
    (card,) = _made(found, "1 | Novena | Tuesday 5th January + 7pm | 2027-01-05")
    assert "Plume" not in card["heading"] + " ".join(card["lines"]) and card["when"]["date"] == "2027-01-05"
    found = _found(["FIRST FRIDAY", "Friday 8th January 7pm Mass for Quill Plume followed by Adoration in the Oratory"])
    (card,) = _made(found, "1 | Mass for Quill Plume followed by Adoration | Friday 8th January 7pm | 2027-01-08")
    assert "Plume" not in card["heading"] + " ".join(card["lines"])
    found = _found(["Weekday Masses", "Tuesday 7.00pm: Novena Joseph Plume", "Wednesday 10.00am"])  # a name straight after it
    (card,) = _made(found, "1 | Novena Joseph Plume | Tuesday 7.00pm | every tuesday")
    assert card["heading"] == "Novena" and "Plume" not in " ".join(card["lines"])
    found = _found(["7pm Mass", "Penitential Service in Fernhill Church", "Saturday 9th January 6.30pm", "* Joseph Plume and his son Tom, Fern Road", "* Mary Plume, Oak Road"])
    (card,) = _made(found, "1 | Penitential Service | Saturday 9th January 6.30pm | 2027-01-09")
    assert "Plume" not in " ".join(card["lines"]) and "Fernhill Church" in " ".join(card["lines"])


@pytest.mark.parametrize("text, people", [
    ("Novena Joseph Plume", 1), ("John & Mary Plume", 1), ("Pádraig Plume, Fern Road", 1), ("Contact Mary Plume 087", 0), ("Fr Joseph Plume", 0), ("Sts Mary & Peter Fernhill", 0),
    ("Legion of Mary First Saturday", 0), ("St Joseph Church", 0), ("Mary Mother of God", 0), ("the Birth of Mary God Our Father", 0), ("Adoration Edward Street", 0), ("Peter Street and Oliver Plunkett Park", 0),
])
def test_a_person_is_told_from_a_place_and_from_a_saint(text, people):
    assert len(reader._persons(text)) == people


def test_a_heading_holds_only_printed_words():
    found = _found(*PAPER)
    (card,) = _made(found, f"{_box(found, 'TABLE QUIZ')} | TABLE QUIZ Village Hall Tables Cancelled | Friday 8th January at 8pm | 2027-01-08")
    assert "ancelled" not in card["heading"]


def test_a_churchs_name_alone_says_what_it_is_for_or_is_left_out():
    found = _found(["EUCHARISTIC ADORATION", "St Quill's Church: Mondays 11am to 12 noon"], ["PARISH OFFICE", "St Ivy's Church: Tuesdays 11am to 12 noon"])
    made = _made(found, f"{_box(found, 'Quill')} | St Quill's Church | Mondays 11am to 12 noon | every monday\n{_box(found, 'Ivy')} | St Ivy's Church | Tuesdays 11am to 12 noon | every tuesday")
    assert [c["heading"].upper().startswith("EUCHARISTIC ADORATION") for c in made] == [True]


def test_without_an_answer_that_can_be_used_the_rules_make_the_cards():
    found = _found(*PAPER)
    rules = cards.build({"a": (ISSUE, found)}, TODAY, gated=True)
    assert rules
    for answer in (None, "", "I can't help with that.", "3 | Tractor Run | ? | ?"):
        assert _when(_made(found, answer)) == _when(rules)


def test_an_odd_line_costs_only_itself():
    assert reader.rows('1 box | 27 | Table Quiz | Friday 8pm | 2027-01-08\n2. 9 | Yoga | Tues 7pm | every tuesday\n[4] Bowls / Monday 8pm / every monday\nHere are the events:\n9 M\n| 12 | "Whist" | ? | ?') == [
        (27, "Table Quiz", "Friday 8pm", "2027-01-08"), (9, "Yoga", "Tues 7pm", "every tuesday"), (4, "Bowls", "Monday 8pm", "every monday"), (12, "Whist", "?", "?")]


def test_a_reader_that_corrects_itself_is_taken_at_its_last_word():
    assert reader.rows("3 | Remembrance | ? | ?\nWait, that line does not count. Corrected list:\n4 | Bowls | ? | ?") == [(4, "Bowls", "?", "?")]
    assert reader.rows("4 | Bowls | ? | ?\nCorrection: box 1 is only a website.") == [(4, "Bowls", "?", "?")]


# ── Attacks: what three reviewers tried (29/12/2026). "note" is "see the notice", None is no card ──
def _shown(notice, name, quote, say, issue=ISSUE, today=TODAY):
    """" / " between the lines of a notice, " // " between two notices."""
    made = cards.build({"a": (issue, _found(*(box.split(" / ") for box in notice.split(" // "))))}, today, gated=True, answers={"a": f"1 | {name} | {quote} | {say}"})
    if not made:
        return None, ""
    when = {k: v for k, v in made[0]["when"].items() if k != "shown"}
    return "note" if "note" in when else when["date"] if set(when) == {"date"} else when, " ".join([made[0]["heading"], *made[0]["lines"]])


@pytest.mark.parametrize("notice, name, quote, say, shown", [
    ("BINGO / There will be no bingo on Friday 1st January.", "Bingo", "Friday 1st January", "2027-01-01", "note"),
    ("BINGO / No Bingo on Friday 1st January.", "Bingo", "Friday 1st January", "2027-01-01", "note"),
    ("ADORATION / No Adoration on Thursday 31st December.", "Adoration", "Thursday 31st December", "2026-12-31", "note"),
    ("TABLE QUIZ / The Table Quiz on Friday 8th January is cancelled.", "Table Quiz", "Friday 8th January", "2027-01-08", "note"),
    ("TABLE QUIZ / Friday 8th January 8pm in the Hall. / This has been cancelled.", "Table Quiz", "Friday 8th January 8pm", "2027-01-08", "note"),
    ("TABLE QUIZ / The quiz will not go ahead on Friday 8th January.", "Table Quiz", "Friday 8th January", "2027-01-08", "note"),
    ("TABLE QUIZ / The quiz of Friday 8th January is postponed.", "Table Quiz", "Friday 8th January", "2027-01-08", "note"),
    ("TABLE QUIZ / The quiz on Friday 8th January has been called off.", "Table Quiz", "Friday 8th January", "2027-01-08", "note"),
    ("TABLE QUIZ / Friday 8th January CANCELLED, now Friday 15th January 8pm.", "Table Quiz", "Friday 8th January", "2027-01-08", "note"),
    ("TABLE QUIZ / The quiz has moved from Friday 8th January to Friday 15th January.", "Table Quiz", "Friday 8th January", "2027-01-08", "note"),
    ("TABLE QUIZ / The quiz has moved from Friday 8th January to Friday 15th January.", "Table Quiz", "Friday 15th January", "2027-01-15", "2027-01-15"),
    ("BINGO / Bingo moves from Friday to Saturday 9th January at 8pm.", "Bingo", "Friday 8pm", "every friday", "note"),
    ("PARTY / Due to the match on 10th January we are postponing the party until 17th January.", "Party", "17th January", "2027-01-17", "2027-01-17"),
    ("COFFEE MORNING / Friday 8th January 11am. No charge, all welcome.", "Coffee Morning", "Friday 8th January 11am", "2027-01-08", "2027-01-08"),
    ("CONCERT / Friday 8th January 8pm. There will be no Mass that evening.", "Concert", "Friday 8th January 8pm", "2027-01-08", "2027-01-08"),
    ("ACTIVE AGE / Yoga on Wednesday 6th January at 11am. No monthly meeting until 13th January.", "Yoga", "Wednesday 6th January at 11am", "2027-01-06", "2027-01-06"),
    *((f"BINGO / Friday 8th January 8pm.{more}", "Bingo", "Friday 8th January 8pm", "2027-01-08", "note") for more in (
        " / Due to the forecast it will now be on the following week.", " / Unfortunately we have had to pull the plug on this one.", " Put back to a later date.", " / Now not taking place.", " CANCELLED", " / CANCELLED.",
        " / Cancelled due to the weather.", " / Please note: now postponed.", " / Regretfully this has been cancelled.", " / Bingo is cancelled.")),
    ("BINGO / No bingo this Friday, 1st January.", "Bingo", "Friday, 1st January", "2027-01-01", "note"),
    ("COFFEE MORNING / The coffee morning on Friday 8th January will not now happen.", "Coffee Morning", "Friday 8th January", "2027-01-08", "note"),
    ("TABLE QUIZ / Friday 8th January - OFF due to illness. New date to follow.", "Table Quiz", "Friday 8th January", "2027-01-08", "note"),
    ("CARD DRIVE / Friday 8th January at 8pm is deferred.", "Card Drive", "Friday 8th January at 8pm", "2027-01-08", "note"),
    ("YOUTH DISCO / Friday 8th January changed to Friday 15th January.", "Youth Disco", "Friday 8th January", "2027-01-08", "note"),
    ("BINGO - CANCELLED / Friday 8th January 8pm", "Bingo", "Friday 8th January 8pm", "2027-01-08", "note"),
    ("BINGO / Friday 8th January 8pm (Cancelled)", "Bingo", "Friday 8th January 8pm", "2027-01-08", "note"),
])
def test_something_called_off_or_moved_is_not_shown_on_its_old_day(notice, name, quote, say, shown):
    assert _shown(notice, name, quote, say)[0] == shown


BUT, HOLY, ADORE = {"weekly": ["thursday"], "but": True}, ("Holy Hour", "Thursday 31st December 7pm", "2026-12-31"), ("Adoration", "Every Thursday 10am", "every thursday")


@pytest.mark.parametrize("notice, about, shown, told", [
    ("HOLY HOUR / Thursday 31st December 7pm // Please note: there is no Holy Hour this week.", HOLY, "note", "there is no Holy Hour this week"),
    ("HOLY HOUR / Thursday 31st December 7pm // There will be no Holy Hour on Thursday 31st December.", HOLY, "note", "There will be no Holy Hour"),
    ("HOLY HOUR / Thursday 31st December 7pm // No Holy Hour until Friday 8th January.", HOLY, "note", "No Holy Hour until"),
    ("HOLY HOUR / Thursday 31st December 7pm // There was no Holy Hour on Thursday 24th December.", HOLY, "2026-12-31", ""),
    ("HOLY HOUR / Thursday 31st December 7pm // No Holy Hour on Thursday 24th December, postponed until Thursday 31st December.", HOLY, "2026-12-31", ""),
    ("HOLY HOUR / Thursday 31st December 7pm // No Holy Hour on Thursday 7th January. Back in February.", HOLY, "2026-12-31", ""),
    ("HOLY HOUR / Thursday 31st December 7pm // There is no charge for the Holy Hour tea this week.", HOLY, "2026-12-31", ""),
    ("ADORATION / Every Thursday 10am // Please note: There will be NO Adoration in any of our churches this coming week.", ADORE, BUT, "NO Adoration in any of our churches"),
    ("ADORATION / Every Thursday 10am // There will be no morning Mass or Eucharistic Adoration on Thursday 31st December.", ADORE, BUT, "no morning Mass or Eucharistic Adoration"),
    ("ADORATION / Every Thursday 10am // Thurs 31st December / No Adoration. / Fri 1st January", ADORE, BUT, "Thurs 31st December No Adoration."),
    ("ADORATION / Every Thursday 10am // Adoration is cancelled this Thursday.", ADORE, BUT, "Adoration is cancelled"),
    ("ADORATION / Every Thursday 10am // The adoration closed on Thursday 17th December and resumes on Thursday 7th January.", ADORE, {"weekly": ["thursday"], "from": "2027-01-07"}, "resumes on Thursday 7th January"),
    ("Every Thursday 10am: rota for the Adoration, names to the sacristy. // Adoration: - No Adoration on Thursday. / ....................", ADORE, BUT, "No Adoration on Thursday."),
    ("ADORATION IN OAKHILL / Every Thursday 10am // Adoration has taken a break for the Christmas and will resume again on Thursday 7th January.", ("Adoration in Oakhill", *ADORE[1:]), {"weekly": ["thursday"], "from": "2027-01-07"}, "resume again"),
    ("ADORATION IN OAKHILL / Every Thursday 10am // Adoration resumes on Monday 11th January.", ("Adoration in Oakhill", *ADORE[1:]), {"weekly": ["thursday"]}, ""),
    ("ADORATION / Every Thursday 10am // No Adoration on Monday.", ADORE, {"weekly": ["thursday"]}, ""),
    ("ADORATION / Every Thursday 10am // There will be no evening Adoration this Thursday.", ADORE, {"weekly": ["thursday"]}, ""),
    ("ADORATION / Every Thursday 10am // There was no Adoration on Thursday 24th December.", ADORE, {"weekly": ["thursday"]}, ""),
    ("ADORATION IN OAKHILL CHURCH / Every Thursday 10am // No Adoration in Fernhill until the New Year.", ("Adoration in Oakhill Church", *ADORE[1:]), {"weekly": ["thursday"]}, ""),
    ("ADORATION IN OAKHILL CHURCH / Every Thursday 10am // No Adoration in Oakhill until the New Year.", ("Adoration in Oakhill Church", *ADORE[1:]), BUT, "No Adoration in Oakhill"),
])
def test_what_another_notice_calls_off_is_told_on_the_card(notice, about, shown, told):
    """In 9 of 444 newsletters that Christmas week the card said "every Thursday" and another box "no Adoration this week"."""
    when, words = _shown(notice, *about)
    assert when == shown and told in words and (told or "no" not in words.lower().split())


PLAIN = {"weekly": ["monday"]}


@pytest.mark.parametrize("another, shown", [
    *((words, {**PLAIN, "but": True}) for words in (
        "CENTRE NEWS / Fernhill Parish Centre will be closed from 24th December and will reopen on Monday 4th January.", "NOTICE / Fernhill Parish Centre closed until further notice.",
        "There will be no classes in the Parish Centre over Christmas.", "All classes in the Parish Centre are cancelled this week.", "The Monday evening class is cancelled.", "No Yoga this week.",
        "There will be no Yoga class on Monday 28th December.", "Yoga is cancelled this week.", "Please note Yoga will not take place next Monday.", "No Yoga or Pilates until January.")),
    ("Yoga will be back on Monday 11th January.", {**PLAIN, "from": "2027-01-11"}), ("Fernhill Yoga returns on Friday 8th January.", {**PLAIN, "from": "2027-01-08"}),
    *((words, PLAIN) for words in (
        "There will be no Yoga Teacher Training this week.", "No Yoga mats will be provided from next week, please bring your own.", "Chair Yoga in Oakhill is cancelled this week.",
        "Children's Yoga on Saturdays is cancelled until February.", "No Yoga in Oakhill Hall this week.", "Yoga was cancelled on Monday 21st December.", "The Parish Centre was closed on Monday 21st December.",
        "The Parish Office is closed until Monday 4th January.", "Oakhill Hall is closed until Monday 4th January.")),
])
def test_only_what_is_really_about_it_is_told(another, shown):
    assert _shown(f"YOGA / Mondays at 7pm in Fernhill Parish Centre. // {another}", "Yoga", "Mondays at 7pm", "every monday")[0] == shown


@pytest.mark.parametrize("notice, about, shown", [
    ("YOGA / Every Thursday 10am in the Parish Centre. // The Parish Centre will reopen on Monday 4th January 2027.", "Yoga", BUT),
    ("YOGA / Every Thursday 10am in the Parish Centre. // The Parish Office and Parish Centre remain closed until Monday 4th January.", "Yoga", BUT),
    ("FERNHILL BINGO / Every Thursday 10am in FCC. // FERNHILL COMMUNITY CENTRE / The centre will be closed until Tuesday 5th January.", "Fernhill Bingo", BUT),
    ("The Parish Centre will reopen on Monday 4th January. / WHAT'S ON IN THE CENTRE? / Every Thursday 10am: YOGA", "Yoga", {"weekly": ["thursday"], "from": "2027-01-04"}),
    ("YOGA / Every Thursday 10am in the Parish Centre. // The Community Hall is closed until Monday 4th January.", "Yoga", {"weekly": ["thursday"]}),
    ("YOGA / Every Thursday 10am in the Parish Centre. // The Parish Centre was closed until Monday 21st December.", "Yoga", {"weekly": ["thursday"]}),
])
def test_a_weekly_thing_in_a_hall_that_is_closed_for_now_says_so(notice, about, shown):
    when, words = _shown(notice, about, "Every Thursday 10am", "every thursday")
    assert when == shown and ("January" in words) == (len(shown) > 1)


def test_a_day_under_a_saints_name_heads_what_is_printed_under_it():
    """In a week's timetable the next day's heading can stand at the foot of the box above."""
    week = "Monday 28th December / 10am Mass // Tuesday 29th December / Legion of Mary ~ 10.30 am in the Centre / Wednesday 30th December ~ St. Olaf, bishop // 8 am 10 am / 7 pm / 8 pm ~ Youth Prayer Group in the Cathedral // Thursday 31st December / 10am Mass"
    assert _shown(week, "Youth Prayer Group", "Wednesday 30th December + 8 pm", "2026-12-30")[0] == "2026-12-30"


@pytest.mark.parametrize("notice, name, quote, say, shown", [
    ("ACTIVE AGE / Meets on the 1st and 3rd Monday of each month at 2pm.", "Active Age", "Monday of each month at 2pm", "every monday", {"monthly": "1st & 3rd monday"}),
    ("ACTIVE AGE / 2nd Tuesday of the month, 2pm.", "Active Age", "Tuesday of the month, 2pm", "every tuesday", {"monthly": "2nd tuesday"}),
    ("CARDS / 1st and 3rd Monday 8pm.", "Cards", "Monday 8pm", "every monday", {"monthly": "1st & 3rd monday"}),
    ("CARDS / 2nd & 4th Monday of the month, 8pm.", "Cards", "2nd & 4th Monday of the month, 8pm", "monthly second monday", {"monthly": "2nd & 4th monday"}),
    ("CARDS / Mondays (1st & 3rd of the month) 8pm.", "Cards", "Mondays 8pm", "every monday", "note"),
    ("CARDS / Mondays 8pm, every other week.", "Cards", "Mondays 8pm", "every monday", "note"),
    ("CARDS / Meets once a month on a Monday at 8pm.", "Cards", "Monday at 8pm", "every monday", "note"),
    ("CARDS / Monthly meeting, Monday 8pm.", "Cards", "Monday 8pm", "every monday", "note"),
    ("BINGO / Fridays 8pm until the 18th December.", "Bingo", "Fridays 8pm", "every friday", None),
    ("BINGO / Bingo has finished for the season. It was on Fridays at 8pm.", "Bingo", "Fridays at 8pm", "every friday", "note"),
    ("BINGO / Last bingo of the season was Thursday 17th December. Thursdays 8pm.", "Bingo", "Thursdays 8pm", "every thursday", "note"),
    ("BINGO / Thursdays 8pm. / Now on Christmas holidays.", "Bingo", "Thursdays 8pm", "every thursday", {"weekly": ["thursday"], "but": True}),
    ("BINGO / Fridays 8pm. Will resume after Christmas.", "Bingo", "Fridays 8pm", "every friday", {"weekly": ["friday"], "but": True}),
    ("BINGO / Fridays 8pm. Taking a break for January.", "Bingo", "Fridays 8pm", "every friday", {"weekly": ["friday"], "but": True}),
    ("BINGO / Fridays 8pm. Resumes Friday 15th January.", "Bingo", "Fridays 8pm", "every friday", {"weekly": ["friday"], "from": "2027-01-15"}),
    ("BINGO / Fridays 8pm. Resumes Sunday 11 January 2026.", "Bingo", "Fridays 8pm", "every friday", {"weekly": ["friday"], "but": True}),  # last year's date
    ("ADORATION / Wednesdays 6pm. Adoration resumes: St. Olaf's: Thurs. 14 January.", "Adoration", "Wednesdays 6pm", "every wednesday", {"weekly": ["wednesday"], "from": "2027-01-14"}),
    ("BINGO / Every Thursday 8pm. No Bingo New Year's Eve.", "Bingo", "Every Thursday 8pm", "every thursday", {"weekly": ["thursday"], "but": True}),
    ("YOUTH CLUB / Fridays 7pm during school term.", "Youth Club", "Fridays 7pm", "every friday", {"weekly": ["friday"], "but": True}),
    ("WALKING CLUB / Thursdays 7pm during summer.", "Walking Club", "Thursdays 7pm", "every thursday", "note"),
    ("YOGA / Tuesdays 7pm, starting 2nd week of January.", "Yoga", "Tuesdays 7pm", "every tuesday", {"weekly": ["tuesday"], "but": True}),
    ("YOGA / Tuesdays 7pm, classes begin in January.", "Yoga", "Tuesdays 7pm", "every tuesday", {"weekly": ["tuesday"], "but": True}),
    ("ADORATION / Every Friday 9am to 10am. First Friday Mass 7pm.", "Adoration", "Every Friday 9am to 10am", "every friday", {"weekly": ["friday"]}),
    *((f"SET DANCING / Fridays 8pm{more}", "Set Dancing", "Fridays 8pm", "every friday", shown) for more, shown in (
        (", last Friday only.", "note"), (", every 2nd week.", "note"), (". Meets twice monthly.", "note"), (" (weeks 1 and 3).", "note"), (" in Lent.", "note"), (". It has been discontinued.", "note"),
        (". Our final session was before Christmas.", "note"), (". The course is now complete.", "note"), (". Suspended until further notice.", "note"), (" up to Christmas.", None),
        *((more, {"weekly": ["friday"], "but": True}) for more in (". We are off for January.", ". Back in February.", ". Closed for the festive season.", ". No session 1 January.", ", apart from bank holidays.", ". None for the month of January.")),
        (". First class 15th January.", {"weekly": ["friday"], "from": "2027-01-15"}), (". New six week course starts 5th February.", {"weekly": ["friday"], "from": "2027-02-05"}))),
    ("COMMUNITY CHALLENGE / 8-Week Training Programme 4th January 2027 | 7pm Sports Park. Every Monday & / Wednesday @ 7pm sharp. The 5K takes place on Friday 5th March 2027.", "Community Challenge training programme",
     "Every Monday & Wednesday @ 7pm sharp", "every monday,wednesday", {"weekly": ["monday", "wednesday"], "from": "2027-01-04"}),
    ("LOCAL HISTORY / A series of six Tuesday evening lectures on the old roads. / Topics include maps and bridges. / Given by Dr Quill, the course runs from / 19 January to 2 March 2027, from 7pm-9.30pm.", "Local History",
     "Tuesday evening lectures + from 7pm-9.30pm", "every tuesday", {"weekly": ["tuesday"], "from": "2027-01-19"}),
    ("MOVE WELL / Thursdays at 2 p.m. Easy fitness for older people. Build strength with chair-based routines. / Enjoy a cup of tea after. €10 per week. Will resume on Thursday 14 / January", "Move Well",
     "Thursdays at 2 p.m.", "every thursday", {"weekly": ["thursday"], "from": "2027-01-14"}),
    ("CIRCLE OF LIGHT / From the 11th December to early January the churchyard is open every day from 6pm to 8pm. Carol singing.", "Circle of Light carol singing", "every day from 6pm to 8pm", "every day",
     {"weekly": ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"], "but": True}),
    ("ADORATION / The Adoration Chapel will be closed from Wednesday 23rd December and will reopen on Monday, 4th January. / Adoration on Sunday in St Olaf's Church will continue as normal.", "Adoration in St Olaf's Church",
     "Adoration on Sunday in St Olaf's Church will continue as normal", "every sunday", {"weekly": ["sunday"]}),
    ("Contact Quill: 01 2345678 / Relax Yoga: Thursday 7.00pm - 8.00pm. / T.L.C. / We return with our wool and needles on / Wednesday 6th January", "Relax Yoga", "Thursday 7.00pm - 8.00pm", "every thursday", {"weekly": ["thursday"]}),
    *((f"YOGA / Mondays at 7pm in Fernhill Hall. {more}", "Yoga", "Mondays at 7pm", "every monday", {"weekly": ["monday"], **also}) for more, also in (
        ("Yoga continues as usual. No Yoga on Monday 11th January.", {"but": True}), ("Yoga continues as usual. No class on Monday 4th January.", {"but": True}), ("/ PILATES / 10-week course from 18th January, Mondays 8pm.", {}),
        ("Our 6-week Art course starts Thursday 14th January.", {}), ("The Youth Club resumes on Friday 15th January.", {}), ("Bowls resumes Monday 18th January.", {}), ("The class resumes on Monday 18th January.", {"from": "2027-01-18"}))),
    ("YOGA / Thursday 7.00pm - 8.00pm. / Classes resume on Monday 4th January.", "Yoga", "Thursday 7.00pm - 8.00pm", "every thursday", {"weekly": ["thursday"], "from": "2027-01-04"}),
    ("SET DANCING / Fridays in November and December, 8pm.", "Set Dancing", "Fridays in November and December, 8pm", "every friday", "note"),
    ("SENIORS CLUB / The first Friday of each month, 2pm.", "Seniors Club", "Friday of each month, 2pm", "every friday", {"monthly": "first friday"}),
    ("DROP IN / Monday - Friday 10am to 1pm.", "Drop In", "Monday - Friday 10am to 1pm", "every monday,tuesday,wednesday,thursday,friday", {"weekly": ["monday", "tuesday", "wednesday", "thursday", "friday"]}),
])
def test_a_weekly_thing_is_only_weekly_when_the_notice_says_no_more(notice, name, quote, say, shown):
    assert _shown(notice, name, quote, say)[0] == shown


@pytest.mark.parametrize("notice, name, quote, say, shown", [
    ("BINGO NIGHT / A week from Friday at 8pm in the Hall.", "Bingo Night", "Friday at 8pm", "2027-01-01", "note"),
    ("BINGO / Friday week, 8pm in the Hall.", "Bingo", "Friday week, 8pm", "2027-01-01", "note"),
    ("BINGO / Friday of next week at 8pm in the Hall.", "Bingo", "Friday of next week at 8pm", "2027-01-01", "note"),
    ("CONCERT / Tickets on sale from Monday 4th January. Concert on 12th February.", "Concert", "Monday 4th January", "2027-01-04", "note"),
    ("CONCERT / Friday 8th January 8pm. Tickets on sale from Monday 4th January.", "Concert", "Friday 8th January 8pm", "2027-01-08", "2027-01-08"),
    ("PANTOMIME / Booking opens Monday 4th January at the box office.", "Pantomime", "Monday 4th January", "2027-01-04", "note"),
    ("PILGRIMAGE TO KNOCK / Bookings close on Friday 8th January.", "Pilgrimage to Knock", "Friday 8th January", "2027-01-08", "note"),
    ("PILGRIMAGE TO KNOCK / Names to be given in no later than Friday 8th January.", "Pilgrimage to Knock", "Friday 8th January", "2027-01-08", "note"),
    ("PILGRIMAGE / Leaving Friday 8th January. Bookings close on Monday 4th January.", "Pilgrimage", "Friday 8th January", "2027-01-08", "2027-01-08"),
    ("ART COMPETITION / Entries to be returned by Friday 15th January.", "Art Competition", "Friday 15th January", "2027-01-15", "note"),
    ("ART COMPETITION / Entries due Friday 15th January.", "Art Competition", "Friday 15th January", "2027-01-15", "note"),
    ("ART COMPETITION / Closing date is Friday 15th January.", "Art Competition", "Friday 15th January", "2027-01-15", "note"),
    ("CAMINO / Deposit of 100 euro due on or before 15th January.", "Camino", "15th January", "2027-01-15", "note"),
    ("YOGA / Register before Monday 11th January. Classes Wednesdays 7pm.", "Yoga", "Monday 11th January", "2027-01-11", "note"),
    ("SCHOOL ENROLMENT / Forms must be in by Friday 15th January.", "School Enrolment", "Friday 15th January", "2027-01-15", "note"),
    ("LOURDES PILGRIMAGE / Option 1: 8 - 13 July. Option 2: 7 - 14 July.", "Lourdes Pilgrimage", "8 - 13 July + 7 - 14 July", "2027-07-07,2027-07-08,2027-07-13,2027-07-14", "note"),
    ("LOURDES PILGRIMAGE / 8 - 13 July, 5 nights.", "Lourdes Pilgrimage", "8 - 13 July", "2027-07-08,2027-07-13", {"date": "2027-07-08", "until": "2027-07-13"}),
    ("COFFEE MORNING / Thank you all who came on Saturday 19th December. Next one Saturday 30th January.", "Coffee Morning", "Saturday 19th December", "2027-12-19", "note"),
    ("COFFEE MORNING / Before Christmas we met. On Friday 8th January we meet again at 11am.", "Coffee Morning", "Friday 8th January", "2027-01-08", "2027-01-08"),
    ("CARD DRIVE / Tomorrow (Monday) at 8pm.", "Card Drive", "Tomorrow (Monday) at 8pm", "2027-01-04", "note"),
    ("WALK / Meet by the bridge, Friday 8th January 2pm.", "Walk", "Friday 8th January 2pm", "2027-01-08", "2027-01-08"),
    *((f"DINNER DANCE / {words}", "Dinner Dance", "Friday 8th January", "2027-01-08", "note") for words in (
        "Final payment Friday 8th January.", "Closing Friday 8th January.", "Tickets available from Friday 8th January at the shop.", "RSVP Friday 8th January.", "Applications accepted up to Friday 8th January.",
        "Applications close Friday 8th January.", "Places must be confirmed Friday 8th January.", "Tables to register Friday 8th January. Date to follow.", "Sponsorship cards to be returned on Friday 8th January.",
        "Booking line open Friday 8th January.", "Saturday 30th January 8pm. / Ticket sales begin Friday 8th January in the shop.")),
    ("WOMEN'S CHRISTMAS DINNER / Nollaig na mBan, 7pm in the Fernhill Arms.", "Women's Christmas Dinner", "Nollaig na mBan, 7pm", "2027-01-06", "2027-01-06"),
    ("TABLE QUIZ / Friday 8th January 2026 at 8pm.", "Table Quiz", "Friday 8th January 2026 at 8pm", "2027-01-08", "2027-01-08"),  # last year's number, printed out of habit
    ("TABLE QUIZ / Friday 9th January at 8pm.", "Table Quiz", "Friday 9th January at 8pm", "2027-01-09", "note"),  # there is no such day
    # the day of the thing above, or of the one below
    ("QUIZ / Friday 8th January // COFFEE MORNING / All welcome, tea and scones.", "Coffee Morning", "Friday 8th January", "2027-01-08", "note"),
    ("CONCERT / Friday 8th January 3pm. // SALE OF WORK / Date to be announced.", "Sale of Work", "Friday 8th January 3pm", "2027-01-08", None),
    ("SALE OF WORK / More details soon. // CONCERT / Friday 8th January 3pm.", "Sale of Work", "Friday 8th January 3pm", "2027-01-08", None),
    ("WHAT IS ON / Table Quiz - Friday 8th January / Cake Sale - details next week / Coffee Morning - Saturday 16th January", "Cake Sale", "Friday 8th January", "2027-01-08", "note"),
    ("WHAT IS ON / Table Quiz - Friday 8th January / Cake Sale - details next week / Coffee Morning - Saturday 16th January", "Cake Sale", "Saturday 16th January", "2027-01-16", "note"),
    ("DIARY / Friday 8th January / Bowls 2pm / Saturday 9th January / Chess 11am", "Chess", "Friday 8th January + 11am", "2027-01-08", "note"),
    ("DIARY / Friday 8th January / Bowls 2pm / Saturday 9th January / Chess 11am", "Bowls", "Saturday 9th January + 2pm", "2027-01-09", "note"),
    ("DATES IN JANUARY / Adoration resumes. / Annual Ecumenical Service at 7.30pm. / Catholic Schools Sunday 2027 // 7th January: / 20th January: / 24th January:", "Annual Ecumenical Service", "24th January + 7.30pm", "2027-01-24", "note"),
    ("BINGO / Friday 8th January 8pm. / Last week's cancelled draw is included.", "Bingo", "Friday 8th January 8pm", "2027-01-08", "2027-01-08"),
    ("NOTICES / Youth Club resumes soon. The Men's Shed meets on Friday 8th January at 10am.", "Youth Club", "Friday 8th January at 10am", "2027-01-08", "note"),
])
def test_a_date_for_something_else_is_not_the_day_it_is_on(notice, name, quote, say, shown):
    assert _shown(notice, name, quote, say)[0] == shown


@pytest.mark.parametrize("name, text, is_shown", [
    ("AA", "AA every Friday 8pm in the Parish Centre.", False), ("Men's Meeting", "AA Men's Meeting every Friday 8pm.", False),
    ("Friday Night Meeting", "Friday Night Meeting of A.A. every Friday 8pm in the Centre.", False), ("Parish Centre Friday", "Parish Centre Friday: AA 8pm every week.", False),
    ("Living Sober", "Living Sober: every Friday 8pm, for anyone with a drink problem.", False), ("Coffee and Chat", "Coffee and Chat for the bereaved, every Friday 11am.", False),
    ("Carers Support", "Carers Support meets every Friday 11am.", False), ("LifeRing", "LifeRing, for people with an alcohol addiction, every Friday 8pm", False),
    ("Christmas Concert", "Christmas Concert by the Fernhill Cancer Support Centre Choir, every Friday 8pm", True), ("Bingo", "Bingo every Friday 8pm in the AA Roadside Hall", True),
    ("Fresh Start", "Fresh Start meets every Friday 8pm for people in recovery from alcohol.", False), ("Rainbows", "Rainbows programme for children who have suffered loss, every Friday 4pm.", False),
    ("Solas", "Solas, for families bereaved by suicide, every Friday 8pm.", False), ("Bethany", "Bethany every Friday 8pm for those who grieve.", False), ("SMART Recovery", "SMART Recovery every Friday 8pm.", False),
    ("Moving Parents And Children Together (M-PACT)", "Moving Parents And Children Together (M-PACT) every Friday 8pm.", False), ("Separated and Divorced Group", "Separated and Divorced Group every Friday 8pm.", False),
    *((name, f"{name} every Friday 8pm in the Centre.", False) for name in (
        "Parish Pastoral Council", "Finance Committee AGM", "PPC Meeting", "Hall Committee Meeting", "Liturgy Group meets", "Christmas Raffle", "Monster Draw Night", "Weekly 50/50", "Club Lotto Draw",
        "Mass in St Pio Church", "Vigil Mass", "First Friday Mass", "Sunday Mass", "New Year's Day Mass", "Christmas Novena Mass", "Parish Assembly Core Group", "Parish Pastoral Area Council", "Cemetery Committee", "Board of Management", "PPC will meet", "Synodal Core Team", "Christmas Hamper Draw", "200 Club", "Church Cleaning", "Readers Meeting")),
    *((name, f"{name} every Friday 8pm in the Centre.", True) for name in (
        "Mass with Bishop Plume", "Mass of Thanksgiving", "Mass of Appreciation for Parish Volunteers", "Taizé Mass", "Sensory Friendly Mass", "Mass for the Sick", "First Holy Communion Mass", "Confirmation Mass", "Mass in Portuguese",
        "Midnight Mass to welcome the New Year", "St Padre Pio Mass", "Teas after 10am Mass", "Active Retired Group party and Mass", "Family Meditation, Children's Liturgy Group", "Morning Prayer before Mass", "Bingo and Raffle Night", "Table Quiz and Draw", "Carol Service & Parish Raffle", "Community Council Coffee Morning", "Prize Bingo")),
])
def test_what_frank_leaves_out_and_what_only_looks_like_it(name, text, is_shown):
    assert (_shown(f"THIS WEEK / {text}", name, "every Friday", "every friday")[0] is not None) == is_shown


@pytest.mark.parametrize("notice, name, is_shown", [
    ("Adoration for Quill Plume, late of Fern Road, Friday 8th January 7pm", "Adoration for Quill Plume", False),
    *((f"Adoration for {who}, late of Fern Road, Friday 8th January 7pm", f"Adoration for {who}", False) for who in (
        "J. Plume", "Mrs Plume", "Seán Ó Plume", "Baby Robin Plume", "little Robin Plume", "Mary Plume (nee Tallow)", "John Plume Snr")),
    ("Rosary for the repose of the soul of Quill Plume, Friday 8th January 7pm", "Rosary for the repose of the soul of Quill Plume", False),
    ("Friday 8th January 7pm Mass for John Plume followed by Adoration", "Mass for John Plume followed by Adoration", True),
    ("Healing Mass for John Plume, Friday 8th January 7pm in Oakhill Church", "Healing Mass for John Plume", True),
    ("COFFEE MORNING / In memory of John Plume, Friday 8th January 7pm in the Hall.", "Coffee Morning in memory of John Plume", True),
    ("QUIZ NIGHT / Friday 8th January 7pm in memory of John / Plume, in the Hall.", "Quiz Night", True),
    ("Holy Hour / Friday 8th January 7pm / Month's Mind: John Plume, Mary Tallow", "Holy Hour", True),
    ("PRAYER GROUP / Friday 8th January 7pm in the Centre. We remember Fionnuala Tallow who died this week.", "Prayer Group", True),
    ("PRAYER GROUP / Friday 8th January 7pm in the Centre. Please pray for John Plume who is ill, and for Mary Tallow, recently deceased.", "Prayer Group", True),
    ("SUNDAY SCHOOL / Friday 8th January 7pm in the Hall. / We welcome baby Mary Tallow and Tom Plume who were baptised last week.", "Sunday School", True),
    ("BINGO / Friday 8th January 7pm in the hall. / Last week's winners: John Plume 50 euro, Mary Tallow, Fernhill, 1000 euro.", "Bingo", True),
    ("CHRISTMAS PARTY / Friday 8th January 7pm in the hall. / Oakhill Cards 1st John Plume, 2nd shared by Mary Tallow, Tom Quill. Spots Kate Fennel.", "Christmas Party", True),
    ("Adoration for Vocations, Friday 8th January 7pm in the Oratory", "Adoration for Vocations", True),
    *((f"BINGO / Friday 8th January 7pm in the Hall. / {words}", "Bingo", True) for words in (
        "Please keep Mary Plume in your prayers.", "Get well soon to John Plume and Kate Fennel.", "Our thoughts are with Seamus Plume in hospital.", "Sympathy to the Plume family on the death of John.", "Winner: Mary Plume €50.",
        "This month we honour the memory of John Plume of Fernhill, who sadly", "The £1000 prize was won by / Pauline Plume, Fernhill.", "Last week's jackpot went to John Plume.", "Snowball scooped by Mrs Tallow of Oakhill.",
        "Well done Mary Plume on taking the £200.", "Altar servers: John Plume, Kate Fennel.", "Readers 10am John Plume; 12 noon Kate Fennel.", "Next week: M. Plume, J. Fennel, K. Tallow (collectors)",
        "Special prayers for little Sean Plume (6) who is very ill.", "Our run remembers our friend Tom Tallow, taken from us last May.", "Deepest sympathy to Ann Tallow on the loss of her husband Tom.")),
    *((f"Friday 8th January 7pm {name}", name, True) for name in (
        "Novena for the intentions of Mary Plume", "Holy Hour offered for John Plume", "Rosary at the grave of John Plume", "Vigil for missing man John Plume", "Healing Service for little Plume")),
    ("ADORATION / Friday 8th January 7pm / for the recovery of Niamh Plume", "Adoration", True), ("ADORATION / Friday 8th January 7pm / R.I.P. John Tallow, Mary Fennel", "Adoration", True),
    ("TRACTOR RUN IN MEMORY OF TOM TALLOW / Friday 8th January 7pm", "Tractor Run in memory of Tom Tallow", True), ("MEMORIAL ROSARY FOR JOHN PLUME / Friday 8th January 7pm", "Memorial Rosary for John Plume", True),
])
def test_no_names_of_the_dead_of_the_sick_or_of_winners(notice, name, is_shown):
    day, words = _shown(notice, name, "Friday 8th January 7pm", "2027-01-08")
    assert day == ("2027-01-08" if is_shown else None) and not any(who in words for who in ("Plume", "Tallow", "Fennel")) and "January 8th January" not in words


def test_last_weeks_timetable_and_a_trip_that_has_left_are_not_shown():
    old, told = date(2026, 12, 20), lambda *of, **more: _shown(*of, **more)[0]
    assert told("St Olaf's Church / 11am Mass 5.45pm Adoration / 9.30am Mass", "Adoration", "5.45pm Adoration", "?", issue=old) is None  # of which day? Of a week that is over
    assert told("St Olaf's Church / 11am Mass 5.45pm Adoration / 9.30am Mass", "Adoration", "5.45pm Adoration", "?") == "note"
    assert told("YOUNG ADULTS GROUP / The group meets every two weeks at 5.30pm in Oakhill Church.", "Young Adults Group", "every two weeks at 5.30pm", "?", issue=old) == "note"
    assert told("PILGRIMAGE TO KNOCK / 27th December - 3rd January.", "Pilgrimage to Knock", "27th December - 3rd January", "2026-12-27..2027-01-03", issue=old) is None
    assert told("CRIB EXHIBITION / 27th December - 3rd January.", "Crib Exhibition", "27th December - 3rd January", "2026-12-27..2027-01-03", issue=old) == {"date": "2026-12-27", "until": "2027-01-03"}


def test_what_belongs_to_the_mass_lists_or_only_fills_a_line_is_cut():
    assert _shown("Thu 31st December 9.30 am - Thanksgiving Mass to End the Year / Plume & McTallow families", "Thanksgiving Mass to End the Year", "Thu 31st December 9.30 am", "2026-12-31")[1].count("Tallow") == 0
    assert "With the Tallow and Fennel families" in _shown("CONCERT / Friday 8th January 8pm after the vigil Mass. / With the Tallow and Fennel families", "Concert", "Friday 8th January 8pm", "2027-01-08")[1]
    assert "Oakhill Church" in _shown("NOVENA / Friday 8th January 8pm. Mass intentions may be left in the basket. Oakhill Church.", "Novena", "Friday 8th January 8pm", "2027-01-08")[1]
    assert "*" not in _shown("******************** / Friday 8th January 8pm Bingo in the Hall ----------", "Bingo", "Friday 8th January 8pm", "2027-01-08")[1]
    assert _shown("Morning Prayer & Holy Hour / Mass Intentions for week commencing 21st December", "Morning Prayer & Holy Hour", "Mass Intentions for week commencing 21st December", "?")[0] is None


def test_the_hours_of_the_thing_above_are_not_the_next_ones():
    """"11 to 1 in the Hall" is the coffee morning's: the party it is for is on another day."""
    found = _found(["Sunday 3rd of January, Fernhill coffee morning", "11 to 1 in Fernhill Hall in aid of the", "Senior Citizens Christmas Party which will be held", "on Friday the 22nd of January."])
    made = cards.build({"a": (ISSUE, found)}, TODAY, gated=True, answers={"a": "1 | Fernhill coffee morning | Sunday 3rd of January + 11 to 1 | 2027-01-03\n1 | Senior Citizens Christmas Party | Friday the 22nd of January | 2027-01-22"})
    party = next(c for c in made if "Party" in c["heading"])
    assert party["when"]["date"] == "2027-01-22" and "11 to 1" not in " ".join(party["lines"])


def test_the_end_of_another_notice_is_cut_and_the_events_own_words_are_not():
    said = lambda *box: _shown(" / ".join(box), "Bingo", "Friday 8th January 8pm", "2027-01-08")[1]
    assert said("Help with forms is there for all. Ring the Centre on 01-2345678", "Bingo in the Hall, Friday 8th January 8pm. All welcome.") == "Bingo Bingo in the Hall, Friday 8th January 8pm. All welcome."
    assert "Doors open at 7pm" in said("Our Bingo is back after two years away. Doors open at 7pm.", "Friday 8th January 8pm in the Hall.", "This big night is for the roof.")
    assert said("Bingo in the Hall, Friday 8th January 8pm. All welcome.", "Fernhill Lunch Club: meets on Tuesdays in the Centre.") == "Bingo Bingo in the Hall, Friday 8th January 8pm. All welcome."
    for business in ("Christmas dues can be left in the box.", "Baptisms: Saturday 3.30pm", "Catholic newspapers are on sale after Mass.", "Notices for the newsletter are to be in by Wednesday."):  # what a parish says beside its events
        assert said("Bingo in the Hall, Friday 8th January 8pm.", business, "Thanks to all.") == "Bingo Bingo in the Hall, Friday 8th January 8pm."
        assert said(f"{business} Thanks to all who help us with that.", "Bingo in the Hall, Friday 8th January 8pm.") == "Bingo Bingo in the Hall, Friday 8th January 8pm."
    for its in ("Bingo dues can be paid at the door.", "Join us in person or by webcam.", "The money goes to the", "Thanks to all who help us with that."):
        assert "Fernhill Hall" in said("Bingo, Friday 8th January 8pm.", "Contacts", "Quill 087 1234567", "Fernhill Hall.")
        assert "Venue Fernhill Hall" in said("Bingo, Friday 8th January 8pm.", "Contact", "Quill 087 1234567", "Venue Fernhill Hall.")
        assert "Admission 10 euro" in said("Bingo, Friday 8th January 8pm.", "Weekly collection boxes for the hospice will be there.", "Venue: Fernhill Hall. Admission 10 euro.")
        assert its in said("Bingo in the Hall, Friday 8th January 8pm.", *([its] if its != "The money goes to the" else [its, "Society of St Vincent de Paul."]))


@pytest.mark.parametrize("line, sent", [
    ("7.00pm John & Mary Plume, Fern Road", "7.00pm"), ("Friday 8th January 10am Quill Tallow", "Friday 8th January 8th January 10am"),  # whom a Mass is for is not sent
    ("Friday 8th January Morning Prayer 9.30am", None), ("Wednesday 6th January at Fernhill HQ", None), ("9.30pm. Venue: Oakhill Institute", None),
    ("Sunset at Knockhill, 3.40pm", None), ("The Lyric, Waking Plume, Tuesday 23rd Feb 7.30, £15", None), ("Wednesday, Chairobics at 11am, Plume at 7pm", None),
])
def test_a_line_about_an_event_is_not_taken_for_a_list_of_names(line, sent):
    assert reader._nameless(line) == (line if sent is None else sent)


def test_a_date_that_lost_its_number_is_no_day():
    assert _shown("CHRISTMAS AT THE CRIB / Sunday December, from 2pm to 4pm.", "Christmas at the Crib", "Sunday December, from 2pm to 4pm", "2026-12-27")[0] == "note"


def test_who_reads_and_ministers_is_not_part_of_an_event():
    found = _found(["OAKHILL CHURCH: Eucharistic Minister: Quill Plume", "Rosary every Friday at 9.05am"])
    (card,) = _made(found, "1 | Rosary | every Friday at 9.05am | every friday")
    assert "Plume" not in " ".join(card["lines"])


def test_the_heading_under_an_event_is_the_next_ones_day():
    found = _found(["13th December Sunday Sunday", "Children are invited to the noon Mass."], ["7pm Advent Song, preparing for Christmas in song.", "20th December Sunday", "7pm Advent Evening Prayer"])
    made = _made(found, "2 | Advent Song | 7pm + 20th December Sunday | 2026-12-20\n2 | Advent Evening Prayer | 20th December Sunday + 7pm | 2026-12-20", date(2026, 11, 29), date(2026, 11, 30))
    assert _when(made) == {"Advent Song": {"note": reader.SEE}, "Advent Evening Prayer": {"date": "2026-12-20"}}
    assert not any("20th" in " ".join(c["lines"]) for c in made if c["heading"] == "Advent Song")


def test_two_events_of_one_festival_or_one_hall_are_two_cards():
    found = _found(["PLUME FESTIVAL", "Saturday 9th January: talks in the Fernhill Hotel", "Saturday 9th January: gala concert in the Fernhill Hotel"])
    at = "Fernhill Hotel | Saturday 9th January | 2027-01-09"
    assert len(_made(found, f"1 | Plume Festival talks, {at}\n1 | Plume Festival gala concert, {at}")) == 2
    assert len(_made(found, f"1 | Plume Festival gala concert, {at}\n1 | Plume Festival gala concert | Saturday 9th January | 2027-01-09")) == 1  # told twice
    found = _found(["FERNHILL HALL", "Wednesday 6th January: Kettlebells 7pm, Pilates 8pm"])
    made = _made(found, "1 | Kettlebells, Fernhill Hall | Wednesday 6th January + 7pm | 2027-01-06\n1 | Pilates, Fernhill Hall | Wednesday 6th January + 8pm | 2027-01-06")
    assert {c["heading"] for c in made} == {"Kettlebells, Fernhill Hall", "Pilates, Fernhill Hall"}


@pytest.mark.parametrize("one, name, other, name_too, joined", [
    ("Miraculous Medal Novena in Oakhill after the 10am Mass on Mondays.", "Miraculous Medal Novena", "Miraculous Medal Novena is prayed at Mass in Fernhill on Mondays.", "Miraculous Medal Novena", False),
    ("Oakhill College Open Day, 9th January. The address is at 10am. All pupils welcome.", "Oakhill College Open Day", "Fernhill Academy Open Day, 9th January. The address is at 10am. All pupils welcome.", "Fernhill Academy Open Day", False),
    ("Oakhill College Open Day, 9th January. The address is at 10am. All pupils welcome.", "Oakhill College Open Day", "The Open Day of Oakhill College is on 9th January. All pupils welcome.", "Open Day of Oakhill College", True),
    ("Adoration in the Fernhill Shrine on 9th January from 10am, with Benediction. All families welcome.", "Adoration in the Fernhill Shrine", "All families are welcome to Adoration and Benediction at Fernhill Shrine on 9th January, 10am to 5pm.", "Adoration and Benediction at Fernhill Shrine", True),
])
def test_two_parishes_share_a_card_only_when_it_is_the_same_event(one, name, other, name_too, joined):
    day = lambda text: ("Mondays", "every monday") if "Mondays" in text else ("9th January", "2027-01-09")
    read = {k: (ISSUE, _found([text])) for k, text in (("a", one), ("b", other))}
    made = cards.build(read, TODAY, gated=True, answers={k: "1 | {} | {} | {}".format(n, *day(text)) for k, n, text in (("a", name, one), ("b", name_too, other))})
    assert len(made) == (1 if joined else 2) and [len(c["also"]) for c in made] == ([1] if joined else [0, 0])


def test_a_thing_is_found_by_any_of_its_words_and_joined_only_to_boxes_about_it():
    found = _found(["Eucharistic Adoration", "Mon-Fri. 8.30am to 9.20am", "Friday 6.30pm-8pm"], ["Peace Rosary", "Sundays 3pm"], ["Envelopes are at the Church. Thank you for your support."])
    card = next(c for c in _made(found, "1 | Friday Rosary and Adoration | Friday 6.30pm-8pm | every friday") if "Friday" in c["heading"])
    assert card["lines"][0] == "Eucharistic Adoration" and card["when"] == {"weekly": ["friday"]}
    found = _found(["Every Monday"], ["Adoration 6pm with Healing Prayers"], ["Bowls 7pm in the Hall"], ["St. Olaf's"], ["Envelopes are at the Church. Thank you for your support."])
    (card,) = _made(found, "2 | Adoration with Healing Prayers, St. Olaf's Church | Every Monday + 6pm | every monday")
    assert "Adoration 6pm with Healing Prayers" in card["lines"] and "Envelopes" not in " ".join(card["lines"])


def test_the_free_rules_cards_are_held_to_the_same_rules():
    card = dict(heading="Adoration for Quill Plume", lines=["Adoration for Quill Plume, late of Fern Road, Friday 8th January 7pm"], kind="prayer")
    assert reader.tidied(card, set()) is None
    assert reader.tidied(dict(heading="Parish Lotto", lines=["Parish Lotto, Friday 8pm"], kind="keep"), set()) is None
    kept = dict(heading="Table Quiz", lines=["Table Quiz in the Hall on Friday 8th January at 8pm."], kind="keep")
    assert reader.tidied(kept, set()) == kept


# ── What it may cost ─────────────────────────────────────────────────────
class _Asker:
    """Stands in for the paid reader: ask() makes a batch, fetch() gives its answers."""

    def __init__(self, answer="", dollars=0.0, silent=()):
        self.answer, self.dollars, self.silent, self.calls, self.made = answer, dollars, silent, [], {}

    def ask(self, questions):
        out = self.store["waiting"]
        assert set(questions) == set(out["asked"]) and out["batch"] is None and self.store["spent"][out["week"]] >= out["most"]  # set aside before it is asked
        self.calls.append(sorted(k for k, *_ in out["asked"].values()))
        if self.dollars is None:
            return None
        batch = f"batch{len(self.calls)}"
        self.made[batch] = ({n: self.answer for n, (k, *_) in out["asked"].items() if k not in self.silent}, self.dollars(len(questions), out["most"]) if callable(self.dollars) else self.dollars)
        return batch

    def fetch(self, batch, until):
        return self.made[batch]


def _read(papers, store, asker, keep=lambda: None, day=TODAY):
    asker.store = store
    return reader.read_new(papers, store, day, asker.ask, asker.fetch, keep)


def _store():
    return {"answers": {}, "spent": {}}


def _papers(names):
    return {k: (ISSUE, _found([f"QUIZ {k}", "Friday 8th January at 8pm"])) for k in names}


WEEK = reader.week_of(TODAY)  # Sunday 3rd January


def test_a_newsletter_is_paid_for_once(monkeypatch):
    monkeypatch.setattr(reader, "overlooked", lambda *a: False)
    papers, store, asker = {"a": (ISSUE, _found(*PAPER)), "b": (ISSUE, _found(*PAPER[1:]))}, _store(), _Asker("1 | Table Quiz | ? | ?", 0.01)
    kept = []
    assert _read(papers, store, asker, lambda: kept.append(1)) == 2
    assert _read(papers, store, asker, lambda: kept.append(1)) == 0
    assert asker.calls == [["a", "b"]] and len(kept) == 3 and store["spent"] == {WEEK: 0.01}  # put away before it was asked, when it was asked, and after
    papers["b"] = (ISSUE, _found(*PAPER[1:3]))  # a corrected newsletter is read again, the other is not
    assert _read(papers, store, asker) == 1 and asker.calls[-1] == ["b"]


def test_a_second_reading_only_where_the_rules_saw_more_and_only_once():
    found = _found(*PAPER)
    asker, store = _Asker(f"{_box(found, 'Bowls')} | Bowls | Monday + 8pm | every monday", 0.01), _store()
    _read({"a": (ISSUE, found)}, store, asker)  # it did not list the quiz
    assert asker.calls == [["a"], ["a"]] and store["answers"]["a"]["asked"] == 2
    _read({"a": (ISSUE, found)}, store, asker)
    assert len(asker.calls) == 2


@pytest.mark.parametrize("dollars, asked", [(lambda n, most: most, 5), (lambda n, most: 0.01 * n, 24), (None, 5)])
def test_the_weeks_money_is_never_overrun(monkeypatch, dollars, asked):
    """Whether a reading costs the most it can, or little, or nobody knows: 12 newsletters, each worth two readings, 10 cents at the dearest."""
    monkeypatch.setattr(reader, "overlooked", lambda *a: True)
    monkeypatch.setattr(reader, "dearest", lambda text: 0.1)
    store, asker, seen = _store(), _Asker("1 | QUIZ | ? | ?", dollars), []
    for _ in range(3):
        _read(_papers("abcdefghijkl"), store, asker, lambda: seen.append(store["spent"][WEEK]))
    assert sum(map(len, asker.calls)) == asked and max(seen) <= reader.LIMIT
    before = len(asker.calls)
    _read(_papers(["new"]), store, asker, day=date(2027, 1, 4))  # a Monday: a new week, new money
    assert asker.calls[before] == ["new"]


class _CutOff(_Asker):
    def __init__(self, at, **more):
        super().__init__(**more)
        self.at = at

    def ask(self, questions):
        batch = super().ask(questions)
        if self.at == "ask":
            raise KeyboardInterrupt
        return batch

    def fetch(self, batch, until):
        if self.at == "fetch":
            raise KeyboardInterrupt
        return super().fetch(batch, until)


@pytest.mark.parametrize("at, new, calls, spent, then", [
    ("fetch", 2, [["a", "b", "c"], ["c"]], 0.01, [["c"]]),  # the next run fetches those answers, and asks only for what is still wanting
    ("ask", 0, [["a", "b", "c"]], 0.3, [["a", "b"], ["c"]]),  # nobody knows if it was asked: 30 cents stay counted, so only two more fit
])
def test_what_a_run_that_was_cut_off_paid_for_is_not_lost(monkeypatch, at, new, calls, spent, then):
    monkeypatch.setattr(reader, "dearest", lambda text: 0.1)
    monkeypatch.setattr(reader, "overlooked", lambda *a: False)
    store, put_away, asker = _store(), [], _CutOff(at, answer="1 | QUIZ | ? | ?", dollars=0.01)
    asker.silent = "c"
    with pytest.raises(KeyboardInterrupt):
        _read(_papers("abc"), store, asker, lambda: put_away.append(json.dumps(store)))
    store, asker.at, asker.dollars = json.loads(put_away[-1]), "", 0.0  # what comes back empty and free is nobody's fault
    assert _read(_papers("abc"), store, asker) == new and asker.calls == calls and store["spent"] == {WEEK: spent} and "waiting" not in store
    asker.silent = ""
    _read(_papers("abc"), store, asker)
    assert asker.calls[len(calls):] == then and all(isinstance(store["answers"][k].get("text"), str) for k in "abc")


def test_answers_that_are_slow_are_fetched_by_the_next_run(tmp_path, monkeypatch):
    monkeypatch.setattr(reader, "overlooked", lambda *a: False)
    store, asker, path = _store(), _Asker("1 | QUIZ | ? | ?", 0.01), tmp_path / "readings.json"
    answers, asker.fetch = asker.fetch, lambda batch, until: None
    assert _read(_papers("ab"), store, asker) == 0 and len(asker.calls) == 1 and store["waiting"]["batch"] == "batch1"
    path.write_text(json.dumps(store))
    store = reader.load(path)
    assert _read(_papers("abc"), store, asker) == 0 and len(asker.calls) == 1  # one portion at a time
    late = json.loads(json.dumps(store))
    asker.fetch = answers
    assert _read(_papers("abc"), store, asker) == 3 and asker.calls[1:] == [["c"]] and store["spent"] == {WEEK: 0.02} and "waiting" not in store
    asker.fetch, most = lambda batch, until: None, late["waiting"]["most"]
    assert _read({}, late, asker, day=TODAY + timedelta(days=3)) == 0 and "waiting" not in late and late["spent"] == {WEEK: most}  # given up, and counted at its dearest


def test_nothing_is_asked_when_the_answers_cannot_be_put_away_or_the_time_is_up_or_the_week_is_over(monkeypatch):
    def full():
        raise SystemExit("no")
    asker = _Asker("1 | QUIZ | ? | ?", 0.01)
    with pytest.raises(SystemExit):
        _read(_papers("abc"), _store(), asker, full)
    days = iter([date(2027, 1, 3), date(2027, 1, 4)])  # past midnight on Sunday
    with monkeypatch.context() as m:
        m.setattr(reader, "_now", lambda: next(days))
        assert _read(_papers("abc"), _store(), asker) == 0
    monkeypatch.setattr(reader, "_now", lambda: date(2027, 1, 4))  # it was Sunday when the run began, and Monday when the newsletters had been read
    asker.store = _store()
    assert reader.read_new(_papers("abc"), asker.store, date(2027, 1, 3), asker.ask, asker.fetch, calendar=reader.week_of(date(2027, 1, 3))) == 0
    monkeypatch.setattr(reader, "TIME", -1)
    assert _read(_papers("abc"), _store(), asker) == 0 and not asker.calls


def test_one_newsletter_that_breaks_the_second_look_does_not_stop_the_others(monkeypatch, capsys):
    def overlooked(key, *more):
        if key == "a":
            raise ValueError("odd")
        return True
    monkeypatch.setattr(reader, "overlooked", overlooked)
    asker = _Asker("1 | QUIZ | ? | ?", 0.01)
    assert _read(_papers("ab"), _store(), asker) == 2 and asker.calls == [["a", "b"], ["b"]] and "a could not be looked at again" in capsys.readouterr().out


def test_a_batch_without_answers_stops_the_run_and_is_nobodys_fault(monkeypatch):
    monkeypatch.setattr(reader, "dearest", lambda text: 0.3)
    store, asker = _store(), _Asker(dollars=0.0, silent="abc")
    _read(_papers("abc"), store, asker)
    assert len(asker.calls) == 1 and store == {"answers": {}, "spent": {WEEK: 0.0}}


def test_a_reading_that_failed_is_tried_once_more_and_keeps_what_was_known(monkeypatch):
    monkeypatch.setattr(reader, "overlooked", lambda *a: False)
    papers, store = {"a": (ISSUE, _found(*PAPER))}, _store()
    _read(papers, store, _Asker("2 | TABLE QUIZ | ? | ?", 0.01))
    papers["a"], silent = (ISSUE, _found(*PAPER[1:])), _Asker("1 | QUIZ | ? | ?", 0.01, silent=("a",))
    for n in range(4):
        _read({**papers, **_papers([f"b{n}"])}, store, silent)  # the others in the batch are answered
    assert sum("a" in c for c in silent.calls) == 2 and store["answers"]["a"]["text"] == "2 | TABLE QUIZ | ? | ?"


def test_an_answer_that_is_always_cut_short_is_paid_for_twice_at_most(monkeypatch):
    store, asker = _store(), _Asker(dollars=0.004, silent="a")
    for _ in range(5):
        _read(_papers("a"), store, asker)
    assert len(asker.calls) == 2 and store["spent"] == {WEEK: 0.008}


def test_the_answers_are_fetched_even_when_the_number_of_the_batch_cannot_be_put_away(monkeypatch):
    monkeypatch.setattr(reader, "overlooked", lambda *a: False)
    store, asker, goes = _store(), _Asker("1 | QUIZ | ? | ?", 0.01), []

    def keep():
        goes.append(json.loads(json.dumps(store)))
        if len(goes) == 2:
            raise SystemExit("GitHub did not take it")
    assert _read(_papers("ab"), store, asker, keep) == 2 and len(asker.calls) == 1 and goes[-1]["spent"] == {WEEK: 0.01} and "waiting" not in goes[-1]


WHOLE = {"answers": {"a": {"issue": "2026-12-27", "text": "1 | Quiz | ? | ?"}}, "spent": {WEEK: 0.4}, "written": "2026-12-28T10:00"}
OLDER = {"answers": {}, "spent": {}, "written": "2026-12-28T09:00"}


@pytest.mark.parametrize("main, spare, spent", [
    (WHOLE, OLDER, 0.4), (OLDER, WHOLE, 0.4), (WHOLE, None, 0.4), (None, WHOLE, 0.4), ("", WHOLE, 0.4), (json.dumps(WHOLE)[:40], OLDER, None), ([], WHOLE, 0.4), ({}, WHOLE, 0.4), (OLDER, {}, None),
    (None, None, "lost"), ("", "", "lost"), ("[]", json.dumps(WHOLE)[:90], "lost"), ({}, {"answers": {}}, "lost"),
])
def test_the_newest_whole_copy_counts_and_without_one_nothing_is_spent_that_week(tmp_path, monkeypatch, main, spare, spent):
    path = tmp_path / "readings.json"
    for one, what in ((path, main), (reader.spare_of(path), spare)):
        if what is not None:
            one.write_text(what if isinstance(what, str) else json.dumps(what))
    assert reader.load(path)["spent"].get(WEEK) == (None if spent == "lost" else spent) and ("lost" in reader.load(path)) == (spent == "lost")
    from scripts import enrich_site
    (tmp_path / "status.json").write_text("{}")
    monkeypatch.setattr(enrich_site, "event_entries", lambda *a, **k: {"parishes_read": {}})
    order = []
    monkeypatch.setattr(reader, "put_up", lambda path, lost=False: order.append(lost) or reader.spare_of(path).write_bytes(path.read_bytes()))
    if spent == "lost":  # good copies are put up at once, so next week has its own money again
        assert reader.main(str(tmp_path), str(tmp_path / "status.json"), str(path), TODAY.isoformat()) == 0
        assert reader.load(path)["spent"] == {WEEK: reader.LIMIT} and "lost" not in reader.load(path) and order == [True]
        asker = _Asker("1 | QUIZ | ? | ?", 0.01)
        _read(_papers("a"), reader.load(path), asker)
        assert not asker.calls
        _read(_papers("a"), reader.load(path), asker, day=TODAY + timedelta(days=7))
        assert asker.calls


class _Batches:
    """The part of Anthropic's own client that is used."""

    def __init__(self, error=None, listed=(), status=("ended",), results=()):
        self.messages = self.batches = self
        self.error, self.listed, self.status, self._results, self.sent = error, listed, list(status), results, None

    def create(self, requests):
        self.sent = requests
        if self.error:
            raise self.error
        return SimpleNamespace(id="b1")

    def list(self, limit):
        if self.listed is None:
            raise TimeoutError
        return SimpleNamespace(data=[SimpleNamespace(created_at=at) for at in self.listed])

    def retrieve(self, batch):
        if isinstance(now := self.status.pop(0) if len(self.status) > 1 else self.status[0], Exception):
            raise now
        return SimpleNamespace(processing_status=now)

    def results(self, batch):
        return iter(self._results)


def _error(code=None):
    error = RuntimeError("no")
    if code:
        error.status_code = code
    return error


@pytest.mark.parametrize("error, hours_ago, batch", [
    (None, [], "b1"), (_error(400), [0], ""), (_error(429), [0], ""), (TypeError("no key"), [0], ""),  # refused: nothing was spent
    (_error(529), [2], ""), (_error(529), [0], None), (_error(), None, None),  # was it made all the same?
])
def test_a_batch_that_was_not_made_costs_nothing(monkeypatch, error, hours_ago, batch):
    client, tries = _Batches(error, None if hours_ago is None else [datetime.now(timezone.utc) - timedelta(hours=h) for h in hours_ago]), []
    monkeypatch.setattr(reader, "_claude", lambda retries=3: tries.append(retries) or client)
    assert reader.ask_claude({"n0": "the question"}) == batch and tries[0] == 0  # never asked twice by the client itself: a lost reply would make a second batch
    (one,) = client.sent
    assert one["custom_id"] == "n0" and one["params"]["model"] == reader.MODEL and one["params"]["max_tokens"] == reader.ANSWER and one["params"]["messages"][0]["content"] == "the question"


def test_the_answers_are_fetched_and_their_price_is_added_up(monkeypatch):
    def answer(n, text="", stop="end_turn", type_="succeeded"):
        blocks = [SimpleNamespace(type="thinking"), SimpleNamespace(type="text", text=text)]
        return SimpleNamespace(custom_id=n, result=SimpleNamespace(type=type_, message=SimpleNamespace(content=blocks, stop_reason=stop, usage=SimpleNamespace(input_tokens=1000, output_tokens=2000))))
    results = [answer("n0", "1 | Quiz | ? | ?\n"), answer("n1", "1 | Qu", "max_tokens"), answer("n2", type_="errored"), answer("n3")]
    used = {"input_tokens": 0, "output_tokens": 0, "asked": 0, "dollars": 0.0}
    monkeypatch.setattr(reader, "_USED", used)
    monkeypatch.setattr(reader.time, "sleep", lambda s: None)
    client = _Batches(status=[_error(), "in_progress", "ended"], results=results)
    monkeypatch.setattr(reader, "_claude", lambda retries=3: client)
    got, dollars = reader.fetch_claude("b1", reader.time.monotonic() + 60)
    assert got == {"n0": "1 | Quiz | ? | ?", "n3": ""} and used["input_tokens"] == 3000  # nothing on is an answer too, one that was cut short is not
    assert dollars == pytest.approx(3 * reader._api().cost(reader.MODEL, 1000, 2000, batch=True))
    client.status = ["in_progress"]
    assert reader.fetch_claude("b1", reader.time.monotonic() - 1) is None


@pytest.mark.parametrize("error, waits, came", [(_error(404), 2, ({}, None)), (_error(401), 0, None), (_error(403), 0, None), (TypeError("no key"), 0, None), (_error(529), 9, None)])
def test_a_batch_that_cannot_be_had_is_not_waited_for(monkeypatch, error, waits, came):
    slept, clock = [], [0]
    monkeypatch.setattr(reader.time, "sleep", lambda s: (slept.append(s), clock.append(clock[-1] + s)))
    monkeypatch.setattr(reader.time, "monotonic", lambda: clock[-1])
    monkeypatch.setattr(reader, "_claude", lambda retries=3: _Batches(status=[error]))
    assert reader.fetch_claude("b1", 250) == came and len(slept) == waits


def test_one_good_copy_is_always_in_the_release(tmp_path, monkeypatch):
    path, calls, fails = tmp_path / "readings.json", [], {"readings.json"}
    path.write_text("{}")

    def gh(args):
        calls.append(args[4].rsplit("/")[-1])
        return type("Done", (), {"returncode": int(calls[-1] in fails)})
    monkeypatch.setattr(reader.subprocess, "run", gh)
    monkeypatch.setattr(reader.time, "sleep", lambda s: None)
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    reader.put_up(path)
    assert not calls  # only on GitHub
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    with pytest.raises(SystemExit):
        reader.put_up(path)
    assert calls == ["readings-spare.json"] + ["readings.json"] * 3 and (tmp_path / "readings-spare.json").read_text() == "{}"
    fails.add("readings-spare.json")
    calls.clear()
    with pytest.raises(SystemExit):
        reader.put_up(path)
    assert "readings.json" not in calls  # the spare could not go up: the good one is not touched
    calls.clear()
    fails.clear()
    reader.put_up(path, lost=True)
    assert calls == ["readings.json", "readings-spare.json"]  # the file itself was gone there: the spare is not touched while it is the only one


@pytest.mark.parametrize("workflow, step", [("whats-on-reader", "Fetch the answers there are"), ("deploy-pages", "Fetch the reader's answers for What's on")])
@pytest.mark.parametrize("release, had", [
    ("both", "readings-spare.json readings.json"), ("no main", "readings-spare.json"), ("no spare", "readings.json"), ("neither", ""), ("GitHub is down", ""), ("empty", "lost"), ("none", "new"),
])
def test_both_copies_are_fetched_and_a_new_start_is_made_only_when_nothing_was_ever_put_away(tmp_path, workflow, step, release, had):
    yaml = pytest.importorskip("yaml")
    jobs = yaml.safe_load((Path(__file__).resolve().parent.parent / f".github/workflows/{workflow}.yml").read_text(encoding="utf-8"))["jobs"]
    (script,) = [s["run"] for job in jobs.values() for s in job["steps"] if s.get("name") == step]
    (tmp_path / "bin").mkdir()
    (tmp_path / "work").mkdir()
    (tmp_path / "bin/sleep").write_text("#!/bin/bash\n")
    (tmp_path / "bin/gh").write_text("""#!/bin/bash
        [ "$RELEASE" = "GitHub is down" ] && { echo "HTTP 502" >&2; exit 1; }
        [ "$1" = api ] && { case "$RELEASE" in none) echo "HTTP 404" >&2; exit 1;; empty) ;; *) printf "readings.json\\nreadings-spare.json\\n";; esac; exit 0; }
        [ "$2" = create ] && exit 0
        while [ $# -gt 0 ]; do case "$1" in --pattern) name="$2";; --output) out="$2";; esac; shift; done
        case "$RELEASE $name" in "both "*|"no main readings-spare.json"|"no spare readings.json") echo "$name" > "$out";; *) exit 1;; esac
    """)
    for tool in ("gh", "sleep"):
        (tmp_path / "bin" / tool).chmod(0o755)
    done = subprocess.run(["bash", "-e", "-c", script.replace("/tmp/", f"{tmp_path}/work/")], cwd=tmp_path / "work", capture_output=True, text=True,
                          env={"PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}", "RELEASE": release, "GITHUB_REPOSITORY": "a/b"})
    here = sorted(f.name for f in (tmp_path / "work").iterdir())
    if workflow == "deploy-pages":  # the pages are made whatever happens
        assert done.returncode == 0 and " ".join(here) == had.replace("new", "").replace("lost", "") and ("::warning::" in done.stdout) == (not here)
    elif had == "lost":  # a release without files has lost them: the script goes on with nothing, and takes this week's money as spent
        assert done.returncode == 0 and not here
    elif had == "new":
        assert done.returncode == 0 and here == ["readings.json"] and json.loads((tmp_path / "work/readings.json").read_text()) == {"answers": {}, "spent": {}}
    else:  # when nothing could be had it stops: to start empty would be to pay twice
        assert done.returncode == (0 if had else 1) and " ".join(here) == had


def test_the_only_good_copy_in_the_release_is_never_the_first_to_be_replaced(tmp_path, monkeypatch):
    """GitHub takes the old file away before the new one is up. Whatever fails, and in whatever order, one good copy stays there."""
    from scripts import enrich_site
    path, release, down = tmp_path / "readings.json", {}, set()
    path.write_text(json.dumps({"answers": {}, "spent": {}}))
    release.update({"readings.json": "old", "readings-spare.json": "old"})
    (tmp_path / "status.json").write_text("{}")

    def gh(args):
        name, goes = Path(args[4]).name, len(uploads)
        uploads.append(name)
        release.pop(name, None)
        if goes // 3 in down:
            return SimpleNamespace(returncode=1)
        release[name] = "new"
        return SimpleNamespace(returncode=0)

    def saves(newsletters, store, today, ask, fetch, keep, calendar):
        for _ in range(4):
            try:
                keep()
            except SystemExit:
                pass
            left.append(len(release))
        return 0
    monkeypatch.setattr(enrich_site, "event_entries", lambda *a, **k: {"parishes_read": {}})
    monkeypatch.setattr(reader, "read_new", saves)
    monkeypatch.setattr(reader.subprocess, "run", gh)
    monkeypatch.setattr(reader.time, "sleep", lambda s: None)
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.delenv("GITHUB_OUTPUT", raising=False)
    for fails in range(16):  # the uploads fail in every pattern of four spells
        down, uploads, left = {n for n in range(4) if fails >> n & 1}, [], []
        release.update({"readings.json": "old", "readings-spare.json": "old"})
        reader.main(str(tmp_path), str(tmp_path / "status.json"), str(path), TODAY.isoformat())
        assert min(left) >= 1, (fails, uploads)


def test_the_page_uses_the_answer_of_that_issue_only(tmp_path, monkeypatch):
    path = tmp_path / "readings.json"
    path.write_text(json.dumps({"spent": {}, "answers": {"a": {"issue": "2026-12-27", "text": "1 | Quiz | ? | ?"}, "b": {"issue": "2026-12-27", "tried": "x", "tries": 2}}}))
    monkeypatch.setattr(reader, "READINGS", str(path))
    monkeypatch.setattr(reader, "_STORE", None)
    assert reader.saved("a", ISSUE) == "1 | Quiz | ? | ?"
    assert reader.saved("a", date(2027, 1, 3)) is None and reader.saved("b", ISSUE) is None and reader.saved("c", ISSUE) is None
    monkeypatch.setattr(reader, "READINGS", str(tmp_path / "none.json"))
    monkeypatch.setattr(reader, "_STORE", None)
    assert reader.saved("a", ISSUE) is None
