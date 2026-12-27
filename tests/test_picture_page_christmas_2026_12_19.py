"""Reviewed Christmas lines read from two picture-only bulletins (19 Dec 2026), plus dotted a.m./p.m. clocks."""
from datetime import date
import html
import json
from pathlib import Path
import re
import shutil

from scripts import christmas_publisher_schedules as cps, enrich_site as es, listing_completeness as audit
from tests.mass_page import seen, written

ROOT = Path(__file__).parents[1]
NOW = date(2026, 12, 19)
KEYS = ("clogherhead", "monasterboice", "termonfechin", "haggardstownandblackrock")
REGISTER = json.loads((ROOT / "parishes/parish_status.json").read_text())["parishes"]
CONFIG = ROOT / "parishes/christmas_publisher_schedules.json"
REVIEWS = {r["key"]: r for r in json.loads(CONFIG.read_text(encoding="utf-8")) if r["key"] in KEYS}


def _site(tmp_path):
    status = {}
    for key, review in REVIEWS.items():
        p = tmp_path / "parishes" / review["folder"]
        p.mkdir(parents=True, exist_ok=True)
        (p / f"{key}.html").write_text("<p>Fixture</p>")
        archived = tmp_path / cps.archive_path(review["folder"], key, review["bulletin_date"], 2026).lstrip("/")
        archived.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / "docs" / archived.relative_to(tmp_path), archived)
        # The bulletin current on the day is the archived one; a later harvest may replace or remove the live file.
        shutil.copy(archived, p / f"{key}.pdf")
        status[key] = dict(REGISTER[key])
    return status


def _line(row):
    return f"{row['venue']}: {row.get('kind', 'Mass')}, {row['time']}"


def test_every_reviewed_line_is_accepted_with_eve_and_day():
    assert set(REVIEWS) == set(KEYS)
    accepted = {r["key"]: r for r in cps.publisher_schedules(NOW, 2026)}
    for key in KEYS:
        assert {s["day"] for s in accepted[key]["services"]} == {"eve", "day"}


def test_added_times_render_once_in_reader_draft_and_copy(tmp_path):
    status = _site(tmp_path)
    es.build_christmas(tmp_path, {"parishes": status}, NOW)
    base = tmp_path / "christmas" / "armagh"
    reader = seen((base / "index.html").read_text())
    draft = (base / "broadcast/index.html").read_text()
    shared = html.unescape(re.search(r'<textarea[^>]*id="pp-plain"[^>]*>(.*?)</textarea>', draft, re.S)[1])
    visible = html.unescape(re.sub(r"<[^>]+>", "", draft.split("<textarea", 1)[0]))
    for review in REVIEWS.values():
        for row in review["services"]:
            line = written(_line(row))
            assert line in reader, line
            assert visible.count(line) == 1, line
            assert shared.count(line) == 1, line
    found = audit.check_diocese(tmp_path, "armagh", NOW, "not-needed")["publisher_differences"]
    assert [d for d in found if d["parish"] in KEYS] == []


def _use_config(monkeypatch, tmp_path, key, change):
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps([{**REVIEWS[key], **change}]))
    monkeypatch.setattr(es, "publisher_schedules", lambda today, year: cps.publisher_schedules(today, year, cfg))


def test_wrong_mirror_hash_is_rejected(tmp_path, monkeypatch):
    status = _site(tmp_path)
    for key in KEYS:
        rows = {}
        _use_config(monkeypatch, tmp_path, key, {"mirror_pdf_sha256": "0" * 64})
        es._add_publisher_schedules(tmp_path, {key: status[key]}, rows, {}, {}, set(), NOW, 2026)
        assert not any(rows.values())
        rows = {}
        _use_config(monkeypatch, tmp_path, key, {})
        es._add_publisher_schedules(tmp_path, {key: status[key]}, rows, {}, {}, set(), NOW, 2026)
        assert rows["Armagh"][0]["key"] == key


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


# What the printed pages say (sharp pages re-read).
# St Colmcille's Pastoral Area bulletin (13 Dec 2026) is one shared file under three parish keys. The page does not
# state parish membership in words; attribution follows each parish's own "Masses Times" table headings
# (Clogherhead: Walshestown + Clogherhead; Monasterboice: Fieldstown + Tenure; Termonfechin: Termonfechin + Sandpit).
# Togher parish (Dysart, Togher, Dillonstown) is not added: its register key 'togher' is a Cork & Ross parish with a different file.
# Termonfechin is printed "Termonfeckin" in the eve line. No St Stephen's Day Masses or carols are added.
EXPECTED = {
    "clogherhead": {("eve", "Clogherhead", "17:30"), ("day", "Walshestown", "09:30"), ("day", "Clogherhead", "11:00")},
    "monasterboice": {("eve", "Tenure", "16:00"), ("eve", "Fieldstown", "20:30"),
                      ("day", "Fieldstown", "09:45"), ("day", "Tenure", "11:30")},
    "termonfechin": {("eve", "Sandpit", "18:00"), ("eve", "Termonfechin", "20:00"),
                     ("day", "Sandpit", "09:15"), ("day", "Termonfechin", "11:00")},
    # Haggardstown & Blackrock bulletin, page 2: Thurs 24 Dec and Fri 25 Dec boxes (dotted times like 3.00p.m.).
    "haggardstownandblackrock": {("eve", "St. Oliver Plunkett Church, Blackrock", "15:00"),
                                 ("eve", "St. Oliver Plunkett Church, Blackrock", "17:30"),
                                 ("eve", "St. Fursey's Church, Haggardstown", "19:00"),
                                 ("day", "St. Fursey's Church", "09:00"), ("day", "St. Fursey's Church", "10:30"),
                                 ("day", "St. Oliver Plunkett Church", "12:00")},
}


def test_added_masses_are_exactly_the_printed_ones():
    assert set(EXPECTED) == set(KEYS)
    for key, expected in EXPECTED.items():
        assert {(s["day"], s["venue"], s["clock"]) for s in REVIEWS[key]["services"]} == expected, key


def test_dotted_am_pm_clocks_parse():
    c = cps._clocks
    assert c("3.00p.m.") == {"15:00"}
    assert c("9.00a.m.") == {"09:00"}
    assert c("10.30 a.m.") == {"10:30"}
    assert c("5.30 P.M.") == {"17:30"}
    assert c("9.00a.m. & 10.30a.m.") == {"09:00", "10:30"}
    assert c("12 noon.") == {"12:00"}


def test_existing_spellings_and_non_times_unchanged():
    c = cps._clocks
    assert c("3pm") == {"15:00"} and c("11:30 am") == {"11:30"} and c("8.30PM") == {"20:30"}
    assert c("noon") == {"12:00"} and c("midnight") == {"00:00"}
    assert c("3.00 pmx") == set() and c("12.30") == set() and c("3.00p.mx") == set()
    assert c("13pm") == set() and c("1.75pm") == set()


def test_rows_are_masses_and_point_at_the_right_pdf_page():
    for key, review in REVIEWS.items():
        for row in review["services"]:
            assert row.get("kind", "Mass") == "Mass", (key, row["excerpt"])
            page = "#page=2" if key == "haggardstownandblackrock" else "#page=1"
            assert row["url"].endswith(f"{key}-{review['bulletin_date']}.pdf{page}"), (key, row["url"])
