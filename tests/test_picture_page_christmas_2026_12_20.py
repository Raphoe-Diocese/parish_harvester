"""Reviewed Christmas lines read from a picture in the parish's own 20/12/2026 PDF (20 Dec 2026).

Tullamore (Meath): the Christmas timetable is a picture on the 20/12/2026 bulletin. Two readers read it
separately and agreed on every line; it was then checked by eye on a 170 dpi render of the parish's own page.
The 24 Dec morning Masses and the 12 noon Penitential Service were added on 21 Dec, as other parishes show them.
Left out on purpose: the Monday 21 "Reconciliation Day" note (no confession time printed), St Stephen's Day and 27 Dec (not Christmas Eve or Day).
"""
from datetime import date
import html
import json
from pathlib import Path
import re
import shutil

import pytest

from scripts import christmas_publisher_schedules as cps, enrich_site as es
from tests.mass_page import seen, written

ROOT = Path(__file__).parents[1]
NOW = date(2026, 12, 20)
REGISTER = json.loads((ROOT / "parishes/parish_status.json").read_text())["parishes"]
CONFIG = ROOT / "parishes/christmas_publisher_schedules.json"
ISSUE = "2026-12-20"

KEYS = ("tullamore",)
EXPECTED = {
    "tullamore": {
        ("eve", "", "07:45"),
        ("eve", "", "10:00"),
        ("eve", "", "17:00"),
        ("eve", "", "19:00"),
        ("eve", "", "21:00"),
        ("eve", "Durrow", "00:00"),
        ("day", "", "08:30"),
        ("day", "", "10:00"),
        ("day", "", "11:30"),
        ("day", "", "13:00"),
        ("day", "Durrow", "11:30"),
        ("day", "Hospital", "09:00"),
    },
}
EXPECTED_CONFESSIONS = {
    "tullamore": {("2026-12-24", None, ("12:00",)), ("2026-12-24", None, ("14:00", "16:00"))},
}
REVIEWS = {r["key"]: r for r in json.loads(CONFIG.read_text(encoding="utf-8")) if r["key"] in KEYS}


def _site(tmp_path, keys=KEYS):
    status = {}
    for key in keys:
        review = REVIEWS[key]
        p = tmp_path / "parishes" / review["folder"]
        p.mkdir(parents=True, exist_ok=True)
        (p / f"{key}.html").write_text("<p>Fixture</p>")
        shutil.copy(ROOT / f"docs/parishes/{review['folder']}/{key}.pdf", p / f"{key}.pdf")
        archived = tmp_path / cps.archive_path(review["folder"], key, review["bulletin_date"], 2026).lstrip("/")
        archived.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / "docs" / archived.relative_to(tmp_path), archived)
        status[key] = dict(REGISTER[key])
    return status


def _line(row):
    venue = f"{row['venue']}: " if row.get("venue") else ""
    return f"{venue}{row.get('kind', 'Mass')}, {row['time']}"


def _use_config(monkeypatch, tmp_path, key, change):
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps([{**REVIEWS[key], **change}]))
    monkeypatch.setattr(es, "publisher_schedules", lambda today, year: cps.publisher_schedules(today, year, cfg))


def test_reviewed_parish_is_accepted_with_eve_and_day():
    assert set(REVIEWS) == set(KEYS)
    accepted = {r["key"]: r for r in cps.publisher_schedules(NOW, 2026)}
    for key in KEYS:
        assert {s["day"] for s in accepted[key]["services"]} == {"eve", "day"}, key


def test_added_masses_are_exactly_the_printed_ones():
    assert set(EXPECTED) == set(KEYS)
    for key, expected in EXPECTED.items():
        got = {(s["day"], s.get("venue", ""), s["clock"]) for s in REVIEWS[key]["services"]}
        assert got == expected, key
        assert len(got) == len(REVIEWS[key]["services"]), key


def test_added_confessions_are_exactly_the_printed_dated_ones():
    for key, expected in EXPECTED_CONFESSIONS.items():
        got = {(c["date"], c.get("venue"), tuple(c["clocks"])) for c in REVIEWS[key]["confessions"]}
        assert got == expected, key
        for c in REVIEWS[key]["confessions"]:
            assert date(2026, 12, 20) <= date.fromisoformat(c["date"]) <= date(2026, 12, 24), (key, c["date"])


def test_every_excerpt_contains_its_clock_and_page_is_the_printed_one():
    for key, review in REVIEWS.items():
        for row in review["services"]:
            assert row["clock"] in cps._clocks(row["excerpt"]), (key, row["excerpt"])
            assert row["url"].endswith(f"{key}-{ISSUE}.pdf#page=1"), (key, row["url"])
        for c in review.get("confessions", []):
            assert set(c["clocks"]) == cps._clocks(c["excerpt"]), (key, c["excerpt"])
            assert c["url"].endswith(f"{key}-{ISSUE}.pdf#page=1"), (key, c["url"])


# The newsletter of 20/12/2026 as the register had it that week: the review is for exactly these bytes.
PINNED = {"tullamore": "25c1dc6fb462676ceb2f20afbfa20fe63f78ffe8763eec4cd238cc34a019895d"}


