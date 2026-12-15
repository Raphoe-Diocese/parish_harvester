"""Deploy-time gate (scripts/withhold_misfiled_kerry.py apply_gate): every current-week parish
PDF in the staging tree goes through harvester/gate.py; a failure is withheld everywhere."""
import json
from pathlib import Path

import pytest

from harvester import gate
from scripts import withhold_misfiled_kerry as w
from tests.test_gate import BAD, GOOD, TARGET, _pdf

WEEK = TARGET.isoformat()


def _site(tmp_path: Path, files: dict[str, tuple[str, str]]):
    """files: key -> (diocese folder, fixture text). Returns (site, status)."""
    site = tmp_path / "site"
    rows = {}
    for key, (folder, fx) in files.items():
        d = site / "parishes" / folder
        d.mkdir(parents=True, exist_ok=True)
        _pdf(d, fx["text"]).rename(d / f"{key}.pdf")
        (d / f"{key}.html").write_text("<html>viewer</html>", encoding="utf-8")
        (d / f"{key}-ocr.html").write_text("<html>ocr</html>", encoding="utf-8")
        rows[key] = {"outcome": "ok", "last_pdf_week": WEEK, "display_name": fx["name"], "diocese": fx["diocese_name"], "url": fx["url"]}
    return site, {"target_date": WEEK, "parishes": rows}


def test_failing_files_are_withheld_and_good_files_are_untouched(tmp_path):
    site, status = _site(tmp_path, {
        "thomastown": ("ossory", BAD["thomastown_march"]),
        "sutton": ("dublin", BAD["sutton_diocesan"]),
        "rathdowney": ("ossory", GOOD["rathdowney_good"]),
        "haroldscross": ("dublin", GOOD["haroldscross_good"]),
    })
    held = w.apply_gate(site, status)
    assert held == {"thomastown", "sutton"}
    for key, folder in (("thomastown", "ossory"), ("sutton", "dublin")):
        assert not (site / "parishes" / folder / f"{key}.pdf").exists()
        assert not (site / "parishes" / folder / f"{key}-ocr.html").exists()
        assert "viewer" not in (site / "parishes" / folder / f"{key}.html").read_text()  # the holding page
        row = status["parishes"][key]
        assert row["outcome"] == "failed" and row["last_error"].startswith("Held by the gate (")
        assert row["held_by_gate"]["held"] and row["held_by_gate"]["reasons"]
    for key, folder in (("rathdowney", "ossory"), ("haroldscross", "dublin")):
        assert (site / "parishes" / folder / f"{key}.pdf").is_file()
        assert status["parishes"][key]["outcome"] == "ok" and "held_by_gate" not in status["parishes"][key]


def test_undated_policy_decides_files_that_cannot_prove_their_date(tmp_path, monkeypatch):
    files = {"ballyhale": ("ossory", BAD["undated_example"])}
    monkeypatch.setattr(gate, "UNDATED_POLICY", "publish")
    site, status = _site(tmp_path / "pub", files)
    assert w.apply_gate(site, status) == set()
    assert (site / "parishes" / "ossory" / "ballyhale.pdf").is_file()
    monkeypatch.setattr(gate, "UNDATED_POLICY", "hold")
    site, status = _site(tmp_path / "hold", files)
    assert w.apply_gate(site, status) == {"ballyhale"}
    assert status["parishes"]["ballyhale"]["held_by_gate"]["reasons"][0]["code"] == "no_readable_date"


@pytest.mark.parametrize("policy,expect_held", [("publish", set()), ("hold", {"ballyhale"})])
def test_deploy_gate_with_each_undated_policy(tmp_path, monkeypatch, policy, expect_held):
    monkeypatch.setattr(gate, "UNDATED_POLICY", policy)
    site, status = _site(tmp_path, {
        "ballyhale": ("ossory", BAD["undated_example"]),
        "thomastown": ("ossory", BAD["thomastown_march"]),
        "rathdowney": ("ossory", GOOD["rathdowney_good"]),
    })
    assert w.apply_gate(site, status) == expect_held | {"thomastown"}
    assert (site / "parishes" / "ossory" / "rathdowney.pdf").is_file()


def test_only_ok_parishes_for_the_target_week_are_judged(tmp_path):
    site, status = _site(tmp_path, {"thomastown": ("ossory", BAD["thomastown_march"])})
    status["parishes"]["thomastown"]["outcome"] = "stale"  # already labelled old: not the gate's job
    assert w.apply_gate(site, status) == set()
    status["parishes"]["thomastown"].update(outcome="ok", last_pdf_week="2026-12-20")  # another week's file
    assert w.apply_gate(site, status) == set()
    status["parishes"]["thomastown"]["last_pdf_week"] = WEEK
    assert w.apply_gate(site, status) == {"thomastown"}
