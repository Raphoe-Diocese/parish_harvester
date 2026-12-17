from datetime import date
import json

from scripts import enrich_site as es, listing_completeness as coverage

NOW = date(2026, 12, 17)
PARISH = {"parishes": {"palmerstown": {
    "diocese": "Dublin Archdiocese", "display_name": "Palmerstown",
    "url": "https://palmerstownparish.com/powerpoints-for-sunday-gospel/",
    "outcome": "error",
}}}


def test_publisher_schedule_without_mega_map_reaches_all_three_views(tmp_path):
    p = tmp_path / "parishes/dublin/palmerstown.html"
    p.parent.mkdir(parents=True)
    p.write_text("Registered parish page\n")
    missing = coverage.check_diocese(tmp_path, "dublin", NOW, "not-needed")
    assert len(missing["publisher_differences"]) == 4
    assert {v for r in missing["publisher_differences"] for v in r["checks"].values()} == {"missing_or_wrong_time"}
    assert es.build_christmas(tmp_path, PARISH, NOW) == 1
    got = coverage.check_diocese(tmp_path, "dublin", NOW, "not-needed")
    assert got["source_state"] == "input_missing"
    assert got["publisher_differences"] == []
    reader = tmp_path / "christmas/dublin/index.html"
    draft = tmp_path / "christmas/dublin/broadcast/index.html"
    assert "Official parish timetable" in reader.read_text()
    assert "Official parish timetable" in draft.read_text()
    assert "Draft for checking, not for broadcast or print." in draft.read_text()
    assert "From the Palmerstown newsletter dated" not in draft.read_text()

    first = next(es.publisher_schedules(NOW, 2026))["services"][0]["url"]
    raw = reader.read_text()
    reader.write_text(raw.replace(first, "https://palmerstownparish.com/"))
    damaged = coverage.check_diocese(tmp_path, "dublin", NOW, "not-needed")["publisher_differences"]
    assert [(x["clock"], x["checks"]["reader"]) for x in damaged] == [("18:00", "wrong_or_missing_source")]
    assert damaged[0]["checks"]["copy"] == "matched_reviewed_source"


def test_publisher_schedule_does_not_override_or_duplicate_existing_mass_data(tmp_path):
    p = tmp_path / "parishes/dublin/palmerstown.html"
    p.parent.mkdir(parents=True)
    p.touch()
    entries = {"Dublin": [{"key": "palmerstown", "times": {"eve": ["Mass 7pm"], "day": []}}]}
    es._add_publisher_schedules(tmp_path, PARISH["parishes"], entries, {}, {}, set(), NOW, 2026)
    assert len(entries["Dublin"]) == 1
    assert entries["Dublin"][0]["times"]["eve"] == ["Mass 7pm"]


def test_publisher_schedule_is_not_used_next_year_or_under_wrong_parish_host(tmp_path):
    assert list(es.publisher_schedules(date(2027, 12, 17), 2027)) == []
    assert list(es.publisher_schedules(date(2026, 12, 16), 2026)) == []
    p = tmp_path / "parishes/dublin/palmerstown.html"
    p.parent.mkdir(parents=True)
    p.touch()
    entries = {}
    wrong = {"palmerstown": {**PARISH["parishes"]["palmerstown"], "url": "https://unrelated.example/"}}
    es._add_publisher_schedules(tmp_path, wrong, entries, {}, {}, set(), NOW, 2026)
    assert entries == {}

def test_mismatched_reviewed_display_clock_rejects_the_schedule_before_publication(tmp_path):
    payload = next(es.publisher_schedules(NOW, 2026))
    payload["services"][0]["time"] = "7pm"
    path = tmp_path / "source.json"
    path.write_text(json.dumps([payload]))
    assert list(es.publisher_schedules(NOW, 2026, config=path)) == []
