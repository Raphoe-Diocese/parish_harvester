import json
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import date_doubt_report as dd  # noqa: E402

D = date.fromisoformat


def chk(prev, new, target=None, monthly=False):
    return dd.check_date(D(prev) if prev else None, D(new) if new else None,
                         D(target) if target else None, monthly)


def test_normal_plus_seven_is_fine():
    assert chk("2026-11-15", "2026-11-22", "2026-11-22") is None
    assert chk("2026-11-15", "2026-11-22") is None


def test_christmas_double_issue_not_flagged():
    assert chk("2026-12-20", "2027-01-03", "2027-01-03") is None
    assert chk("2026-12-20", "2027-01-03") is None          # +14
    assert chk("2026-12-20", "2026-12-26") is None          # Saturday issue
    assert chk("2026-12-27", "2027-01-10") is None          # +14 from window


def test_easter_double_issue_not_flagged():
    assert chk("2027-03-21", "2027-04-04") is None           # Easter 2027 is 28 Mar


def test_monthly_not_flagged():
    assert chk("2026-11-01", "2026-12-01", "2026-12-20", monthly=True) is None


def test_first_record_not_flagged():
    assert chk(None, "2026-12-20", "2026-12-20") is None


def test_stale_repeat_flagged():
    assert "same date" in chk("2026-11-15", "2026-11-15", "2026-11-22")


def test_same_as_target_is_fine_even_if_repeated_run():
    assert chk("2026-12-20", "2026-12-20", "2026-12-20") is None


def test_backwards_flagged():
    assert "backwards" in chk("2026-11-22", "2026-11-15", "2026-11-29")


def test_far_ahead_flagged():
    assert "jumped ahead" in chk("2026-10-04", "2026-11-22", "2026-10-11")


def test_skipped_week_outside_holidays_flagged():
    assert "skipped" in chk("2026-11-01", "2026-11-15", "2026-11-22")


def test_odd_short_gap_flagged():
    assert "only 3 days" in chk("2026-11-12", "2026-11-15", "2026-11-22")


def _status(target, parishes):
    return {"target_date": target, "parishes": parishes}


def _p(date_s, outcome="ok", name="X"):
    return {"outcome": outcome, "bulletin_date": date_s, "display_name": name, "diocese": "D"}


def test_build_report_caps_and_counts():
    prev = {f"p{i}": _p("2026-11-08") for i in range(40)}
    prev["youghal"] = _p("2026-11-01")
    prev["noprev"] = None
    cur = {f"p{i}": _p("2026-11-08") for i in range(30)}       # 30 stale repeats
    cur.update({f"p{i}": _p("2026-11-15") for i in range(30, 40)})  # fine
    cur["youghal"] = _p("2026-12-01")
    cur["brandnew"] = _p("2026-11-15")
    cur["nodate"] = _p(None)
    cur["failed"] = _p("2026-01-01", outcome="failed")
    rep = dd.build_report(_status("2026-11-15", prev_wrap(prev)), _status("2026-11-15", cur), cap=5)
    assert rep["flagged_total"] == 30
    assert len(rep["shown"]) == 5 and rep["not_shown"] == 25
    assert rep["first_record_not_checked"] == 1
    assert rep["no_date_not_checked"] == 1
    assert rep["compared"] == 41   # 40 + youghal (known monthly, compared but never flagged)
    assert "25 more" in dd.to_markdown(rep)


def prev_wrap(prev):
    return {k: v for k, v in prev.items() if v}


def test_build_report_uses_last_pdf_week_when_no_bulletin_date():
    prev = {"a": {"outcome": "stale", "bulletin_date": None, "last_pdf_week": "2026-11-08"}}
    cur = {"a": _p("2026-11-15")}
    rep = dd.build_report({"parishes": prev}, _status("2026-11-15", cur))
    assert rep["flagged_total"] == 0 and rep["compared"] == 1


def test_cli_writes_files_never_touches_inputs_and_exits_zero(tmp_path):
    prev = tmp_path / "prev.json"
    cur = tmp_path / "cur.json"
    prev.write_text(json.dumps(_status("2026-11-08", {"a": _p("2026-11-08", name="Alpha")})))
    cur.write_text(json.dumps(_status("2026-11-22", {"a": _p("2026-11-08", name="Alpha")})))
    before = (prev.read_bytes(), cur.read_bytes())
    r = subprocess.run([sys.executable, str(Path(dd.__file__)), "--previous", str(prev),
                        "--current", str(cur), "--out-md", str(tmp_path / "o.md"),
                        "--out-json", str(tmp_path / "o.json")], capture_output=True, text=True)
    assert r.returncode == 0
    assert (prev.read_bytes(), cur.read_bytes()) == before
    assert json.loads((tmp_path / "o.json").read_text())["flagged_total"] == 1
    assert "Alpha" in (tmp_path / "o.md").read_text()


def test_cli_missing_file_exits_zero(tmp_path):
    r = subprocess.run([sys.executable, str(Path(dd.__file__)), "--previous", str(tmp_path / "no.json"),
                        "--current", str(tmp_path / "no2.json")], capture_output=True, text=True)
    assert r.returncode == 0
