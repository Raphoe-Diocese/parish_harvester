"""Ballyhale, Thomastown, Mooncoin must pick the current issue on a re-harvest.

14/12/2026: last harvest's URL (the right 13/12 file) no longer counts as
"changed", so undated side files that matched a loose href_patterns were
scored as this Sunday and won. Narrow patterns keep them out of the pool.
"""
import asyncio
import json
from datetime import date
from pathlib import Path

import pytest

from harvester import replay

ROOT = Path(__file__).resolve().parent.parent

BALLY = "https://ballyhaleparish.ie/wp-content/uploads/"
THOMAS = "https://thomastownparish.ie/wp-content/uploads/"
MOON = "https://www.mooncoinparish.ie/"

LISTINGS = {
    "ballyhale": [
        BALLY + "2026/12/Ballyhale-Parish-Newsletter-4th-Sunday-of-Advent-2026.pdf",
        BALLY + "2026/12/Ballyhale-Parish-Newsletter-3rd-Sunday-of-Advent-2026.pdf",
        BALLY + "2026/10/Ballyhale-Parish-Newsletter-the-Sunday-in-Ordinary-Time-2026.pdf",
        BALLY + "2026/06/NL-12th-Ordinary-Time.pdf",
        BALLY + "2025/01/Ballyhale-Parish-Newsletter-Second-Sunday-of-Christmas-2025.pdf",
    ],
    "thomastown": [
        THOMAS + "2026/12/Newsletter-2026-12-20.pdf",
        THOMAS + "2026/12/Newsletter-2026-12-13.pdf",
        THOMAS + "2026/03/Newsletter-St.-Patricks-Day.pdf",
        THOMAS + "2026/01/SECOND-SUNDAY-IN-ORDINARY-TIME.pdf",
    ],
    "mooncoin": [
        MOON + "grapevine/Grapevine December 20th 2026.pdf",
        MOON + "grapevine/Grapevine December 13th 2026.pdf",
        MOON + "cms-images/doc01097620250227122229.pdf",
        MOON + "pdfs/Financial%20Statement%202023.pdf",
        MOON + "cms-images/LITANY%20FOR%20THE%20DIOCESE%20OF%20OSSORY%20PARISHES.pdf",
    ],
}
# The live listing labels each file; the typo'd Ballyhale name has no Sunday number
# in the URL but its label ("28th Sunday in Ordinary Time 2026") dates it.
LABELS = {
    LISTINGS["ballyhale"][0]: "Ballyhale Parish Newsletter &#8211; 4th Sunday of Advent 2026",
    LISTINGS["ballyhale"][1]: "Ballyhale Parish Newsletter &#8211; 3rd Sunday of Advent 2026",
    LISTINGS["ballyhale"][2]: "Ballyhale Parish Newsletter &#8211; 28th Sunday in Ordinary Time 2026",
    LISTINGS["thomastown"][2]: "St. Patrick&#8217;s Day",
}
# index 0 = 20/12 issue, index 1 = 13/12 issue
GOOD = {
    "ballyhale": (LISTINGS["ballyhale"][0], LISTINGS["ballyhale"][1]),
    "thomastown": (LISTINGS["thomastown"][0], LISTINGS["thomastown"][1]),
    "mooncoin": (
        MOON + "grapevine/Grapevine%20December%2020th%202026.pdf",
        MOON + "grapevine/Grapevine%20December%2013th%202026.pdf",
    ),
}


def _recipe(key):
    return json.loads((ROOT / "parishes/recipes/ossory" / f"{key}.json").read_text())


def _run(monkeypatch, tmp_path, key, listing, target, previous):
    recipe = _recipe(key)
    html = "".join(f'<a href="{u}">{LABELS.get(u, "Newsletter")}</a>' for u in listing).encode()

    def fake_fetch(url, **kwargs):
        if url.rstrip("/") == recipe["start_url"].rstrip("/"):
            return html, {"content-type": "text/html"}
        return b"%PDF-1.7 fixture", {"content-type": "application/pdf"}

    monkeypatch.setattr(replay, "_fetch_bytes_with_retries", fake_fetch)
    monkeypatch.setattr(replay, "previous_harvest_url", lambda _: previous)
    found = asyncio.run(replay._try_http_scrape_newest_pdf(
        recipe["start_url"],
        tmp_path / f"{key}.pdf",
        href_patterns=[p.lower() for p in recipe["href_patterns"]],
        target_date=target,
    ))
    return found[0] if found else None


@pytest.mark.parametrize("key", sorted(LISTINGS))
def test_reharvest_same_sunday_keeps_the_dated_issue(monkeypatch, tmp_path, key):
    """14/12 re-harvest of 13/12: last harvest's own URL must be picked again."""
    _new, current = GOOD[key]
    listing = [u for u in LISTINGS[key] if u != LISTINGS[key][0]]
    got = _run(monkeypatch, tmp_path, key, listing, date(2026, 12, 13), current)
    assert got == current


@pytest.mark.parametrize("key", sorted(LISTINGS))
def test_new_sunday_picks_the_new_issue_over_side_files(monkeypatch, tmp_path, key):
    """20/12 harvest: previous is the 13/12 file; the 20/12 issue must win."""
    new, current = GOOD[key]
    got = _run(monkeypatch, tmp_path, key, LISTINGS[key], date(2026, 12, 20), current)
    assert got == new


@pytest.mark.parametrize("key", sorted(LISTINGS))
def test_issue_not_posted_yet_never_returns_a_side_file(monkeypatch, tmp_path, key):
    """Before the 20/12 file exists the last dated issue (stale) is the only answer."""
    _new, current = GOOD[key]
    listing = [u for u in LISTINGS[key] if u != LISTINGS[key][0]]
    got = _run(monkeypatch, tmp_path, key, listing, date(2026, 12, 20), current)
    assert got == current


@pytest.mark.parametrize("key", sorted(LISTINGS))
def test_patterns_do_not_match_side_files(key):
    patterns = [p.lower() for p in _recipe(key)["href_patterns"]]
    assert ".pdf" not in patterns and "newsletter" not in patterns
    side = {
        "ballyhale": BALLY + "2025/01/Ballyhale-Parish-Newsletter-Second-Sunday-of-Christmas-2025.pdf",
        "thomastown": THOMAS + "2026/03/Newsletter-St.-Patricks-Day.pdf",
        "mooncoin": MOON + "cms-images/doc01097620250227122229.pdf",
    }[key]
    assert not replay._href_matches_patterns(side, patterns)


@pytest.mark.parametrize("key", sorted(LISTINGS))
def test_no_match_raises_and_never_falls_back(monkeypatch, tmp_path, key):
    """No listing match must raise, not reach the accounts-prone fallbacks."""
    recipe_path = ROOT / "parishes/recipes/ossory" / f"{key}.json"
    assert _recipe(key)["parish_scoped_only"] is True
    called = []

    async def no_match(*a, **k):
        return None

    async def spy(*a, **k):
        called.append(1)
        return ("https://example.invalid/accounts.pdf", "pdf")

    monkeypatch.setattr(replay, "_try_http_scrape_newest_pdf", no_match)
    monkeypatch.setattr(replay, "_try_http_recipe_document_fallbacks", spy)
    monkeypatch.setattr(replay, "_try_newsletter_brain", spy)
    with pytest.raises(replay.UnverifiedParishMediaError):
        asyncio.run(replay.replay_recipe(
            recipe_path, tmp_path / f"{key}.pdf", None, target_date=date(2026, 12, 20)
        ))
    assert called == []
