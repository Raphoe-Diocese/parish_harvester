"""A published copy from last Sunday must not replace a newer download."""

import json
from datetime import date
from pathlib import Path

import fitz
import pytest

from harvester.fetcher import FetchResult
from harvester.keep_this_week import keep_this_weeks_good
from harvester.parish_status import build_parish_status
from harvester.report import generate_report, merge_diocese_reports

ROOT = Path(__file__).resolve().parent.parent
T = date(2026, 12, 27)


def _pdf(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open()
    doc.new_page().insert_text((30, 80), text)
    path.write_bytes(doc.tobytes() + b"\n%" + b"x" * 3000)
    return path


def _run(tmp_path, old_text, *, marked=True, status="ok"):
    _pdf(tmp_path / "docs" / "d" / "p.pdf", old_text)
    row = {"outcome": "ok", "url": "https://example.ie/old.pdf", "last_pdf_week": T.isoformat()}
    if marked:
        row["full_run_week"] = T.isoformat()
    path = tmp_path / "parish_status.json"
    path.write_text(json.dumps({"target_date": T.isoformat(), "parishes": {"p": row}}))
    new = _pdf(tmp_path / "new.pdf", "Mass Times")
    results = [FetchResult(key="p", display_name="P", status=status, url="https://example.ie/new.pdf",
                           file_path=new if status == "ok" else None, file_type="pdf")]
    keep_this_weeks_good(results, T, tmp_path / "raw", path, tmp_path / "docs")
    return results[0]


def test_without_a_full_run_mark_the_published_copy_does_not_replace(tmp_path):
    assert _run(tmp_path, "Parish Newsletter", marked=False).url.endswith("new.pdf")


@pytest.mark.parametrize("status", ["ok", "error"])
def test_last_sundays_published_copy_is_never_used(tmp_path, status):
    got = _run(tmp_path, "Parish Newsletter\nSunday 20th December 2026", status=status)
    assert got.status == "error"


def test_stale_rejected_rows_carry_the_mark_through_the_stitch(tmp_path):
    ahead = FetchResult(key="p", display_name="P", status="ok",
                        url="https://example.ie/n.pdf?bulletin_date=2027-01-10",
                        file_path=_pdf(tmp_path / "f.pdf", "Parish Newsletter\nSunday 10th January 2027"))
    old = FetchResult(key="q", display_name="Q", status="ok", url="u", is_stale=True,
                      stale_reason="old", file_path=_pdf(tmp_path / "g.pdf", "Old"))
    report = generate_report([ahead, old], tmp_path / "raw", tmp_path / "cur", tmp_path / "report.json",
                             tmp_path / "report.txt", T, full_run=True)
    report = json.loads((tmp_path / "report.json").read_text())
    status = build_parish_status(merge_diocese_reports([report]), parishes_dir=tmp_path / "parishes",
                                 consecutive_failures={"x": 0}, disabled_keys=set())
    for key in ("p", "q"):
        assert status["parishes"][key]["outcome"] == "stale"
        assert status["parishes"][key]["full_run_week"] == T.isoformat()


def test_the_20_december_full_run_is_marked():
    data = json.loads((ROOT / "parishes" / "parish_status.json").read_text(encoding="utf-8"))
    if data["target_date"] != "2026-12-20":
        pytest.skip("a later harvest has replaced that week")
    marked = [r for r in data["parishes"].values() if r.get("full_run_week") == "2026-12-20"]
    assert len(marked) == 1335
