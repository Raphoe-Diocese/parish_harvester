"""Whose hour is whose: tables and lists of Masses (25/12/2026).

On 61 pages of 20/12/2026 the text had a pile of hours and then a pile of churches or names, as the PDF keeps a table's columns one after the other.
Every layout here is one of those pages, drawn again; the words are fewer.
"""
from __future__ import annotations

import re

import pymupdf
import pytest

from ocr import mass_tables as mt
from ocr import text_extract as te


def _page(columns, *, rules=(), sides=(), size=9, extra=()):
    """Each column is (x, [(y, words), ...]) and is written to the PDF as a whole, like Word and Publisher do. *rules*, *sides*: printed lines."""
    page = pymupdf.open().new_page(width=595, height=842)
    for x, words in columns:
        for y, text in words:
            page.insert_text((x, y + size), text, fontsize=size)
    for x, y, text, points in extra:
        page.insert_text((x, y + points), text, fontsize=points)
    if rules:
        for y in rules:
            page.draw_line((sides[0], y), (sides[-1], y))
        for x in sides:
            page.draw_line((x, rules[0]), (x, rules[-1]))
    return page


def _lines(page):
    return te._page_lines_with_headings(page)


def test_a_table_with_the_church_and_the_hour_in_two_columns():
    """Caherdaniel: "9.30am / 11.30am / Caherdaniel / The Glen"."""
    page = _page([
        (40, [(102, "Fri 18th Dec"), (122, "Sat 19th Dec"), (152, "Thur 24th Dec"), (182, "Fri 25th Dec")]),
        (240, [(102, "7.30pm"), (122, "6.00pm"), (134, "7.30pm"), (152, "6.00pm"), (164, "8.00pm"), (182, "9.30am"), (194, "11.30am")]),
        (120, [(102, "The Glen"), (122, "Lohar"), (134, "Portmagee"), (152, "Ballinskelligs"), (164, "Portmagee"), (182, "Caherdaniel"), (194, "The Glen")]),
        (320, [(102, "Patrick King"), (134, "John O'Shea"), (152, "Christmas Eve"), (182, "Christmas Day"), (194, "Jack and Sheila O'Connell")]),
    ], rules=(100, 120, 150, 180, 212), sides=(36, 116, 236, 316, 560))
    assert _lines(page) == [
        "Fri 18th Dec The Glen 7.30pm Patrick King", "Sat 19th Dec", "Lohar 6.00pm", "Portmagee 7.30pm John O'Shea",
        "Thur 24th Dec", "Ballinskelligs 6.00pm Christmas Eve", "Portmagee 8.00pm", "Fri 25th Dec", "Caherdaniel 9.30am Christmas Day",
        "The Glen 11.30am Jack and Sheila O'Connell"]


def test_a_church_over_every_column():
    """Saul: "Sunday 27th December 9.30am 11am 12noon" did not say where."""
    page = _page([
        (40, [(102, "Date"), (122, "Saturday 26th December"), (142, "Sunday 27th December"), (162, "Monday 28th December"), (182, "Tuesday 29th December")]),
        (180, [(102, "Saul"), (122, "5pm"), (142, "9.30am"), (162, "10am"), (182, "10am")]),
        (290, [(102, "Strangford"), (122, "6.30pm"), (162, "7.30pm")]),
        (400, [(102, "Kilclief"), (142, "11am")]),
    ], rules=(100, 120, 140, 160, 180, 200), sides=(36, 176, 286, 396, 540))
    assert _lines(page)[1:] == [
        "Saturday 26th December: Saul 5pm, Strangford 6.30pm", "Sunday 27th December: Saul 9.30am, Kilclief 11am",
        "Monday 28th December: Saul 10am, Strangford 7.30pm", "Tuesday 29th December: Saul 10am"]


