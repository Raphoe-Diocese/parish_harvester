"""Whose hour is whose: tables and lists of Masses (25/12/2026).

On 61 pages of 20/12/2026 the text had a pile of hours and then a pile of churches or names, as the PDF keeps a table's columns one after the other.
Every layout here is one of those pages, drawn again; the words are fewer.
"""
from __future__ import annotations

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
    assert _lines(straide)[2:4] == ["Tuesday, December 22nd. No Mass.", "7.00 - 8.00pm Adoration in Straide"]


def test_a_title_over_the_hours_and_a_church_below_one():
    """Clontibret."""
    page = _page([
        (40, [(102, "Sat 19th"), (132, "Thurs 24th"), (143, "Christmas"), (154, "Eve"), (192, "Sat 26th")]),
        (120, [(102, "7.30pm"), (113, "St Mary's"), (154, "6pm"), (165, "7pm"), (192, "7.30pm"), (203, "St Mary's")]),
        (200, [(102, "Pat Murphy, Gallagh."), (113, "Bennie Hughes, Lisaginney."), (132, "Christmas Eve Vigil Mass"), (154, "St Michael's Church, Annyalla"),
               (165, "St Mary's Church, Clontibret"), (192, "John McMullen, Drumgoalet")]),
    ], rules=(100, 130, 190, 220), sides=(36, 116, 196, 560))
    assert _lines(page) == [
        "Sat 19th 7.30pm St Mary's Pat Murphy, Gallagh.", "Bennie Hughes, Lisaginney.", "Thurs 24th Christmas Eve Christmas Eve Vigil Mass",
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
