"""Reviewed Christmas lines for 35 more parishes, read from each parish's own 13/12/2026 PDF (19 Dec 2026, batch b).

Every line was read by helpers and re-checked by eye on a 200 dpi render of the parish's own page. Only the
churches this parish's own page attributes to it are used (shared bulletins: Drumquin, Newtown Killea, Kilrush,
Greenlough, Newmarket-on-Fergus, Portarlington, Naas, Melmount, Donore).
Left out on purpose (see the pull request): Glenbeigh (8;00 pm misprint), Doon and Clonmore (no am/pm printed),
Carndonagh (prints Friday 24th / Saturday 25th: weekdays of another year), Killenaule (page too blurry), Turnerscross.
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
NOW = date(2026, 12, 19)
# Frozen register rows of the 13/12/2026 harvest: every review here is pinned to that week's bulletin, and the
# live register is rewritten by each Sunday harvest (new hashes; some parishes' PDFs are dropped).
REGISTER = json.loads((ROOT / "tests/fixtures/register_2026_12_13.json").read_text())["parishes"]
CONFIG = ROOT / "parishes/christmas_publisher_schedules.json"

KEYS = (
    "athlone",
    "saintpetersdrogheda",
    "corcaghanthreemilehouse",
    "drumquinparish",
    "watersideparish",
    "saintmalachysparish",
    "stpatricksdownpatrick",
    "naas",
    "borrisokane",
    "duleek",
    "newportburrishoole",
    "kiltubrid",
    "charleville",
    "melmountparish",
    "gorey",
    "beaufort",
    "portarlington",
    "oughteragh",
    "newtownkilleaparish",
    "tuamparish",
    "carlingfordandomeath",
    "holycrossballycahill",
    "wilton",
    "errigalparish",
    "stbrigidsparishbelfast",
    "stjohnskerry",
    "kilrushparish",
    "donore",
    "carnacon",
    "ballinasloe",
    "greenlough",
    "stoliverplunkettparish",
    "rathmines",
    "newmarketonfergus",
    "castlebar",
)
EXPECTED = {
    "athlone": {
        ('day', 'Our Lady, Queen of Peace', '10:30'),
        ('day', 'Our Lady, Queen of Peace', '12:00'),
        ('day', "St. Mary's", '10:00'),
        ('day', "St. Mary's", '12:00'),
        ('eve', 'Our Lady, Queen of Peace', '17:30'),
        ('eve', 'Our Lady, Queen of Peace', '20:00'),
        ('eve', "St. Mary's", '21:00'),
    },
    "saintpetersdrogheda": {
        ('day', 'Our Lady of Lourdes Church', '09:00'),
        ('day', 'Our Lady of Lourdes Church', '10:30'),
        ('day', 'Our Lady of Lourdes Church', '12:00'),
        ('day', "St Peter's Church", '08:00'),
        ('day', "St Peter's Church", '11:00'),
        ('eve', 'Our Lady of Lourdes Church', '10:00'),
        ('eve', 'Our Lady of Lourdes Church', '16:00'),
        ('eve', 'Our Lady of Lourdes Church', '18:00'),
        ('eve', 'Our Lady of Lourdes Church', '20:00'),
        ('eve', "St Peter's Church", '10:30'),
        ('eve', "St Peter's Church", '17:00'),
        ('eve', "St Peter's Church", '19:00'),
        ('eve', "St Peter's Church", '21:00'),
    },
    "corcaghanthreemilehouse": {
        ('day', "St. Mary's Church", '10:00'),
        ('day', "St. Michael's Church", '10:00'),
        ('eve', "St. Mary's Church", '20:00'),
        ('eve', "St. Michael's Church", '19:30'),
    },
    "drumquinparish": {
        ('day', 'Drumquin', '11:00'),
        ('eve', 'Drumquin', '18:00'),
    },
    "watersideparish": {
        ('day', 'Church of Immaculate Conception', '10:15'),
        ('day', 'Church of Immaculate Conception', '12:15'),
        ('day', "St Columb's Church", '10:00'),
        ('day', "St Columb's Church", '12:30'),
        ('day', "St Mary's Oratory", '09:15'),
        ('day', 'St Oliver Plunkett Church', '11:15'),
        ('eve', 'Church of Immaculate Conception', '18:00'),
        ('eve', "St. Columb's Church", '20:00'),
        ('eve', "St. Oliver Plunkett's Church", '18:00'),
    },
    "saintmalachysparish": {
        ('day', "St. Malachy's Parish", '10:30'),
        ('eve', "St. Malachy's Parish", '19:00'),
    },
    "stpatricksdownpatrick": {
        ('day', "St. Colmcille's", '12:00'),
        ('day', "St. Malachy's", '10:00'),
        ('day', "St. Patrick's", '10:30'),
        ('eve', "St. Brigid's", '18:30'),
        ('eve', "St. Patrick's", '10:00'),
        ('eve', "St. Patrick's", '17:00'),
        ('eve', "St. Patrick's", '21:00'),
    },
    "naas": {
        ('day', 'Church of the Irish Martyrs, Ballycane', '10:30'),
        ('day', 'Church of the Irish Martyrs, Ballycane', '12:00'),
        ('day', "Our Lady & St David's Church", '09:00'),
        ('day', "Our Lady & St David's Church", '11:00'),
        ('day', "Our Lady & St David's Church", '12:30'),
        ('eve', 'Church of the Irish Martyrs, Ballycane', '16:00'),
        ('eve', 'Church of the Irish Martyrs, Ballycane', '18:00'),
        ('eve', 'Church of the Irish Martyrs, Ballycane', '20:00'),
        ('eve', "Our Lady & St David's Church", '17:00'),
        ('eve', "Our Lady & St David's Church", '19:00'),
        ('eve', "Our Lady & St David's Church", '21:00'),
        ('eve', "Our Lady & St David's Church", '23:00'),
    },
    "borrisokane": {
        ('day', 'Borrisokane', '10:30'),
        ('eve', 'Borrisokane', '19:00'),
    },
    "duleek": {
        ('day', "St. Cianan's, Duleek", '09:00'),
        ('day', "St. Cianan's, Duleek", '12:00'),
        ('day', "St. Therese's, Bellewstown", '10:00'),
        ('eve', "St. Cianan's, Duleek", '17:00'),
        ('eve', "St. Cianan's, Duleek", '21:00'),
        ('eve', "St. Therese's, Bellewstown", '19:00'),
    },
    "newportburrishoole": {
        ('day', 'Mulranny', '11:30'),
        ('day', 'Newport', '10:00'),
        ('day', 'Shramore', '08:30'),
        ('eve', 'Fahy', '17:00'),
        ('eve', 'Newport', '20:30'),
        ('eve', 'Tiernaur', '19:00'),
    },
    "kiltubrid": {
        ('day', 'Drumcong', '11:30'),
        ('eve', 'Drumcong', '21:00'),
        ('eve', 'Rantogue', '19:30'),
    },
    "charleville": {
        ('day', 'Holy Cross Church, Charleville', '09:00'),
        ('day', 'Holy Cross Church, Charleville', '11:00'),
        ('eve', 'Holy Cross Church, Charleville', '17:00'),
        ('eve', 'Holy Cross Church, Charleville', '20:00'),
    },
    "melmountparish": {
        ('day', 'Melmount', '08:00'),
        ('day', 'Melmount', '11:30'),
        ('day', 'Sion Mills', '09:30'),
        ('eve', 'Melmount', '17:00'),
        ('eve', 'Melmount', '21:00'),
        ('eve', 'Sion Mills', '19:00'),
    },
    "gorey": {
        ('day', "St Kevin's Church", '12:00'),
        ('day', "St Michael's Church", '08:30'),
        ('day', "St Michael's Church", '10:00'),
        ('day', "St Michael's Church", '12:00'),
        ('eve', "St Kevin's Church", '20:00'),
        ('eve', "St Michael's Church", '10:00'),
        ('eve', "St Michael's Church", '16:30'),
        ('eve', "St Michael's Church", '18:30'),
        ('eve', "St Michael's Church", '21:00'),
    },
    "beaufort": {
        ('day', 'Beaufort', '10:00'),
        ('day', 'Valley', '11:30'),
        ('eve', 'Beaufort', '19:30'),
    },
    "portarlington": {
        ('day', "St. John's Church, Killenard", '10:30'),
        ('day', "St. Michael's Church, Portarlington", '09:00'),
        ('day', "St. Michael's Church, Portarlington", '12:15'),
        ('eve', "St. John's Church, Killenard", '19:00'),
        ('eve', "St. Michael's Church, Portarlington", '18:15'),
        ('eve', "St. Michael's Church, Portarlington", '21:00'),
    },
    "oughteragh": {
        ('day', 'Aughawillan', '10:00'),
        ('day', 'Ballinamore', '11:30'),
        ('eve', 'Aughnasheelin', '18:00'),
        ('eve', 'Ballinamore', '21:00'),
        ('eve', 'Corraleehan', '19:30'),
    },
    "newtownkilleaparish": {
        ('day', 'All Saints', '11:00'),
        ('day', 'I C, Killea', '09:00'),
        ('eve', 'All Saints', '00:00'),
        ('eve', 'All Saints', '18:00'),
        ('eve', 'I C, Killea', '20:00'),
    },
    "tuamparish": {
        ('day', 'Cathedral of the Assumption', '08:30'),
        ('day', 'Cathedral of the Assumption', '10:30'),
        ('day', 'Cathedral of the Assumption', '12:30'),
        ('day', "St. Patrick's Church Cortoon", '11:00'),
        ('eve', 'Cathedral of the Assumption', '10:00'),
        ('eve', 'Cathedral of the Assumption', '17:00'),
        ('eve', 'Cathedral of the Assumption', '19:00'),
        ('eve', 'Cathedral of the Assumption', '21:00'),
        ('eve', 'Church of Our Lady & St. Jarlath Lavally', '20:00'),
    },
    "carlingfordandomeath": {
        ('day', 'Carlingford', '11:30'),
        ('day', 'Omeath', '10:30'),
        ('eve', 'Carlingford', '20:00'),
        ('eve', 'Omeath', '19:30'),
    },
    "holycrossballycahill": {
        ('day', 'Ballycahill', '10:00'),
        ('day', 'The Abbey', '11:00'),
        ('eve', 'Ballycahill', '20:00'),
        ('eve', 'The Abbey', '20:00'),
    },
    "wilton": {
        ('day', "St Joseph's Church Wilton", '10:30'),
        ('day', "St Joseph's Church Wilton", '12:00'),
        ('eve', "St Joseph's Church Wilton", '20:00'),
    },
    "errigalparish": {
        ('day', "St. Joseph's Church", '11:00'),
        ('day', "St. Mary's Church", '09:00'),
        ('eve', "St. Joseph's Church", '19:00'),
        ('eve', "St. Mary's Church", '17:00'),
    },
    "stbrigidsparishbelfast": {
        ('day', "St Brigid's Parish", '09:30'),
        ('day', "St Brigid's Parish", '12:00'),
        ('eve', "St Brigid's Parish", '09:30'),
        ('eve', "St Brigid's Parish", '18:00'),
        ('eve', "St Brigid's Parish", '21:00'),
    },
    "stjohnskerry": {
        ('day', 'Church of the Immaculate Conception', '10:00'),
        ('day', "St Brendan's Church Curraheen", '11:00'),
        ('day', 'St Johns', '09:00'),
        ('day', 'St Johns', '10:30'),
        ('day', 'St Johns', '12:00'),
        ('eve', 'Church of the Immaculate Conception', '19:00'),
        ('eve', "St Brendan's Church, Curraheen", '00:00'),
        ('eve', 'St Johns', '16:00'),
        ('eve', 'St Johns', '18:00'),
        ('eve', 'St Johns', '19:30'),
        ('eve', 'St Johns', '21:00'),
    },
    "kilrushparish": {
        ('day', 'Kilrush', '09:00'),
        ('day', 'Kilrush', '12:00'),
        ('eve', 'Kilrush', '18:00'),
        ('eve', 'Kilrush', '21:00'),
    },
    "donore": {
        ('day', 'Church of the Nativity of Our Lady, Donore', '11:00'),
        ('eve', 'Church of the Nativity of Our Lady, Donore', '20:00'),
        ('eve', 'Church of the Nativity of Our Lady, Rossnaree', '18:00'),
    },
    "carnacon": {
        ('day', 'Ballintubber', '11:00'),
        ('day', 'Carnacon', '09:00'),
        ('day', 'Killawalla', '10:00'),
        ('eve', 'Ballintubber', '20:00'),
        ('eve', 'Carnacon', '18:30'),
        ('eve', 'Killawalla', '17:00'),
    },
    "ballinasloe": {
        ('day', 'Our Lady of Lourdes, Creagh', '10:30'),
        ('day', "St. Michael's Church", '09:00'),
        ('day', "St. Michael's Church", '12:00'),
        ('eve', 'Our Lady of Lourdes, Creagh', '19:30'),
        ('eve', "St. Michael's Church", '18:00'),
    },
    "greenlough": {
        ('day', 'Greenlough', '08:00'),
        ('eve', 'Greenlough', '18:00'),
    },
    "stoliverplunkettparish": {
        ('day', 'St Oliver Plunkett Parish', '11:00'),
        ('eve', 'St Oliver Plunkett Parish', '17:00'),
        ('eve', 'St Oliver Plunkett Parish', '21:00'),
    },
    "rathmines": {
        ('day', 'Mary Immaculate Refuge of Sinners, Rathmines', '11:00'),
        ('eve', 'Mary Immaculate Refuge of Sinners, Rathmines', '18:00'),
        ('eve', 'Mary Immaculate Refuge of Sinners, Rathmines', '21:00'),
    },
    "newmarketonfergus": {
        ('day', 'Carrigerry', '09:00'),
        ('day', 'Newmarket', '12:00'),
        ('day', 'Wells', '10:30'),
        ('eve', 'Carrigerry', '16:00'),
        ('eve', 'Newmarket on Fergus', '18:00'),
        ('eve', 'Wells', '20:00'),
    },
    "castlebar": {
        ('day', 'Breaffy Church', '10:00'),
        ('day', 'Parish Church', '09:00'),
        ('day', 'Parish Church', '11:00'),
        ('eve', 'Ballyheane Church', '19:30'),
        ('eve', 'Parish Church', '17:00'),
        ('eve', 'Parish Church', '20:00'),
    },
}

EXPECTED_CONFESSIONS = {
    "athlone": {
        ('2026-12-22', "St. Mary's", ('20:00',)),
        ('2026-12-24', "St. Mary's", ('12:00', '15:00')),
    },
    "saintpetersdrogheda": {
        ('2026-12-21', 'Our Lady of Lourdes Church', ('19:30',)),
        ('2026-12-24', "St Peter's Church", ('12:00', '14:00')),
        ('2026-12-24', 'Our Lady of Lourdes Church', ('12:00', '14:00')),
    },
    "naas": {
        ('2026-12-21', "Our Lady & St David's Church", ('19:30',)),
        ('2026-12-24', "Our Lady & St David's Church", ('10:30', '12:00')),
    },
    "duleek": {
        ('2026-12-24', "St. Cianan's, Duleek", ('10:00', '13:00')),  # added later
        ('2026-12-19', "St. Cianan's, Duleek", ('10:00', '13:00', '16:00', '19:00')),
        ('2026-12-23', "St. Cianan's, Duleek", ('10:00', '13:00', '16:00', '19:00')),
        ('2026-12-19', "St. Therese's, Bellewstown", ('10:00', '12:00')),
    },
    "charleville": {
        ('2026-12-22', 'Holy Cross Church, Charleville', ('19:30',)),
    },
    "melmountparish": {
        ('2026-12-19', 'Sion Mills', ('10:00', '10:30')),
        ('2026-12-19', 'Melmount', ('11:30',)),
        ('2026-12-20', 'Melmount', ('15:00', '17:00')),
        ('2026-12-21', 'Melmount', ('16:00', '18:00')),
        ('2026-12-22', 'Melmount', ('19:30', '21:00')),
        ('2026-12-23', 'Melmount', ('10:00', '10:30')),
        ('2026-12-24', 'Melmount', ('10:00', '10:30', '12:00')),
    },
    "gorey": {
        ('2026-12-23', None, ('19:00',)),
    },
    "beaufort": {
        ('2026-12-22', 'Beaufort', ('19:30',)),
    },
    "portarlington": {
        ('2026-12-24', "St. Michael's Church, Portarlington", ('10:30', '11:30')),  # added later
        ('2026-12-22', "St. Michael's Church, Portarlington", ('19:30',)),
    },
    "oughteragh": {
        ('2026-12-24', 'Ballinamore', ('12:00',)),  # added later
        ('2026-12-19', 'Corraleehan', ('19:00',)),
        ('2026-12-20', 'Ballinamore', ('18:00',)),
    },
    "wilton": {
        ('2026-12-20', 'SMA Wilton', ('17:00',)),
    },
    "stbrigidsparishbelfast": {
        ('2026-12-20', "St Brigid's Parish", ('16:00',)),
    },
    "kilrushparish": {
        ('2026-12-21', "St. Senan's Church Kilrush", ('19:30',)),
    },
    "donore": {
        ('2026-12-20', "St Mary's Church, Drogheda", ('19:00',)),
    },
    "greenlough": {
        ('2026-12-22', 'Greenlough', ('19:30',)),
    },
    "rathmines": {
        ('2026-12-21', 'Mary Immaculate Refuge of Sinners, Rathmines', ('19:00',)),
    },
    "castlebar": {
        ('2026-12-21', 'Parish Church', ('19:00',)),
        ('2026-12-24', 'Parish Church', ('12:00', '15:00')),  # "Christmas Eve - 12pm to 3pm" (added later)
    },
    "ballinasloe": {
        ('2026-12-21', "St. Michael's Church", ('19:00',)),  # "Monday, Dec 21st @ 7p.m." (added later)
    },
    "newportburrishoole": {
        ('2026-12-21', 'Parish Church, Newport', ('20:00',)),  # "Monday, Dec 21st at 8pm" (added later)
    },
}

REVIEWS = {r["key"]: r for r in json.loads(CONFIG.read_text(encoding="utf-8")) if r["key"] in KEYS}
# Pages of the parish's own PDF that carry the Masses (confessions may be on another page).
MASS_PAGE = {"drumquinparish": 2, "watersideparish": 2, "naas": 4, "kiltubrid": 2, "melmountparish": 3, "beaufort": 2,
             "oughteragh": 2, "stbrigidsparishbelfast": 2, "greenlough": 2, "stoliverplunkettparish": 3,
             "newmarketonfergus": 2, "castlebar": 2}
CONFESSION_PAGE = {**MASS_PAGE, "melmountparish": 2}


def _site(tmp_path, keys=KEYS):
    status = {}
    for key in keys:
        review = REVIEWS[key]
        p = tmp_path / "parishes" / review["folder"]
        p.mkdir(parents=True, exist_ok=True)
        (p / f"{key}.html").write_text("<p>Fixture</p>")
        archived = tmp_path / cps.archive_path(review["folder"], key, review["bulletin_date"], 2026).lstrip("/")
        archived.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / "docs" / archived.relative_to(tmp_path), archived)
        # The parish's "current" file is the permanent archived copy of the 13/12 issue, not the live
        # docs/parishes/<folder>/<key>.pdf, which each Sunday harvest replaces or drops.
        shutil.copy(archived, p / f"{key}.pdf")
        status[key] = dict(REGISTER[key])
    return status


def _line(row):
    return f"{row['venue']}: {row.get('kind', 'Mass')}, {row['time']}"


def _use_config(monkeypatch, tmp_path, key, change):
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps([{**REVIEWS[key], **change}]))
    monkeypatch.setattr(es, "publisher_schedules", lambda today, year: cps.publisher_schedules(today, year, cfg))


def test_every_reviewed_parish_is_accepted_with_eve_and_day():
    assert set(REVIEWS) == set(KEYS) and len(KEYS) == 35
    accepted = {r["key"]: r for r in cps.publisher_schedules(NOW, 2026)}
    for key in KEYS:
        assert {s["day"] for s in accepted[key]["services"]} == {"eve", "day"}, key


def test_added_masses_are_exactly_the_printed_ones():
    assert set(EXPECTED) == set(KEYS)
    for key, expected in EXPECTED.items():
        got = {(s["day"], s["venue"], s["clock"]) for s in REVIEWS[key]["services"]}
        assert got == expected, key
        assert len(got) == len(REVIEWS[key]["services"]), key


def test_added_confessions_are_exactly_the_printed_dated_ones():
    assert {k for k, r in REVIEWS.items() if r.get("confessions")} == set(EXPECTED_CONFESSIONS)
    for key, expected in EXPECTED_CONFESSIONS.items():
        got = {(c["date"], c.get("venue"), tuple(c["clocks"])) for c in REVIEWS[key]["confessions"]}
        assert got == expected, key
        for c in REVIEWS[key]["confessions"]:
            assert date(2026, 12, 19) <= date.fromisoformat(c["date"]) <= date(2026, 12, 24), (key, c["date"])


def test_every_excerpt_contains_its_clock_and_pages_are_the_printed_ones():
    for key, review in REVIEWS.items():
        for row in review["services"]:
            assert row["clock"] in cps._clocks(row["excerpt"]), (key, row["excerpt"])
            assert row["url"].endswith(f"{key}-{review['bulletin_date']}.pdf#page={MASS_PAGE.get(key, 1)}"), (key, row["url"])
        for c in review.get("confessions", []):
            assert set(c["clocks"]) == cps._clocks(c["excerpt"]), (key, c["excerpt"])
            assert c["url"].endswith(f"{key}-{review['bulletin_date']}.pdf#page={CONFESSION_PAGE.get(key, 1)}"), (key, c["url"])


def test_pinned_to_the_register_hash_and_an_archived_copy():
    for key, review in REVIEWS.items():
        assert review["register_pdf_sha256"] == REGISTER[key]["last_pdf_sha256"], key
        assert review["bulletin_date"] == REGISTER[key]["last_pdf_week"] == "2026-12-13", key
        assert review["register_mirror"] is True and "bulletin_url" not in review


def test_other_parishes_lines_on_shared_bulletins_are_not_added():
    lines = {key: " | ".join(_line(s) for s in review["services"]) for key, review in REVIEWS.items()}
    assert "Castlederg" not in lines["drumquinparish"] and "Aghyaran" not in lines["drumquinparish"]
    assert "Baithin" not in lines["newtownkilleaparish"]
    assert "Knockerra" not in lines["kilrushparish"] and "Killimer" not in lines["kilrushparish"]
    assert "Bellaghy" not in lines["greenlough"] and "Ballyscullion" not in lines["greenlough"]
    assert "Shannon" not in lines["newmarketonfergus"] and "Kilmurry" not in lines["newmarketonfergus"]
    assert not re.search(r"Emo|Rath\b", lines["portarlington"])
    assert "Sallins" not in lines["naas"] and "Two Mile House" not in lines["naas"]
    assert "Dominicans" not in lines["stjohnskerry"]
    assert "Aglish" not in lines["borrisokane"] and "Terryglass" not in lines["borrisokane"]


def test_added_times_render_once_in_reader_draft_and_copy(tmp_path):
    status = _site(tmp_path)
    es.build_christmas(tmp_path, {"parishes": status}, NOW)
    by_slug = {}
    for key, review in REVIEWS.items():
        slug = es.FOLDER_TO_DIOCESE_SLUG.get(review["folder"], review["folder"].replace("_", "-"))
        by_slug.setdefault(slug, []).append(review)
    for slug, reviews in by_slug.items():
        base = tmp_path / "christmas" / slug
        reader = seen((base / "index.html").read_text())
        draft = (base / "broadcast/index.html").read_text()
        shared = html.unescape(re.search(r'<textarea[^>]*id="pp-plain"[^>]*>(.*?)</textarea>', draft, re.S)[1])
        visible = html.unescape(re.sub(r"<[^>]+>", "", draft.split("<textarea", 1)[0]))
        for review in reviews:
            for row in review["services"]:
                line = written(_line(row))
                assert line in reader, (review["key"], line)
                # the same church and time may legitimately print for two parishes of one diocese
                twins = sum(written(_line(s)) == line for r in reviews for s in r["services"])
                assert visible.count(line) == twins and shared.count(line) == twins, (review["key"], line)


@pytest.mark.parametrize("key", KEYS)
def test_wrong_clock_is_rejected(tmp_path, monkeypatch, key):
    review = REVIEWS[key]
    services = [dict(s) for s in review["services"]]
    services[0] = {**services[0], "clock": "03:17"}
    _use_config(monkeypatch, tmp_path, key, {"services": services})
    assert list(cps.publisher_schedules(NOW, 2026, tmp_path / "config.json")) == []
    # a time that is not in the printed excerpt is rejected too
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


def test_changed_current_pdf_keeps_entries_pinned_to_the_archive(tmp_path, monkeypatch):
    status = _site(tmp_path)
    for key in ("athlone", "castlebar", "kiltubrid"):
        rows = {}
        _use_config(monkeypatch, tmp_path, key, {})
        stale = {**status[key], "last_pdf_sha256": "1" * 64, "last_pdf_week": "2026-12-20"}
        es._add_publisher_schedules(tmp_path, {key: stale}, rows, {}, {}, set(), NOW, 2026)
        (entry,) = [e for entries in rows.values() for e in entries]
        assert entry["key"] == key and entry["date_uk"] == "13/12/2026"
        assert "/archive/christmas-2026/" in entry["publisher_schedule"]
