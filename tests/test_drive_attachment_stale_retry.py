"""The stale-file recovery loop may retry a folder, never browse a saved PDF."""

import asyncio
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from harvester import fetcher


ATTACHMENT = "https://drive.usercontent.google.com/download?export=download&id=old"
OTHER_ATTACHMENT = "https://drive.google.com/uc?export=download&id=another"
FOLDER = "https://drive.google.com/drive/folders/verified"
TARGET = date(2026, 12, 13)


@pytest.mark.parametrize("u", (ATTACHMENT, OTHER_ATTACHMENT))
def test_exact_google_download_endpoints(u):
    assert fetcher._is_drive_attachment(u)


@pytest.mark.parametrize("u", (
    FOLDER, "https://drive.google.com/uc", "https://drive.google.com.evil.example/uc?id=abc",
    "https://example.test/?next=drive.usercontent.google.com/download&id=abc",
))
def test_non_attachments_still_follow_normal_path(u):
    assert not fetcher._is_drive_attachment(u)


@pytest.mark.parametrize("listing", ("", FOLDER, "https://example.test/newsletters/"))
def test_stale_drive_file_does_not_block_normal_recovery(tmp_path, monkeypatch, listing):
    dest = tmp_path / "bulletin.pdf"
    dest.write_bytes(b"%PDF-old")
    e = fetcher.ParishEntry(key="test", display_name="Test", pattern="H",
                           content_type="pdf", example_url=OTHER_ATTACHMENT,
                           bulletin_page=listing)
    saved = fetcher.FetchResult(key="test", display_name="Test", status="ok", url=ATTACHMENT,
                                file_type="pdf", file_path=dest)
    monkeypatch.setattr(fetcher, "freshness_after_unknown_url", lambda *a:
                        SimpleNamespace(status="stale", extracted_date=date(2026, 12, 6), reason="date_behind_of_target"))
    monkeypatch.setattr(fetcher, "suggest_retry_strategy", lambda *a: "rescrape_bulletin_page")
    monkeypatch.setattr(fetcher, "_stale_rescue_from_discovery", AsyncMock(return_value=None))

    async def scrape(entry, target, url, dest, browser, **kwargs):
        assert url == listing  # no binary attachment or generic Drive root
        dest.write_bytes(b"%PDF-fresh")
        return fetcher.FetchResult(key="test", display_name="Test", status="ok",
                                   url="https://example.test/current.pdf", file_path=dest, file_type="pdf")
    fake = AsyncMock(side_effect=scrape)
    monkeypatch.setattr(fetcher, "_scrape_and_download", fake)
    monkeypatch.setattr(fetcher, "_retry_pdf_still_stale", lambda *a: False)
    out = asyncio.run(fetcher._recover_stale_bulletin(saved, e, TARGET, dest, None, {}, {}))
    if listing:
        assert out.status == "ok" and dest.read_bytes() == b"%PDF-fresh"
        fake.assert_awaited_once()
    else:
        fake.assert_not_awaited()
        assert out.is_stale and dest.read_bytes() == b"%PDF-old"
