"""The "What's on" pages of every diocese but Raphoe: only what plainly is an event, each with its own day (28/12/2026)."""
import tempfile
from datetime import date, timedelta

import pytest

from scripts import enrich_site as es
from scripts import whats_on_cards as cards
from scripts import whats_on_gate as gate
from scripts import whats_on_notices as notices

pymupdf = pytest.importorskip("pymupdf")

ISSUE = date(2026, 12, 27)
TODAY = date(2026, 12, 28)


def _made(*boxes, issue=ISSUE, today=TODAY):
    """The cards for boxes of print in a PDF."""
    doc = pymupdf.open()
    page = doc.new_page(width=900, height=1200)
    top = 40
    for box in boxes:
        for n, line in enumerate([box] if isinstance(box, str) else box):
            page.insert_text((30, top), line, fontsize=10, fontname="hebo" if n == 0 else "helv")
            top += 12
        top += 60
    with tempfile.TemporaryDirectory() as folder:
        doc.save(f"{folder}/a.pdf")
        found = notices.pdf_notices(f"{folder}/a.pdf")
    return cards.build({"a": (issue, found)}, today, gated=True)


def _days(made):
    return {c["heading"]: {k: v for k, v in c["when"].items() if k in ("date", "dates", "until", "weekly", "printed", "note")} for c in made}


@pytest.mark.parametrize("lines", [
    ["Feast of the Holy Innocents: Monday 28th December. Mass at 10am."],
    ["World Day of Peace", "The 60th World Day of Peace will be celebrated on Friday 1st January at all Masses."],
    ["The Pope's Intentions for January 2027: let us pray on Friday 1st January for families."],
    ["The Parish Office will reopen on Monday 4th January at 10am."],
    ["The next bulletin will be on Sunday 10th January. Items for the bulletin by Wednesday 6th January at noon."],
    ["Anam Cara bereavement support meeting on Wednesday 6th January at 7.30pm in the hotel."],
    ["The December draw takes place on Sunday 10th January at 1pm."],
    ["The Courthouse Cafe volunteers wish all our customers a very Happy Christmas. We reopen on Monday 4th January at 10am."],
    ["Playgroup is looking for a room assistant, 22 hours per week, Monday to Friday 9am to 1pm."],
    ["Parish Finance Committee: Tuesday 19th January at 7pm."],
    ["Mass Times: Saturday 7pm, Sunday 9am and 11am, weekdays 10am. Rosary before Mass."],
    ["Those we love don't go away, they walk beside us every day. Sadly missed, Monday 28th December 10am."],
    ["NEW YEAR BLESSINGS", "Fr Pat and the team wish all our parishioners a happy New Year. Epiphany: Wednesday 6 January 10am."],
    ["Come to our weekly Monday evening meetings from 7.30pm to 9pm in the Pastoral Centre.", "Further information: www.RecoveryIreland.ie. Please come and see; it's free."],
    ["CIVIC AWARDS 2027: The County Council's Civic Awards are now open for nominations. Closing Friday 8th January."],
    ["Our parish cribs will be put in place on Sunday 3rd January and will remain until the 2nd February."],
    ["Bank Holidays: 10.00a.m. (Church closes at 11.00 a.m.) Mass Monday 10am, Tuesday 10am."],
    ["Helen would like to thank all who came to the coffee day in the hall on Sunday 20th December at 11am."],
])
def test_what_is_not_an_event_gets_no_card(lines):
    assert _made(lines) == []


@pytest.mark.parametrize("lines", [
    ["TABLE QUIZ", "in the Village Inn on Friday 8th January at 9pm. All welcome."],
    ["CHRISTMAS CHEER on Tuesday 5th January from 11am to 1pm.", "Tea, coffee and cake. All welcome to come along."],
    ["Coffee Morning in the Parish Centre on Tuesday 5th January at 10.30am."],
])
def test_an_event_gets_a_card_with_its_day(lines):
    (card,) = _made(lines)
    assert card["when"]["date"] in ("2027-01-08", "2027-01-05") and card["sure"]


def test_two_things_in_one_box_each_keep_their_own_day():
    made = _made(["Seniors and Friends: our next social evening is Tuesday 5th January 7pm in the Community", "Centre. All welcome. Also, seniors and friends have an upcoming tour of the Workhouse,",
                  "Wednesday the 13th of January 11.30 am."])
    assert sorted(c["when"]["date"] for c in made) == ["2027-01-05", "2027-01-13"]
    assert {c["when"]["date"]: c["time"] for c in made} == {"2027-01-05": "7pm", "2027-01-13": "11.30 am"}


