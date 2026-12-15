"""A parish held at deploy keeps its earlier, checked Christmas times (Frank 14/12/2026, run 15/12/2026).

Real cases from the 06/12/2026 reviews in parishes/christmas_2026 (newtownforbes, donoreavenue): when the
gate (or a reviewed incident) withholds this week's file, the earlier times stay, labelled with their
newsletter. Times from the held file itself never appear.
"""
import importlib.util
import json
import sys
from datetime import date
from pathlib import Path

import pytest

from harvester import gate
from scripts import withhold_misfiled_kerry as w
from tests.test_gate import BAD, _pdf

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("enrich_site", ROOT / "scripts" / "enrich_site.py")
es = importlib.util.module_from_spec(spec)
sys.modules["enrich_site"] = es
spec.loader.exec_module(es)

TODAY = date(2026, 12, 15)
WEEK = "2026-12-13"
# The wrong file text carries a Christmas time of its own, to prove it is never shown.
WRONG = BAD["sutton_diocesan"]["text"] + " Christmas Eve 11pm Vigil Mass WRONGFILE"
CASES = {  # key: (diocese folder, status diocese name, display name)
    "newtownforbes": ("ardagh", "Ardagh and Clonmacnoise Diocese", "Newtownforbes (Clonguish)"),
    "donoreavenue": ("dublin", "Dublin Archdiocese", "Donore Avenue"),
}


def _site(tmp_path, keys, *, held=True):
    site = tmp_path / "site"
    rows = {}
    for key in keys:
        folder, diocese, name = CASES[key]
        d = site / "parishes" / folder
        d.mkdir(parents=True, exist_ok=True)
        _pdf(d, WRONG).rename(d / f"{key}.pdf")
        (d / f"{key}.html").write_text("<html>viewer</html>", encoding="utf-8")
        (d / f"{key}-ocr.html").write_text(f"<html><body><p>Christmas Eve 11pm Vigil Mass WRONGFILE</p></body></html>",
                                           encoding="utf-8")
        rows[key] = {"outcome": "ok", "display_name": name, "diocese": diocese, "url": "https://x.ie/a.pdf",
                     "last_pdf_week": WEEK, "bulletin_date_uk": "13/12/2026"}
    status = {"target_date": WEEK, "parishes": rows}
    if held:
        assert w.apply_gate(site, status) == set(keys)
    return site, status


@pytest.mark.parametrize("key", sorted(CASES))
def test_gate_held_parish_keeps_its_06_12_times_and_never_the_held_files(tmp_path, key):
    site, status = _site(tmp_path, [key])
    assert status["parishes"][key]["outcome"] == "failed" and status["parishes"][key]["held_by_gate"]["held"]
    data = es.christmas_entries(site, status, TODAY, link=False)
    folder, diocese, _ = CASES[key]
    (entry,) = [e for e in data["by_diocese"][es._diocese_short(diocese)] if e["key"] == key]
    shown = json.dumps(entry)
    assert "WRONGFILE" not in shown and "11pm" not in shown
    assert entry["curated"] and entry["newer_note"] and entry["date_uk"] == "06/12/2026"
    lines = [ln for day in entry["times"].values() for ln in day] + [t for _, t in entry["items"]]
    assert lines and all("(from the 06/12/2026 newsletter)" in ln for ln in lines)
    assert not data["review"]


@pytest.mark.parametrize("key", sorted(CASES))
def test_same_entry_as_before_the_hold(tmp_path, key):
    """The held parish shows the same times a published 06/12 review showed beside a newer newsletter."""
    folder, diocese, _ = CASES[key]
    site, status = _site(tmp_path / "held", [key])
    held = es.christmas_entries(site, status, TODAY, link=False)["by_diocese"][es._diocese_short(diocese)][0]
    site2, status2 = _site(tmp_path / "ok", [key], held=False)
    (site2 / "parishes" / folder / f"{key}-ocr.html").write_text("<p>Christmas 2026</p>", encoding="utf-8")
    before = es.christmas_entries(site2, status2, TODAY, link=False)["by_diocese"][es._diocese_short(diocese)][0]
    assert held["times"] == before["times"] and held["items"] == before["items"]


def test_reviewed_incident_hold_keeps_times_too(tmp_path):
    site, status = _site(tmp_path, ["newtownforbes"], held=False)
    row = status["parishes"]["newtownforbes"]
    row.update(outcome="failed", last_error="Wrong parish bulletin withheld", withheld_at_deploy=True)
    (site / "parishes" / "ardagh" / "newtownforbes-ocr.html").unlink()
    data = es.christmas_entries(site, status, TODAY, link=False)
    assert [e["key"] for e in data["by_diocese"]["Ardagh and Clonmacnoise"]] == ["newtownforbes"]


def test_an_ordinary_failed_harvest_is_not_this_rule(tmp_path):
    site, status = _site(tmp_path, ["newtownforbes"], held=False)
    status["parishes"]["newtownforbes"]["outcome"] = "failed"  # no withheld_at_deploy: unchanged behaviour
    assert not es.christmas_entries(site, status, TODAY, link=False)["by_diocese"]


def test_review_of_the_held_week_or_the_held_file_is_never_carried(tmp_path):
    site, status = _site(tmp_path, ["donoreavenue"])
    row = status["parishes"]["donoreavenue"]
    cur = es.load_curated()["dublin"]["donoreavenue"]
    base = (cur, row, date(2026, 12, 13), TODAY, 2026)
    assert es._held_carryover(*base)  # the 06/12 review: carried
    assert es._held_carryover({**cur, "newsletter_date": "2026-12-13"}, row, date(2026, 12, 13), TODAY, 2026) is None
    assert es._held_carryover({**cur, "newsletter_date": "2026-11-15"}, row, date(2026, 12, 13), TODAY, 2026) is None
    assert es._held_carryover({**cur, "status": "none-printed"}, row, date(2026, 12, 13), TODAY, 2026) is None
    row["last_pdf_sha256"] = "c" * 64
    assert es._held_carryover({**cur, "source_pdf_sha256": "c" * 64}, row, date(2026, 12, 13), TODAY, 2026) is None
    assert es._held_carryover({**cur, "source_pdf_sha256": "d" * 64}, row, date(2026, 12, 13), TODAY, 2026)
    assert es._held_carryover(cur, row, None, TODAY, 2026) is None


def test_undated_hold_policy_also_keeps_times(tmp_path, monkeypatch):
    """Under "hold" a parish whose file only fails to prove its date is withheld: its times stay as well."""
    monkeypatch.setattr(gate, "UNDATED_POLICY", "hold")
    site, status = _site(tmp_path, ["newtownforbes"], held=False)
    (site / "parishes" / "ardagh" / "newtownforbes.pdf").unlink()
    (site / "parishes" / "ardagh" / "newtownforbes.pdf").write_bytes(b"")
    _pdf(site / "parishes" / "ardagh", "Parish newsletter no date here at all, Mass times and notices.").rename(
        site / "parishes" / "ardagh" / "newtownforbes.pdf")
    assert w.apply_gate(site, status) == {"newtownforbes"}
    assert status["parishes"]["newtownforbes"]["held_by_gate"]["reasons"][0]["code"] == "no_readable_date"
    data = es.christmas_entries(site, status, TODAY, link=False)
    assert data["by_diocese"]["Ardagh and Clonmacnoise"][0]["date_uk"] == "06/12/2026"
