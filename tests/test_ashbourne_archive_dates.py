import asyncio
from datetime import date

from harvester import replay
from harvester.bulletin_freshness import check_bulletin_freshness

LISTING = "https://ashbourneparish.ie/2025/08/11/newsletters/"
ROOT = "https://ashbourneparish.ie/wp-content/uploads/2025/08/"
TARGET = date(2026, 12, 6)


def test_short_ordinary_time_filename_uses_printed_year_not_upload_folder():
    assert replay._http_scrape_item_date(ROOT + "33rd-sunday-a-2026.pdf", TARGET) == date(2026, 11, 15)
    assert replay._http_scrape_item_date(ROOT + "christ-the-king-a-2026.pdf", TARGET) == date(2026, 11, 22)


def test_ashbourne_chooses_advent_over_old_archive_even_if_previous_link_changed(monkeypatch, tmp_path):
    old = ROOT + "33rd-sunday-a-2026.pdf"
    good = ROOT + "2nd-sunday-advent-b-2026.pdf"
    archive = f'<a href="{old}">33rd Sunday A 2026</a><a href="{good}">2nd Sunday Advent B 2026</a>'
    monkeypatch.setattr(replay, "previous_harvest_url", lambda _: ROOT + "32nd-sunday-a-2026.pdf")

    def fetch(url, **kwargs):
        if url == LISTING:
            return archive.encode(), {"content-type": "text/html"}
        assert url == good
        return b"%PDF-1.7 fixture", {"content-type": "application/pdf"}

    monkeypatch.setattr(replay, "_fetch_bytes_with_retries", fetch)
    dest = tmp_path / "ashbourne.pdf"
    ret = asyncio.run(replay._try_http_scrape_newest_pdf(LISTING, dest, href_patterns=[".pdf"], target_date=TARGET))
    assert ret and ret[0].split("?")[0] == good
    assert check_bulletin_freshness(ret[0], date(2026, 12, 13)).status == "stale"


def test_changed_opaque_link_is_not_stamped_with_harvest_date(monkeypatch, tmp_path):
    opaque = "https://ashbourneparish.ie/files/latest-opaque.pdf"
    monkeypatch.setattr(replay, "previous_harvest_url", lambda _: ROOT + "33rd-sunday-a-2026.pdf")

    def fetch(url, **kwargs):
        if url == LISTING:
            return f'<a href="{opaque}">Current Newsletter</a>'.encode(), {"content-type": "text/html"}
        return b"%PDF-1.7 fixture", {"content-type": "application/pdf"}

    monkeypatch.setattr(replay, "_fetch_bytes_with_retries", fetch)
    ret = asyncio.run(replay._try_http_scrape_newest_pdf(
        LISTING, tmp_path / "ashbourne.pdf", href_patterns=[".pdf"], target_date=TARGET
    ))
    assert ret == (opaque, "pdf")
