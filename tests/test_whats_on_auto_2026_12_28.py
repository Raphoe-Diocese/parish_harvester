"""The card list made from the newsletters (scripts/whats_on_auto.py). Nothing is called."""
from datetime import date

from scripts import whats_on_auto as auto
from scripts import whats_on_page as page

ISSUE = date(2026, 12, 20)
LINES = [
    "Table Quiz Night",                                                   # 1
    "Tuesday 29th December in the Viking House at 9.00pm.",               # 2
    "Eucharistic Adoration",                                              # 3
    "Frosses: Every Tuesday 10am to 11am",                                # 4
    "No Adoration on Tuesday 29th December.",                             # 5
    "Parents' Liturgy Group meets Thursday 7th January at 8pm.",          # 6
    "St Naul's Lotto numbers 1-4-7-2-5 drawn 13 December jackpot €500",   # 7
    "Monday 28",                                                          # 8
    "Raphoe: 7pm: Divine Mercy Holy Hour",                                # 9
]


def _item(start, end, kind="community", **more):
    return {"kind": kind, "start": start, "end": end, **more}


def _make(*items, lines=LINES):
    return auto.make_list({"a": {"events": list(items)}}, {"a": (lines, ISSUE)})


def test_shown_words_are_cut_from_the_newsletter():
    data, _ = _make(_item(1, 2, title="table quiz night", time="9.00pm", place="the viking house", date="2026-12-29"))
    card = data["cards"][0]
    assert (card["heading"], card["place"], card["date"]) == ("Table Quiz Night", "the Viking House", "2026-12-29")
    assert card["sources"][0]["lines"] == LINES[:2]
    page._check(data)


def test_what_is_not_printed_is_dropped_and_noted():
    data, notes = _make(_item(1, 2, title="Grand Quiz", time="8pm", place="Town Hall", date="2026-12-29"),
                        _item(1, 2, title="Table Quiz Night", date="2027-01-05"),
                        _item(3, 4, "prayer", title="Eucharistic Adoration", weekly=["friday"]))
    card, adoration = data["cards"]  # the adoration is kept, without the Friday that is not printed
    assert adoration["weekly"] == [] and len(data["cards"]) == 2
    assert (card["heading"], card["time"], card["place"]) == ("Table Quiz Night", "", "")
    said = " | ".join(notes)
    assert "Town Hall" in said and "2027-01-05 not printed" in said and "weekly day not printed" in said


def test_a_time_is_not_found_inside_a_longer_time():
    assert not auto.printed_span("1pm", ["at 11pm"]) and not auto.printed_span("30", ["at 7.30"])
    assert auto.printed_span("7.30 pm", ["at 7.30pm sharp"]) == "7.30pm"


def test_lotto_numbers_must_be_printed():
    data, _ = _make(_item(7, 7, "lotto", title="St Naul's", numbers="1-4-7-2-5", drawn="13 December",
                          jackpot="jackpot €500"))
    assert data["lotto"][0]["drawn_on"] == "2026-12-13" and data["cards"] == []
    data, _ = _make(_item(7, 7, "lotto", title="St Naul's", numbers="1-4-7-2-6"))
    assert data["lotto"] == []


def test_cancelled_day_is_taken_off():
    data, _ = _make(_item(3, 4, "prayer", title="Eucharistic Adoration", weekly=["tuesday"]))
    card = data["cards"][0]
    assert card["off"] == ["2026-12-29"] and LINES[4] in card["sources"][0]["lines"] and card["prayer"]


def test_parish_groups_are_left_out_but_devotions_stay():
    data, _ = _make(_item(6, 6, title="Liturgy Group", date="2027-01-07"),
                    _item(9, 9, "church", title="Divine Mercy Holy Hour", time="7pm", date="2026-12-28"))
    assert [c["heading"] for c in data["cards"]] == ["Divine Mercy Holy Hour"]
    assert data["cards"][0]["sources"][0]["lines"] == ["Monday 28", "Raphoe: 7pm: Divine Mercy Holy Hour"]


