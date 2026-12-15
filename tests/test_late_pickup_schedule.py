"""late-pickup.yml runs on Sunday evening only (Frank, 14/12/2026): the
Monday-Wednesday crons were removed and must not come back by accident."""
from pathlib import Path

import yaml

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "late-pickup.yml"


def _on():
    data = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    return data.get("on", data.get(True))


def test_only_sunday_crons():
    crons = [c["cron"] for c in _on()["schedule"]]
    assert crons == ["40 18 * * 0", "40 21 * * 0"]
    for c in crons:
        assert c.split()[4] == "0", f"non-Sunday cron: {c}"


def test_manual_dispatch_kept():
    assert "workflow_dispatch" in _on()
