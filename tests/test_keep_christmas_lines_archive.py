"""Reviewed Christmas lines survive the next harvest: they are read from, and linked to, an archived bulletin."""
from datetime import date
import hashlib
import json
from pathlib import Path
import shutil

import pytest

from scripts import christmas_publisher_schedules as cps, enrich_site as es

ROOT = Path(__file__).parents[1]
NOW = date(2026, 12, 19)
CONFIG = ROOT / "parishes/christmas_publisher_schedules.json"
ALL = [r for r in json.loads(CONFIG.read_text(encoding="utf-8")) if r.get("register_mirror") is True]
REVIEW = {r["key"]: r for r in ALL}["dundrum"]  # has Masses and confessions
KEY = "dundrum"
ISSUE = "13/12/2026"


def _config(tmp_path, monkeypatch, **change):
    path = tmp_path / "config.json"
    path.write_text(json.dumps([{**REVIEW, **change}]))
    monkeypatch.setattr(es, "publisher_schedules", lambda today, year: cps.publisher_schedules(today, year, path))
    return path


def _site(tmp_path, body=None):
    page = tmp_path / "parishes/dublin" / f"{KEY}.html"
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text("<p>Fixture</p>")
    archived = tmp_path / cps.archive_path("dublin", KEY, REVIEW["bulletin_date"], 2026).lstrip("/")
    archived.parent.mkdir(parents=True, exist_ok=True)
    if body is None:
        shutil.copy(ROOT / "docs" / archived.relative_to(tmp_path), archived)
    else:
        archived.write_bytes(body)
    return archived


def _row(**change):
    return {"diocese": "Dublin Diocese", "display_name": "Dundrum", "outcome": "ok",
            "last_pdf_week": REVIEW["bulletin_date"], "last_pdf_sha256": REVIEW["register_pdf_sha256"], **change}


def _run(tmp_path, row, existing=(), today=NOW):
    entries = {"Dublin": list(existing)}
    es._add_publisher_schedules(tmp_path, {KEY: row}, entries, {}, {}, set(), today, 2026)
    return entries["Dublin"]


def test_every_archived_file_exists_and_matches_its_pinned_hash():
    assert len(ALL) >= 19
    for r in ALL:
        path = ROOT / "docs" / cps.archive_path(r["folder"], r["key"], r["bulletin_date"], 2026).lstrip("/")
        assert hashlib.sha256(path.read_bytes()).hexdigest() == r["mirror_pdf_sha256"], r["key"]


def test_archive_url_is_pinned_for_schedule_services_and_confessions():
    latest = max(date.fromisoformat(r["checked_on"]) for r in ALL)  # an entry only counts from the day it was checked
    assert len({r["key"] for r in cps.publisher_schedules(latest, 2026)} & {r["key"] for r in ALL}) == len(ALL)
    for r in ALL:
        base = "https://www.parishpress.ie" + cps.archive_path(r["folder"], r["key"], r["bulletin_date"], 2026)
        assert r["schedule_url"] == base
        for row in [*r["services"], *r.get("confessions", [])]:
            assert row["url"].split("#")[0] == base and row["url"].split("#")[1].startswith("page=")


@pytest.mark.parametrize("url", [
    "https://www.parishpress.ie/parishes/dublin/dundrum.pdf",  # the live copy, replaced every harvest
    "https://www.parishpress.ie/archive/christmas-2026/dublin/donoreavenue-2026-12-13.pdf",  # another parish
    "https://www.parishpress.ie/archive/christmas-2026/dublin/dundrum-2026-12-06.pdf",  # another issue
])
def test_a_mirrored_entry_must_name_its_own_archived_issue(tmp_path, url):
    cfg = tmp_path / "c.json"
    cfg.write_text(json.dumps([{**REVIEW, "schedule_url": url}]))
    assert list(cps.publisher_schedules(NOW, 2026, cfg)) == []
    cfg.write_text(json.dumps([{k: v for k, v in REVIEW.items() if k != "mirror_pdf_sha256"}]))
    assert list(cps.publisher_schedules(NOW, 2026, cfg)) == []


def test_same_issue_case_is_unchanged(tmp_path, monkeypatch):
    _config(tmp_path, monkeypatch)
    _site(tmp_path)
    old_ocr = {"key": KEY, "date_uk": ISSUE, "times": {"eve": ["partial"], "day": []}, "items": [], "item_urls": []}
    (entry,) = _run(tmp_path, _row(), [old_ocr])
    assert entry["date_uk"] == ISSUE and entry["publisher_schedule"] == REVIEW["schedule_url"]
    assert len(entry["times"]["eve"]) == 4 and len(entry["times"]["day"]) == 3