def test_repeats_across_parishes_are_one_card():
    lines = ["There are over seventy Cribs on display in St Eunan's Church, Raphoe.",
             "The display will end on 6 January. All are welcome."]
    item = _item(1, 2, "church", title="Cribs on display", place="St Eunan's Church", until="2027-01-06")
    data, _ = auto.make_list({"a": {"events": [item]}, "b": {"events": [item]}},
                             {"a": (lines, ISSUE), "b": (lines, ISSUE)})
    assert len(data["cards"]) == 1 and [s["parish"] for s in data["cards"][0]["sources"]] == ["a", "b"]


def test_a_parish_that_could_not_be_read_keeps_its_old_cards_only_for_the_same_newsletter():
    old, _ = _make(_item(1, 2, title="Table Quiz Night", date="2026-12-29"))
    data, notes = auto.make_list({"a": None}, {"a": (LINES, ISSUE)}, old)
    assert len(data["cards"]) == 1 and "NOT READ" in notes[0]
    data, _ = auto.make_list({"a": None}, {"a": (LINES, date(2026, 12, 27))}, old)
    assert data["cards"] == [] and data["newsletters"] == {}  # so the page shows it the usual way


def test_the_parents_liturgy_group_is_off_the_list():
    import json
    from scripts import enrich_site as es
    assert "Liturgy Group" not in (es.WHATS_ON_DIR / page.FILE_NAME).read_text(encoding="utf-8")


def test_dates_as_newsletters_print_them():
    for text, days in (("Walk on Boxing Day at 12 noon", {26}), ("On Wed 30, Thurs 31 December", {30, 31}),
                       ("On Wednesday 30th/Thursday 31st December", {30, 31})):
        assert {d.day for d in auto.dates_printed(text, ISSUE)} == days, text
    assert {"monday", "tuesday"} <= auto.days_printed("achan Luan agus achan Mháirt")


def test_a_wrong_year_from_the_reader_does_not_lose_the_item():
    data, _ = _make(_item(1, 2, title="Table Quiz Night", date="2025-12-29"))
    assert data["cards"][0]["date"] == "2026-12-29"


def test_if_there_is_a_funeral_cancels_nothing():
    lines = ["Adoration every Wednesday 10am", "Please note if there is a funeral there will be no adoration"]
    data, _ = _make(_item(1, 1, "prayer", title="Adoration", weekly=["wednesday"]), lines=lines)
    assert "off" not in data["cards"][0]


def test_confessions_and_appeals_are_left_out_even_when_the_heading_is_a_picture():
    lines = ["6:15pm to 6:45pm Saturdays", "Mary's Meals donations doubled until 11th January"]
    data, _ = _make(_item(1, 1, "prayer", title="Confessions", weekly=["saturday"]),
                    _item(2, 2, title="Mary's Meals", until="2027-01-11"), lines=lines)
    assert data["cards"] == []


def test_the_same_prayer_under_several_day_headings_is_one_card():
    lines = ["Monday 21", "Raphoe: 7.30am: Morning Prayer", "Tuesday 22", "Raphoe: 7.30am: Morning Prayer"]
    data, _ = _make(_item(1, 2, "prayer", title="Morning Prayer", time="7.30am", place="Raphoe", date="2026-12-21"),
                    _item(3, 4, "prayer", title="Morning Prayer", time="7.30am", place="Raphoe", date="2026-12-22"), lines=lines)
    assert [c["dates"] for c in data["cards"]] == [["2026-12-21", "2026-12-22"]]


def test_two_readers_agree_differ_and_find_alone():
    quiz = _item(1, 2, title="Table Quiz Night", time="9.00pm", date="2026-12-29")
    adoration = _item(3, 4, "prayer", title="Eucharistic Adoration", weekly=["tuesday"])
    moved = _item(8, 9, "church", title="Divine Mercy Holy Hour", time="7pm", date="2026-12-28")
    read = {"a": (LINES, ISSUE)}
    every, both, check = auto.combine({"a": {"events": [quiz, adoration]}},
                                      {"a": {"events": [{**quiz, "time": ""}, moved]}}, read)
    assert [c["heading"] for c in both["cards"]] == ["Table Quiz Night"] and both["cards"][0]["time"] == "9.00pm"
    assert len(every["cards"]) == 3
    assert sorted(item["why"] for item in check) == ["only gemini", "only groq"]
    assert "Holy Hour" in auto.disagreements(check)


