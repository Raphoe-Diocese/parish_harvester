"""File-name day/month beat an old upload folder; site icons never score (Balally, 05/12/2026)."""
from datetime import date

from harvester.replay import _http_scrape_item_date, _score_http_scrape_pdf_hrefs

T = date(2026, 11, 29)
NL = "https://www.balallyparish.ie/wp-content/uploads/2020/06/Newsletter-28th-29th-November.pdf"
ICON = "https://www.balallyparish.ie/wp-content/uploads/2020/06/cropped-cropped-Balally-Contemplative-Parish-scaled-1-32x32.jpg"


def test_yearless_name_in_old_folder_is_this_november():
    assert _http_scrape_item_date(NL, T) == date(2026, 11, 29)


def test_site_icons_are_not_scored():
    assert _score_http_scrape_pdf_hrefs([ICON, NL], T) == [(date(2026, 11, 29), NL)]


def test_named_year_still_wins():
    u = "https://x.ie/wp-content/uploads/2026/11/Newsletter-November-22nd-2026-rotated-1.pdf"
    assert _http_scrape_item_date(u, T) == date(2026, 11, 22)
