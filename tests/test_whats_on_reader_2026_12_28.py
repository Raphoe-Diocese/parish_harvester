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
])
def test_the_day(say, quote, about, when):
    assert reader.day_of(say, quote, about, ISSUE, TODAY) == when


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
    ("Communion Service", "Communion Service Monday 10am"), ("Morning Prayer with Communion", "Morning Prayer with Communion, Tuesday 10am"),
])
def test_what_frank_wants_left_out(name, text):
    assert reader.owner_leaves_out(name, text)


@pytest.mark.parametrize("name, text", [
    ("Bingo", "Bingo on Monday 8pm in the hall. AA meeting next door."), ("Children's Mass and carols", "Children's Mass and carols, Thursday 5pm"),
    ("Service of Reconciliation", "Service of Reconciliation, Monday 7.30pm"), ("NA PIARSAIGH juvenile training", "NA PIARSAIGH juvenile training Friday 6pm"),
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


def test_without_an_answer_the_rules_make_the_cards():
    found = _found(*PAPER)
    rules = cards.build({"a": (ISSUE, found)}, TODAY, gated=True)
    assert rules and _when(_made(found, None)) == _when(rules)  # not read
    assert _when(_made(found, "3 | Tractor Run | ? | ?")) == _when(rules)  # nothing it names is printed: not this newsletter's answer
    assert _made(found, "") == []  # read, and nothing is on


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

    def __call__(self, asked):
        self.calls.append(sorted(asked))
        return {k: self.answer for k in asked if k not in self.silent}, self.dollars


def _store():
    return {"answers": {}, "spent": {}}


def test_a_newsletter_is_paid_for_once(monkeypatch):
    monkeypatch.setattr(reader, "overlooked", lambda *a: False)
    papers, store, ask = {"a": (ISSUE, _found(*PAPER)), "b": (ISSUE, _found(*PAPER[1:]))}, _store(), _Asker("1 | Table Quiz | ? | ?", 0.01)
    kept = []
    assert reader.read_new(papers, store, TODAY, ask, lambda: kept.append(1)) == 2
    assert reader.read_new(papers, store, TODAY, ask) == 0 and ask.calls == [["a", "b"]] and kept == [1]
    assert store["spent"] == {"2026-12-27": 0.01}
    papers["b"] = (ISSUE, _found(*PAPER[1:3]))  # a corrected newsletter is read again, the other is not
    assert reader.read_new(papers, store, TODAY, ask) == 1 and ask.calls[-1] == ["b"]


def test_a_second_reading_only_where_the_rules_saw_more_and_only_once():
    found = _found(*PAPER)
    ask, store = _Asker(f"{_box(found, 'Bowls')} | Bowls | Monday + 8pm | every monday", 0.01), _store()
    reader.read_new({"a": (ISSUE, found)}, store, TODAY, ask)  # it did not list the quiz
    assert ask.calls == [["a"], ["a"]] and store["answers"]["a"]["asked"] == 2
    reader.read_new({"a": (ISSUE, found)}, store, TODAY, ask)
    assert len(ask.calls) == 2


def test_the_weeks_money_is_never_overrun(monkeypatch):
    monkeypatch.setattr(reader, "PORTION", 2)
    monkeypatch.setattr(reader, "overlooked", lambda *a: True)
    papers = {k: (ISSUE, _found([f"QUIZ {k}", "Friday 8th January at 8pm"])) for k in "abcdefgh"}
    store, ask = _store(), _Asker("1 | QUIZ | ? | ?", 0.2)
    reader.read_new(papers, store, TODAY, ask)
    assert len(ask.calls) == 3 and store["spent"]["2026-12-27"] <= reader.LIMIT + 0.2  # two portions fit; a third began under the limit
    before = len(ask.calls)
    reader.read_new(papers, store, TODAY, ask)
    assert len(ask.calls) == before
    papers["next"] = (date(2027, 1, 3), _found(["QUIZ next", "Friday 8th January at 8pm"]))  # the next week has its own money
    reader.read_new(papers, store, date(2027, 1, 3), ask)
    assert ask.calls[before] == ["next"]


def test_a_reading_that_failed_is_tried_once_more_and_keeps_what_was_known(monkeypatch):
    monkeypatch.setattr(reader, "overlooked", lambda *a: False)
    papers, store = {"a": (ISSUE, _found(*PAPER))}, _store()
    reader.read_new(papers, store, TODAY, _Asker("2 | TABLE QUIZ | ? | ?", 0.01))
    papers["a"], silent = (ISSUE, _found(*PAPER[1:])), _Asker(dollars=0.01, silent=("a",))
    for _ in range(4):
        reader.read_new(papers, store, TODAY, silent)
    assert len(silent.calls) == 2 and store["answers"]["a"]["text"] == "2 | TABLE QUIZ | ? | ?"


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
