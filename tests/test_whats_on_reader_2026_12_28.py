"""The small AI reader for "What's on": it only points, and nothing it says is shown unless the newsletter prints it (28/12/2026).

No test asks a real reader: its answers are written here by hand. All names are invented."""
import json
import tempfile
from datetime import date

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


# ── What it may cost ─────────────────────────────────────────────────────
class _Asker:
    def __init__(self, answer="", dollars=0.0, silent=()):
        self.answer, self.dollars, self.silent, self.calls = answer, dollars, silent, []

    def __call__(self, asked, most):
        self.calls.append(sorted(asked))
        dollars = self.dollars(asked, most) if callable(self.dollars) else self.dollars
        return {k: self.answer for k in asked if k not in self.silent}, dollars


def _store():
    return {"answers": {}, "spent": {}}


def _papers(names):
    return {k: (ISSUE, _found([f"QUIZ {k}", "Friday 8th January at 8pm"])) for k in names}


WEEK = reader.week_of(TODAY)  # Sunday 3rd January


def test_a_newsletter_is_paid_for_once(monkeypatch):
    monkeypatch.setattr(reader, "overlooked", lambda *a: False)
    papers, store, ask = {"a": (ISSUE, _found(*PAPER)), "b": (ISSUE, _found(*PAPER[1:]))}, _store(), _Asker("1 | Table Quiz | ? | ?", 0.01)
    kept = []
    assert reader.read_new(papers, store, TODAY, ask, lambda: kept.append(1)) == 2
    assert reader.read_new(papers, store, TODAY, ask, lambda: kept.append(1)) == 0
    assert ask.calls == [["a", "b"]] and len(kept) == 2 and store["spent"] == {WEEK: 0.01}  # put away before it was asked, and after
    papers["b"] = (ISSUE, _found(*PAPER[1:3]))  # a corrected newsletter is read again, the other is not
    assert reader.read_new(papers, store, TODAY, ask) == 1 and ask.calls[-1] == ["b"]


def test_a_second_reading_only_where_the_rules_saw_more_and_only_once():
    found = _found(*PAPER)
    ask, store = _Asker(f"{_box(found, 'Bowls')} | Bowls | Monday + 8pm | every monday", 0.01), _store()
    reader.read_new({"a": (ISSUE, found)}, store, TODAY, ask)  # it did not list the quiz
    assert ask.calls == [["a"], ["a"]] and store["answers"]["a"]["asked"] == 2
    reader.read_new({"a": (ISSUE, found)}, store, TODAY, ask)
    assert len(ask.calls) == 2


@pytest.mark.parametrize("dollars, asked", [(lambda asked, most: most, 5), (lambda asked, most: 0.01 * len(asked), 24), (None, 5)])
def test_the_weeks_money_is_never_overrun(monkeypatch, dollars, asked):
    """Whether a reading costs the most it can, or little, or nobody knows: 12 newsletters, each worth two readings, 10 cents at the dearest."""
    monkeypatch.setattr(reader, "overlooked", lambda *a: True)
    monkeypatch.setattr(reader, "dearest", lambda text: 0.1)
    store, ask, seen = _store(), _Asker("1 | QUIZ | ? | ?", dollars), []
    for _ in range(3):
        reader.read_new(_papers("abcdefghijkl"), store, TODAY, ask, lambda: seen.append(store["spent"][WEEK]))
    assert sum(map(len, ask.calls)) == asked and max(seen) <= reader.LIMIT
    before = len(ask.calls)
    reader.read_new(_papers(["new"]), store, date(2027, 1, 4), ask)  # a Monday: a new week, new money
    assert ask.calls[before] == ["new"]


def test_a_run_that_is_cut_off_leaves_its_money_counted(monkeypatch):
    monkeypatch.setattr(reader, "dearest", lambda text: 0.1)
    store, put_away = _store(), []

    def cut_off(asked, most):
        raise KeyboardInterrupt
    with pytest.raises(KeyboardInterrupt):
        reader.read_new(_papers("abc"), store, TODAY, cut_off, lambda: put_away.append(json.dumps(store)))
    ask = _Asker("1 | QUIZ | ? | ?", lambda asked, most: most)
    monkeypatch.setattr(reader, "overlooked", lambda *a: False)
    reader.read_new(_papers("abc"), json.loads(put_away[-1]), TODAY, ask)
    assert ask.calls == [["a", "b"]]  # 30 cents may be gone: only two more fit


