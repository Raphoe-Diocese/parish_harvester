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


@pytest.mark.parametrize("listing", (FOLDER, "https://example.test/newsletters/"))
def test_normal_rescrape_can_still_recover_when_its_other_seed_is_drive(tmp_path, monkeypatch, listing):
    dest = tmp_path / "bulletin.pdf"
    dest.write_bytes(b"%PDF-old")
    old = "https://example.test/weekly-2026-12-06.pdf"
    e = fetcher.ParishEntry(key="test", display_name="Test", pattern="H",
                           content_type="pdf", example_url=OTHER_ATTACHMENT,
                           bulletin_page=listing)
    saved = fetcher.FetchResult(key="test", display_name="Test", status="ok", url=old,
                                file_type="pdf", file_path=dest)
    monkeypatch.setattr(fetcher, "freshness_after_unknown_url", lambda *a:
                        SimpleNamespace(status="stale", extracted_date=date(2026, 12, 6), reason="date_behind_of_target"))
    monkeypatch.setattr(fetcher, "_stale_rescue_from_discovery", AsyncMock(return_value=None))
    checked = []

    async def scrape(entry, target, url, dest, browser, **kwargs):
        checked.append(url)
        assert not fetcher._is_drive_attachment(url)
        assert url != "https://drive.google.com/"
        return fetcher.FetchResult(key="test", display_name="Test", status="error",
                                   url=url, file_type="pdf")
    monkeypatch.setattr(fetcher, "_scrape_and_download", scrape)
    out = asyncio.run(fetcher._recover_stale_bulletin(saved, e, TARGET, dest, None, {}, {}))
    assert checked[0] == listing  # existing verified listing still runs first
    assert OTHER_ATTACHMENT not in checked
    assert out.is_stale


def test_stale_saved_drive_download_remains_manual_if_no_discovery_hit(tmp_path, monkeypatch):
    dest = tmp_path / "bulletin.pdf"
    dest.write_bytes(b"%PDF-old")
    e = fetcher.ParishEntry(key="test", display_name="Test", pattern="H",
                           content_type="pdf", example_url=OTHER_ATTACHMENT, bulletin_page=FOLDER)
    saved = fetcher.FetchResult(key="test", display_name="Test", status="ok", url=ATTACHMENT,
                                file_type="pdf", file_path=dest)
    monkeypatch.setattr(fetcher, "freshness_after_unknown_url", lambda *a:
                        SimpleNamespace(status="stale", extracted_date=date(2026, 12, 6), reason="date_behind_of_target"))
    discovery = AsyncMock(return_value=None)
    monkeypatch.setattr(fetcher, "_stale_rescue_from_discovery", discovery)
    scrape = AsyncMock(side_effect=AssertionError("do not browse a saved Drive download"))
    monkeypatch.setattr(fetcher, "_scrape_and_download", scrape)
    out = asyncio.run(fetcher._recover_stale_bulletin(saved, e, TARGET, dest, None, {}, {}))
    discovery.assert_awaited_once()
    scrape.assert_not_awaited()
    assert out.is_stale and out.retry_strategy == "manual_review"
    assert dest.read_bytes() == b"%PDF-old"
