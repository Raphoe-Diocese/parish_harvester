"""Published Christmas times stay until a newer newsletter has times (Frank 14/12/2026)."""
import hashlib
import importlib.util
import json
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


es = _load("enrich_site")
cc = _load("check_christmas_curated")
TODAY = date(2026, 12, 14)
ISSUE_TEXT = "Second Sunday of Advent. Christmas Eve: St Mary's Church 6pm Vigil Mass. Christmas Day: St Mary's Church 10am Mass."
NEW_WITH_TIMES = "<p>Third Sunday of Advent</p><p>Christmas Masses 2026</p><p>Christmas Eve: St Mary's Church, 7pm Mass</p>"
NEW_NO_TIMES = "<p>Third Sunday of Advent</p><p>Thank you to everyone who came to the Advent concert.</p>"


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _entry(**kw):
    ev = {"issue": "2026-12-06", "origin": "test", "rule": "test"}
    base = {"newsletter_date": "2026-12-06", "status": "partial", "keep_until_newer": True, "evidence": ev,
            "services": [{"day": "Christmas Eve", "date": "2026-12-24", "time": "6pm", "time_24": "18:00",
                          "church": "St Mary's Church", "kind": "Vigil Mass", "note": "",
                          "source": "Christmas Eve: St Mary's Church 6pm Vigil Mass", "pdf_page": 1},
                         {"day": "Christmas Day", "date": "2026-12-25", "time": "10am", "time_24": "10:00",
                          "church": "St Mary's Church", "kind": "Mass", "note": "",
                          "source": "Christmas Day: St Mary's Church 10am Mass", "pdf_page": 1}],
            "confessions": [], "held": []}
    base.update(kw)
    return base


def _setup(tmp_path, ocr, entry=None, withheld=False):
    site = tmp_path / "docs"
    d = site / "parishes" / "achonry"
    d.mkdir(parents=True)
    d.joinpath("ballyroan-ocr.html").write_text(
        (f'<div data-no-bulletin="1">{ocr}</div>' if withheld else ocr))
    d.joinpath("ballyroan.html").write_text("<html><head></head><body></body></html>")
    pdf, txt = b"%PDF-1.4 test", ISSUE_TEXT
    d.joinpath("ballyroan-issue-2026-12-06.pdf").write_bytes(pdf)
    d.joinpath("ballyroan-issue-2026-12-06-ocr.txt").write_text(txt)
    entry = entry or _entry()
    if isinstance(entry.get("evidence"), dict) and entry["evidence"].get("issue") == "2026-12-06":
        entry["evidence"].update(source_pdf="parishes/achonry/ballyroan-issue-2026-12-06.pdf",
                                 source_pdf_sha256=_sha(pdf),
                                 source_text="parishes/achonry/ballyroan-issue-2026-12-06-ocr.txt",
                                 source_text_sha256=_sha(txt.encode()))
    cur = tmp_path / "cur"
    cur.mkdir()
    (cur / "achonry.json").write_text(json.dumps(
        {"diocese": "achonry", "edition": "2026-12-06", "parishes": {"ballyroan": entry}}))
    return site, cur


def _status(date_uk="13/12/2026", **kw):
    row = {"outcome": "ok", "display_name": "Ballyroan", "diocese": "Achonry Diocese", "bulletin_date_uk": date_uk}
    row.update(kw)
    return {"parishes": {"ballyroan": row}}


def _entries(site, cur, status):
    return es.christmas_entries(site, status, TODAY, link=False, curated_dir=cur)["by_diocese"]["Achonry"]


def test_newer_issue_with_times_replaces_the_kept_times(tmp_path):
    site, cur = _setup(tmp_path, NEW_WITH_TIMES)
    # Per day (was one entry): the newer bulletin has only Christmas Eve Mass times, so the kept Christmas Day
    # line stays beside it, labelled with its own issue.
    e, kept = sorted(_entries(site, cur, _status("13/12/2026")), key=lambda x: bool(x.get("kept")))
    assert not e.get("kept") and "7pm" in e["times"]["eve"][0]
    assert "6pm" not in str(e["times"]) and e["date_uk"] == "13/12/2026"
    assert kept["times"]["eve"] == [] and "10am" in kept["times"]["day"][0] and kept["date_uk"] == "06/12/2026"


