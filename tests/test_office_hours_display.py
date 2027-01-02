import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import contact_directory as cd  # noqa: E402


def test_cafe_and_hours_reach_the_parish(monkeypatch):
    saved = {"office_hours.json": {"clogher": {"x": "Mon 10am - 1pm"}},
             "community_cafes.json": {"clogher": {"name:The Cathedral": "Café: Mondays"}}}
    monkeypatch.setattr(cd, "_saved", lambda name: saved[name])
    a = {"name": "X", "newsletters": [("/parishes/clogher/x-ocr.html", "")]}
    b = {"name": "The Cathedral"}
    cd.add_hours_and_cafes({"dioceses": {"clogher": {"parishes": [a, b]}}})
    assert a["hours"] == "Mon 10am - 1pm"
    assert b["cafe"] == "Café: Mondays"


def test_saved_cafes_name_real_folders():
    cafes = json.loads((ROOT / "parishes" / "community_cafes.json").read_text(encoding="utf-8"))
    for dio, found in cafes.items():
        if dio == "note":
            continue
        for key in found:
            if not key.startswith("name:"):
                assert list((ROOT / "docs" / "parishes" / dio).glob(f"{key}*.html")), key


def test_rename_only_while_old_name_remains():
    row = {"key": "+353", "label": "Parish contact"}
    model = {"dioceses": {"cork_and_ross": {"parishes": [{"name": "St. Patrick's", "contacts": [row]}]}}}
    rows = [["cork-and-ross", "st-patrick-s", "+353", "Parish contact", "Parish telephone"]]
    assert cd.apply_names(model, rows) == 1
    assert cd.apply_names(model, rows) == 0
    assert model["dioceses"]["cork_and_ross"]["parishes"][0]["contacts"][0]["label"] == "Parish telephone"


def test_extra_office_never_replaces_one():
    empty = {"name": "Gortahork", "contacts": [], "official": []}
    has = {"name": "X", "contacts": [{"category": "office"}], "official": []}
    model = {"dioceses": {"raphoe": {"parishes": [empty, has]}}}
    rows = [["raphoe", "Gortahork", "074 913 5214", ""], ["raphoe", "X", "074 000 0000", ""]]
    assert cd.add_missing_offices(model, rows) == 1
    assert len(empty["contacts"]) == 1 and len(has["contacts"]) == 1


def test_saved_office_rows_all_build():
    rows = json.loads((ROOT / "parishes" / "office_extra.json").read_text(encoding="utf-8"))["offices"]
    model = {"dioceses": {d: {"parishes": []} for d, *_ in rows}}
    for d, name, *_ in rows:
        model["dioceses"][d]["parishes"].append({"name": name, "contacts": [], "official": []})
    assert cd.add_missing_offices(model, rows) == len(rows)
