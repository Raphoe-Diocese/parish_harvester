"""Checked Christmas times stay for EVERY parish until a newer newsletter has its own (Frank 14/12/2026).

On 20/12/2026 late, replaced or wrong files made checked times of 29 parishes vanish, because the keep rule
only covered parishes somebody had flagged by hand.
"""
from datetime import date
import hashlib
import json
from pathlib import Path

import pytest

from scripts import christmas_publisher_schedules as cps, enrich_site as es

ROOT = Path(__file__).parents[1]
TODAY = date(2026, 12, 21)
KEY = "ballyroan"


def _service(day, time, clock, **kw):
    return {"day": day, "date": "2026-12-24" if day == "Christmas Eve" else "2026-12-25", "time": time, "time_24": clock,
            "church": "St Mary's", "kind": "Mass", "note": "", "source": f"{day} {time}", **kw}


def _entry(**kw):
    return {"newsletter_date": "2026-12-06", "status": "complete", "confessions": [], "held": [],
            "services": [_service("Christmas Eve", "6pm", "18:00"), _service("Christmas Day", "10am", "10:00")], **kw}


def _run(tmp_path, cur, existing=(), row=None, today=TODAY):
    page = tmp_path / f"parishes/achonry/{KEY}.html"
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text("<p>Fixture</p>")
    row = {"diocese": "Achonry Diocese", "display_name": "Ballyroan", "outcome": "stale", **(row or {})}
    found = {"Achonry": list(existing)} if existing else {}
    es._add_kept_times(tmp_path, {KEY: row}, {"achonry": {KEY: cur}}, found, {}, {}, set(), today, 2026)
    return [e for e in found.get("Achonry", []) if e.get("kept")]


@pytest.mark.parametrize("outcome", ["stale", "failed", "skipped", "ok"])
def test_unflagged_checked_times_stay_whatever_happened_to_the_file(tmp_path, outcome):
    kept = _run(tmp_path, _entry(source_pdf_sha256="0" * 64), row={"outcome": outcome, "last_pdf_sha256": "f" * 64})
    assert len(kept) == 1 and kept[0]["times"]["eve"] and kept[0]["times"]["day"]
    assert kept[0]["date_uk"] == "06/12/2026" and kept[0]["newer_note"] is True
    assert kept[0]["newer_here"] is (outcome == "ok")  # only then is there a newer newsletter to look at
    assert all("from the 06/12/2026 newsletter" in line for day in ("eve", "day") for line in kept[0]["times"][day])


def test_it_only_fills_a_gap(tmp_path):
    shown = {"key": KEY, "date_uk": "20/12/2026", "times": {"eve": ["8pm"], "day": []}, "items": []}
    assert _run(tmp_path, _entry(), existing=[shown]) == []
    notice_only = {**shown, "times": {"eve": [], "day": []}, "items": [("cservice", "Carols 7pm")]}
    assert len(_run(tmp_path, _entry(), existing=[notice_only])) == 1


@pytest.mark.parametrize("change", [
    {"keep_until_newer": False}, {"status": "none-printed"}, {"newsletter_date": "2025-12-07"},
    {"newsletter_date": "2026-11-15"}, {"newsletter_date": "2026-12-27"}, {"newsletter_date": None},
    {"native_source_url": "https://example.org/"}, {"services": []},
    {"services": [{**_service("Christmas Eve", "6pm", "18:00"), "day": "other"}]},
])
def test_what_is_never_kept(tmp_path, change):
    assert _run(tmp_path, _entry(**change)) == []


def test_a_reviewed_publisher_schedule_wins(tmp_path, monkeypatch):
    monkeypatch.setattr(es, "publisher_schedules", lambda today, year: [{"folder": "achonry", "key": KEY}])
    assert _run(tmp_path, _entry()) == []


def test_a_withheld_bulletin_stays_withheld(tmp_path):
    page = tmp_path / f"parishes/achonry/{KEY}-ocr.html"
    page.parent.mkdir(parents=True)
    page.write_text('<header data-no-bulletin="1">No bulletin</header>')
    assert _run(tmp_path, _entry()) == []


def test_past_confessions_are_left_out(tmp_path):
    conf = [{"day": "other", "date": d, "time": "7pm", "time_24": "19:00", "church": "St Mary's", "kind": "Confession",
             "note": "", "source": "x"} for d in ("2026-12-19", "2026-12-22")]
    kept = _run(tmp_path, _entry(confessions=conf))
    text = json.dumps(kept[0]["items"])
    assert "22 Dec" in text and "19 Dec" not in text


NINE = {"killeeshil": 4, "donaghmoyne": 6, "kilnadeema": 2, "carrigtwohill": 4, "brayholyredeemer": 7,
        "mourneroad": 4, "kilmoremoy": 11, "dunboyne": 7, "inverparish": 6}


def test_the_nine_archived_bulletins_are_accepted_and_pinned():
    reviews = {r["key"]: r for r in cps.publisher_schedules(TODAY, 2026) if r["key"] in NINE}
    assert {k: len(r["services"]) for k, r in reviews.items()} == NINE
    for key, r in reviews.items():
        path = ROOT / "docs" / cps.archive_path(r["folder"], key, r["bulletin_date"], 2026).lstrip("/")
        assert hashlib.sha256(path.read_bytes()).hexdigest() == r["mirror_pdf_sha256"], key


@pytest.mark.parametrize("folder,key,when", [
    ("dublin", "baldoyle", "2026-12-22"), ("dublin", "bohernabreena", "2026-12-24"),
    ("cork_and_ross", "crosshaven", "2026-12-22")])
def test_the_confessions_found_missing_on_21_december_are_kept(folder, key, when):
    kept = es.kept_times_entry(es.load_curated()[folder][key], TODAY, 2026, automatic=True)
    assert when in {c["date"] for c in kept["confessions"]}
