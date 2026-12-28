"""Raphoe "What's on" cards made straight from the newsletters, free and with no AI (28/12/2026)."""
from datetime import date

import pytest

from scripts import enrich_site as es
from scripts import whats_on_cards as cards
from scripts import whats_on_dates as dates
from scripts import whats_on_notices as notices
from scripts import whats_on_page as layout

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
    assert cards.lotto(found) == ["The numbers drawn were 2,7,1,6,21,18.", "The jackpot is now €3,750"]
    assert cards.lotto([{"lines": ["Masses at 9, 10, 11 on Sunday."]}]) == []


def test_a_line_broken_at_the_edge_of_its_box_runs_on():
    assert layout.flowing(["TABLE QUIZ NIGHT at the Viking House,", "Kincasslagh on Tuesday 29th Decem-", "ber at 9.00.", "Monday 8pm: Bowls", "Tuesday 7pm: Darts"]) == [
        "TABLE QUIZ NIGHT at the Viking House, Kincasslagh on Tuesday 29th December at 9.00.", "Monday 8pm: Bowls", "Tuesday 7pm: Darts"]


# ── Faults the independent check found, 28/12/2026 ───────────────────────
CHRISTMAS = date(2026, 12, 27)


@pytest.mark.parametrize("text", [
    "Wed. 30th Thurs 31st & Fri 1st Jan 2027 a Holy Hour will be held at 7.30pm.",
    "ON WEDNESDAY 30, THURSDAY 31 AND FRIDAY 1, WE WILL HAVE THREE HOLY HOURS AT 7.30PM.",
    "On Wednesday (30 December), Thursday (31 December) and Friday (1 January) we will have a Holy Hour at 7.30pm.",
])
def test_a_run_of_days_over_the_new_year(text):
    assert dates.when(text, CHRISTMAS, CHRISTMAS)["dates"] == ["2026-12-30", "2026-12-31", "2027-01-01"]


def _one(lines, today=CHRISTMAS, issue=CHRISTMAS):
    return cards.build({"a": (issue, [{"page": 1, "bold": True, "lines": lines, "rows": [], "every": [], "rules": []}])}, today)


def test_names_of_the_dead_and_collections_are_not_shown_over_a_notice():
    (card,) = _one(["Recent Deaths:", "John Boyle, Main Street", "Sunday Collection €932 Shrines €556",
                    "There will be no Legion of Mary meeting or Exposition until further notice."])
    assert "Boyle" not in " ".join(card["lines"]) and "€" not in " ".join(card["lines"])
    assert "a change" in card["when"]["note"]


def test_private_mass_intentions_are_left_out():
    assert _one(["11 am: Mary Boyle, Main Street", "9.30 am: John Boyle, Main Street"]) == []


def test_support_group_meetings_are_left_out():
    assert _one(["Test Friary: Fridays 8.30pm; or visit www.alcoholicsanonymous.ie"]) == []


def test_a_list_of_different_dates_gets_no_date_of_its_own():
    (card,) = _one(["Dates for the Year Ahead in 2027.", "Ash Wednesday", "February 10th", "Easter Sunday:", "Sunday 28th March.",
                    "Confirmation: Test Church,", "Saturday 10th April: 11:00am"])
    assert card["heading"] == "Dates for the Year Ahead in 2027" and card["when"]["note"] == "several dates"


def test_a_meeting_already_held_is_not_shown():
    assert _one(["The club held its AGM on Tuesday evening in the centre. Thank you to all who helped at the party last week, which raised €200."]) == []


def test_two_notices_printed_as_one_paragraph_are_two():
    cribs = "There are over seventy cribs on display in the church hall this Christmas, from every part of the world. The display will end on 6 January. All are very welcome at any time."
    hours = "On Wednesday 30, Thursday 31 December and Friday 1 January we will have a Holy Hour in the church asking for help for all who want it. Each Holy Hour will be at 7.30pm."
    assert notices.two_in_one(f"{cribs} {hours}") == [cribs, hours]
    assert notices.two_in_one("Bingo on Tuesday 5 January. All welcome. Tea after.") == []


