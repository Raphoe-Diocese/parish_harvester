"""Frank 13/12/2026: parishes the harvest never checked are re-harvested that evening."""
from __future__ import annotations

import json
from datetime import date

from scripts import late_pickup_dioceses as lp


def test_unchecked_parishes_are_picked_up(tmp_path, monkeypatch):
    ledger = tmp_path / "ledger.json"
    status = tmp_path / "status.json"
    ledger.write_text(json.dumps({"target_date": "2026-12-13", "rows": []}), encoding="utf-8")
    status.write_text(json.dumps({"target_date": "2026-12-13", "parishes": {
        "ashbourne": {"outcome": "no_evidence"},
        "held": {"outcome": "no_evidence"},
        "fine": {"outcome": "ok"},
    }}), encoding="utf-8")
    monkeypatch.setattr(lp, "LEDGER", ledger)
    monkeypatch.setattr(lp, "STATUS", status)
    monkeypatch.setattr(lp, "forced_keys", lambda target: [])
    monkeypatch.setattr(lp, "recipe_index", lambda: {
        "ashbourne": ("meath", {"start_url": "https://ashbourneparish.ie/"}),
        "held": ("meath", {"skip": True, "reason": "Held"}),
        "fine": ("meath", {}),
    })
    target, rows = lp.late_pickups()
    assert target == date(2026, 12, 13).isoformat()
    assert [(r["parish"], r["harvest_choice"], r["outcome_now"]) for r in rows] == [
        ("ashbourne", lp.harvest_choice("meath"), "no_evidence")
    ]
