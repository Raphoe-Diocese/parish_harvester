"""The church Sunday printed on the paper proves, or refuses, an issue (Frank, 22/12/2026)."""
from datetime import date

import pytest

from harvester import bulletin_freshness as bf
from harvester.liturgical import church_sundays_named, get_liturgical_name

ADVENT_4 = date(2026, 12, 20)
ADVENT_3 = date(2026, 12, 13)


@pytest.mark.parametrize("sunday, name", [
    # Ireland keeps the Epiphany on 6 January, never on the Sunday.
    (date(2027, 1, 3), "2nd_Sunday_of_Christmas"),
    (date(2027, 1, 6), "Epiphany_of_the_Lord"),
    (date(2027, 1, 10), "Baptism_of_the_Lord"),
    (date(2027, 1, 17), "2nd_Sunday_in_Ordinary_Time"),
    (date(2024, 1, 7), "Baptism_of_the_Lord"),
    (date(2024, 1, 14), "2nd_Sunday_in_Ordinary_Time"),
])
def test_irish_january(sunday, name):
    assert get_liturgical_name(sunday) == name


@pytest.mark.parametrize("wording", [
    "Forth Sunday of Advent", "4h Sunday Advent", "4th Sunday in Advent", "FOURTH WEEK OF ADVENT",
    "4th Sun. of Advent", "Fourth Sunday of Adent",
])
def test_real_wordings(wording):
    assert church_sundays_named(wording) == [("advent", 4)]


@pytest.mark.parametrize("page", [
    "St Mary's Parish\nFourth Sunday of Advent\nYear B\nSunday 20th December",
    "Parish Newsletter\n20th December 2026\nForth Sunday of Advent",
    "19/20 Dec\nFourth Sunday of Advent (B)",
    "Fourth Sunday of Advent, 2026",
])
def test_proved(page):
    assert bf.church_sunday_on_page(page, ADVENT_4) == (ADVENT_4, "church_name")


@pytest.mark.parametrize("page", [
    "St Mary's Parish\nFourth Sunday of Advent",  # comes round every year
    "Fourth Sunday of Advent\nYear A",  # last year's reading year
    "Fourth Sunday of Advent 21st December 2025",
    "St X Parish\nFourth Sunday of Advent\nCarol Service Saturday 20th December",  # fits 2025 too
    "Fourth Sunday of Advent\nLotto draw 19th December",
    "Fourth Sunday of Advent - Lotto 19th December",
    "Fourth Sunday of Advent\nSaturday 20th December\nCarol Service in the church",
    "St X\nFourth Sunday of Advent\nChurch envelopes for 2026 are now available",
    "St X\nFourth Sunday of Advent\nCharity No 2026",
    "Fourth Sunday of Advent - envelopes for 2026",
    "St X\nFourth Sunday of Advent Year B\nCarol Service 19th December",
    "St X\nFourth Sunday of Advent\n(b) Christmas cribs\nCarols 19th December",
    "St X Parish\nFourth Sunday of Advent Year B",  # 2023 was Year B too
    "Fourth Sunday of Advent Year B\n20th December\nAccounts 2023",
    "4 Week Advent Journey With Sycamore, 2026",
    "On the Fourth Sunday of Advent 2026 we will bless the crib",
    "Third Sunday of Advent 2026\nMasses\nFourth Sunday of Advent 2026",
])
def test_not_proved(page):
    assert bf.church_sunday_on_page(page, ADVENT_4)[0] is None


def test_wrong_name_beside_another_date_is_no_proof():
    # Four Derry parishes, 06/12/2026.
    page = "Third Sunday of Advent - Year B \u2013 6th December 2026"
    assert bf.church_sunday_on_page(page, ADVENT_3)[0] is None


def test_next_weeks_feast_does_not_prove_next_week():
    assert bf.church_sunday_on_page("20th December 2026\nFeast of the Holy Family\n27th December",
                                    date(2026, 12, 27))[0] is None


def test_killimor_2023_paper_refused():
    page = "Parish of Killimor\nSat 16th/Sun 17th December \u2013 Third Sunday of Advent\nSunday 17th Dec 11.30am"
    assert "not a Sunday in 2026" in bf.church_sunday_refusal(page, ADVENT_4)


def test_old_name_and_no_date_refused():
    assert bf.church_sunday_refusal("Clonskeagh\n29th Sunday in Ordinary Time\nOctober Novena", ADVENT_3)


@pytest.mark.parametrize("page", [
    "NEWSLETTER VOL.3 DECEMBER 20TH 2026 3RD SUNDAY ADVENT NO 4",  # Rivermount: old name left in, right date
    "Christmas Masses\nSunday 27th December\n2nd Sunday of Christmas",  # looks ahead
    "Parish news with no church Sunday at all",
])
def test_not_refused(page):
    assert bf.church_sunday_refusal(page, ADVENT_4) == ""


