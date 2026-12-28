"""Raphoe "What's on" cards made straight from the newsletters, free and with no AI (28/12/2026)."""
from datetime import date

import pytest

from scripts import enrich_site as es
from scripts import whats_on_cards as cards
from scripts import whats_on_dates as dates
from scripts import whats_on_notices as notices

pymupdf = pytest.importorskip("pymupdf")
SUNDAY = date(2026, 11, 29)
MASSES = ["Monday 30th November", "10 am Mass ~ Mary Boyle RIP", "7 pm Mass ~ John Gallagher (First Anniversary)"]
QUIZ = ["TABLE QUIZ NIGHT", "in the Viking House on Tuesday 8th December 2026 at", "9pm. Everyone welcome."]
SALE = ["CHRISTMAS CRAFT FAIR", "Sunday 13th December, 2pm to 5pm in St Peter's", "National School. Admission free."]


def _pdf(path, boxes, rules=()):
    """boxes: (left, top, lines). The first line of each is bold."""
    doc = pymupdf.open()
    page = doc.new_page(width=842, height=595)
    for left, top, lines in boxes:
        for n, line in enumerate(lines):
            page.insert_text((left, top + 12 * n), line, fontsize=10, fontname="hebo" if n == 0 else "helv")
    for left, right, height in rules:
        page.draw_line((left, height), (right, height))
    doc.save(path)
    return path


def _verdicts(found, issue=SUNDAY):
    return {" ".join(n["lines"])[:20]: v for v, _, _, n in notices.pick(found, issue)}


def test_each_box_in_the_pdf_is_its_own_notice(tmp_path):
    pdf = _pdf(tmp_path / "a.pdf", [(30, 40, MASSES), (440, 40, QUIZ), (440, 120, SALE),
                                    (440, 200, ["RECENTLY DECEASED: Mary Ward, whose funeral was on Friday 27th November."])])
    found = notices.pdf_notices(pdf)
    text = [" ".join(n["lines"]) for n in found]
    assert any("QUIZ" in t and "9pm" in t and "CRAFT" not in t for t in text)
    assert any("CRAFT FAIR" in t and "2pm to 5pm" in t and "QUIZ" not in t for t in text)
    kept = [t for v, _, lines, _ in notices.pick(found, SUNDAY) if v != "drop" for t in [" ".join(lines)]]
    assert len(kept) == 2 and not any("RIP" in t or "funeral" in t for t in kept)


def test_an_event_of_a_kind_never_seen_before_is_still_kept():
    odd = {"page": 1, "bold": True, "lines": ["The Spanish and Killybegs, Autumn 1588: a reassessment by Daniel McCall in the",
                                              "Tara Hotel, Thursday 17th December, 7pm. Presented by the history committee."]}
    assert _verdicts([odd]) == {"The Spanish and Kill": "keep"}


@pytest.mark.parametrize("line", [
    "Sunday Collection: €1,250. Thank you for your support on Sunday 22nd November.",
    "A.A. LOCAL MEETINGS are held in Dungloe Hospital on Sundays & Wednesdays 8.30-10.00pm.",
    "Lotto numbers for Tuesday 17th November were 4-1-5-2-3. No winner. Jackpot is €10,000.",
    "Parish Office opening hours: Monday to Friday 9.30am to 1pm.",
    "NOTICES FOR NEWSLETTER: email the parish before 12 noon on Thursday.",
    "VACANCY for an administrator, full-time. Send CV by Friday 11th December 5pm.",
    "The 7.30pm Mass on Friday October 30th will be offered for the repose of the soul of Eileen Harkin.",
])
def test_what_clearly_is_not_an_event_is_left_out(line):
    assert set(_verdicts([{"page": 1, "bold": False, "lines": [line]}]).values()) <= {"drop", "more"}
    if "Mass" not in line:
        assert set(_verdicts([{"page": 1, "bold": False, "lines": [line]}]).values()) == {"drop"}


