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


def test_scraper_stamps_name_date_over_old_folder(tmp_path):
    import asyncio
    from unittest.mock import patch

    from harvester.bulletin_freshness import extract_bulletin_date
    from harvester.replay import _try_http_scrape_newest_pdf
    from reportlab.pdfgen import canvas

    src = tmp_path / "s.pdf"
    c = canvas.Canvas(str(src))
    c.drawString(72, 720, "Balally Parish Newsletter 28th/29th November 2026")
    c.save()
    payload = src.read_bytes()
    listing = f'<a href="{ICON}">i</a><a href="{NL}">Newsletter</a>'

    def fake(url, **kw):
        if "category" in url:
            return listing.encode(), {"content-type": "text/html"}
        if url == NL:
            return payload, {"content-type": "application/pdf"}
        return None

    with patch("harvester.replay._fetch_bytes_with_retries", side_effect=fake):
        found = asyncio.run(_try_http_scrape_newest_pdf(
            "https://www.balallyparish.ie/category/parish-newsletters/", tmp_path / "balally.pdf",
            href_patterns=["/wp-content/uploads/"], target_date=T))
    assert found is not None and extract_bulletin_date(found[0]) == date(2026, 11, 29)


def test_far_off_folder_gives_no_address_date():
    from harvester.bulletin_freshness import extract_bulletin_date

    assert extract_bulletin_date(NL) is None  # printed heading decides
    assert extract_bulletin_date(
        "https://dromodparish.ie/wp-content/uploads/2026/10/Dromod-1st-November-Newsletter.pdf"
    ) == date(2026, 11, 1)
