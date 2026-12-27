"""Reviewed dated Christmas-week confessions read from picture-only bulletins (19 Dec 2026)."""
from datetime import date
import html
import json
from pathlib import Path
import re
import shutil

from scripts import christmas_publisher_schedules as cps, enrich_site as es
from tests.mass_page import on_other_day

ROOT = Path(__file__).parents[1]
NOW = date(2026, 12, 19)
KEYS = ("bree", "clonmelsspeterpaul", "holy-familyparish", "parishofmaghera", "parishofardkeen",
        "monasterboice", "haggardstownandblackrock")
REGISTER = json.loads((ROOT / "parishes/parish_status.json").read_text())["parishes"]
CONFIG = ROOT / "parishes/christmas_publisher_schedules.json"
ALL = {r["key"]: r for r in json.loads(CONFIG.read_text(encoding="utf-8"))}
REVIEWS = {k: ALL[k] for k in KEYS}

# Pinned from the sharp pages: (date, venue as printed, clocks).
# Not added: weekly Saturday confessions without a Christmas date; Tenure/Fieldstown belong to Monasterboice, while
# Togher and Dillonstown (Togher parish) are skipped; Ardkeen's Sat 19 table rows ("Sat 19", no month printed) and
# Bangor's Mon 21 Dec service (another parish's church); Clogherhead and Termonfechin print none of their own.
EXPECTED = {
    "bree": {("2026-12-21", "Bree", ("19:30",))},
    "clonmelsspeterpaul": {("2026-12-21", "Ss Peter and Pauls", ("19:30",)),
                           ("2026-12-24", "Church of the Resurrection", ("09:30",)),
                           ("2026-12-24", "Ss Peter and Pauls", ("11:00", "13:00"))},
    "holy-familyparish": {("2026-12-19", "St Thérèse", ("10:30", "12:00")),
                          ("2026-12-19", "Holy Family", ("17:00", "17:45")),
                          ("2026-12-20", "Holy Family", ("16:00",))},
    "parishofmaghera": {("2026-12-19", "Newcastle", ("15:30",))},
    "parishofardkeen": {("2026-12-20", "Ardkeen", ("19:00",))},
    "monasterboice": {("2026-12-21", "Tenure Church", ("20:30",)),
                      ("2026-12-24", "Fieldstown Church", ("12:00", "13:00"))},
    "haggardstownandblackrock": {("2026-12-19", "St. Fursey's Church, Haggardstown", ("10:00",))},
}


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


def test_added_confessions_are_exactly_the_printed_ones():
    assert set(EXPECTED) == set(KEYS)
    for key, expected in EXPECTED.items():
        got = {(n["date"], n["venue"], tuple(n["clocks"])) for n in REVIEWS[key]["confessions"]}
        assert got == expected, key
        for n in REVIEWS[key]["confessions"]:
            page = "#page=2" if key in ("parishofmaghera", "haggardstownandblackrock") else "#page=1"
            assert n["url"].endswith(f"{key}-{REVIEWS[key]['bulletin_date']}.pdf{page}"), (key, n["url"])
            assert n["url"] == [s["url"] for s in REVIEWS[key]["services"]][0], key
    assert not any("togher" in n["text"].lower() or "dillonstown" in n["text"].lower()
                   for n in REVIEWS["monasterboice"]["confessions"])


def test_every_entry_is_still_accepted():
    accepted = {r["key"]: r for r in cps.publisher_schedules(NOW, 2026)}
    assert set(KEYS) <= set(accepted) and len(accepted) >= 34  # later batches add more entries
    for key in KEYS:
        assert len(accepted[key]["confessions"]) == len(EXPECTED[key])