def test_newer_issue_without_times_keeps_them_labelled(tmp_path):
    site, cur = _setup(tmp_path, NEW_NO_TIMES)
    (e,) = _entries(site, cur, _status("13/12/2026"))
    assert e["kept"] and "6pm" in e["times"]["eve"][0] and "7pm" not in str(e["times"])
    assert all("(from the 06/12/2026 newsletter)" in line for line in e["times"]["eve"] + e["times"]["day"])
    assert e["date_uk"] == "06/12/2026" and e["newer_note"]
    assert e["time_urls"]["eve"] == ["/parishes/achonry/ballyroan-issue-2026-12-06.pdf#page=1"]
    line = es._from_line(e)
    assert "newsletter dated 06/12/2026" in line and "may have changes" in line.replace("&#x27;", "'")
    assert "dated 06/12/2026" in es._christmas_plain("H", [e])


@pytest.mark.parametrize("label,kw,withheld,ocr", [
    ("older-issue label (stale outcome)", {"outcome": "stale"}, False, NEW_NO_TIMES),
    ("older issue dated before the kept one", {}, False, NEW_NO_TIMES),
    ("withheld file", {}, True, NEW_WITH_TIMES),
    ("wrong undated file", {"bulletin_date_uk": None, "last_pdf_week": None}, False, "<p>Annual accounts 2024</p>"),
    ("failed harvest", {"outcome": "failed"}, False, NEW_WITH_TIMES),
])
def test_older_withheld_or_wrong_file_keeps_them(tmp_path, label, kw, withheld, ocr):
    site, cur = _setup(tmp_path, ocr, withheld=withheld)
    date_uk = "01/12/2026" if label.startswith("older issue dated") else "13/12/2026"
    (e,) = _entries(site, cur, _status(date_uk, **kw))
    assert e["kept"], label
    assert "6pm" in e["times"]["eve"][0] and e["date_uk"] == "06/12/2026"
    assert "(from the 06/12/2026 newsletter)" in e["times"]["eve"][0]
    assert "7pm" not in str(e["times"])
    assert bool(e.get("newer_note")) == (label == "withheld file")  # only a dated, harvested newer file gets the note


def test_current_count_unchanged_for_parish_not_otherwise_counted(tmp_path):
    site, cur = _setup(tmp_path, NEW_NO_TIMES)
    data = es.christmas_entries(site, _status(outcome="stale"), TODAY, link=False, curated_dir=cur)
    assert data["current"]["Achonry"] == 1 and data["slug_for"]["Achonry"] == "achonry"
    data = es.christmas_entries(site, _status(), TODAY, link=False, curated_dir=cur)
    assert data["current"]["Achonry"] == 1


@pytest.mark.parametrize("patch", [
    {"newsletter_date": "2025-12-07", "evidence": {"issue": "2025-12-07"}},   # last year's Christmas
    {"newsletter_date": "2026-11-01", "evidence": {"issue": "2026-11-01"}},   # before the season floor
    {"newsletter_date": "2026-12-20", "evidence": {"issue": "2026-12-20"}},   # not printed yet
    {"status": "none-printed"},
    {"evidence": None},
    {"keep_until_newer": False},
    {"native_source_url": "https://example.org/x"},
])
def test_unsafe_entries_are_never_kept(tmp_path, patch):
    entry = _entry(**patch)
    site, cur = _setup(tmp_path, NEW_NO_TIMES, entry)
    assert "Achonry" not in es.christmas_entries(site, _status(outcome="stale"), TODAY, link=False,
                                                 curated_dir=cur)["by_diocese"]