def test_new_pdf_without_christmas_times_keeps_entry_with_issue_label(tmp_path, monkeypatch):
    _config(tmp_path, monkeypatch)
    _site(tmp_path)
    new_row = _row(last_pdf_sha256="1" * 64, last_pdf_week="2026-12-20")
    for existing in ([], [{"key": KEY, "date_uk": "20/12/2026", "times": {"eve": [], "day": []},
                           "items": [("event", "Parish quiz")], "item_urls": ["/q"]}]):
        entries = _run(tmp_path, new_row, existing, date(2026, 12, 21))
        kept = [e for e in entries if e.get("publisher_schedule")]
        assert len(kept) == 1 and kept[0]["date_uk"] == ISSUE
        assert len(kept[0]["times"]["eve"]) == 4
        assert len(entries) == len(existing) + 1  # the new bulletin's notices-only entry stays beside it
    html = es._from_line(kept[0])
    assert "newsletter dated 13/12/2026" in html and REVIEW["schedule_url"] in html


def test_failed_harvest_with_no_new_pdf_keeps_entry(tmp_path, monkeypatch):
    _config(tmp_path, monkeypatch)
    _site(tmp_path)
    (entry,) = _run(tmp_path, _row(outcome="failed", last_pdf_sha256="", last_pdf_week=""), [], date(2026, 12, 22))
    assert entry["date_uk"] == ISSUE


def _newer(eve=False, day=False, date_uk="20/12/2026"):
    return {"key": KEY, "date_uk": date_uk, "items": [], "item_urls": [],
            "times": {"eve": ["Holy Cross: Mass, 7pm"] if eve else [], "day": ["Holy Cross: Mass, 10am"] if day else []}}


def test_new_bulletin_with_times_for_both_days_wins(tmp_path, monkeypatch):
    _config(tmp_path, monkeypatch)
    _site(tmp_path)
    newer = _newer(eve=True, day=True)
    new_row = _row(last_pdf_sha256="1" * 64, last_pdf_week="2026-12-20")
    assert _run(tmp_path, new_row, [newer], date(2026, 12, 21)) == [newer]


def test_new_bulletin_with_only_eve_times_keeps_the_reviewed_day_lines(tmp_path, monkeypatch):
    _config(tmp_path, monkeypatch)
    _site(tmp_path)
    newer = _newer(eve=True)
    new_row = _row(last_pdf_sha256="1" * 64, last_pdf_week="2026-12-20", newsletter_date="2026-12-20")
    got, kept = _run(tmp_path, new_row, [newer], date(2026, 12, 21))
    assert got == newer
    assert kept["times"]["eve"] == [] and len(kept["times"]["day"]) == 3
    assert kept["date_uk"] == ISSUE and kept["newer_note"] is True
    assert "newsletter dated 13/12/2026" in es._from_line(kept)


def test_new_bulletin_with_only_day_times_keeps_the_reviewed_eve_lines(tmp_path, monkeypatch):
    _config(tmp_path, monkeypatch)
    _site(tmp_path)
    newer = _newer(day=True)
    new_row = _row(last_pdf_sha256="1" * 64, last_pdf_week="2026-12-20")
    got, kept = _run(tmp_path, new_row, [newer], date(2026, 12, 21))
    assert got == newer and kept["times"]["day"] == [] and len(kept["times"]["eve"]) == 4
    assert kept["date_uk"] == ISSUE


def test_an_undated_entry_with_times_blocks_both_days(tmp_path, monkeypatch):
    _config(tmp_path, monkeypatch)
    _site(tmp_path)
    undated = _newer(eve=True, date_uk="")
    assert _run(tmp_path, _row(last_pdf_sha256="1" * 64), [undated]) == [undated]


def test_a_different_file_for_the_same_issue_with_own_times_wins_but_without_them_does_not(tmp_path, monkeypatch):
    _config(tmp_path, monkeypatch)
    _site(tmp_path)
    row = _row(last_pdf_sha256="1" * 64)
    own = _newer(eve=True, day=True, date_uk=ISSUE)
    assert _run(tmp_path, row, [own]) == [own]
    bare = {**own, "times": {"eve": [], "day": []}}
    (entry,) = _run(tmp_path, row, [bare])
    assert entry["publisher_schedule"] == REVIEW["schedule_url"]