def test_a_list_without_printed_lines():
    """Monaleen: the day over its hour in one column, and both names of the 10 o'clock Mass belong to it."""
    page = _page([
        (40, [(100, "Sat 19th Dec"), (111, "7pm"), (140, "Sun 20th Dec"), (151, "10am"), (180, "11.30am"), (220, "Tue 22nd Dec"), (231, "9.45am"), (260, "Sat 26th Dec"), (271, "7pm")]),
        (130, [(100, "Deceased members of the"), (111, "Swann and Larkin Families"), (140, "Ann Gleeson RIP"), (151, "Martin Feeley RIP"), (180, "Philomena Yelverton"),
               (191, "Willie O'Brien RIP"), (220, "Tom O'Brien RIP"), (231, "Breda Sheehan RIP")]),
    ])
    assert _lines(page) == [
        "Sat 19th Dec 7pm Deceased members of the Swann and Larkin Families", "Sun 20th Dec 10am Ann Gleeson RIP", "Martin Feeley RIP",
        "11.30am Philomena Yelverton", "Willie O'Brien RIP", "Tue 22nd Dec 9.45am Tom O'Brien RIP", "Breda Sheehan RIP", "Sat 26th Dec 7pm"]


def test_a_day_without_an_hour_and_a_first_line_without_one():
    """Roslea: "Thurs 24th Dec: CHRISTMAS EVE:" over its Masses. Straide: "No Mass." on Tuesday, and Adoration from seven."""
    roslea = _page([
        (40, [(100, "Tues 22nd Dec:"), (111, "Thurs 24th Dec:"), (144, "Fri 25th Dec:")]),
        (130, [(100, "9.30am:"), (122, "9.30am:"), (133, "6.00pm:"), (155, "10.30am:")]),
        (200, [(100, "No Mass"), (111, "Christmas Eve"), (122, "Mass"), (133, "Vigil Mass"), (144, "Christmas Day"), (155, "Mass of the Nativity")]),
    ])
    assert _lines(roslea) == ["Tues 22nd Dec: 9.30am: No Mass", "Thurs 24th Dec: Christmas Eve", "9.30am: Mass", "6.00pm: Vigil Mass",
                              "Fri 25th Dec: Christmas Day", "10.30am: Mass of the Nativity"]
    straide = _page([
        (40, [(102, "Monday, December 21st."), (132, "Tuesday, December 22nd."), (162, "Friday, December 25th.")]),
        (180, [(102, "11.00am"), (114, "1.00pm"), (144, "7.00 - 8.00pm"), (162, "9.30am"), (174, "11.00am")]),
        (280, [(102, "Teresa Dooley"), (114, "Funeral Mass"), (132, "No Mass."), (144, "Adoration in Straide"), (162, "Christmas Day Mass."), (174, "Christmas Day Mass.")]),
    ], rules=(100, 130, 160, 190), sides=(36, 176, 276, 560))
    assert _lines(straide)[:5] == ["Monday, December 21st.", "11.00am Teresa Dooley", "1.00pm Funeral Mass", "Tuesday, December 22nd. No Mass.", "7.00 - 8.00pm Adoration in Straide"]


def test_a_title_over_the_hours_and_a_church_below_one():
    """Clontibret."""
    page = _page([
        (40, [(102, "Sat 19th"), (132, "Thurs 24th"), (143, "Christmas"), (154, "Eve"), (192, "Sat 26th")]),
        (120, [(102, "7.30pm"), (113, "St Mary's"), (154, "6pm"), (165, "7pm"), (192, "7.30pm"), (203, "St Mary's")]),
        (200, [(102, "Pat Murphy, Gallagh."), (113, "Bennie Hughes, Lisaginney."), (132, "Christmas Eve Vigil Mass"), (154, "St Michael's Church, Annyalla"),
               (165, "St Mary's Church, Clontibret"), (192, "John McMullen, Drumgoalet")]),
    ], rules=(100, 130, 190, 220), sides=(36, 116, 196, 560))
    assert _lines(page) == [
        "Sat 19th 7.30pm St Mary's Pat Murphy, Gallagh.", "Bennie Hughes, Lisaginney.", "Thurs 24th Christmas Eve", "Christmas Eve Vigil Mass",
        "6pm St Michael's Church, Annyalla", "7pm St Mary's Church, Clontibret", "Sat 26th 7.30pm St Mary's John McMullen, Drumgoalet"]