def test_dates_of_one_list_stay_together(tmp_path):
    rows = ["CONFIRMATION DATES", "Saturday 16th January: 11 am - Test School", "Saturday 13th February: 3 pm - Second School"]
    _pdf(tmp_path / "a.pdf", [(30, 40, rows[:2]), (30, 68, rows[2:])])
    assert [n["lines"] for n in notices.pdf_notices(tmp_path / "a.pdf")] == [rows]


def test_an_old_newsletters_one_off_is_dropped_after_a_week():
    words = ["Blessing of Crib and Tree on Thursday at 9 p.m. All welcome."]
    assert _one(words, today=date(2027, 1, 4)) == []


def test_long_awkward_lines_do_not_hold_up_the_site():
    import time
    start = time.time()
    for text in ("Mon 1st " * 300, "1 & 2 " * 400, "Wednesday 30, " * 200, "a, " * 800, "MARY " * 500, "All welcome. " * 300, "10 am - " * 300):
        _one([text])
        notices.pick([{"page": 1, "bold": False, "lines": [text]}], CHRISTMAS)
    assert time.time() - start < 5


# ── Faults the second independent check found, 28/12/2026 ────────────────

def test_names_printed_over_a_notice_with_no_heading_are_not_shown():
    assert notices.trim(["Mary Test Boyle, Glasgow. Ann Test Gallagher, Loch Test. The Holy Rosary is prayed before Mass: every Tuesday (11am)"]) == \
        ["The Holy Rosary is prayed before Mass: every Tuesday (11am)"]
    found = notices.text_notices(["Mary Test Boyle, Glasgow. Ann Test Gallagher, Loch Test.", "The Holy Rosary is prayed before Mass: every Tuesday (11am)"])
    assert "Boyle" not in " ".join(found[-1]["lines"])


@pytest.mark.parametrize("lines", [
    ["Sunday October 25th 11 a.m.", "Mary Boyle (44th anniversary) + her", "parents and her late brothers", "Thursday 29th 7 p.m."],
    ["John James & Susan Test,", "Upper Main Street", "Mary Boyle, Test Road", "John Boyle, Chapel Road", "Sun 8th 11am.", "Ann Test Quay Rd. 1st Ann."],
    ["Month’s Mind Mass", "The Month’s Mind Mass for Mary Test will take place in the church on", "Saturday 31st October at 12 Noon."],
])
def test_lists_of_mass_names_never_make_a_card(lines):
    assert _one(lines, today=date(2026, 10, 25), issue=date(2026, 10, 25)) == []


def test_a_name_with_its_anniversary_is_cut_from_a_rosary_notice():
    (card,) = _one(["Mary Test R.I.P.", "Droim Test, 9th Anniversary", "The rosary will be recited every Monday at the Grotto at 7pm."])
    assert "Mary" not in " ".join(card["lines"]) and "Anniversary" not in card["heading"]


def test_one_row_of_a_mass_timetable_keeps_its_church_and_drops_the_intention():
    (card,) = _one(["Friday 8th Jan Frosses 10:00am Holy Mass", "Mountcharles 7:30pm Confession and Holy Hour"])
    assert card["lines"] == ["Friday 8th Jan Mountcharles 7:30pm Confession and Holy Hour"] and card["time"] == "7:30pm"
    (card,) = _one(["Tuesday 5th Jan Frosses 10:00am Mary Boyle RIP – Adoration after Mass to 11:30am"])
    assert "Boyle" not in card["lines"][0] and "Adoration" in card["lines"][0]


