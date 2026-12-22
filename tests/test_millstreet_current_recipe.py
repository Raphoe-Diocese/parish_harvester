import asyncio
import json
from datetime import date
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from harvester import replay

ROOT = Path(__file__).resolve().parent.parent
WEEK = date(2026, 12, 6)
ARCHIVE = "https://millstreet.ie/archives/tag/millstreet-parish-newsletter"
REAL_POST = "https://millstreet.ie/archives/220487"
LISTING = f"""
  <a href="https://millstreet.ie/archives/221960">Community notices – 6th Dec. 2026</a>
  <a href="https://bad.example/archives/11099">Millstreet Parish Newsletter – 6th Dec. 2026</a>
  <a href="http://millstreet.ie/archives/123456">Millstreet Parish Newsletter – 6th Dec. 2026</a>
  <a href="/archives/224278">Millstreet Parish Newsletter – 13th Dec. 2026</a>
  <a href="/archives/220300">Millstreet Parish Newsletter – 29th Nov. 2026</a>
  <a href="{REAL_POST}">Millstreet Parish Newsletter &#8211; 6th Dec. 2026</a>
"""


def test_millstreet_selects_the_exact_issue_not_first_or_newest_url():
    pick = replay._same_week_post_from_title
    args = (ARCHIVE, ["/archives/"], ["Millstreet Parish Newsletter"])
    assert pick(LISTING, *args, WEEK) == REAL_POST
    assert pick(LISTING, *args, date(2026, 12, 20)) is None
    conflict = '<a href="/archives/299999">Millstreet Parish Newsletter – 6th Dec. 2026</a>'
    assert pick(LISTING + conflict, *args, WEEK) is None


def test_millstreet_recipe_uses_plain_listing_and_prints_the_article(monkeypatch, tmp_path):
    path = ROOT / "tests/fixtures/millstreet_archive_recipe.json"  # the archive reader, as used until 13/12/2026
    recipe = json.loads(path.read_text())
    assert recipe["start_url"] == ARCHIVE
    assert recipe["site_type"] == "http_scrape_newest_html"

    def fake_fetch(url, **kwargs):
        assert url == ARCHIVE
        return LISTING.encode(), {"content-type": "text/html"}

    monkeypatch.setattr(replay, "_fetch_bytes_with_retries", fake_fetch)
    printer = AsyncMock(return_value=(REAL_POST, "print_to_pdf"))
    monkeypatch.setattr(replay, "_try_http_first_html_print", printer)
    browser = object()
    dest = tmp_path / "millstreet.pdf"
    assert asyncio.run(replay.replay_recipe(path, dest, browser, target_date=WEEK)) == (
        dest, "print_to_pdf", REAL_POST
    )
    printer.assert_awaited_once_with(REAL_POST, dest, browser, WEEK, recipe)
    with pytest.raises(replay.UnverifiedParishMediaError):
        asyncio.run(replay.replay_recipe(path, dest, browser, target_date=date(2026, 12, 20)))
    assert printer.await_count == 1


def test_millstreet_does_not_retry_unavailable_https_listing_over_http(monkeypatch, tmp_path):
    path = ROOT / "tests/fixtures/millstreet_archive_recipe.json"  # the archive reader, as used until 13/12/2026
    fetched = []

    def miss(url, **kwargs):
        fetched.append(url)
        return None

    monkeypatch.setattr(replay, "_fetch_bytes_with_retries", miss)
    with pytest.raises(replay.UnverifiedParishMediaError):
        asyncio.run(replay.replay_recipe(path, tmp_path / "millstreet.pdf", object(), target_date=WEEK))
    assert fetched == [ARCHIVE]


def test_live_recipe_uses_the_parishs_own_pdf():
    # millstreet.ie changed its addresses in December 2026; the parish's PDF is on its page on the diocese site.
    recipe = json.loads((ROOT / "parishes/recipes/kerry/millstreet.json").read_text())
    assert recipe["start_url"] == "https://www.dioceseofkerry.ie/parish/millstreet/"
    assert recipe["site_type"] == "http_scrape_newest_pdf" and not recipe.get("skip")
