"""20/12/2026: Leighlin and Inver were rejected as date-ahead (03/01 and 10/01/2027)."""

from datetime import date

from harvester.bulletin_freshness import heading_dates_in_text, verdict_for_extracted_date

TARGET = date(2026, 12, 20)

# Wording from the saved Leighlin page (docs/parishes/kildare_and_leighlin/leighlin.html).
LEIGHLIN_NOTICE = (
    "Fourth Sunday of Advent\n"
    "All Notices including Anniversaries for the newsletter dated 27th Dec and 3rd Jan 2027 "
    "must be into the Parish Office by 5.00pm on Tuesday 22nd Dec. Thank You.\n"
)


def test_notice_about_later_newsletters_is_not_a_heading_date():
    assert date(2027, 1, 3) not in heading_dates_in_text(LEIGHLIN_NOTICE)


def test_real_masthead_heading_still_counts():
    text = "Parish Newsletter\nSunday 27th December 2026\n"
    assert heading_dates_in_text(text) == [date(2026, 12, 27)]
    assert verdict_for_extracted_date(date(2026, 12, 27), TARGET).status == "stale"


def test_short_notice_line_about_the_bulletin_does_not_leak():
    assert heading_dates_in_text("Notices for the bulletin by Wed 3rd Jan 2027\n") == []


def test_real_headings_still_count():
    for line, expected in (
        ("Newsletter for 27th December 2026", date(2026, 12, 27)),
        ("Parish Newsletter for Sunday 27th December 2026", date(2026, 12, 27)),
        ("Bulletin for the week beginning 27th December 2026", date(2026, 12, 27)),
        ("Next week's newsletter 27 December 2026", date(2026, 12, 27)),
    ):
        assert expected in heading_dates_in_text(line + "\n"), line
