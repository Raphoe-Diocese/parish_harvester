"""02/12/2026: file names on Frank's-list sites that the date reader missed,
so the newest-PDF recipes took an older file or nothing."""
from datetime import date

from harvester.utils import extract_date_from_string


def test_glued_day_month_short_or_long_year():
    assert extract_date_from_string("warehouse/29Nov26.pdf") == date(2026, 11, 29)        # Johnstown-Killiney
    assert extract_date_from_string("/s/Bulletin29thNov2026.pdf") == date(2026, 11, 29)   # Tullamore
    assert extract_date_from_string("n18october2026.pdf") == date(2026, 10, 18)           # unchanged


def test_year_first_with_dots():
    assert extract_date_from_string("uploads/2026/11/Upload-2026.11.29-1.pdf") == date(2026, 11, 29)  # Rosbercon
    assert extract_date_from_string("wp/wp-content/uploads/2026.11.29.pdf") == date(2026, 11, 29)     # Grange Park


def test_dashed_two_digit_year_is_the_reading_nearer_today():
    assert extract_date_from_string("Newsletter-27-11-26.pdf") == date(2026, 11, 27)   # St Peter's Drogheda
    assert extract_date_from_string("26-08-23pdf.pdf") == date(2026, 8, 23)            # Ballymoney (unchanged)
    assert extract_date_from_string("16-8-26.pdf") == date(2026, 8, 16)                # Limavady (unchanged)