@pytest.mark.parametrize("lines, day", [
    (["Annual Christmas concert on Sunday 27th December at 8pm. Admission €10.", "The Centre will reopen on Monday 4th January."], None),
    (["St. Mary's Primary School Open Day will take place on Tuesday 5 January 2027.", "Online applications will open at 12 noon on Wednesday 6 January and close on Wednesday 20 January."], "2027-01-05"),
    (["Eucharistic Adoration: Will resume on Friday 15th January", "Church Arrangements for January: Zelda Plume (Sun 3rd & 10th) Rufus Quill (Sun 17th, 24th)"], "2027-01-15"),
    (["Coffee morning on Sunday 3rd of January 11am to 1pm in the hall in aid of the Christmas party", "which will be held on Friday the 22nd of January."], "2027-01-03"),
    (["Carol Service: Sunday 3rd January at 5 pm", "Communal Rite of Reconciliation Monday 4th January at 7 pm"], "2027-01-03"),
])
def test_another_things_date_is_never_the_events(lines, day):
    made = _made(lines)
    assert [c["when"].get("date") for c in made] == ([day] if day else [])


def test_days_in_a_list_are_all_there_or_none():
    (card,) = _made(["EUCHARISTIC ADORATION", "Tuesdays Frosses 10:30am –11:30am", "Thursdays Ardaghey", "7:00pm – 8:00pm", "Confession available on request.", "Fridays Mountcharles 3:00pm – 4:00pm"])
    assert "note" in card["when"] or card["when"]["weekly"] == ["tuesday", "thursday", "friday"]


def test_every_day_and_all_but_one_day():
    assert _days(_made(["Rosary: at 8 pm in Abbey Church (except Saturdays) and relayed on the radio."])).popitem()[1].keys() == {"note"}
    (card,) = _made(["Exercise class daily at 9.30 a.m. in the Parish Hall. All are welcome."])
    assert len(card["when"]["weekly"]) == 7


def test_a_season_that_is_over_is_over():
    assert _made(["For the four Sundays of Advent there will be a Holy Hour every Sunday from 4-5pm in the church."]) == []


def test_no_bingo_is_not_bingo():
    (card,) = _made(["Parish Bingo every Friday at 8.30pm in the hall. There will be no bingo on Friday 1st January."])
    assert card["when"]["note"] == "a change: read the notice"


@pytest.mark.parametrize("line", [
    "Fri 1st Jan 10am Rufus & Zelda Quill, Main Street.",
    "Friday 18th 10am Zelda O'Quill and her father Rufus",
    "Mon. 28th Dec. - 10.30 am - Zelda & Rufus Plume.",
])
def test_whom_a_mass_is_for_is_never_shown(line):
    made = _made([line, "Friday 8th January at 8pm: Table Quiz in the hall. All welcome."])
    assert made and not any(name in " ".join([c["heading"], *c["lines"]]) for c in made for name in ("Quill", "Rufus", "Plume"))


def test_mass_names_after_the_word_mass_are_cut():
    text = " ".join(gate.without_names(["Fri 18th Dec: 6pm – 6.50pm: Exposition of the Blessed Sacrament & Rosary 7.00pm: Mass: Rufus Quill, Quay Road, Zelda Plume, Quay Road."]))
    assert "Exposition" in text and "Quill" not in text and "Plume" not in text


@pytest.mark.parametrize("lines", [["Mass in Holy Rosary Church, Tuesday 29 December at 10.00 am."], ["Our Lady of the Rosary Church Culfadda", "Tuesday 29th December 10.00am"]])
def test_a_church_called_holy_rosary_is_not_a_rosary(lines):
    assert _made(lines) == []


@pytest.mark.parametrize("title, text, whole", [
    ("Adoration of the Blessed", "Adoration of the Blessed Sacrament Each Tuesday 10am –9pm", "Adoration of the Blessed Sacrament"),
    ("BINGO EVERY MONDAY NIGHT AT", "BINGO EVERY MONDAY NIGHT AT 9.00PM", "BINGO EVERY MONDAY NIGHT"),
    ("The adoration will close", "The adoration will close on Monday 21st December and resumes again on Monday 4th January.", "The adoration will close on Monday 21st December and resumes again on Monday 4th January."),
])
def test_a_heading_is_whole(title, text, whole):
    assert gate.tidy(title, text) == whole


def test_a_range_and_a_time_that_is_a_bible_verse():
    (trip,) = _made(["Armagh Lourdes Pilgrimage 2027 will take place from 9th to the 14th of May 2027. Booking now."])
    assert (trip["when"]["date"], trip["when"]["until"]) == ("2027-05-09", "2027-05-14")
    (liturgy,) = _made(["Children's Liturgy will recommence on Sunday 10th January", "Colossians 3:12-21 Luke 2:22-40"])
    assert liturgy["when"]["date"] == "2027-01-10" and liturgy["time"] == ""


