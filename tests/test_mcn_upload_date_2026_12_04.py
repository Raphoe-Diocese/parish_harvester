"""MCN card with no date in its title: use the upload time (Ballaghaderreen, 04/12/2026)."""
from datetime import date

from harvester.utils import mcn_newsletter_stated_date, mcn_newsletter_upload_sunday, url_with_stated_issue_date
from harvester.bulletin_freshness import extract_bulletin_date


def _p(title, created):
    return {"newsletter": {"newsLetterTitle": title, "newsLetterName": "x.pdf", "createdAt": created}}


def test_title_date_wins():
    assert mcn_newsletter_stated_date(_p("29th November 2026", "2024-03-29T10:00:00")) == date(2026, 11, 29)


def test_undated_easter_2024_upload_is_2024():
    got = mcn_newsletter_stated_date(_p("Parish Newsletter", "2024-03-29T10:00:00"))  # Friday
    assert got == date(2024, 3, 31)


def test_saturday_upload_is_next_day_sunday():
    assert mcn_newsletter_upload_sunday(_p("This weeks newsletter", "2026-11-28T11:51:46")) == date(2026, 11, 29)


def test_monday_upload_is_previous_sunday():
    assert mcn_newsletter_upload_sunday(_p("Newsletter", "2026-11-30T09:00:00")) == date(2026, 11, 29)


def test_empty_created_at():
    assert mcn_newsletter_stated_date(_p("Newsletter", "0001-01-01T00:00:00")) is None


def test_stamped_url_carries_the_date():
    u = "https://d3gxiup807zlof.cloudfront.net/live/Uploads/306/NewsLetter/6460677f.pdf"
    assert extract_bulletin_date(url_with_stated_issue_date(u, date(2024, 3, 31))) == date(2024, 3, 31)


def test_wednesday_upload_is_coming_sunday():
    assert mcn_newsletter_upload_sunday(_p("Newsletter", "2026-11-25T09:00:00")) == date(2026, 11, 29)