@pytest.mark.parametrize("page, target", [
    ("34th Sunday in Ordinary Time\nChrist the King\nSaturday 7pm John Doe", date(2027, 11, 21)),
    ("First Sunday after Christmas\nSaturday 7pm", date(2026, 12, 27)),
    ("1st Sunday in Ordinary Time\nSunday 10am", date(2027, 1, 10)),
    ("First Sunday of Christmas Year B\nSunday 27th December\nSunday 3rd", date(2027, 1, 3)),
    ("Parish December\nFirst Sunday of Advent\nSunday the 20th", ADVENT_4),
    ("Parish December\nFirst Sunday of Advent\n20th - 10am Mass", ADVENT_4),
    ("St X Parish December 2026\nFirst Sunday of Advent\nSunday 20th 10am", ADVENT_4),
])
def test_other_names_and_long_issues_are_not_refused(page, target):
    assert bf.church_sunday_refusal(page, target) == ""


def test_church_name_does_not_beat_a_file_named_last_year():
    page = "Fourth Sunday of Advent, Year B\nSunday 20th December"
    assert bf.issue_date_from_pages([page], ADVENT_4, url="https://x.ie/b-21st-Dec-2025.pdf")[0] is None
    assert bf.issue_date_from_pages([page], ADVENT_4, url="https://x.ie/uploads/2020/06/latest.pdf")[0] == ADVENT_4


def test_main_gate_refuses(monkeypatch, tmp_path):
    from harvester import keep_this_week

    pdf = tmp_path / "killimor.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(bf, "read_pdf_page_texts",
                        lambda *a, **k: ["Sat 16th/Sun 17th December - Third Sunday of Advent"])
    monkeypatch.setattr("harvester.report._pdf_error_page_reason", lambda *_: "")
    ok, why = keep_this_week.proven_current(pdf, "https://x.ie/Killimor-17th-Dec.pdf", ADVENT_4)
    assert not ok and "17/12" in why


def test_harvest_gate_refuses(monkeypatch, tmp_path):
    """The Sunday run's own gate, not only the second look."""
    from harvester.fetcher import FetchResult

    pdf = tmp_path / "killimor.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(bf, "read_pdf_page_texts",
                        lambda *a, **k: ["Sat 16th/Sun 17th December - Third Sunday of Advent"])
    result = FetchResult(key="killimor", display_name="Killimor", status="ok",
                         url="https://x.ie/Killimor-17th-Dec.pdf", file_path=pdf)
    verdict = bf.freshness_verdict_for_ok_result(result, ADVENT_4)
    assert (verdict.status, verdict.reason) == ("stale", "church_calendar_names_another_sunday")


@pytest.mark.parametrize("line", ["Sat 19.00 John Doe", "Sun 20:00 Mass", "Sunday 20th September"])
def test_mass_time_or_other_month_is_not_this_weekend(line):
    assert bf.church_sunday_refusal("29th Sunday in Ordinary Time\n" + line, ADVENT_4)


@pytest.mark.parametrize("name", ["b-24th-Dec-2023.pdf", "b-21st-Dec-2025.pdf", "b-21-12-25.pdf"])
def test_scanned_paper_named_for_another_year(monkeypatch, tmp_path, name):
    from harvester import keep_this_week
    from harvester.fetcher import FetchResult

    pdf = tmp_path / "b.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(bf, "read_pdf_page_texts", lambda *a, **k: [""])
    monkeypatch.setattr(bf, "_ocr_first_page_text", lambda *a, **k: "St X\nFourth Sunday of Advent Year B\n20th December")
    monkeypatch.setattr("harvester.report._pdf_error_page_reason", lambda *_: "")
    assert bf.saved_bulletin_issue_date(pdf, target=ADVENT_4, url="https://x.ie/" + name)[0] is None
    assert not keep_this_week.proven_current(pdf, "https://x.ie/" + name, ADVENT_4)[0]
    result = FetchResult(key="b", display_name="B", status="ok", url="https://x.ie/" + name, file_path=pdf)
    assert bf.freshness_verdict_for_ok_result(result, ADVENT_4).status != "fresh"


@pytest.mark.parametrize("url", [
    "https://x.ie/get.pdf?bulletin_date=2025-12-21", "https://x.ie/uploads/2025/12/Newsletter-21st-December.pdf",
])
def test_church_name_never_overrules_an_old_source(monkeypatch, tmp_path, url):
    from harvester.fetcher import FetchResult

    pdf = tmp_path / "b.pdf"
    pdf.write_bytes(b"%PDF-1.4")
    monkeypatch.setattr(bf, "read_pdf_page_texts", lambda *a, **k: ["Fourth Sunday of Advent (B)\n20 Dec"])
    result = FetchResult(key="b", display_name="B", status="ok", url=url, file_path=pdf)
    assert bf.freshness_verdict_for_ok_result(result, ADVENT_4).status != "fresh"