def test_a_label_and_date_list_is_cut_and_schools_stay_with_first_communion(tmp_path):
    doc = pymupdf.open(); page = doc.new_page(width=842, height=595)
    for n, (line, font) in enumerate([("First Communions:", "hebo"), ("Gaelscoil: Saturday, 8th May: 11:00 am", "hebo"), ("Scoil Test Naofa:", "hebo"), ("Saturday. 22nd May: 11:00am", "helv"),
                                      ("Graveyard Sunday:", "hebo"), ("Sunday, July 4th: 1:00pm", "helv")]):
        page.insert_text((30, 40 + 11 * n), line, fontsize=9, fontname=font)
    doc.save(tmp_path / "a.pdf")
    found = cards.build({"a": (CHRISTMAS, notices.pdf_notices(tmp_path / "a.pdf"))}, CHRISTMAS)
    assert {c["heading"].rstrip(":"): c["when"].get("dates") or [c["when"].get("date")] for c in found} == {
        "First Communions": ["2027-05-08", "2027-05-22"], "Graveyard Sunday": ["2027-07-04"]}


def test_every_day_of_a_run_is_on_the_radio_page_with_its_own_line():
    rows = [{"page": 1, "bold": False, "lines": ["Monday 28 10 am Mass John Test RIP", "8am: Rosary and Benediction", "Tuesday 29 10 am Mass Mary Test RIP", "8am: Rosary and Benediction"], "rows": []}]
    made = cards.build({"a": (CHRISTMAS, rows)}, CHRISTMAS)
    dated, _ = cards.as_events(made, {"a": ({"href": "/a.html"}, CHRISTMAS)})
    assert [(e["date"].day, e["text"].split()[1]) for e in dated] == [(28, "28"), (29, "29")]


def test_headings_of_a_scanned_newsletter_are_kept():
    page = '<p>Mary Boyle, Main Street</p><h3 class="b-head">Eucharistic Adoration</h3><p>Each Tuesday from 7.30pm - 8.45pm. All welcome.</p>'
    found = cards.parish_notices(notices_path := __import__("pathlib").Path("none.pdf"), page, [], set())
    assert found[-1]["lines"][0] == "Eucharistic Adoration" and not notices_path.exists()


def test_same_start_printed_twice_is_one_time():
    assert cards.one_time("Ardaghey 9:00pm VIGIL 9pm till Midnight") == "9pm till Midnight"
    assert cards.one_time("Mass at 7pm, bingo 8pm") == ""


# ── Faults seen on weeks the method had never met, 28/12/2026 ────────────

def test_a_scan_that_was_not_read_is_left_out_and_said_so(tmp_path):
    good = ["Bingo every Tuesday night in the hall at 8.30pm. Everyone is welcome to come along and join us."] * 5
    bad = ["Bingo | e k e r «every» Tuesday “ ” night t h in the h ha|l at 8.30pm. = Everyone ~is w [come"] * 5
    assert not notices.badly_read(good) and notices.badly_read(bad)
    status = _site(tmp_path, [(440, 40, QUIZ), (30, 200, PADDING)])
    folder = tmp_path / "parishes/raphoe"
    (folder / "test-ocr.html").write_text("".join(f"<p>{x}</p>" for x in bad), encoding="utf-8")
    status["parishes"]["test"] = {**status["parishes"]["ardara"], "display_name": "Test Parish"}
    es.build_events(tmp_path, status, SUNDAY)
    page = (tmp_path / "events/raphoe/index.html").read_text(encoding="utf-8")
    assert "could not be read clearly enough" in page and "Test Parish</a>" in page and "ha|l" not in page and "TABLE QUIZ NIGHT" in page


def test_one_line_of_a_scanned_mass_list_is_left_out():
    line = "Sat 05 Dec 6.30pm Mary, John & Ann Test Boyle, Loch na Test Ann & John Boyle, Test East Mary & Sarah Test Boyle Eddie Test, Annagry"
    assert cards.build({"a": (CHRISTMAS, [{"page": 0, "bold": False, "lines": [line]}])}, date(2026, 12, 1)) == []