def test_two_readers_with_different_times_is_a_disagreement():
    quiz = _item(1, 2, title="Table Quiz Night", time="9.00pm", date="2026-12-29")
    every, both, check = auto.combine({"a": {"events": [quiz]}},
                                      {"a": {"events": [{**quiz, "date": "2027-01-05", "time": ""}]}},
                                      {"a": (LINES, ISSUE)})
    assert len(every["cards"]) == 1 and len(check) == 1  # the second reader's unprinted date was never a card
    lines = ["Table Quiz Night", "Tuesday 29th December at 9pm or 8pm."]
    every, both, check = auto.combine({"a": {"events": [{**quiz, "time": "9pm"}]}},
                                      {"a": {"events": [{**quiz, "time": "8pm"}]}}, {"a": (lines, ISSUE)})
    assert both["cards"] == [] and check[0]["why"] == "differ on time" and every["cards"][0]["time"] == "9pm"


def test_a_long_newsletter_goes_to_groq_in_parts_and_nothing_twice():
    lines = [f"Line {n} " + "word " * 30 for n in range(1, 151)]
    ranges = auto.parts(lines, ISSUE)
    assert len(ranges) > 1 and ranges[0][0] == 1 and ranges[-1][1] == 150
    assert all(b[0] <= a[1] for a, b in zip(ranges, ranges[1:]))
    assert all(len(auto.build_prompt(lines, ISSUE, *r)) <= auto.GROQ_ROOM for r in ranges)
    every = [{"events": [{"start": n} for n in range(first, last + 1)]} for first, last in ranges]
    assert [e["start"] for e in auto.join_parts(every, ranges)["events"]] == list(range(1, 151))


def test_groq_alone_moves_to_its_second_model_when_the_day_is_used_up(monkeypatch):
    from scripts import whats_on

    asked = []

    def ask(prompt, model, key):
        asked.append(model)
        if len(asked) == 1:
            raise RuntimeError("429 Too Many Requests: tokens per day (TPD)")
        return '{"events": []}', {}, "stop"

    monkeypatch.setattr(whats_on, "ask_groq", ask)
    monkeypatch.setattr(whats_on.time, "sleep", lambda seconds: None)
    monkeypatch.setenv("GROQ_API_KEY", "x")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    answer, _ = whats_on.Readers().read("question", attempts=2)
    assert answer == {"events": []} and asked == list(whats_on.GROQ_MODELS)


def test_a_date_that_does_not_fit_its_printed_weekday_is_never_shown():
    lines = ["Table Quiz Friday 5th January in the Viking House."]  # 5 January 2027 is a Tuesday
    data, _ = _make(_item(1, 1, title="Table Quiz", date="2027-01-05"), lines=lines)
    card = data["cards"][0]
    assert "date" not in card and card["weekday"] == "friday"
    page._check(data)
    assert page.when(card, ISSUE) == (None, "Friday")


def test_a_weekly_day_is_not_turned_into_a_date_printed_elsewhere():
    lines = ["Bingo Tuesday nights at 8pm.", "Entries close 1st January."]  # a Friday
    for item in (_item(1, 2, title="Bingo", weekly=["tuesday"]), _item(1, 2, title="Bingo", date="2027-01-01")):
        card = _make(item, lines=lines)[0]["cards"][0]
        assert "date" not in card and card.get("weekly") != ["friday"], card
        assert card.get("weekly") == ["tuesday"] or card.get("undated"), card


def test_weekdays_that_fit_keep_their_dates():
    for text, day in (("Walk on Wednesday 30, Thursday 31 December", "2026-12-31"),
                      ("Quiz 29th December (Tuesday) at 9pm", "2026-12-29"),
                      ("Concert 3rd January. Tickets from Monday 28th December.", "2027-01-03"),
                      ("Coffee morning Saturday, January 2nd", "2027-01-02")):
        assert auto.weekday_clash(date.fromisoformat(day), text)[0] == "", text


def test_one_event_under_two_names_is_one_card():
    lines = ["Christmas concert at the Abbey Hotel, 3rd January at 8pm with the Abbey Singers."]
    data, _ = _make(_item(1, 1, title="Christmas concert", time="8pm", place="the Abbey Hotel", date="2027-01-03"),
                    _item(1, 1, title="Abbey Singers", time="8pm", place="Abbey Hotel", date="2027-01-03"),
                    lines=lines)
    assert len(data["cards"]) == 1