def test_wrong_diocese_row_is_not_shown(tmp_path):
    site, cur = _setup(tmp_path, NEW_NO_TIMES)
    assert "Achonry" not in es.christmas_entries(site, _status(diocese="Kerry Diocese"), TODAY, link=False,
                                                 curated_dir=cur)["by_diocese"]


def test_kept_times_survive_replacement_of_the_current_pdf_and_text(tmp_path):
    site, cur = _setup(tmp_path, NEW_NO_TIMES)
    d = site / "parishes" / "achonry"
    d.joinpath("ballyroan.pdf").write_bytes(b"%PDF-1.4 something else")
    d.joinpath("ballyroan-ocr.html").write_text("<p>Annual accounts 2024</p>")
    (e,) = _entries(site, cur, _status(outcome="stale"))
    assert e["kept"] and "6pm" in e["times"]["eve"][0]


def test_deploy_check_accepts_good_evidence_and_rejects_tampering(tmp_path):
    site, cur = _setup(tmp_path, NEW_NO_TIMES)
    pub = _status(outcome="stale")["parishes"]

    def run():
        errs, _ = cc.check_all(cur, site, TODAY, public_status=pub)
        return errs["achonry"]

    assert run() == []
    d = site / "parishes" / "achonry"
    d.joinpath("ballyroan-issue-2026-12-06-ocr.txt").write_text(ISSUE_TEXT + " edited")
    assert any("does not match its SHA-256" in e for e in run())
    d.joinpath("ballyroan-issue-2026-12-06-ocr.txt").unlink()
    assert any("missing from the site" in e for e in run())


def test_deploy_check_rejects_quote_not_in_the_issue_and_missing_evidence(tmp_path):
    entry = _entry()
    entry["services"][0]["source"] = "Christmas Eve: St Mary's Church 9pm Vigil Mass"
    entry["services"][0]["time"] = "9pm"
    site, cur = _setup(tmp_path, NEW_NO_TIMES, entry)
    errs, _ = cc.check_all(cur, site, TODAY, public_status=_status(outcome="stale")["parishes"])
    assert any("not found" in e for e in errs["achonry"])
    site, cur = _setup(tmp_path / "b", NEW_NO_TIMES, _entry(evidence=None))
    errs, _ = cc.check_all(cur, site, TODAY, public_status=_status(outcome="stale")["parishes"])
    assert any("needs an 'evidence' object" in e for e in errs["achonry"])


def test_committed_seed_for_iskaheen_and_ballyhale():
    site = ROOT / "docs"
    for folder, key, issue, eve in (("derry", "iskaheenparish", "2026-12-06", "4.00 p.m."),
                                    ("ossory", "ballyhale", "2026-12-13", "5 p.m.")):
        cur = json.loads((ROOT / "parishes" / "christmas_2026" / f"{folder}.json").read_text())["parishes"][key]
        assert cur["keep_until_newer"] is True and cur["newsletter_date"] == issue
        assert cc.retained_evidence_errors(cur, site, folder, key, key) == []
        kept = es.kept_times_entry(cur, TODAY, 2026)
        assert kept and any(s["time"] == eve for s in kept["services"])
        assert {s["from_issue"] for s in kept["services"]} == {issue}


CAROL_ONLY = "<p>Third Sunday of Advent</p><p>Christmas Carol Service: Sunday 20th December at 7pm</p>"


def test_notices_only_newer_issue_keeps_the_mass_times_and_shows_the_notice(tmp_path):
    site, cur = _setup(tmp_path, CAROL_ONLY)
    entries = _entries(site, cur, _status("13/12/2026"))
    kept = [e for e in entries if e.get("kept")]
    assert len(kept) == 1 and "6pm" in kept[0]["times"]["eve"][0] and kept[0]["date_uk"] == "06/12/2026"
    assert "(from the 06/12/2026 newsletter)" in kept[0]["times"]["eve"][0]
    notices = [e for e in entries if not e.get("kept")]
    assert len(notices) == 1 and notices[0]["date_uk"] == "13/12/2026"
    assert not any(notices[0]["times"].values()) and "Carol Service" in str(notices[0]["items"])
    assert "7pm" not in str(kept[0]["times"])


