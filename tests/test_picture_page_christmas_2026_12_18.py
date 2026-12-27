"""Reviewed Christmas lines read from picture-only bulletin pages (18 Dec 2026)."""
from datetime import date
import html
import json
from pathlib import Path
import re
import shutil

from scripts import christmas_publisher_schedules as cps, enrich_site as es, listing_completeness as audit
from tests.mass_page import seen, written

ROOT = Path(__file__).parents[1]
NOW = date(2026, 12, 18)
KEYS = ("bree", "clonmelsspeterpaul", "holy-familyparish", "parishofmaghera", "parishofardkeen")
REGISTER = json.loads((ROOT / "parishes/parish_status.json").read_text())["parishes"]
CONFIG = ROOT / "parishes/christmas_publisher_schedules.json"
REVIEWS = {r["key"]: r for r in json.loads(CONFIG.read_text(encoding="utf-8")) if r["key"] in KEYS}
SLUG = {"ferns": "ferns", "waterford_and_lismore": "waterford-and-lismore", "down_and_connor": "down-and-connor"}


def _site(tmp_path):
    status = {}
    for key, review in REVIEWS.items():
        folder = review["folder"]
        p = tmp_path / "parishes" / folder
        p.mkdir(parents=True, exist_ok=True)
        (p / f"{key}.html").write_text("<p>Fixture</p>")
        archived = tmp_path / cps.archive_path(folder, key, review["bulletin_date"], 2026).lstrip("/")
        archived.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / "docs" / archived.relative_to(tmp_path), archived)
        # The bulletin current on the day is the archived one; a later harvest may replace or remove the live file.
        shutil.copy(archived, p / f"{key}.pdf")
        status[key] = dict(REGISTER[key])
    return status


def _line(row):
    venue = f"{row['venue']}: " if row.get("venue") else ""
    return f"{venue}{row.get('kind', 'Mass')}, {row['time']}"


def test_every_reviewed_line_is_accepted_with_eve_and_day():
    assert set(REVIEWS) == set(KEYS)
    accepted = {r["key"]: r for r in cps.publisher_schedules(NOW, 2026)}
    for key in KEYS:
        days = {s["day"] for s in accepted[key]["services"]}
        assert days == {"eve", "day"}


def test_added_times_render_once_in_reader_draft_and_copy(tmp_path):
    status = _site(tmp_path)
    es.build_christmas(tmp_path, {"parishes": status}, NOW)
    for key, review in REVIEWS.items():
        base = tmp_path / "christmas" / SLUG[review["folder"]]
        reader = seen((base / "index.html").read_text())
        draft = (base / "broadcast/index.html").read_text()
        shared = html.unescape(re.search(r'<textarea[^>]*id="pp-plain"[^>]*>(.*?)</textarea>', draft, re.S)[1])
        visible = html.unescape(re.sub(r"<[^>]+>", "", draft.split("<textarea", 1)[0]))
        for row in review["services"]:
            line = written(_line(row))
            assert line in reader
            assert visible.count(line) == 1, line
            assert shared.count(line) == 1, line
    for folder in {r["folder"] for r in REVIEWS.values()}:
        found = audit.check_diocese(tmp_path, SLUG[folder], NOW, "not-needed")["publisher_differences"]
        assert [d for d in found if d["parish"] in KEYS] == []


def _use_config(monkeypatch, tmp_path, key, change):
    review = {**REVIEWS[key], **change}
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps([review]))
    monkeypatch.setattr(es, "publisher_schedules", lambda today, year: cps.publisher_schedules(today, year, cfg))


def test_wrong_mirror_hash_is_rejected(tmp_path, monkeypatch):
    status = _site(tmp_path)
    key = "bree"
    rows = {}
    _use_config(monkeypatch, tmp_path, key, {"mirror_pdf_sha256": "0" * 64})
    es._add_publisher_schedules(tmp_path, {key: status[key]}, rows, {}, {}, set(), NOW, 2026)
    assert not rows.get("Ferns")
    rows = {}
    _use_config(monkeypatch, tmp_path, key, {})
    es._add_publisher_schedules(tmp_path, {key: status[key]}, rows, {}, {}, set(), NOW, 2026)
    assert rows["Ferns"][0]["key"] == key


def test_changed_current_pdf_keeps_entry_pinned_to_archive(tmp_path, monkeypatch):
    # Was test_stale_register_hash_drops_entry. A new harvest replaces the parish's current PDF,
    # but the reviewed lines are read from the archived copy, so they stay, labelled with their
    # issue date and linked to the archive.
    status = _site(tmp_path)
    for key in KEYS:
        rows = {}
        _use_config(monkeypatch, tmp_path, key, {})
        stale = {**status[key], "last_pdf_sha256": "1" * 64, "last_pdf_week": "2026-12-20"}
        es._add_publisher_schedules(tmp_path, {key: stale}, rows, {}, {}, set(), NOW, 2026)
        (entry,) = [e for entries in rows.values() for e in entries]
        assert entry["key"] == key and entry["date_uk"] == "13/12/2026"
        assert "/archive/christmas-2026/" in entry["publisher_schedule"]


# What the printed Christmas boxes say (read from the sharp pages and independently re-checked).
# A wrong venue, day or time, or a dropped or added Mass, fails here; the data file alone cannot vouch for itself.
EXPECTED = {
    "bree": {("eve", "Galbally", "18:00"), ("eve", "Bree", "20:00"),
             ("day", "Bellevue", "08:30"), ("day", "Bree", "10:30")},
    "clonmelsspeterpaul": {("eve", "Church of the Resurrection", "09:30"), ("eve", "Ss Peter & Paul’s Church", "13:00"),
                           ("eve", "Church of the Resurrection", "19:00"), ("eve", "Ss Peter & Paul’s Church", "21:00"),
                           ("day", "Church of the Resurrection", "10:00"), ("day", "Ss Peter & Paul’s Church", "11:00"),
                           ("day", "Ss Peter & Paul’s Church", "12:30")},
    "holy-familyparish": {("eve", "Holy Family", "18:00"), ("eve", "Holy Family", "21:00"), ("eve", "St Thérèse", "19:30"),
                          ("day", "Holy Family", "10:30"), ("day", "St Thérèse", "09:00"), ("day", "St Thérèse", "12:00")},
    # Castlewellan and Kilcoo belong to the neighbouring Kilmegan & Kilcoo parish: not listed here.
    "parishofmaghera": {("eve", "Our Lady of the Assumption, Newcastle", "17:00"),
                        ("eve", "Our Lady of the Assumption, Newcastle", "19:00"),
                        ("day", "St Patrick’s Church, Bryansford", "09:30"),
                        ("day", "Our Lady of the Assumption, Newcastle", "11:30")},
}


def test_added_masses_are_exactly_the_printed_ones():
    for key, expected in EXPECTED.items():
        assert {(s["day"], s["venue"], s["clock"]) for s in REVIEWS[key]["services"]} == expected, key
    ardkeen = {(s["day"], s["venue"], s["clock"]) for s in REVIEWS["parishofardkeen"]["services"]}
    assert ardkeen == {("eve", "St Mary Star of the Sea", "10:00"), ("eve", "St Mary Star of the Sea", "17:00"),
                       ("eve", "St Joseph's", "21:00"), ("day", "St Joseph's", "10:00")}
