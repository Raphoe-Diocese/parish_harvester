"""New Year lines from a newer newsletter are added without taking any saved time off the site (Frank 27/12/2026)."""
import json
from pathlib import Path

from scripts import enrich_site as es

ROOT = Path(__file__).resolve().parent.parent


def _svc(day, time, church=""):
    return {"date": day, "time_24": time, "church": church}


def test_only_a_service_printed_again_is_left_out_of_the_older_entry():
    old = {"services": [_svc("2027-01-01", "10:00", "St Peter's"), _svc("2027-01-01", "10:00", "St Paul's Church"),
                        _svc("2027-01-01", "19:00"), _svc("2027-01-06", "09:00")], "confessions": [{"date": "2026-12-23"}]}
    new = {"services": [_svc("2027-01-01", "10:00", "St. Paul's")]}
    out = es.without_repeats(old, new)
    assert out["services"] == [old["services"][0], old["services"][2], old["services"][3]]
    assert out["confessions"] == old["confessions"]


def test_a_line_naming_no_church_never_replaces_a_named_one():
    old = {"services": [_svc("2027-01-01", "09:30", "Cathedral")]}
    new = {"services": [_svc("2027-01-01", "09:30"), _svc("2027-01-01", "11:00")]}
    assert es.without_repeats(old, new)["services"] == old["services"]
    assert es.only_new(new, old)["services"] == [new["services"][1]]


def test_lines_are_listed_in_calendar_order():
    parts = {"items": ["b", "a"], "item_urls": ["2", "1"], "extra": [("Fri 1 Jan", "b", "2"), ("Thu 31 Dec", "a", "1")]}
    assert es._by_day(parts)["items"] == ["a", "b"]


def test_the_new_year_files_hold_only_new_year_and_epiphany():
    days = {"2026-12-31", "2027-01-01", "2027-01-05", "2027-01-06"}
    files = sorted((ROOT / "parishes" / "new_year_2027").glob("*.json"))
    assert files
    for f in files:
        for key, entry in json.loads(f.read_text(encoding="utf-8"))["parishes"].items():
            assert {s["date"] for s in entry["services"]} <= days, key
            assert not entry["confessions"], key
