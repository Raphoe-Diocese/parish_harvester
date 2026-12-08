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
