"""The publisher's rolling PDF must prove its own issue, not just load."""

import asyncio
from datetime import date
from pathlib import Path

import fitz
import pytest

from harvester import replay
from harvester.fetcher import FetchResult
from harvester.bulletin_freshness import (
    freshness_verdict_for_ok_result,
    greater_finglas_issue_date,
    heading_date_in_pdf_bytes,
    issue_date_from_pages,
    pdf_date_before_harvest_week,
)

TITLE = "THE GREATER FINGLAS PARISH NEWSLETTER"
VOLUME = "VOL.3       DECEMBER 13TH 2026    3RD SUNDAY ADVENT"
WEEK = date(2026, 12, 13)
RECIPE = Path("parishes/recipes/dublin/rivermount.json")


@pytest.mark.parametrize("title", [f"{TITLE}\n{VOLUME}", f"{TITLE} {VOLUME}"])
def test_print_order_and_joined_masthead(title):
    text = "Monday, 11 January 2027 at 7.30 pm\n" * 41 + title
    assert greater_finglas_issue_date(text) == WEEK
    assert issue_date_from_pages([text], WEEK) == (WEEK, "front_page")
    assert issue_date_from_pages([text], date(2027, 1, 10)) == (None, "front_outside")


@pytest.mark.parametrize("text", [
    "Another Parish Newsletter\nVOL.3 DECEMBER 13TH 2026",
    f"{TITLE}\nConcert on Sunday 13 December 2026\nVOL.3 DECEMBER 13TH 2026",
    f"{TITLE}\nVOL.3 DECEMBER 12TH 2026",
    f"{TITLE}\n{VOLUME}\n{TITLE}\nVOL.3 DECEMBER 20TH 2026",
])
def test_wrong_or_ambiguous_masthead_does_not_prove_issue(text):
    assert greater_finglas_issue_date(text) is None


def pdf(text):
    with fitz.open() as doc:
        doc.new_page().insert_text((50, 50), text)
        return doc.tobytes()


@pytest.mark.parametrize(("body", "accepted"), [
    (f"{TITLE}\n{VOLUME}", True),
    (f"{TITLE}\nVOL.3 DECEMBER 6TH 2026", False),
    (f"{TITLE}\nVOL.3 DECEMBER 20TH 2026", False),
    ("An unrelated parish newsletter\nSunday 13 December 2026", False),
])
def test_rolling_recipe_rejects_stale_future_or_different_pdf(tmp_path, monkeypatch, body, accepted):
    content = pdf(body)
    dest = tmp_path / "rivermount.pdf"
    checked = []

    async def download(url, output):
        checked.append(url)
        output.write_bytes(content)
        return url, "pdf"

    async def no_external_fallback(recipe, output, target):
        return None

    monkeypatch.setattr(replay, "_try_http_document_url", download)
    monkeypatch.setattr(replay, "_try_http_recipe_document_fallbacks", no_external_fallback)
    call = replay.replay_recipe(RECIPE, dest, None, target_date=WEEK)
    if accepted:
        assert asyncio.run(call)[0] == dest
        assert heading_date_in_pdf_bytes(content, target=WEEK) == WEEK
        assert pdf_date_before_harvest_week(dest, date(2026, 12, 20)) == WEEK
    else:
        with pytest.raises(replay.RecipeReplayError, match="did not prove the target Sunday"):
            asyncio.run(call)
        assert not dest.exists()
    assert checked[0] == "https://greaterfinglasparish.ie/newsletters/weekly.pdf"


def test_undated_url_uses_its_verified_issue_not_a_later_event(tmp_path):
    p = tmp_path / "rivermount.pdf"
    p.write_bytes(pdf("Monday, 11 January 2027 at 7.30 pm\n" + TITLE + "\n" + VOLUME))
    result = FetchResult(key="rivermount", display_name="Rivermount", status="ok", file_path=p,
                         url="https://greaterfinglasparish.ie/newsletters/weekly.pdf", file_type="pdf")
    assert freshness_verdict_for_ok_result(result, WEEK).extracted_date == WEEK
    assert freshness_verdict_for_ok_result(result, WEEK).status == "fresh"
    assert freshness_verdict_for_ok_result(result, date(2026, 12, 20)).status == "stale"
    assert freshness_verdict_for_ok_result(result, date(2026, 12, 6)).status == "stale"
