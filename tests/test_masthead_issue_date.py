from datetime import date

from harvester.bulletin_freshness import (
    issue_date_from_pages, masthead_issue_date, text_date_before_harvest_week)

T = date(2026, 12, 6)
CHERRY = (
    "Baptisms We welcome those baptized recently\\nChurch Collection Next weekend 12/13 December\\n"
    "Sunday 29th Nov 2026 Winning Numbers; 6, 16, 24. Jackpot Winner; Margaret Roche\\n"
    "6th November 2026, Second Sunday of Advent\\nwww.cherryorchardparish.com\\n"
).replace("\\n", "\n")


def test_masthead_beats_lottery_and_collection_dates():
    assert masthead_issue_date(CHERRY, T) == T
    assert text_date_before_harvest_week(CHERRY, T) is None
    assert issue_date_from_pages([CHERRY], T) == (T, "masthead")


def test_old_masthead_is_still_old():
    old = "Sunday 29th Nov 2026 Winning Numbers\n29th November 2026, First Sunday of Advent\n"
    assert masthead_issue_date(old, T) is None
    assert text_date_before_harvest_week(old, T) == date(2026, 11, 29)