def test_a_later_week_file_still_printed_with_the_reviewed_date_is_the_same_issue(tmp_path, monkeypatch):
    _config(tmp_path, monkeypatch)
    _site(tmp_path)
    row = _row(last_pdf_sha256="1" * 64, last_pdf_week="2026-12-20")  # harvested 20/12, printed 13/12
    own = _newer(eve=True, day=True, date_uk=ISSUE)
    assert _run(tmp_path, row, [own], date(2026, 12, 21)) == [own]  # its own times win; no stale second entry


def test_newer_published_issue_gets_the_newer_note(tmp_path, monkeypatch):
    _config(tmp_path, monkeypatch)
    _site(tmp_path)
    row = _row(last_pdf_sha256="1" * 64, last_pdf_week="2026-12-20", bulletin_date="2026-12-20",
               newsletter_date="2026-12-20")
    (entry,) = _run(tmp_path, row, [], date(2026, 12, 21))
    assert entry["date_uk"] == ISSUE and entry.get("newer_note") is True


@pytest.mark.parametrize("body", [b"%PDF-other bulletin", None])
def test_archived_file_hash_mismatch_rejects_the_entry(tmp_path, monkeypatch, body):
    _config(tmp_path, monkeypatch)
    archived = _site(tmp_path)
    assert _run(tmp_path, _row())  # right file: accepted
    if body is None:
        archived.unlink()  # missing archive also rejects
    else:
        archived.write_bytes(body)
    assert _run(tmp_path, _row()) == []
    assert _run(tmp_path, _row(last_pdf_sha256="1" * 64, last_pdf_week="2026-12-20"), [], date(2026, 12, 21)) == []


def test_live_mirror_change_does_not_matter(tmp_path, monkeypatch):
    _config(tmp_path, monkeypatch)
    _site(tmp_path)
    live = tmp_path / "parishes/dublin/dundrum.pdf"
    live.write_bytes(b"%PDF-next week's bulletin")
    assert len(_run(tmp_path, _row(last_pdf_sha256="1" * 64, last_pdf_week="2026-12-20"), [], date(2026, 12, 21))) == 1


def test_nothing_is_kept_after_25_december(tmp_path, monkeypatch):
    _config(tmp_path, monkeypatch)
    _site(tmp_path)
    new_row = _row(last_pdf_sha256="1" * 64, last_pdf_week="2026-12-20")
    assert len(_run(tmp_path, new_row, [], date(2026, 12, 25))) == 1
    assert _run(tmp_path, new_row, [], date(2026, 12, 26)) == []
    assert list(cps.publisher_schedules(date(2026, 12, 25), 2026, tmp_path / "config.json"))
    assert list(cps.publisher_schedules(date(2026, 12, 26), 2026, tmp_path / "config.json")) == []
    assert list(cps.publisher_schedules(date(2027, 1, 3), 2026, tmp_path / "config.json")) == []


def test_confessions_stay_until_their_date_then_expire(tmp_path, monkeypatch):
    _config(tmp_path, monkeypatch)
    _site(tmp_path)
    new_row = _row(last_pdf_sha256="1" * 64, last_pdf_week="2026-12-20")
    assert REVIEW["confessions"][0]["date"] == "2026-12-19"
    (entry,) = _run(tmp_path, new_row, [], date(2026, 12, 19))
    assert any("Sat 19 Dec" in text for _, text in entry["items"])
    assert all(url.startswith("https://www.parishpress.ie/archive/christmas-2026/") for url in entry["item_urls"])
    (entry,) = _run(tmp_path, new_row, [], date(2026, 12, 21))
    assert not any("Sat 19 Dec" in text for _, text in entry["items"])  # past date: dropped, Masses stay
    assert len(entry["times"]["eve"]) == 4


def test_entries_of_parishes_with_live_publisher_urls_also_survive_a_new_harvest(tmp_path, monkeypatch):
    # Not mirrored: the reviewed lines cite the parish's own PDF, so the live register hash is not a gate.
    review = next(r for r in json.loads(CONFIG.read_text(encoding="utf-8")) if r["key"] == "stranorlarparish")
    path = tmp_path / "c.json"
    path.write_text(json.dumps([review]))
    monkeypatch.setattr(es, "publisher_schedules", lambda today, year: cps.publisher_schedules(today, year, path))
    page = tmp_path / "parishes/raphoe/stranorlarparish.html"
    page.parent.mkdir(parents=True)
    page.touch()
    host = review["schedule_url"].split("/")[2]
    row = {"diocese": "Raphoe Diocese", "url": f"https://{host}/", "last_pdf_sha256": "1" * 64, "last_pdf_week": "2026-12-20"}
    entries = {}
    es._add_publisher_schedules(tmp_path, {"stranorlarparish": row}, entries, {}, {}, set(), date(2026, 12, 21), 2026)
    assert entries["Raphoe"][0]["date_uk"] == ISSUE


