"""Sruleen and Rathfarnham: weekly listing scrape drafted from the 15/12/2026 batch probe.

Runs the real ``_try_http_scrape_newest_pdf`` with a mocked network. Offline
proof only; a live targeted harvest is still needed before either counts as
recovered.
"""
from __future__ import annotations

import asyncio
import json
from datetime import date
from pathlib import Path

import pytest

from harvester import replay as R

REPO = Path(__file__).resolve().parent.parent
PDF = b"%PDF-1.4\n" + b"x" * 6000
SRU = "https://sruleenparish.com/wp-content/plugins/sruleen-parish/assets/newsletters/"
RAT = "https://rathfarnhamparish.ie/wp-content/uploads/"

CASES = {
    "sruleen": {
        "dir": "dublin", "page": "https://sruleenparish.com",
        "proved13": SRU + "2026-12-13.pdf", "good20": SRU + "2026-12-20.pdf",
        "good27": SRU + "2026-12-27.pdf", "old06": SRU + "2026-12-06.pdf",
        "wrong_year": SRU + "2025-12-21.pdf",
        "undated": [SRU + "christmas-masses.pdf",
                    "https://sruleenparish.com/wp-content/uploads/2026/12/christmas-mass-times.pdf",
                    "https://sruleenparish.com/wp-content/uploads/2026/12/pppc-newsletter.pdf"],
    },
    "rathfarnham": {
        "dir": "dublin", "page": "https://rathfarnhamparish.ie/",
        "proved13": RAT + "K-Third-Sunday-of-Advent-Cycle-B-December-13th-2026.pdf",
        "good20": RAT + "K-Fourth-Sunday-of-Advent-Cycle-B-December-20th-2026.pdf",
        "good27": RAT + "K-Sunday-of-Advent-Cycle-B-December-27th-2026.pdf",
        "old06": RAT + "K-Second-Sunday-of-Advent-Cycle-B-December-6th-2026.pdf",
        "wrong_year": RAT + "K-Fourth-Sunday-of-Advent-Cycle-B-December-21st-2025.pdf",
        "undated": [RAT + "K-Christmas-Poster.pdf", RAT + "K-Christmas-Cycle-B.pdf",
                    RAT + "Mass-times-sheet.pdf", RAT + "Large-Print-Newsletter.pdf"],
    },
}


def _recipe(key):
    return json.loads((REPO / "parishes" / "recipes" / CASES[key]["dir"] / f"{key}.json").read_text(encoding="utf-8"))


def _run(monkeypatch, tmp_path, key, links, target, previous=""):
    recipe = _recipe(key)
    fetched = []

    def fake_fetch(url, **kw):
        fetched.append(url)
        if url.rstrip("/") == CASES[key]["page"].rstrip("/"):
            html = "".join(f'<a href="{u}">link</a>' for u in links)
            return html.encode(), {"content-type": "text/html"}
        return PDF, {"content-type": "application/pdf"}

    monkeypatch.setattr(R, "_fetch_bytes_with_retries", fake_fetch)
    monkeypatch.setattr(R, "previous_harvest_url", lambda stem, *a, **k: previous)
    dest = tmp_path / f"{key}.pdf"
    found = asyncio.run(R._try_http_scrape_newest_pdf(
        recipe["start_url"], dest, href_patterns=[p.lower() for p in recipe["href_patterns"]],
        target_date=target))
    pdfs = [u for u in fetched if u.endswith(".pdf")]
    return found, pdfs


@pytest.mark.parametrize("key", sorted(CASES))
def test_recipe_shape(key):
    r = _recipe(key)
    assert r["site_type"] == "http_scrape_newest_pdf" and r["skip"] is False and r["status"] == "active"
    assert "example_url" not in r and "reason" not in r
    assert [s["action"] for s in r["steps"]] == ["goto"] and r["steps"][0]["url"] == r["start_url"]


@pytest.mark.parametrize("key", sorted(CASES))
@pytest.mark.parametrize("previous", ["", "OLD"])
def test_picks_right_sunday_and_never_the_next_one(monkeypatch, tmp_path, key, previous):
    c = CASES[key]
    prev = c["old06"] if previous else ""
    links = [c["old06"], c["proved13"], c["good20"], c["good27"], c["wrong_year"], *c["undated"]]
    for target, want in ((date(2026, 12, 13), c["proved13"]), (date(2026, 12, 20), c["good20"])):
        found, pdfs = _run(monkeypatch, tmp_path, key, links, target, prev)
        assert found is not None and found[1] == "pdf"
        assert pdfs == [want], (target, pdfs)


@pytest.mark.parametrize("key", sorted(CASES))
def test_undated_files_and_next_sunday_are_never_fetched(monkeypatch, tmp_path, key):
    c = CASES[key]
    # Only junk on the page and last week's URL known: an undated file must not
    # stand in for this Sunday. The scraper's stale fallback (newest older dated
    # file, rejected later by the freshness gate) may fetch the wrong-year file,
    # never an undated one.
    found, pdfs = _run(monkeypatch, tmp_path, key, [*c["undated"], c["wrong_year"]], date(2026, 12, 20), c["old06"])
    assert not set(pdfs) & set(c["undated"])
    assert pdfs in ([], [c["wrong_year"]])
    # Next Sunday's file alone must not stand in for this Sunday.
    found, pdfs = _run(monkeypatch, tmp_path, key, [c["good27"]], date(2026, 12, 20), c["old06"])
    assert c["good27"] not in pdfs
