"""01/12/2026: two year misreads that kept current bulletins out."""
from datetime import date
from pathlib import Path

import fitz

from harvester import bulletin_freshness as bf
from harvester.utils import extract_date_from_string, join_split_years

TARGET = date(2026, 11, 29)


def _pdf(path: Path, lines: list[str]) -> Path:
    doc = fitz.open()
    page = doc.new_page()
    y = 72
    for line in lines:
        page.insert_text((60, y), line, fontsize=11)
        y += 18
    doc.save(path)
    return path


def test_split_year_after_month_is_joined():
    # Straide's PDF text: the year came out as "202 6" and was read as 2020.
    assert extract_date_from_string("First Sunday of Advent – 29th November 202 6") == TARGET
    assert join_split_years("Mass at 202 6pm") == "Mass at 202 6pm"
    assert join_split_years("Room 202 6 people") == "Room 202 6 people"


URL_THIS_WEEK = "https://example.ie/uploads/newsletter-29-11-2026.pdf"


def test_last_years_typo_accepted_only_with_all_proofs():
    printed = date(2025, 11, 29)
    text = "Ballymoney 29th November 2025 First Sunday of Advent. Advent Calendar 2026"
    assert bf.printed_year_typo_date(printed, TARGET, url=URL_THIS_WEEK, text=text) == TARGET
    # No this-week date in the address: refuse.
    assert bf.printed_year_typo_date(printed, TARGET, url="https://example.ie/newsletter.pdf", text=text) is None
    # Never mentions this year anywhere else: refuse.
    assert bf.printed_year_typo_date(printed, TARGET, url=URL_THIS_WEEK, text="29th November 2025") is None
    # Two years old, or another week: refuse.
    assert bf.printed_year_typo_date(date(2024, 11, 29), TARGET, url=URL_THIS_WEEK, text=text) is None
    assert bf.printed_year_typo_date(date(2025, 10, 5), TARGET, url=URL_THIS_WEEK, text=text) is None


def test_body_verdict_uses_typo_rule(tmp_path):
    pdf = _pdf(tmp_path / "b.pdf", [
        "Ballymoney & Derrykeighan Parish Newsletter",
        "29th November 2025 First Sunday of Advent",
        "Our Advent Calendar 2026",
    ])
    fresh = bf.pdf_body_heading_verdict(pdf, TARGET, url=URL_THIS_WEEK)
    assert fresh is not None and fresh.status == "fresh" and fresh.extracted_date == TARGET
    plain = bf.pdf_body_heading_verdict(pdf, TARGET)
    assert plain is not None and plain.status == "stale"


def test_clock_time_after_month_is_not_a_year():
    # Athlone 04/12/2026: "29th Nov. 11.15 am" was read as 29/11/2011.
    assert extract_date_from_string("29th Nov.   11.15 am  (SP) First Sunday of Advent") is None
    assert extract_date_from_string("Nursery Open Day - 8th December  12  -  2pm") is None
    assert extract_date_from_string("29th November 2026") == TARGET
    assert extract_date_from_string("Sunday 29 Nov 26") == TARGET


def test_dash_between_month_and_time_is_not_a_year():
    """Aughrim-Kilconnell 04/12/2026: 'Sun. 6th Dec. - 10.30 am' read as 2010."""
    from harvester.utils import extract_date_from_string

    assert extract_date_from_string("Sun. 6th Dec. - 10.30 am - Frank & Rita Melvin") != date(2010, 12, 6)
    assert extract_date_from_string("Sunday 6th December 2026 - 11am Mass") == date(2026, 12, 6)