def test_adoration_run_on_after_the_mass_names_keeps_only_itself():
    lines = ["Saturday 21st November : 07.00pm - John Test (5th Anniversary) Ann Test (24th Anniversary)",
             "Sunday 22nd November : 09.00am - Special Intentions 11.00am - John Test (Anniversary) & deceased family members Adoration of the Blessed Sacrament on Monday 11am - 7pm Final Hymn: Test"]
    (card,) = cards.build({"a": (date(2026, 11, 22), [{"page": 0, "bold": False, "lines": lines}])}, date(2026, 11, 22))
    assert card["lines"] == ["Adoration of the Blessed Sacrament on Monday 11am - 7pm"] and card["when"] == {"printed": ["monday"]}


def test_a_private_anniversary_mass_is_cut_from_a_notice():
    out = _one(["ADORATION: No Adoration on Wednesday 30th December.", "1st Anniversary: The 7.30pm mass on Wednesday December 30th will be offered for the repose of the soul of Mary Test, Testtown."])
    assert "Mary" not in str(out)


def test_mass_cards_for_sale_are_not_an_event():
    assert _one(["PARISH CHRISTMAS CARDS - Are now available! A pack of five are €5. The Recipient’s intentions are included in all Masses from 25th December until 1st January. The cards are ON SALE in the Sacristy."],
                today=date(2026, 12, 1), issue=date(2026, 11, 29)) == []


def test_a_time_the_scan_split_is_mended():
    assert notices.clean("before Mass: every Sunday (1 1am)") == "before Mass: every Sunday (11am)"
    assert notices.clean("Rooms 1 2 and 3 at 9: 30 am") == "Rooms 1 2 and 3 at 9:30 am"


def test_two_far_apart_dates_in_one_notice_are_not_both_its_own():
    text = "Choir practice Friday 1st January at 8pm. Pilgrimage to Medjugorje departs on September 8th 2027 for 8 nights."
    assert dates.when(text, CHRISTMAS, CHRISTMAS)["note"] == "several dates"


# ── Days that belong to something else, 28/12/2026 ───────────────────────

@pytest.mark.parametrize("text", [
    "CROCHET Crochet class is every Wednesday morning 11am. ADULT BADMINTON Adult badminton is every Monday evening at 7pm.",
    "Test Concern Bazaar will take place on Sunday January 3rd at 3pm and our annual Carol Singing is on Saturday January 9th & Sunday 10th from 11am.",
    "There will be an Ultreya on Wed Jan 6th at 7:30pm. Then come join us on Sun Jan 10th at 3.00pm for 30 min Adoration.",
])
def test_days_of_two_different_things_are_not_given_to_the_first(text):
    (card,) = _one([text])
    assert "note" in card["when"] and not card["time"]


@pytest.mark.parametrize("text, days", [
    ("EUCHARISTIC ADORATION Tuesdays Frosses 10:30am Thursdays Ardaghey 7:00pm Confession available on request. Fridays Mountcharles 3:00pm", ["tuesday", "thursday", "friday"]),
    ("Adoration of the Blessed Sacrament every Wednesday 10 am - 1 pm. Confessions after the 10am Mass every Saturday in the Side Chapel.", ["wednesday"]),
])
def test_adoration_keeps_its_own_days(text, days):
    (card,) = _one([text])
    assert card["when"]["weekly"] == days


def test_an_undated_appeal_for_volunteers_borrows_no_day():
    notice = {"page": 1, "bold": True, "lines": ["Volunteers requested for a Bereavement Group who could provide help to people who suffer bereavements, to say the",
              "Rosary at the wake or assist in picking readings for the requiem mass. A meeting will be held in due course for all volunteers."]}
    assert notices.judge(notice, CHRISTMAS, "Thursday 10th")[1] != "in the Mass list"