def test_two_lists_side_by_side_are_not_one():
    """Falcarragh had two weeks side by side and was right already; Glanmire has a church's Sunday beside the other's."""
    page = _page([
        (40, [(100, "Saturday 19th"), (111, "Sunday 20th"), (122, "Monday 21st"), (133, "Tuesday 22nd")]),
        (120, [(100, "7:00 pm"), (111, "9:00 am"), (122, "9:30 am"), (133, "9:30 am")]),
        (180, [(100, "Teresa Doherty"), (111, "Aifreann don Phobal"), (122, "Seamus Ferry"), (133, "Private Intention")]),
        (310, [(100, "Saturday 26th"), (111, "Sunday 27th"), (122, "Monday 28th"), (133, "Tuesday 29th")]),
        (390, [(100, "7:00 pm"), (111, "9:00 am"), (122, "9:30 am"), (133, "9:30 am")]),
        (450, [(100, "Peggy Boyle"), (111, "Sean Heraghty"), (122, "Danny McGeever"), (133, "Sally Boyce")]),
    ], rules=(98, 146), sides=(36, 300, 560))
    assert _lines(page) == [
        "Saturday 19th 7:00 pm Teresa Doherty", "Sunday 20th 9:00 am Aifreann don Phobal", "Monday 21st 9:30 am Seamus Ferry", "Tuesday 22nd 9:30 am Private Intention",
        "Saturday 26th 7:00 pm Peggy Boyle", "Sunday 27th 9:00 am Sean Heraghty", "Monday 28th 9:30 am Danny McGeever", "Tuesday 29th 9:30 am Sally Boyce"]
    glanmire = _page([
        (40, [(102, "St Joseph's Church"), (122, "Weekdays 10 am"), (133, "Saturday 5.30pm"), (144, "Sunday 10.30am")]),
        (300, [(102, "St Michael's Church"), (144, "Sunday 10.00 am")]),
    ], rules=(100, 120, 160), sides=(36, 296, 560))
    assert not any("10.30am" in line and "10.00 am" in line for line in _lines(glanmire))


def test_running_text_beside_opening_hours_is_left_alone():
    """Whitehall: "09:30 - 13:00 celebrated on" is no Mass."""
    page = _page([
        (40, [(100, "Mon - Fri"), (111, "Sat"), (122, "Sun"), (133, "Bank Hol")]),
        (100, [(100, "9.15am"), (111, "7pm"), (122, "10.30am"), (133, "10am")]),
        (240, [(100, "Baptism is normally"), (111, "celebrated on"), (122, "saturdays. this can"), (133, "be arranged by phone")]),
    ])
    text = _lines(page)
    assert text[:4] == ["Mon - Fri 9.15am", "Sat 7pm", "Sun 10.30am", "Bank Hol 10am"] and not any("9.15am" in line and "Baptism" in line for line in text)


def test_an_hour_that_ends_a_line_is_no_list():
    """Portstewart: "Children's Mass at / 6.00pm" in narrow boxes, right as the PDF has them."""
    page = _page([
        (40, [(100, "THURSDAY 24 December"), (150, "FRIDAY 25 December"), (200, "SATURDAY 26 December"), (250, "SUNDAY 27 December")]),
        (220, [(100, "Children's Mass at"), (111, "6.00pm"), (150, "Christmas Mass at"), (161, "10.00am"), (200, "Vigil Mass at"), (211, "6.30pm"), (250, "Mass at"), (261, "11.00am")]),
    ])
    text = " ".join(_lines(page))
    assert "Children's Mass at 6.00pm" in text and "Christmas Mass at 10.00am" in text and "Vigil Mass at 6.30pm" in text