JUNK = ["Carol Service Christmas Eve 7pm", "Carol Service - Christmas Eve - 7pm", "Children's Liturgy Christmas Eve 6pm",
        "Children's Carol Service Christmas Eve 6pm", "Christmas Eve 7pm", "St Mary's Church: 7pm",
        "Mass of Penitential Service Christmas Eve 7pm", "Nativity play Mass 6pm"]
REAL = ["Christmas Eve Vigil Mass: 7pm", "Christmas Eve: St Mary's Church, 7pm Mass", "Holy Cross: Mass, 7pm",
        "Midnight Mass, 11pm"]


@pytest.mark.parametrize("line", JUNK)
def test_junk_line_never_replaces_reviewed_eve_lines(tmp_path, monkeypatch, line):
    _config(tmp_path, monkeypatch)
    _site(tmp_path)
    newer = {"key": KEY, "date_uk": "20/12/2026", "items": [], "item_urls": [], "times": {"eve": [line], "day": []}}
    row = _row(last_pdf_sha256="1" * 64, last_pdf_week="2026-12-20")
    # Only Mass-free junk may be tested for "not replaced"; the last two junk lines say Mass but are not Masses.
    got, kept = _run(tmp_path, row, [newer], date(2026, 12, 21))
    assert got == newer and len(kept["times"]["eve"]) == 4 and len(kept["times"]["day"]) == 3


@pytest.mark.parametrize("line", REAL)
def test_real_mass_line_replaces_reviewed_eve_lines_only(tmp_path, monkeypatch, line):
    _config(tmp_path, monkeypatch)
    _site(tmp_path)
    newer = {"key": KEY, "date_uk": "20/12/2026", "items": [], "item_urls": [], "times": {"eve": [line], "day": []}}
    row = _row(last_pdf_sha256="1" * 64, last_pdf_week="2026-12-20")
    got, kept = _run(tmp_path, row, [newer], date(2026, 12, 21))
    assert got == newer and kept["times"]["eve"] == [] and len(kept["times"]["day"]) == 3


NEGATED = ["No Mass on Christmas Eve", "There will be no Vigil Mass on Christmas Eve at 6pm",
           "Christmas Eve Mass cancelled 7pm", "No vigil Mass 7pm"]
ADD_ON = ["Christmas Eve Mass 4pm - carol singing from 3.30", "Christmas Eve Vigil Mass 6pm (carols at 5.30)"]


@pytest.mark.parametrize("line", NEGATED)
def test_negated_line_never_replaces_reviewed_lines(tmp_path, monkeypatch, line):
    _config(tmp_path, monkeypatch)
    _site(tmp_path)
    newer = {"key": KEY, "date_uk": "20/12/2026", "items": [], "item_urls": [], "times": {"eve": [line], "day": []}}
    got, kept = _run(tmp_path, _row(last_pdf_sha256="1" * 64, last_pdf_week="2026-12-20"), [newer], date(2026, 12, 21))
    assert len(kept["times"]["eve"]) == 4


@pytest.mark.parametrize("line", ADD_ON)
def test_mass_with_a_carol_add_on_counts_as_a_mass_line(tmp_path, monkeypatch, line):
    assert es._is_own_mass_line(line)
    _config(tmp_path, monkeypatch)
    _site(tmp_path)
    newer = {"key": KEY, "date_uk": "20/12/2026", "items": [], "item_urls": [], "times": {"eve": [line], "day": []}}
    got, kept = _run(tmp_path, _row(last_pdf_sha256="1" * 64, last_pdf_week="2026-12-20"), [newer], date(2026, 12, 21))
    assert kept["times"]["eve"] == []


def test_one_classifier_for_every_path():
    for line in NEGATED + JUNK:
        assert not es._is_own_mass_line(line) or "Mass" in line and "Nativity" not in line and "Penitential" not in line, line
    assert not es._is_own_mass_line("Carol Service Christmas Eve 7pm")
