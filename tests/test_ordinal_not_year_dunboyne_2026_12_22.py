"""20/12/2026: Dunboyne was rejected as 27/07/2010 from "(27th July - 10th Aug. 2027)"."""

from datetime import date

from harvester.bulletin_freshness import heading_dates_in_text, old_issue_from_pages
from harvester.utils import extract_date_from_string

TARGET = date(2026, 12, 20)
NOTICE = "World Youth Day Seoul, Korea (27th July - 10th Aug. 2027)"


def test_ordinal_day_is_not_read_as_a_year():
    assert extract_date_from_string(NOTICE) == date(2027, 8, 10)
    assert date(2010, 7, 27) not in heading_dates_in_text(NOTICE + "\n")


def test_two_digit_year_slugs_still_read():
    assert extract_date_from_string("sun-30th-august-26") == date(2026, 8, 30)


def test_old_paper_with_a_far_future_notice_still_stays_out():
    front = "Saturday 26th September 2026 - Sunday 4th October 2026\n" + NOTICE + "\n"
    assert old_issue_from_pages([front], TARGET) == date(2026, 10, 4)