def test_prayer_in_a_mass_timetable_gets_the_day_of_its_own_row(tmp_path):
    """The day is in a ruled box beside it; the row above belongs to another day."""
    left = [(20, 60, ["Thursday 3rd Dec"]), (120, 60, ["10:00am"]), (190, 60, ["Pat Boyle RIP"]),
            (20, 90, ["Friday 4th Dec"]), (120, 90, ["10:00am"]), (190, 90, ["Ann Ward (Anniversary)"]),
            (120, 102, ["6:30pm"]), (190, 102, ["Adoration of the Blessed Sacrament"])]
    pdf = _pdf(tmp_path / "t.pdf", left, [(15, 400, y) for y in (48, 78, 110)])
    shown = [line for v, _, lines, _ in notices.pick(notices.pdf_notices(pdf), SUNDAY) if v == "prayer" for line in lines]
    assert shown == ["Friday 4th Dec 6:30pm Adoration of the Blessed Sacrament"]


@pytest.mark.parametrize("text, expected", [
    ("Quiz on Tuesday 8th December at 9pm", {"date": "2026-12-08"}),
    ("Christmas display until 6 January. All welcome", {"date": "2026-11-29", "until": "2027-01-06"}),
    ("Weekend from Friday 9th to Sunday 11th April 2027", {"date": "2027-04-09", "until": "2027-04-11"}),
    ("Pilgrimage 26th August to 2nd September 2027", {"date": "2027-08-26", "until": "2027-09-02"}),
    ("Bingo every Tuesday at 8.30pm", {"weekly": ["tuesday"]}),
    ("Adoration Tuesday to Friday, 10am every week", {"weekly": ["tuesday", "wednesday", "thursday", "friday"]}),
    ("Holy Hour first Friday of each month at 7pm", {"monthly": "first friday"}),
    ("Carol singing December 19th & Sunday 20th", {"dates": ["2026-12-19", "2026-12-20"]}),
    ("Thus we meet every Monday at 7pm", {"weekly": ["monday"]}),
    ("The bazaar was held on Friday 6th November at 7pm", None),
])
def test_day_is_read_when_it_is_certain(text, expected):
    assert dates.when(text, SUNDAY, SUNDAY) == expected


@pytest.mark.parametrize("text", [
    "Quiz on Saturday 29th December 2026 at 9pm",  # the 29th is a Tuesday
    "There will be no adoration on Wednesday 23rd December or Wednesday 30th December",
    "Applications before Friday 11th December",
    "Baptism course on the last Tuesday, baptisms on the 1st & 3rd weekends, Saturday or Sunday",
])
def test_no_day_is_given_when_there_is_doubt(text):
    assert set(dates.when(text, SUNDAY, SUNDAY)) <= {"note", "at"}


def test_one_time_only_when_one_is_printed():
    assert cards.one_time("Friday 4th December at 7.00pm in the hall") == "7.00pm"
    assert cards.one_time("from 11am to 2pm") == "11am to 2pm"
    assert cards.one_time("Doors open at 8.30pm, show starts at 9.30pm") == ""
    assert cards.one_time("Adoration until 8pm") == "" and cards.one_time("after 10am Mass") == ""


def test_two_carol_services_are_never_joined():
    """13/12/2026: Falcarragh's 6pm school carols were folded into Ballyshannon's at 7pm."""
    def notice(*lines):
        return [{"page": 1, "bold": True, "lines": list(lines)}]
    read = {"a": (SUNDAY, notice("Christmas Carol Service in the church on Monday 21st December at 7pm. Retiring collection for the school. Everyone welcome.")),
            "b": (SUNDAY, notice("Christmas Carol Service in the church on Monday 21st December at 6pm. Retiring collection for the school. Everyone welcome."))}
    assert sorted(c["time"] for c in cards.build(read, SUNDAY)) == ["6pm", "7pm"]