def test_confessions_render_once_in_reader_draft_and_copy(tmp_path):
    status = _site(tmp_path)
    es.build_christmas(tmp_path, {"parishes": status}, NOW)
    for diocese in {r["folder"] for r in REVIEWS.values()}:
        slug = es.FOLDER_TO_DIOCESE_SLUG.get(diocese, diocese.replace("_", "-"))
        base = tmp_path / "christmas" / slug
        reader = (base / "index.html").read_text()
        draft = (base / "broadcast/index.html").read_text()
        shared = html.unescape(re.search(r'<textarea[^>]*id="pp-plain"[^>]*>(.*?)</textarea>', draft, re.S)[1])
        visible = html.unescape(re.sub(r"<[^>]+>", "", draft.split("<textarea", 1)[0]))
        for review in (r for r in REVIEWS.values() if r["folder"] == diocese):
            for n in review["confessions"]:
                assert on_other_day(reader, n["text"]), n["text"]
                assert visible.count(n["text"]) == 1, n["text"]
                assert shared.count(n["text"]) == 1, n["text"]


def _accepted(tmp_path, key, notice_change):
    review = json.loads(json.dumps(REVIEWS[key]))
    review["confessions"][0].update(notice_change)
    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps([review]))
    return [r["key"] for r in cps.publisher_schedules(NOW, 2026, cfg)]


def test_validator_rejects_wrong_clock_or_date(tmp_path):
    for key in KEYS:
        assert _accepted(tmp_path, key, {}) == [key], key
        assert _accepted(tmp_path, key, {"clocks": ["03:00"]}) == [], key
        first = REVIEWS[key]["confessions"][0]
        assert _accepted(tmp_path, key, {"text": first["text"].replace("pm", "am").replace("a.m.", "p.m.")
                                         if "pm" in first["text"] or "a.m." in first["text"] else "x"}) == [], key
    bree = REVIEWS["bree"]["confessions"][0]
    assert _accepted(tmp_path, "bree", {"date": "2026-12-22"}) == []
    assert _accepted(tmp_path, "bree", {"date": "2026-12-22", "text": bree["text"].replace("Mon 21", "Tue 22")}) == []
    assert _accepted(tmp_path, "bree", {"url": bree["url"].replace("#page=1", "")}) == []
    assert _accepted(tmp_path, "bree", {"excerpt": bree["excerpt"].replace("21st", "22nd")}) == []


def test_printed_date_forms():
    d = date(2026, 12, 21)
    forms = ["Monday 21st December", "Mon 21 Dec", "Monday 21st Dec", "Mon. 21stDec", "Mon 21st December"]
    for f in forms:
        item = json.loads(json.dumps(REVIEWS["bree"]))
        item["confessions"] = [{**item["confessions"][0], "excerpt": f + " Bree 7.30pm"}]
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            cfg = Path(t) / "c.json"
            cfg.write_text(json.dumps([item]))
            assert [r["key"] for r in cps.publisher_schedules(NOW, 2026, cfg)] == ["bree"], f
    for bad in ["Tuesday 21st December", "Monday 22nd December", "Monday 21st Decade", "Monday 21 Nov"]:
        item = json.loads(json.dumps(REVIEWS["bree"]))
        item["confessions"] = [{**item["confessions"][0], "excerpt": bad + " Bree 7.30pm"}]
        with tempfile.TemporaryDirectory() as t:
            cfg = Path(t) / "c.json"
            cfg.write_text(json.dumps([item]))
            assert list(cps.publisher_schedules(NOW, 2026, cfg)) == [], bad
    assert d.strftime("%A") == "Monday"


def test_existing_confession_entries_unchanged():
    assert [n["text"] for n in ALL["milfordrathmullanparishes"]["confessions"]] == [
        "Fri 18 Dec: Exposition & Reconciliation, St Peter’s Church, Milford, 7pm to 8pm.",
        "Mon 21 Dec: Exposition & Reconciliation, Our Lady of Lourdes Church, Kerrykeel, 7pm to 8pm.",
        "Tue 22 Dec: Service of Reconciliation & Confessions, St Joseph’s Church, Rathmullan, 7pm."]
    assert [n["text"] for n in ALL["dundrum"]["confessions"]] == [
        "Sat 19 Dec: Holy Cross Parish: Confessions at noon and 5pm."]
    for key in ("clogherhead", "termonfechin"):
        assert "confessions" not in ALL[key]
