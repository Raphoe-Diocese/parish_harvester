"""Sruleen and Rathfarnham: weekly listing-page scrape drafted from the 15/12/2026 batch probe.

Offline proof only: each recipe must (a) find the file the scanner proved for
13/12/2026 on its listing page, (b) find next Sunday's file when the parish
follows the same naming, (c) not take last week's, and (d) pin no dated file.
A live targeted harvest is still needed before either counts as recovered.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from harvester import replay as R
from harvester.newsletter_brain import same_sunday_urls

REPO = Path(__file__).resolve().parent.parent
# document_url of the masthead-verified row in the 15/12/2026 probe (target 13/12/2026).
# Copied here because the ledger file is rewritten by CI several times a day.
PROVED = {
    "sruleen": "https://sruleenparish.com/wp-content/plugins/sruleen-parish/assets/newsletters/2026-12-13.pdf",
    "rathfarnham": "https://rathfarnhamparish.ie/wp-content/uploads/K-Third-Sunday-of-Advent-Cycle-B-December-13th-2026.pdf",
}

CASES = {
    "sruleen": (
        "dublin",
        "https://sruleenparish.com",
        "https://sruleenparish.com/wp-content/plugins/sruleen-parish/assets/newsletters/2026-12-20.pdf",
        "https://sruleenparish.com/wp-content/plugins/sruleen-parish/assets/newsletters/2026-12-06.pdf",
    ),
    "rathfarnham": (
        "dublin",
        "https://rathfarnhamparish.ie/",
        "https://rathfarnhamparish.ie/wp-content/uploads/K-Fourth-Sunday-of-Advent-Cycle-B-December-20th-2026.pdf",
        "https://rathfarnhamparish.ie/wp-content/uploads/K-Second-Sunday-of-Advent-Cycle-B-December-6th-2026.pdf",
    ),
}


def _recipe(key: str) -> dict:
    folder = CASES[key][0]
    return json.loads((REPO / "parishes" / "recipes" / folder / f"{key}.json").read_text(encoding="utf-8"))


def _pick(recipe: dict, html_links: list[str], target: date) -> list[str]:
    page = recipe["start_url"]
    html = "".join(f'<a href="{u}">x</a>' for u in html_links)
    pairs = R._extract_matching_href_texts(html, page, recipe["href_patterns"])
    scored = R._score_http_scrape_pdf_hrefs([h for h, _ in pairs], target, labels={}, previous_url=None)
    return same_sunday_urls(scored, target) if scored else []


@pytest.mark.parametrize("key", sorted(CASES))
def test_recipe_is_active_listing_scrape_with_no_dated_pin(key):
    r = _recipe(key)
    assert r["parish_key"] == key
    assert r["site_type"] == "http_scrape_newest_pdf"
    assert r["skip"] is False and r["status"] == "active"
    assert r["start_url"] == CASES[key][1]
    assert [s["action"] for s in r["steps"]] == ["goto"]
    assert r["steps"][0]["url"] == r["start_url"]
    assert "reason" not in r


@pytest.mark.parametrize("key", sorted(CASES))
def test_probe_file_is_found_and_next_week_and_old_weeks_are_told_apart(key):
    r = _recipe(key)
    proved = PROVED[key]
    nxt, old = CASES[key][2], CASES[key][3]
    assert _pick(r, [proved, old], date(2026, 12, 13)) == [proved]
    assert _pick(r, [proved, old, nxt], date(2026, 12, 20)) == [nxt]