def test_pinned_to_the_register_hash_and_an_archived_copy():
    assert set(REVIEWS) == set(PINNED)
    for key, review in REVIEWS.items():
        assert (review["bulletin_date"], review["register_pdf_sha256"]) == (ISSUE, PINNED[key]), key
        if REGISTER[key]["last_pdf_week"] == ISSUE:  # the register moves on with the next Sunday's newsletter
            assert review["register_pdf_sha256"] == REGISTER[key]["last_pdf_sha256"], key
        assert review["register_mirror"] is True and "bulletin_url" not in review


def test_the_archived_copy_is_the_sharp_parish_pdf():
    for key, review in REVIEWS.items():
        archived = ROOT / "docs" / cps.archive_path(review["folder"], key, review["bulletin_date"], 2026).lstrip("/")
        assert archived.is_file()
        import hashlib
        assert hashlib.sha256(archived.read_bytes()).hexdigest() == review["mirror_pdf_sha256"], key


def test_no_other_parishes_lines_are_added():
    lines = " | ".join(_line(s) for s in REVIEWS["tullamore"]["services"])
    assert "Saturday" not in lines and "Stephen" not in lines and "6.30" not in lines


def test_added_times_render_once_in_reader_draft_and_copy(tmp_path):
    status = _site(tmp_path)
    es.build_christmas(tmp_path, {"parishes": status}, NOW)
    for key, review in REVIEWS.items():
        slug = es.FOLDER_TO_DIOCESE_SLUG.get(review["folder"], review["folder"].replace("_", "-"))
        base = tmp_path / "christmas" / slug
        reader = seen((base / "index.html").read_text())
        draft = (base / "broadcast/index.html").read_text()
        shared = html.unescape(re.search(r'<textarea[^>]*id="pp-plain"[^>]*>(.*?)</textarea>', draft, re.S)[1])
        visible = html.unescape(re.sub(r"<[^>]+>", "", draft.split("<textarea", 1)[0]))
        for row in review["services"]:
            line = written(_line(row))
            assert line in reader, (key, line)
            twins = sum(written(_line(s)) == line for s in review["services"])
            # a venue-less "Mass, 11.30am" is also the tail of "Durrow: Mass, 11.30am" or "Morning Mass, 10am": do not count those
            whole = re.compile(r"(?<!Durrow: )(?<!Hospital: )(?<!Morning )" + re.escape(line)) if not row.get("venue") else re.compile(re.escape(line))
            assert len(whole.findall(visible)) == twins and len(whole.findall(shared)) == twins, (key, line)


@pytest.mark.parametrize("key", KEYS)
def test_wrong_clock_is_rejected(tmp_path, monkeypatch, key):
    review = REVIEWS[key]
    services = [dict(s) for s in review["services"]]
    services[0] = {**services[0], "clock": "03:17"}
    _use_config(monkeypatch, tmp_path, key, {"services": services})
    assert list(cps.publisher_schedules(NOW, 2026, tmp_path / "config.json")) == []
    services = [dict(s) for s in review["services"]]
    services[0] = {**services[0], "excerpt": "Mass at 3.17pm"}
    _use_config(monkeypatch, tmp_path, key, {"services": services})
    assert list(cps.publisher_schedules(NOW, 2026, tmp_path / "config.json")) == []
    _use_config(monkeypatch, tmp_path, key, {})
    assert [r["key"] for r in cps.publisher_schedules(NOW, 2026, tmp_path / "config.json")] == [key]


def test_wrong_mirror_hash_is_rejected(tmp_path, monkeypatch):
    status = _site(tmp_path)
    for key in KEYS:
        rows = {}
        _use_config(monkeypatch, tmp_path, key, {"mirror_pdf_sha256": "0" * 64})
        es._add_publisher_schedules(tmp_path, {key: status[key]}, rows, {}, {}, set(), NOW, 2026)
        assert not any(rows.values()), key
        rows = {}
        _use_config(monkeypatch, tmp_path, key, {})
        es._add_publisher_schedules(tmp_path, {key: status[key]}, rows, {}, {}, set(), NOW, 2026)
        assert [e["key"] for entries in rows.values() for e in entries] == [key]


def test_a_newer_bulletin_with_its_own_mass_lines_replaces_only_that_day(tmp_path, monkeypatch):
    status = _site(tmp_path)
    key = "tullamore"
    _use_config(monkeypatch, tmp_path, key, {})
    newer = {"key": key, "name": "Tullamore", "folder": "meath", "href": "/x", "ocr_href": "/x",
             "date_uk": "27/12/2026", "extra": [], "items": [], "item_urls": [], "time_sources": {"eve": [], "day": []},
             "time_urls": {"eve": [], "day": []}, "times": {"eve": [], "day": ["Mass, 11am"]}}
    rows = {"Meath": [newer]}
    es._add_publisher_schedules(tmp_path, {key: status[key]}, rows, {}, {}, set(), NOW, 2026)
    kept = [e for e in rows["Meath"] if e is not newer]
    assert len(kept) == 1 and kept[0]["times"]["day"] == [] and kept[0]["times"]["eve"], kept