@pytest.mark.parametrize("rows, joined", [
    (["John Duffy", "Mary Smith", "Patrick Byrne"], ["John Duffy", "Mary Smith", "Patrick Byrne"]),
    (["Deceased members of the", "Quin & Moran Families"], ["Deceased members of the Quin & Moran Families"]),
    (["Peter Gallagher &", "his son Alan", "Betty Coen"], ["Peter Gallagher & his son Alan", "Betty Coen"]),
])
def test_two_names_stay_two_lines(rows, joined):
    lines = [{"text": text, "x0": 0.0, "x1": 6.0 * len(text), "y0": 11.0 * k, "y1": 11.0 * k + 11, "size": 9.0, "word": 30.0} for k, text in enumerate(rows)]
    assert [row["text"] for row in mt._joined(lines, 400.0)] == joined


def test_a_table_and_a_heading_stand_where_they_are_printed():
    """Ovens and Ballinora: the PDF keeps the tables after all the text, and "Mass Times" before the name of the parish."""
    page = _page([], extra=[
        (320, 140, "Mass Times", 14), (320, 100, "Ballinora Parish", 16), (40, 60, "Ovens Mass Times", 14),
        (40, 260, "The office is closed until Tuesday, and there will be no newsletter until the tenth.", 9)])
    for x, y, text in [(320, 165, "Mon: 10am"), (320, 176, "Tue: No Mass"), (320, 187, "Sun: 10am")]:
        page.insert_text((x, y + 9), text, fontsize=9)
    for k, (day, mass) in enumerate(zip(("Sun", "Mon", "Tue", "Wed", "Fri"), ("Farran 9:30am", "Ovens 9am", "Farran 10am", "Ovens 11am", "Ovens 7pm"))):
        for y, words in ((93, day), (104, mass)):
            page.insert_text((67 + 60 * k - pymupdf.get_text_length(words, fontsize=8) / 2, y), words, fontsize=8)
    text = _lines(page)
    at = text.index("## Ovens Mass Times")
    assert text[at + 1] == "Sun: Farran 9:30am" and text.index("Fri: Ovens 7pm") < next(k for k, line in enumerate(text) if line.startswith("The office"))
    at = text.index("## Ballinora Parish")
    assert text[at : at + 3] == ["## Ballinora Parish", "## Mass Times", "Mon: 10am"]


def test_anniversaries_are_not_the_days_of_a_week():
    """Portlaoise: "35th | 15th | 28th | 14th" over four pictures."""
    cells = [[te_row(text, 40 + 100 * k, y) for k, text in enumerate(row)] for y, row in ((100, ("35th", "15th", "28th", "14th")), (112, ("George", "Pat", "Mary", "George")))]
    assert te._week_tables(cells) == cells


def te_row(text, x, y):
    return {"text": text, "heading": False, "x0": x, "x1": x + 5.0 * len(text), "y0": y, "y1": y + 11, "size": 9.0, "level": True, "cells": 1, "word": 20.0, "chars": []}


def test_a_strange_table_never_costs_the_page_its_words(monkeypatch):
    page = _page([(40, [(100, "Fri 25th"), (111, "Sat 26th"), (122, "Sun 27th")]), (120, [(100, "9am"), (111, "10am"), (122, "11am")])])
    monkeypatch.setattr(mt, "worth_a_look", lambda *_: 1 / 0)
    assert len(" ".join(_lines(page)).split()) == 9


# 26/12/2026: what was left. A name beside the wrong hour is the worst mistake, so most of these say when a list is NOT read.


def _list(hours, names, x=(40, 120), **more):
    return _page([(x[0], hours), (x[1], names)], **more)


