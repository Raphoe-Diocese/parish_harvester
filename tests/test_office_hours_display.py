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
