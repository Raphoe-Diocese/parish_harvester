"""Sutton's Christmas timetable survives the wrong file that replaced it (Frank 14/12/2026).

Its newsletter of 20/12/2026 took over on 23/12/2026, so the entry these tests keep is the one of 13/12/2026, from the fixture."""
import hashlib
import importlib.util
import json
import shutil
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TODAY = date(2026, 12, 15)
TIMETABLE_SHA = "0ac8a318395683f3aee7a4d6691dacf2588d696e61a7fb5951ca7c6240ccd28b"
DIR = ROOT / "docs" / "parishes" / "dublin"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


es = _load("enrich_site")
cc = _load("check_christmas_curated")


def _entry():
    data = json.loads((ROOT / "tests" / "fixtures" / "christmas_entries_replaced_2026_12_23.json").read_text(encoding="utf-8"))
    return data["dublin/sutton"]


def test_the_newer_newsletter_speaks_now():
    now = json.loads((ROOT / "parishes" / "christmas_2026" / "dublin.json").read_text(encoding="utf-8"))["parishes"]["sutton"]
    assert now["newsletter_date"] >= "2026-12-20" and not now.get("keep_until_newer")
    was = {(s["date"], s["time_24"]) for s in _entry()["services"] if s["date"] <= "2026-12-25" and s["kind"] != "Carol service"}
    assert was <= {(s["date"], s["time_24"]) for s in now["services"]}


def test_evidence_is_the_timetable_and_matches_its_hashes():
    cur = _entry()
    assert cur["keep_until_newer"] is True and cur["newsletter_date"] == "2026-12-13"
    assert cur["evidence"]["source_pdf_sha256"] == TIMETABLE_SHA
    assert hashlib.sha256((DIR / "sutton-issue-2026-12-13.pdf").read_bytes()).hexdigest() == TIMETABLE_SHA
    assert cc.retained_evidence_errors(cur, ROOT / "docs", "dublin", "sutton", "sutton") == []
    text = (DIR / "sutton-issue-2026-12-13-ocr.txt").read_text(encoding="utf-8")
    assert "St. Fintan" in text and "Christmas 2026" in text


def test_every_timetable_time_is_kept_with_its_issue_label():
    kept = es.kept_times_entry(_entry(), TODAY, 2026)
    assert kept and {s["from_issue"] for s in kept["services"] + kept["confessions"]} == {"2026-12-13"}
    got = {(s["date"], s["time"], s["kind"]) for s in kept["services"]}
    assert got == {
        ("2026-12-24", "10.00am", "Mass"), ("2026-12-24", "6.00pm", "Vigil Mass"),
        ("2026-12-24", "9.00pm", "Carol service"), ("2026-12-24", "9.30pm", "Vigil Mass"),
        ("2026-12-25", "10.00am", "Mass"), ("2026-12-25", "12.30pm", "Mass"),
        ("2026-12-26", "10.00am", "Service"), ("2026-12-26", "6.30pm", "Vigil Mass"),
    }
    assert {(c["date"], c["time"]) for c in kept["confessions"]} == {
        ("2026-12-18", "after the 10.00am Mass"), ("2026-12-19", "10.30am to 12.00 noon"),
        ("2026-12-21", "7.30pm")}
    assert kept["held"] == []


def test_wrong_file_in_place_of_the_timetable_does_not_remove_the_times(tmp_path):
    """The 14/12/2026 pickup put the diocesan safeguarding newsletter in Sutton's place and it is held."""
    site = tmp_path / "docs"
    out = site / "parishes" / "dublin"
    out.mkdir(parents=True)
    for name in ("sutton-issue-2026-12-13.pdf", "sutton-issue-2026-12-13-ocr.txt"):
        shutil.copy(DIR / name, out / name)
    (out / "sutton.html").write_text("<html><head></head><body>Help us find this newsletter</body></html>")
    (out / "sutton-ocr.html").write_text('<div data-no-bulletin="1">Help us find this newsletter</div>')
    cur = tmp_path / "cur"
    cur.mkdir()
    (cur / "dublin.json").write_text(json.dumps({"diocese": "dublin", "edition": "2026-12-20", "parishes": {"sutton": _entry()}}), encoding="utf-8")
    row = {"outcome": "failed", "display_name": "Sutton", "diocese": "Dublin Archdiocese",
           "bulletin_date_uk": None}
    data = es.christmas_entries(site, {"parishes": {"sutton": row}}, TODAY, link=False, curated_dir=cur)
    (e,) = [x for x in data["by_diocese"]["Dublin"] if x["key"] == "sutton"]
    assert e["kept"] and e["date_uk"] == "13/12/2026"
    lines = e["times"]["eve"] + e["times"]["day"]
    assert any("10.00am" in x for x in lines) and any("12.30pm" in x for x in lines)
    assert any("9.30pm" in x for x in e["times"]["eve"])
    assert all("(from the 13/12/2026 newsletter)" in x for x in lines)