def test_an_hour_in_the_middle_of_its_names_with_a_border_round_them():
    """Tarbert: Word sets "11.30am" in the middle of its cell. The first names of the Sunday Mass stood under the funeral of the Saturday."""
    page = _page([
        (40, [(108, "Saturday 19th"), (148, "Sunday 20th"), (188, "Monday 21st"), (208, "Sunday 27th")]),
        (120, [(108, "11am"), (148, "11.30am"), (208, "11.30am")]),
        (200, [(108, "Funeral of Hannah Carmody"), (126, "John O'Connor"), (137, "Mary Hennessy"), (148, "Joan Ferris"), (159, "Phil Buckley"), (170, "Mary Kiely"),
               (208, "Teddy Leahy"), (219, "Helen O'Connor")]),
    ], rules=(100, 122, 184, 204, 236), sides=(36, 116, 196, 560))
    assert _lines(page) == [
        "Saturday 19th 11am Funeral of Hannah Carmody", "Sunday 20th 11.30am John O'Connor", "Mary Hennessy", "Joan Ferris", "Phil Buckley", "Mary Kiely",
        "Monday 21st", "Sunday 27th 11.30am Teddy Leahy", "Helen O'Connor"]


def test_the_anniversaries_beside_the_weeks_masses_are_not_their_names():
    """Aghagallon: a list of the dead that begins higher than the hours is a list of its own."""
    page = _list([(140, "Monday: 10am"), (151, "Tuesday: 7pm"), (162, "Wednesday: 10am"), (173, "Thursday: 7pm"), (184, "Friday: 9am")],
                 [(118 + 11 * k, name) for k, name in enumerate(("Shauna O'Neill", "Annie McDonald", "Eileen Hamill", "Irene Irwin", "James Kelly", "Sarah Mallon", "Dan McHenry"))])
    text = _lines(page)
    assert not any(re.search(r"\d[ap]m", line) and re.search("Hamill|Irwin|Kelly|Mallon|McHenry", line) for line in text)


def test_the_recently_deceased_in_the_next_box_are_not_the_names_of_a_mass():
    """Laurel Lodge: two boxes side by side."""
    hours = [{**te_row(text, 40, y), "x1": 90.0} for text, y in (("5pm", 100), ("7pm", 120), ("9am", 140), ("11am", 160))]
    names = [te_row(text, 120, y) for text, y in (("Melissa Jay", 100), ("Ciara Bailey", 120), ("Patrick Irwin", 140), ("David Maguire", 160))]
    left, right = _box(30, 90, 100, 180), _box(110, 90, 300, 180)
    assert mt.in_columns([hours, names], [left, right]) == [hours, names]
    assert mt.in_columns([hours, names], []) != [hours, names]


def _box(*box):
    from types import SimpleNamespace
    return SimpleNamespace(bbox=box, rows=[SimpleNamespace(cells=[box])])


def test_a_name_goes_under_the_last_hour_above_it():
    """Palmerstown: "12 Noon Moody Family" is one printed line. The names below it went to Saturday's Mass, the last one with a name beside it."""
    row = lambda text, x, y: te_row(text, x, y)  # noqa: E731
    left = [row("10am", 40, 100), row("9.30am", 40, 120), row("12 Noon Moody Family", 40, 140), row("10am", 40, 180)]
    names = [row("Noel O'Hara", 120, 100), row("Justin Hennelly", 120, 151), row("Karl Herra", 120, 162), row("Tony Wasser", 120, 180)]
    read = [line["text"] for line in mt._read_row([(left, float("inf")), (names, float("inf"))], many=True)]
    assert read == ["10am Noel O'Hara", "9.30am", "12 Noon Moody Family", "Justin Hennelly", "Karl Herra", "10am Tony Wasser"]