def test_last_years_number_printed_out_of_habit():
    (card,) = _made(["Table Quiz in Moore's Bar on Monday the 28th of December 2025 at 8.30pm. All welcome."])
    assert card["when"]["date"] == "2026-12-28"


def test_a_date_after_the_afternoon():
    (card,) = _made(["New Year's Peace Service will be held in the church on Sunday afternoon 3rd January at 4.00pm. All welcome."])
    assert (card["when"]["date"], card["time"]) == ("2027-01-03", "4.00pm")


HOME = "/parishes/elphin/quaytown.html"


def _checked_by_hand(text="The Quay Band concert, 7:30pm, St Patrick's Church.", away=3):
    return {"date": TODAY + timedelta(away), "text": text, "parishes": [{"name": "Quaytown", "href": HOME, "reviewed": True}]}


def _card(text, parish="quay", also=(), **when):
    return {"parish": parish, "also": [{"parish": k} for k in also], "when": when or {"date": (TODAY + timedelta(3)).isoformat()}, "lines": [text]}


HREFS = {"quay": HOME, "other": "/parishes/elphin/other.html"}


def test_events_checked_by_hand_are_kept_and_not_shown_twice():
    events = [_checked_by_hand(), _checked_by_hand("Over already.", -3),
              {"date": TODAY + timedelta(4), "text": "Found by the machine.", "parishes": [{"name": "X", "href": "/x"}]}]
    same, other = _card("The Quay Band concert in St Patrick's Church at 7.30pm"), _card("Bingo in the hall at 8pm")
    checked, left = es._hand_checked(events, [same, other], TODAY, HREFS)
    assert [e["text"][:13] for e in checked] == ["The Quay Band"] and left == [other]


def test_events_checked_by_hand_never_take_another_event_away():
    soon = (TODAY + timedelta(3)).isoformat()
    bingo = [_checked_by_hand("Bingo at 8pm.")]
    for card in (_card("Bingo in the Parish Hall at 9pm", parish="other"),  # another parish
                 _card("Bingo in the hall at 8pm and the youth club trip", date=None, dates=[soon, "2027-01-08"]),  # more days than the checked one
                 _card("Bingo in the hall at 8pm. Youth club trip 8th January", note="several dates", at=soon),
                 _card("Bingo in the hall at 8pm and an art exhibition", date=soon, until="2027-01-08"),
                 _card("Bingo in the hall at 8pm", also=["other"])):  # another parish prints it too
        assert es._hand_checked(bingo, [card], TODAY, HREFS)[1] == [card]
    assert es._hand_checked(bingo, [_card("Bingo in the hall at 8pm")], TODAY, HREFS)[1] == []


def test_one_bad_notice_does_not_cost_a_diocese_its_page(monkeypatch, capsys):
    real = gate.refuse

    def refuse(title, *rest):
        if "Quiz" in title:
            raise KeyError("bad")
        return real(title, *rest)
    monkeypatch.setattr(gate, "refuse", refuse)
    made = _made(["Table Quiz in the Village Inn on Friday 8th January at 9pm."], ["Coffee Morning in the Parish Centre on Tuesday 5th January at 10.30am."])
    assert [c["when"]["date"] for c in made] == ["2027-01-05"] and "::warning::" in capsys.readouterr().out


def test_the_same_line_printed_twice_is_one_card():
    assert len(_made(["Adoration", "Wednesday 10am-10pm"], ["Adoration", "Wednesday 10am-10pm"])) == 1


