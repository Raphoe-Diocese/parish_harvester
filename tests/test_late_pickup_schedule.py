"""Guarded recovery ends on Wednesday evening, Dublin time."""
from pathlib import Path

import yaml

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "late-pickup.yml"


def _on():
    data = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    return data.get("on", data.get(True))


def test_only_guarded_sunday_through_wednesday():
    slots = _on()["schedule"]
    assert [s["cron"] for s in slots] == ["40 18 * * 0", "40 21 * * 0", "10 19 * * 1-3"]
    assert all(s["timezone"] == "Europe/Dublin" for s in slots)
    commands = [s for s in WORKFLOW.read_text().splitlines() if "gh workflow run harvest.yml" in s]
    assert len(commands) == 1
    assert "-f guarded_pickup=true" in commands[0] and "-f run_tests=true" in commands[0]


def test_manual_dispatch_kept():
    assert "workflow_dispatch" in _on()
