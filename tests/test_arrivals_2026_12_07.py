"""Usual arrival day for parishes that post after the weekend (Frank 07/12/2026)."""
import json
from datetime import datetime, timezone

from harvester import arrivals
from ocr.parish_pages import stale_parish_caption


def test_record_and_usual_day(tmp_path):
    log = tmp_path / "arrival_log.json"
    status = {"target_date": "2026-11-29", "parishes": {
        "late": {"category": "ok", "bulletin_date": "2026-11-29"},
        "old": {"category": "ok", "bulletin_date": "2026-11-15"},
        "missing": {"category": "stale"}}}
    arrivals.record_arrivals(status, log, now=datetime(2026, 12, 1, 9, 30, tzinfo=timezone.utc))
    status["target_date"] = "2026-12-06"
    status["parishes"]["late"]["bulletin_date"] = "2026-12-06"
    arrivals.record_arrivals(status, log, now=datetime(2026, 12, 8, 15, 0, tzinfo=timezone.utc))
    data = json.loads(log.read_text())
    assert set(data) == {"late"}, "only this week's newsletters count"
    assert arrivals.usual_day("late", data) == "Tuesday"
    # first sighting is kept
    arrivals.record_arrivals(status, log, now=datetime(2026, 12, 10, 9, 0, tzinfo=timezone.utc))
    assert json.loads(log.read_text())["late"]["2026-12-06"].startswith("2026-12-08")


def test_on_time_parish_gets_no_notice():
    log = {"p": {"2026-11-22": "2026-11-22T14:20:00+00:00", "2026-11-29": "2026-11-30T09:40:00+00:00",
                 "2026-12-06": "2026-12-06T14:10:00+00:00"}}
    assert arrivals.usual_day("p", log) == ""


def test_caption_mentions_usual_day():
    meta, note = stale_parish_caption("2026-11-29", "Wednesday")
    assert "usually posts its newsletter by Wednesday" in meta
    assert stale_parish_caption("2026-11-29")[0] == "This is the newsletter from 29/11/2026 \u2014 this week's isn't online yet."


def test_concurrent_runs_merge_arrival_logs_earliest_wins():
    from harvester.mega_pdf_git import merge_arrival_logs, is_generated_harvest_output
    a = {"x": {"2026-12-06": "2026-12-07T09:30:00+00:00"}, "y": {"2026-12-06": "2026-12-06T14:00:00+00:00"}}
    b = {"x": {"2026-12-06": "2026-12-06T21:40:00+00:00"}, "z": {"2026-12-06": "2026-12-08T09:30:00+00:00"}}
    m = merge_arrival_logs(a, b)
    assert m["x"]["2026-12-06"].startswith("2026-12-06T21") and set(m) == {"x", "y", "z"}
    assert is_generated_harvest_output("parishes/arrival_log.json")