def test_every_diocese_has_the_new_page_and_only_raphoe_goes_without_the_gate(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(es.whats_on_cards, "read_site", lambda site, covered, para: ({}, {}, []))
    monkeypatch.setattr(es.whats_on_cards, "build", lambda read, today, gated=False, answers=None: seen.append(gated) or [])
    for slug in ("raphoe", "derry"):
        assert es._whats_on(tmp_path, {}, slug.title(), slug, TODAY) is None
    assert seen == [False, True] and es.CARD_DIOCESES is None


def test_a_line_across_the_notice_starts_another():
    made = _made(["A limited number of copies of this book are for sale in the Pastoral Centre, cost 20 euro.", "-" * 40, "Family Christmas Experience at the Shrine. This free family event takes place on Sunday 3rd January at 5pm."])
    assert [c["when"].get("date") for c in made] == ["2027-01-03"] and "book" not in " ".join(made[0]["lines"])


def test_no_adoration_is_never_shown_as_adoration():
    made = _made(["No evening Mass and no overnight Adoration: SATURDAY 2ND JANUARY 2027: 10.00 a.m."])
    assert all("date" not in c["when"] and not c["heading"].startswith("Adoration") for c in made)


def test_put_off_is_a_change_not_a_run_of_days():
    (card,) = _made(["The Camogie Club bake sale has been deferred until January 31st."])
    assert card["when"]["note"] == "a change: read the notice"


@pytest.mark.parametrize("line", ["from 1lam to 4pm", "12 30pm \u2013 1.00pm"])
def test_the_end_is_never_shown_as_the_start(line):
    assert cards.one_time(f"Advent service every Wednesday {line} in the church") in ("", "12 30pm \u2013 1.00pm")


def test_a_meal_every_day_is_not_an_event_every_day():
    made = _made(["Annual Coffee morning on New Year's Day in the Courthouse Cafe from 10am to 2pm.", "The money will continue providing a meal every day for 70 students."])
    assert made and all("weekly" not in c["when"] for c in made)


def test_two_runs_of_days_are_left_to_the_notice():
    (card,) = _made(["CHAIR YOGA in the Parish Centre, from Monday 11 Jan to 22 Feb at 11am and from Tuesday 12 Jan to 16 Feb at 11.15 am."])
    assert "note" in card["when"]


@pytest.mark.parametrize("text", ["8pm: R. Quill Sun. 20th Dec. 10am: School Children 12 noon: Z. Plume", "Carol Service. Mon-Fri Mass at 9.30am Cortown at 6.30pm-Rufus & Zelda Quill"])
def test_names_beside_the_hours_of_masses_are_refused(text):
    assert gate.refuse("Carol Service", [text], {"date": "2027-01-03"}, False) == "names"


def test_a_woman_called_carol_is_not_a_carol_service():
    assert not gate._act("Rufus & Carol O\u2019Quill,") and gate._act("Carol Service")


def test_the_day_of_the_next_heading_is_not_borrowed():
    made = _made(["Pre-Marriage Course: It is strongly recommended to take part in a course; for bookings contact 052 612 4144.", "Reconciliation Service: First Saturday of the month at 10.00 am. All are welcome."])
    assert all("note" in c["when"] for c in made if c["heading"].startswith("Pre"))


def test_a_meeting_does_not_take_the_day_of_the_party_below_it():
    made = _made(["Our own Guild Christmas meeting takes place in the Community Hall, hope to see you all there.", "The invitations to the Senior Citizens Christmas Party should all be delivered by now.",
                  "We are looking forward to seeing you all on Sunday next, 3rd January at 1.30pm."])
    assert all("note" in c["when"] for c in made if "Guild" in c["heading"])


def test_first_saturday_devotions_that_are_over_get_no_card():
    assert _made(["The Communal First Saturday devotions will be held on Saturday the 5th December commencing at 9.20 am in the Church of the Sacred Heart."]) == []


def test_opening_hours_are_not_the_hours_of_adoration():
    made = _made(["Open daily from 10am to 5pm EUCHARISTIC ADORATION: Fridays, 10.30am-5.00pm"])
    assert [(c["when"].get("weekly"), c["time"]) for c in made] == [(["friday"], "10.30am-5.00pm")]


@pytest.mark.parametrize("lines, heading", [
    (["There will be no morning Mass or Eucharistic Adoration this Friday."], "no"),
    (["Please note: no Eucharistic Adoration in St Mary's on Tuesday 29th December."], "no"),
])
def test_the_no_stays_in_front_of_what_is_off(lines, heading):
    for card in _made(lines):
        assert "date" not in card["when"] and heading in card["heading"].lower().split()


def test_bingo_every_week_that_resumes_later_is_a_change():
    (card,) = _made(["Bingo - Every Wednesday in the Community Complex at 8.15 p.m. New and visiting players are welcome.", "Light refreshments provided.", "Bingo resumes on 6th January."])
    assert card["when"]["note"] == "a change: read the notice"


def test_two_places_with_days_of_their_own_are_left_to_the_notice():
    made = _made(["Confirmation Preparation Programme", "Kilbeg: 13th, 20th, 27th January", "Dunmore: 14th, 21st, 28th January"])
    assert all("note" in c["when"] for c in made)


def test_until_a_feast_day_is_not_that_day():
    made = _made(["This prayer movement invites every parish prayer group to journey together until the Feast of the Sacred Heart on 4th June 2027."])
    assert all("date" not in c["when"] for c in made)