def test_the_same_notice_in_two_newsletters_is_one_card():
    words = "A bus will leave for the Knock Night Vigil on Monday 7th December at 6.30 pm from the Cathedral Car Park. Bring a packed lunch."
    read = {k: (SUNDAY, [{"page": 1, "bold": True, "lines": [words]}]) for k in ("a", "b")}
    (card,) = cards.build(read, SUNDAY)
    assert card["group"] == "trips" and [s["parish"] for s in card["also"]] == ["b"]


def _site(root, boxes):
    folder = root / "parishes" / "raphoe"
    folder.mkdir(parents=True)
    _pdf(folder / "ardara.pdf", boxes)
    text = "".join(f"<p>{line}</p>" for _, _, lines in boxes for line in lines)
    (folder / "ardara-ocr.html").write_text(text, encoding="utf-8")
    return {"parishes": {"ardara": {"outcome": "ok", "display_name": "Ardara", "diocese": "Raphoe Diocese", "last_pdf_week": "2026-11-29"}}}


PADDING = [" ".join(f"{a}{b}{c}ing" for a in "bdf" for b in "aeiou" for c in "lmn"[n % 3:n % 3 + 1]) + f" row{chr(97 + n)}." for n in range(12)] + \
    [" ".join(f"{a}{b}{c}ed" for a in "gkps" for b in "aeiou") + "." for c in "bdlmnprt"]


def test_the_page_shows_the_newsletters_own_words(tmp_path):
    status = _site(tmp_path, [(30, 40, MASSES), (440, 40, QUIZ), (440, 120, SALE), (30, 200, PADDING)])
    es.build_events(tmp_path, status, SUNDAY)
    page = (tmp_path / "events/raphoe/index.html").read_text(encoding="utf-8")
    assert "TABLE QUIZ NIGHT" in page and "Tue 8 Dec · 9pm" in page and "Sun 13 Dec · 2pm to 5pm" in page
    assert "Mary Boyle" not in page and "newsletter dated 29/11/2026" in page
    assert page.index("TABLE QUIZ") < page.index("CRAFT FAIR")
    broadcast = (tmp_path / "events/raphoe/broadcast/index.html").read_text(encoding="utf-8")
    assert "CRAFT FAIR" not in broadcast  # more than a week away


def test_a_fault_shows_the_usual_page_and_never_stops_the_build(tmp_path, monkeypatch):
    status = _site(tmp_path, [(440, 40, QUIZ), (30, 200, PADDING)])
    monkeypatch.setattr(cards, "build", lambda *a: 1 / 0)
    es.build_events(tmp_path, status, SUNDAY)
    assert "What's on in Raphoe parishes" in (tmp_path / "events/raphoe/index.html").read_text(encoding="utf-8")


def test_without_the_pdf_reader_the_text_page_is_used(tmp_path, monkeypatch):
    status = _site(tmp_path, [(440, 40, QUIZ), (30, 200, PADDING)])
    monkeypatch.setattr(notices, "pymupdf", None)
    es.build_events(tmp_path, status, SUNDAY)
    assert "TABLE QUIZ NIGHT" in (tmp_path / "events/raphoe/index.html").read_text(encoding="utf-8")


def test_letters_a_font_has_no_code_for_are_mended():
    assert cards._mend("Glen\ufffdes and Le\ufffderkenny", {"glenties", "letterkenny"}) == "Glenties and Letterkenny"


def test_lotto_numbers_without_the_winners_name():
    found = [{"lines": ["CLG Test Lotto. The numbers drawn were 2,7,1,6,21,18.", "Congratulations to Mary Boyle who wins €100.", "The jackpot is now €3,750."]}]
    assert cards.lotto(found) == ["The numbers drawn were 2,7,1,6,21,18.", "The jackpot is now €3,750."]
    assert cards.lotto([{"lines": ["Masses at 9, 10, 11 on Sunday."]}]) == []
