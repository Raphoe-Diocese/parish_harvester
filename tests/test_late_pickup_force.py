from datetime import date
from pathlib import Path

from scripts import late_pickup_dioceses as lp


def test_forced_keys_only_for_their_week(tmp_path: Path):
    f = tmp_path / "f.txt"
    f.write_text("# c\nlistowel 2026-12-06 # why\nold 2026-11-29\n")
    assert lp.forced_keys(date(2026, 12, 6), f) == ["listowel"]
    assert lp.forced_keys(date(2026, 12, 13), f) == []


def test_kerry_force_list_reaches_the_kerry_harvest():
    target, rows = lp.late_pickups()
    if target == "2026-12-06":
        assert {"listowel", "kilgarvan"} <= {r["parish"] for r in rows}
        assert {r["harvest_choice"] for r in rows if r["parish"] in ("listowel", "kilgarvan")} == {"kerry_diocese"}


def test_an_earlier_paper_that_stands_for_this_sunday_does_not_stop_the_pickup(tmp_path, monkeypatch):
    """Christmas 2026: the paper of 20/12 may stand for 27/12. When the scanner finds a newer one, it is still fetched."""
    import json

    row = lambda sha: {"outcome": "ok", "last_pdf_sha256": sha, "url": "https://a.ie/"}  # noqa: E731
    files = {"LEDGER": {"target_date": "2026-12-27", "rows": [{"parish": "a"}, {"parish": "b"}]},
             "STATUS": {"target_date": "2026-12-27", "parishes": {"a": row("1" * 64), "b": row("2" * 64)}}}
    for name, data in files.items():
        (tmp_path / name).write_text(json.dumps(data))
        monkeypatch.setattr(lp, name, tmp_path / name)
    (tmp_path / "also_for_later_sundays.json").write_text(json.dumps({"2026-12-27": {"a": {"sha256": "1" * 64, "printed": "2026-12-20", "why": "x"}}}))
    monkeypatch.setattr(lp, "recipe_index", lambda: {"a": ("raphoe", {}), "b": ("raphoe", {})})
    monkeypatch.setattr(lp, "eligible_discovery_url", lambda key, *a, **k: f"https://{key}.ie/new.pdf")
    monkeypatch.setattr(lp, "forced_keys", lambda *a: [])
    assert [r["parish"] for r in lp.late_pickups()[1]] == ["a"]
