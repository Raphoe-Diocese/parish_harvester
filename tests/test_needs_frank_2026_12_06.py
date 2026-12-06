"""Problems tab shows only parishes Claude is stuck on (Frank, 06/12/2026)."""
import json

from harvester import parish_status


def _rows():
    return {
        "stuck": {"outcome": "failed", "actionable": True},
        "stale": {"outcome": "stale", "actionable": True},
        "fixed": {"outcome": "ok", "actionable": False},
    }


def test_curated_list_decides_actionable(tmp_path):
    (tmp_path / "needs_frank.json").write_text(json.dumps({"parishes": {"stuck": "blocks GitHub", "fixed": "x"}}))
    rows = _rows()
    parish_status._apply_needs_frank(rows, tmp_path)
    assert rows["stuck"]["actionable"] is True and rows["stuck"]["frank_reason"] == "blocks GitHub"
    assert rows["stale"]["actionable"] is False, "stale parishes a volunteer will update are not Frank's job"
    assert rows["fixed"]["actionable"] is False, "a listed parish drops off once it is ok"


def test_no_file_keeps_old_rule(tmp_path):
    rows = _rows()
    parish_status._apply_needs_frank(rows, tmp_path)
    assert rows["stale"]["actionable"] is True


def test_repo_list_is_short_and_real():
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    data = json.loads((root / "parishes/needs_frank.json").read_text(encoding="utf-8"))
    keys = set(data["parishes"])
    assert 0 < len(keys) <= 40
    status = json.loads((root / "parishes/parish_status.json").read_text(encoding="utf-8"))["parishes"]
    assert keys <= set(status), keys - set(status)