def test_nothing_is_asked_when_the_answers_cannot_be_put_away_or_the_time_is_up(monkeypatch):
    def full():
        raise SystemExit("no")
    ask = _Asker("1 | QUIZ | ? | ?", 0.01)
    with pytest.raises(SystemExit):
        reader.read_new(_papers("abc"), _store(), TODAY, ask, full)
    monkeypatch.setattr(reader, "TIME", -1)
    assert reader.read_new(_papers("abc"), _store(), TODAY, ask) == 0 and not ask.calls


def test_a_batch_without_answers_stops_the_run_and_is_nobodys_fault(monkeypatch):
    monkeypatch.setattr(reader, "dearest", lambda text: 0.3)
    store, ask = _store(), _Asker(dollars=0.0, silent="abc")
    reader.read_new(_papers("abc"), store, TODAY, ask)
    assert len(ask.calls) == 1 and store == {"answers": {}, "spent": {WEEK: 0.0}}


def test_a_reading_that_failed_is_tried_once_more_and_keeps_what_was_known(monkeypatch):
    monkeypatch.setattr(reader, "overlooked", lambda *a: False)
    papers, store = {"a": (ISSUE, _found(*PAPER))}, _store()
    reader.read_new(papers, store, TODAY, _Asker("2 | TABLE QUIZ | ? | ?", 0.01))
    papers["a"], silent = (ISSUE, _found(*PAPER[1:])), _Asker("1 | QUIZ | ? | ?", 0.01, silent=("a",))
    for n in range(4):
        reader.read_new({**papers, **_papers([f"b{n}"])}, store, TODAY, silent)  # the others in the batch are answered
    assert sum("a" in c for c in silent.calls) == 2 and store["answers"]["a"]["text"] == "2 | TABLE QUIZ | ? | ?"


def test_a_refused_batch_costs_nothing_and_a_lost_one_is_not_known(monkeypatch):
    class _Refused(Exception):
        status_code = 400

    class _Api:
        cost = staticmethod(lambda *a, **k: 0.001)

        def __init__(self, error):
            self.error = error

        def run_batch(self, *a):
            raise self.error
    monkeypatch.setattr(reader, "_USED", {"input_tokens": 0, "output_tokens": 0, "asked": 0, "dollars": 0.0})
    monkeypatch.setattr(reader, "_api", lambda: _Api(_Refused("credit is too low")))
    assert reader.ask_claude({"a": "x"}, 0.1) == ({}, 0.0)
    monkeypatch.setattr(reader, "_api", lambda: _Api(TimeoutError()))
    assert reader.ask_claude({"a": "x"}, 0.1) == ({}, None)


def test_one_good_copy_is_always_in_the_release(tmp_path, monkeypatch):
    path, calls, fails = tmp_path / "readings.json", [], {"readings.json"}
    path.write_text("{}")

    def gh(args):
        calls.append(args[4].rsplit("/")[-1])
        return type("Done", (), {"returncode": int(calls[-1] in fails)})
    monkeypatch.setattr(reader.subprocess, "run", gh)
    monkeypatch.setattr(reader.time, "sleep", lambda s: None)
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


def test_the_page_uses_the_answer_of_that_issue_only(tmp_path, monkeypatch):
    path = tmp_path / "readings.json"
    path.write_text(json.dumps({"answers": {"a": {"issue": "2026-12-27", "text": "1 | Quiz | ? | ?"}, "b": {"issue": "2026-12-27", "tried": "x", "tries": 2}}}))
    monkeypatch.setattr(reader, "READINGS", str(path))
    monkeypatch.setattr(reader, "_STORE", None)
    assert reader.saved("a", ISSUE) == "1 | Quiz | ? | ?"
    assert reader.saved("a", date(2027, 1, 3)) is None and reader.saved("b", ISSUE) is None and reader.saved("c", ISSUE) is None
    monkeypatch.setattr(reader, "READINGS", str(tmp_path / "none.json"))
    monkeypatch.setattr(reader, "_STORE", None)
    assert reader.saved("a", ISSUE) is None