def test_christmas_eve_some_lines_below_is_the_next_day():
    """Banagher: "Wed. 23rd Christmas Eve 9.30 a.m."."""
    rows = [te_row("Wed. 23rd", 40, 100), te_row("Christmas", 40, 122), te_row("Eve", 40, 133)]
    assert [row["text"] for row in mt._one_day(rows, near=True)] == ["Wed. 23rd", "Christmas Eve"]
    rows = [te_row("Thursday", 40, 100), te_row("24th December", 40, 111), te_row("Christmas Eve", 40, 122)]
    assert [row["text"] for row in mt._one_day(rows, near=True)] == ["Thursday 24th December Christmas Eve"]


def test_an_hour_between_a_name_and_the_rosary():
    """Castleblayney: 6pm is the Rosary's."""
    heads = [[te_row("11.30am", 40, 100)], [te_row("6pm", 40, 117)]]
    names = [te_row("Pakie Reynolds", 120, 100), te_row("Patrick Maguire", 120, 111.5), te_row("Rosary", 120, 123.5)]
    assert mt._levels(names, heads) == [0, None, 1]


def test_a_tall_box_beside_the_table_and_a_picture_in_it():
    """Castleblayney has "Mass Times" down the side of its table, and Carrickmacross a crib in the row of Christmas Day."""
    from types import SimpleNamespace
    tall, rows = (25, 50, 170, 800), [[(170, y, 230, y + 80), (230, y, 575, y + 80)] for y in range(60, 700, 80)]
    table = SimpleNamespace(bbox=(25, 50, 575, 800), rows=[SimpleNamespace(cells=[tall])] + [SimpleNamespace(cells=[None, *cells]) for cells in rows])
    assert sorted(part.bbox[0] for part in mt._parts(table)) == [25, 170]
    crib = SimpleNamespace(bbox=(50, 100, 570, 200), rows=[
        SimpleNamespace(cells=[(50, 100, 160, 166), (160, 100, 570, 166), (366, 100, 570, 112)]), SimpleNamespace(cells=[(366, 112, 493, 130), (493, 112, 570, 130)]),
        SimpleNamespace(cells=[(50, 166, 160, 200), (160, 166, 570, 200), None])])
    assert [len(row.cells) for row in mt._parts(crib)[0].rows] == [2, 2]


def test_two_hours_apart_from_their_names_and_years_under_pictures():
    """Loughrea and Portlaoise."""
    blocks = [[te_row("9am Tom Manton", 40, 100), te_row("11am", 200, 100), te_row("6pm", 200, 111)], [te_row("Anna Horan", 226, 100), te_row("Julia Martin", 226, 111)]]
    assert [row["text"] for rows in mt.hours_apart(blocks) for row in rows] == ["9am Tom Manton", "11am Anna Horan", "6pm Julia Martin"]
    names = [_centred(text, 60 + 100 * k, 100) for k, text in enumerate(("George", "Pat", "Mary"))]
    years = [_centred(text, 60 + 100 * k, 170) for k, text in enumerate(("35th", "15th", "28th"))]
    words = [_centred("Anniversary", 60 + 100 * k, 182) for k in range(3)]
    said = [row["text"] for rows in mt.hours_apart([names, years, words]) for row in rows]
    assert said == ["George 35th Anniversary", "Pat 15th Anniversary", "Mary 28th Anniversary"]
    names[1]["x0"] += 20; names[1]["x1"] += 20  # noqa: E702
    assert mt.hours_apart([names, years, words]) == [names, years, words]  # one of them cannot be told: all stay as they are


def _centred(text, x, y):
    row = te_row(text, 0, y)
    half = (row["x1"] - row["x0"]) / 2
    return {**row, "x0": x - half, "x1": x + half}


