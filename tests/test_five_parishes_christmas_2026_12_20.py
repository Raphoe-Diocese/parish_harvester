"""Christmas lines re-read from the 20/12/2026 bulletins (21 Dec 2026).

These five parishes' earlier reviewed lines were pinned to an older PDF, so the 20/12 harvest hid or cut them.
Each line below is printed in the parish's own 20/12/2026 bulletin. Left out on purpose: services already past
and Killimer's list of Kilrush Masses (Kilrush has its own entry).
"""
from datetime import date
import hashlib
import json
from pathlib import Path
import shutil

from scripts import christmas_publisher_schedules as cps, enrich_site as es
from tests.mass_page import on_other_day, seen, written

ROOT = Path(__file__).parents[1]
NOW = date(2026, 12, 21)
ISSUE = "2026-12-20"
HEART, KILTEEVAN = "Sacred Heart Church, Roscommon", "St. Joseph's Church, Kilteevan"
SAINTFIELD, CARRICKMANNON = "Mary, Mother of the Church, Saintfield", "St Joseph's Church, Carrickmannon"
MASSES = {
    "roscommon": {("eve", HEART, "19:00"), ("eve", KILTEEVAN, "20:00"), ("day", HEART, "08:30"),
                  ("day", HEART, "10:30"), ("day", HEART, "12:00"), ("day", KILTEEVAN, "10:00")},
    "drive-1m6sogz3de": {("eve", "", "09:30"), ("eve", "", "17:00"), ("eve", "", "21:00"), ("eve", "", "23:30"),
                         ("day", "", "09:30"), ("day", "", "11:30")},
    "drive-14alaxt4mv": {("eve", "Glenties", "18:00"), ("eve", "Fintown", "20:30"),
                         ("day", "Edeninfagh", "09:30"), ("day", "Glenties", "11:00")},
    "carryduffsaintfield": {("eve", SAINTFIELD, "20:00"), ("day", SAINTFIELD, "11:00"), ("day", CARRICKMANNON, "09:00")},
    "killimer": {("eve", "Knockerra", "19:30"), ("day", "Killimer", "10:30")},
}
CONFESSIONS = {
    "roscommon": {("2026-12-24", HEART, ("15:00",))},  # printed "2.00 - 3.00 p.m.": only the end carries p.m.
    "drive-14alaxt4mv": {("2026-12-22", "Fintown", ("17:30",)), ("2026-12-22", "Glenties", ("20:00",)),
                         ("2026-12-23", "Ardara", ("18:00",))},
}
REVIEWS = {r["key"]: r for r in json.loads((ROOT / "parishes/christmas_publisher_schedules.json").read_text(encoding="utf-8"))
           if r["key"] in MASSES}


def test_lines_are_exactly_the_printed_ones():
    accepted = {r["key"] for r in cps.publisher_schedules(NOW, 2026)}
    assert set(MASSES) == set(REVIEWS) and set(MASSES) <= accepted
    for key, review in REVIEWS.items():
        assert {(s["day"], s.get("venue", ""), s["clock"]) for s in review["services"]} == MASSES[key], key
        assert len(review["services"]) == len(MASSES[key]), key
        got = {(c["date"], c["venue"], tuple(c["clocks"])) for c in review.get("confessions", [])}
        assert got == CONFESSIONS.get(key, set()), key


def test_each_entry_is_pinned_to_its_archived_bulletin():
    for key, review in REVIEWS.items():
        path = ROOT / "docs" / cps.archive_path(review["folder"], key, ISSUE, 2026).lstrip("/")
        assert review["bulletin_date"] == ISSUE and review["register_mirror"] is True
        assert hashlib.sha256(path.read_bytes()).hexdigest() == review["mirror_pdf_sha256"], key


def test_every_line_shows_on_the_christmas_page(tmp_path):
    status = {}
    for key, review in REVIEWS.items():
        archive = Path(cps.archive_path(review["folder"], key, ISSUE, 2026).lstrip("/"))
        (tmp_path / archive).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / "docs" / archive, tmp_path / archive)
        page = tmp_path / "parishes" / review["folder"] / f"{key}.html"
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text("<p>Fixture</p>")
        diocese = {"elphin": "Elphin Diocese", "raphoe": "Raphoe Diocese", "killaloe": "Killaloe Diocese",
                   "down_and_connor": "Down & Connor Diocese"}[review["folder"]]
        status[key] = {"diocese": diocese, "display_name": key, "outcome": "ok", "last_pdf_week": ISSUE,
                       "last_pdf_sha256": review["register_pdf_sha256"]}
    es.build_christmas(tmp_path, {"parishes": status}, NOW)
    for key, review in REVIEWS.items():
        slug = es.FOLDER_TO_DIOCESE_SLUG.get(review["folder"], review["folder"].replace("_", "-"))
        page = (tmp_path / "christmas" / slug / "index.html").read_text()
        times = seen(page)
        for s in review["services"]:
            venue = f"{s['venue']}: " if s.get("venue") else ""
            assert written(f"{venue}{s.get('kind', 'Mass')}, {s['time']}") in times, (key, s["excerpt"])
        for c in review.get("confessions", []):
            assert on_other_day(page, c["text"]), (key, c["text"])