@pytest.mark.parametrize("lines", [
    ["Thursday 7th January Afternoon", "Old Golf Course Rd.,", "The Glebe, Main Street & Castle Street."],
    ["Our Lady of Test Church, Testtown", "Sunday 3rd January at 9:30am"],
    ["Christmas Day Friday 1st January", "11:00am The Nativity of the Lord"],
    ["ST VINCENT DE PAUL CHRISTMAS APPEAL, Saturday 2nd & Sunday 3rd January.", "Envelopes will be handed out. Please give generously."],
])
def test_streets_called_to_mass_times_and_appeals_are_not_events(lines):
    assert _one(lines) == []


def test_a_name_beside_a_time_is_cut_from_a_scanned_day():
    (card,) = cards.build({"a": (CHRISTMAS, [{"page": 0, "bold": False, "lines": ["Monday 28th", "- 9.30 am: John Test, Testtown", "- 7 pm: Carol Service"]}])}, CHRISTMAS)
    assert "Testtown" not in str(card["lines"]) and card["time"] == "7 pm"


def test_deaths_run_on_after_adoration_are_cut():
    out = _one(["ADORATION: Thursday 10.30am - 10.00pm.", "Recent Deaths: We offer sympathy to the family of Ann Test, Test Tce., Testtown, whose funeral takes place on Sunday."])
    assert "Ann Test" not in str(out) and "10.30am - 10.00pm" in str(out)


def test_before_this_wednesday_is_a_closing_date():
    assert "date" not in dates.when("Please leave food items in the Prayer Room before this Wednesday 6th January.", CHRISTMAS, CHRISTMAS)


def test_one_bad_newsletter_does_not_cost_the_others(monkeypatch):
    real = notices.pick
    monkeypatch.setattr(notices, "pick", lambda n, *a: 1 / 0 if n == "bad" else real(n, *a))
    good = [{"page": 1, "bold": True, "lines": ["Bingo every Tuesday in the hall at 8pm. All welcome."], "rows": []}]
    assert len(cards.build({"b": (CHRISTMAS, good)}, CHRISTMAS)) == 1
    monkeypatch.setattr(notices, "ordinary_words", lambda n: set())
    assert len(cards.build({"a": (CHRISTMAS, "bad"), "b": (CHRISTMAS, good)}, CHRISTMAS)) == 1


# ── Faults the third independent check found, 28/12/2026 ─────────────────

def test_a_time_in_brackets_after_several_days_is_not_given_to_them_all():
    (card,) = _one(["The Holy Rosary is prayed before Mass: every Tuesday-Friday & Sunday (11am)"])
    assert card["time"] == "" and "(11am)" in card["lines"][0]  # still in the newsletter's own words


def test_money_raised_at_the_last_quiz_is_cut_from_the_next():
    (card,) = _one(["A word of Thanks to all who supported and donated", "to the recent QUIZ €900 was collected towards the party.", "The next QUIZ will be held on Friday 8th of January."])
    assert "€900" not in " ".join(card["lines"]) and card["when"]["date"] == "2027-01-08"


def test_the_funeral_note_stays_with_the_adoration():
    found = notices.text_notices(["Adoration of the Blessed Sacrament in the Oratory", "Wednesdays 10 am - 1 pm", "*Please note if there is a funeral on a Wednesday morning there will be no adoration.*"])
    (card,) = cards.build({"a": (CHRISTMAS, found)}, CHRISTMAS)
    assert card["when"] == {"weekly": ["wednesday"]} and "funeral" in " ".join(card["lines"])


def test_a_day_only_being_talked_about_is_not_shown():
    text = "Adoration in the church. Fr. Test would be open to ideas regarding the time. The following options could be considered: 10:30am on Mondays or 3pm on Fridays."
    assert "note" in dates.when(text, CHRISTMAS, CHRISTMAS)


def test_an_exhibition_under_way_shows_its_last_day():
    assert dates.when("Photography exhibition, dates: 20th December 2026 to 10th January 2027.", CHRISTMAS, CHRISTMAS) == {"date": "2026-12-20", "until": "2027-01-10"}