def test_weekly_dates_over_their_churches():
    """Ovens: "19th Dec | 26th Dec | 2nd Jan" over "Ovens | Farran | Ovens"."""
    cells = [[te_row(text, 40 + 100 * k, y) for k, text in enumerate(row)] for y, row in (
        (100, ("19th Dec", "26th Dec", "2nd Jan", "9th Jan")), (112, ("Ovens", "Farran", "Ovens", "Farran")))]
    assert [row["text"] for rows in te._week_tables(cells) for row in rows] == ["19th Dec: Ovens", "26th Dec: Farran", "2nd Jan: Ovens", "9th Jan: Farran"]


def test_two_intentions_stay_two_and_a_broken_name_is_whole():
    lines = [{"text": text, "x0": 0.0, "x1": 6.0 * len(text), "y0": 11.0 * k, "y1": 11.0 * k + 11, "size": 9.0, "word": 30.0} for k, text in enumerate((
        "Thomas Callan & his wife Alice, Carrickmacross", "Mass for the Deceased of the Choir", "Elizabeth & Bernard Mulli-", "gan"))]
    assert [row["text"] for row in mt._joined(lines, 280.0)] == [
        "Thomas Callan & his wife Alice, Carrickmacross", "Mass for the Deceased of the Choir", "Elizabeth & Bernard Mulligan"]


# 26/12/2026, after the independent review.


def _cells(*rows):
    from types import SimpleNamespace
    boxes = [box for row in rows for box in row]
    return SimpleNamespace(bbox=(min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)),
                           rows=[SimpleNamespace(cells=list(row)) for row in rows])


def test_a_table_whose_rows_lie_over_each_other_is_left_alone():
    """St Brigid's, Belfast: every hour stood on the page twice."""
    blocks = [[te_row("Monday", 40, 104), te_row("7pm", 120, 104), te_row("Tuesday", 40, 124), te_row("9am", 120, 124), te_row("Friday", 40, 144), te_row("7pm", 120, 144)]]
    good = _cells(*[[(30, y, 110, y + 20), (110, y, 200, y + 20)] for y in (100, 120, 140)])
    assert [row["text"] for rows in mt.in_rows([good], blocks)[0] for row in rows] == ["Monday 7pm", "Tuesday 9am", "Friday 7pm"]
    over = _cells(*[[(30, y, 110, y + high), (110, y, 200, y + high)] for y, high in ((100, 32), (120, 20), (140, 20))])
    assert mt.in_rows([over], blocks)[0] == blocks


def test_an_hour_below_its_church_goes_with_both():
    """Corduff: "Corduff." over "11.00am" in one cell; the hour stood apart from its day, beside the second name."""
    cells = [([te_row("Sunday 20th December.", 40, 100)], 120.0), ([te_row("Corduff.", 170, 100), te_row("11.00am.", 170, 111)], 70.0),
             ([te_row("John Hand, Corduff.", 250, 100), te_row("Ann Finnegan, Cornalaragh.", 250, 111)], 300.0)]
    assert [row["text"] for row in mt._read_row(cells)] == ["Sunday 20th December. Corduff. 11.00am. John Hand, Corduff.", "Ann Finnegan, Cornalaragh."]


def test_a_line_that_fits_no_column_stays_between_its_rows():
    """Glenties: "Sunday Collection:" under the Masses went to the foot of the page."""
    wide = {**te_row("Teach Pobail Cholmcille Naofa agus gach duine", 60, 124), "x1": 330.0}
    wide["chars"] = [("T", 60.0, 330.0)]  # one word that lies on the edge of the cells
    blocks = [[te_row("Sunday 20th", 40, 104), te_row("9am", 140, 104), te_row("John Breslin", 220, 104), wide,
               te_row("Friday 25th", 40, 144), te_row("10am", 140, 144), te_row("Mary Boyle", 220, 144)]]
    table = _cells(*[[(30, y, 130, y + 20), (130, y, 210, y + 20), (210, y, 400, y + 20)] for y in (100, 120, 140)])
    text = [row["text"] for rows in mt.in_rows([table], blocks)[0] for row in rows]
    assert text == ["Sunday 20th 9am John Breslin", wide["text"], "Friday 25th 10am Mary Boyle"]