def test_same_date_notices_only_entry_sits_beside_the_kept_times(tmp_path):
    site, cur = _setup(tmp_path, CAROL_ONLY)
    entries = _entries(site, cur, _status("06/12/2026"))
    assert sorted(bool(e.get("kept")) for e in entries) == [False, True]
    assert all(e["date_uk"] == "06/12/2026" for e in entries)


def test_same_date_entry_with_times_is_not_duplicated_by_the_kept_ones(tmp_path):
    site, cur = _setup(tmp_path, NEW_WITH_TIMES)
    e, kept = sorted(_entries(site, cur, _status("06/12/2026")), key=lambda x: bool(x.get("kept")))
    assert not e.get("kept") and "7pm" in e["times"]["eve"][0] and "6pm" not in str(e["times"])
    assert kept["times"]["eve"] == [] and kept["times"]["day"]  # only the day line the entry lacks


@pytest.mark.parametrize("date_uk", ["13/12/2026", "06/12/2026"])
def test_a_newer_or_same_date_entry_with_mass_times_replaces_the_kept_times(tmp_path, date_uk):
    """Stand-in for a carried-over curated or regex-found entry that has Mass times."""
    site, cur = _setup(tmp_path, CAROL_ONLY)
    kept_entry = json.loads((cur / "achonry.json").read_text())["parishes"]["ballyroan"]
    other = {"key": "ballyroan", "date_uk": date_uk, "times": {"eve": ["Vigil Mass, 8pm"], "day": ["Mass, 11am"]}}
    by_diocese = {"Achonry": [other]}
    es._add_kept_times(site, _status()["parishes"], {"achonry": {"ballyroan": kept_entry}}, by_diocese, {}, {},
                       set(), TODAY, 2026)
    assert by_diocese["Achonry"] == [other]


def _kept(tmp_path, other_times, date_uk="20/12/2026"):
    site, cur = _setup(tmp_path, CAROL_ONLY)
    kept_entry = json.loads((cur / "achonry.json").read_text())["parishes"]["ballyroan"]
    other = {"key": "ballyroan", "date_uk": date_uk, "times": other_times, "items": []}
    by_diocese = {"Achonry": [other]}
    es._add_kept_times(site, _status()["parishes"], {"achonry": {"ballyroan": kept_entry}}, by_diocese, {}, {},
                       set(), TODAY, 2026)
    return other, [e for e in by_diocese["Achonry"] if e.get("kept")]


def test_sutton_style_newer_eve_mass_keeps_the_kept_christmas_day_lines(tmp_path):
    other, kept = _kept(tmp_path, {"eve": ["Christmas Eve Vigil Mass: 7pm"], "day": []})
    (k,) = kept
    assert k["times"]["eve"] == [] and len(k["times"]["day"]) == 1 and k["newer_note"] or k["times"]["day"]
    assert "10am" in k["times"]["day"][0]


def test_newer_day_mass_keeps_the_kept_eve_lines(tmp_path):
    other, kept = _kept(tmp_path, {"eve": [], "day": ["Christmas Day: St Mary's Church, 10am Mass"]})
    (k,) = kept
    assert k["times"]["day"] == [] and "6pm" in k["times"]["eve"][0]


def test_newer_mass_for_both_days_replaces_all_kept_lines(tmp_path):
    other, kept = _kept(tmp_path, {"eve": ["Vigil Mass, 7pm"], "day": ["Mass, 10am"]})
    assert kept == []


@pytest.mark.parametrize("junk", ["Carol Service Christmas Eve 7pm", "Children's Liturgy Christmas Eve 6pm",
                                  "Christmas Eve 7pm", "No Mass on Christmas Eve", "There will be no Vigil Mass 6pm"])
def test_junk_or_negated_line_keeps_everything(tmp_path, junk):
    other, kept = _kept(tmp_path, {"eve": [junk], "day": []})
    (k,) = kept
    assert len(k["times"]["eve"]) == 1 and len(k["times"]["day"]) == 1