def test_names_in_two_columns_have_a_bar_between_them():
    """Aghagallon and four more: "Willie Lavery Sheila Doran Edward Fegan" were three people."""
    def line(*cells):
        x, out = 40.0, []
        for text in cells:
            out.append(te_row(text, x, 100))
            x = out[-1]["x1"] + 40
        return te._whole_rows(out)[0]["text"]

    assert line("Willie Lavery", "Sheila Doran", "Edward Fegan (snr)") == "Willie Lavery | Sheila Doran | Edward Fegan (snr)"
    assert line("Sunday", "9:30am", "Lilly Gill (R)", "Tom Grimes (R)") == "Sunday 9:30am Lilly Gill (R) | Tom Grimes (R)"
    for one in (("Rosemary", "O’Carroll"), ("Danny", "Campbell"), ("Peter & Mary", "Walsh"), ("Mary Burke &", "John Burke"), ("Christmas Eve", "Family Mass"),
                ("Sat 7pm", "Mary Burke"), ("St Mary’s", "John Burke")):
        assert " | " not in line(*one), one


def test_the_readers_of_hours_and_services_do_not_mind_the_bar(tmp_path):
    from ocr import convert_bulletin as cb
    from scripts import season_services as ss
    from scripts.mass_times_page import _CLOCK

    barred = ["Thursday 24th December Christmas Eve", "6.00pm Vigil Mass", "Friday 25th December 9.30am Lilly Gill | Tom Grimes"]
    plain = [line.replace(" | ", " ") for line in barred]
    clocks = lambda lines: [m[0] for line in lines for m in _CLOCK.finditer(line)]  # noqa: E731
    assert clocks(barred) == clocks(plain) == ["6.00pm", "9.30am"]
    page = tmp_path / "x-ocr.html"
    page.write_text("".join(cb.render_markdown_lines([cb.clean_ocr_line(line) for line in barred])), encoding="utf-8")
    read = ss.newsletter_lines(page)
    assert "Lilly Gill | Tom Grimes" in read[-1] and "<table" not in page.read_text(encoding="utf-8")
    assert ss.season_part(read).replace(" | ", " ") == ss.season_part([line.replace(" | ", " ") for line in read]) != ""


def test_an_o_name_has_its_bar_and_a_lone_first_name_stays_with_its_surname():
    """Aghagallon: "Annie O'Neill Ambrose O'Neill". Strabane: "Helen Harte" and beside her "Margaret", whose surname is printed below."""
    for mark in "'’":
        rows = [te_row(f"Annie O{mark}Neill", 40, 100), te_row(f"Ambrose O{mark}Neill", 200, 100)]
        assert [row["text"] for row in te._whole_rows(rows)] == [f"Annie O{mark}Neill | Ambrose O{mark}Neill"]
    rows = [te_row("Helen Harte", 40, 100), te_row("Margaret", 200, 100), te_row("McLaughlin", 200, 111)]
    assert [row["text"] for row in te._whole_rows(rows)] == ["Helen Harte", "Margaret", "McLaughlin"]
    rows = [te_row("Brian Foy", 40, 100), te_row("Anniversary", 200, 100)]
    assert [row["text"] for row in te._whole_rows(rows)] == ["Brian Foy Anniversary"], "what is said of a name stays beside it"
    rows = [te_row("Jack Abbey, Phelan Street – 1st Anniversary", 40, 100), te_row("Myra Farrell, Clondalkin", 400, 100)]
    assert " Anniversary | Myra" in te._whole_rows(rows)[0]["text"]
    for left, right in (("10.00am Cathal Bennett", "Sheila Hanlon"), ("Michael, Julia & Leslie Brennan", "Members of the Mulholland")):
        rows = [te_row(left, 40, 100), te_row(right, 300, 100)]
        assert te._whole_rows(rows)[0]["text"] == f"{left} | {right}"
