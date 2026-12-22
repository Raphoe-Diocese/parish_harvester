"""Three faults an independent review found in the second look (22/12/2026)."""

import json
from datetime import date

import fitz
import pytest

from harvester.bulletin_freshness import heading_dates_in_text, old_issue_from_pages
from harvester.fetcher import FetchResult
from harvester.keep_this_week import keep_this_weeks_good, proven_current
from harvester.parish_status import build_parish_status
from harvester.report import generate_report, patch_report_for_parishes
from harvester.utils import extract_date_from_slug, extract_date_from_string

T = date(2026, 12, 20)


def _pdf(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open()
    doc.new_page().insert_text((30, 40), text, fontsize=10)
    path.write_bytes(doc.tobytes() + b"\n%" + b"x" * 3000)
    return path


def _result(tmp_path, key):
    return FetchResult(key=key, display_name=key, status="ok", url=f"https://example.ie/{key}.pdf",
                       file_path=_pdf(tmp_path / "new" / f"{key}.pdf", "Mass Times"), file_type="pdf")


def _second_run(tmp_path, status):
    path = tmp_path / "parish_status.json"
    path.write_text(json.dumps(status))
    results = [_result(tmp_path, k) for k in ("alpha", "beta")]
    keep_this_weeks_good(results, T, tmp_path / "raw", path, tmp_path / "docs")
    return {r.key: r.status for r in results}


def _status(tmp_path, report, previous=None):
    return build_parish_status(json.loads(report.read_text()), parishes_dir=tmp_path / "parishes",
                               consecutive_failures={"x": 0}, disabled_keys=set(), previous_status=previous)


def _full_run(tmp_path, target, previous=None):
    report = tmp_path / "report.json"
    failed = [FetchResult(key=k, display_name=k, status="error", url="u", error="timeout")
              for k in ("alpha", "beta")]
    generate_report(failed, raw_dir=tmp_path / "raw", current_dir=tmp_path / "cur",
                    report_json=report, report_txt=tmp_path / "report.txt", target=target)
    return report, _status(tmp_path, report, previous)


def _patch(tmp_path, report, previous, keys, **kw):
    patch_report_for_parishes([_result(tmp_path, k) for k in keys], report, tmp_path / "report.txt",
                              T, current_dir=tmp_path / "cur", **kw)
    return _status(tmp_path, report, previous)


def test_previous_week_status_is_a_first_run(tmp_path):
    _, status = _full_run(tmp_path, date(2026, 12, 13))
    assert _second_run(tmp_path, status) == {"alpha": "ok", "beta": "ok"}


def test_one_parish_run_does_not_make_the_others_a_rerun(tmp_path):
    report, status = _full_run(tmp_path, date(2026, 12, 13))
    status = _patch(tmp_path, report, status, ["alpha"])
    assert status["target_date"] == "2026-12-20"
    assert _second_run(tmp_path, status) == {"alpha": "ok", "beta": "ok"}


def test_after_a_full_run_of_this_week_proof_is_needed(tmp_path):
    report, status = _full_run(tmp_path, T)
    assert _second_run(tmp_path, status) == {"alpha": "error", "beta": "error"}
    # A later one-parish patch keeps the mark.
    status = _patch(tmp_path, report, status, ["alpha"])
    assert _second_run(tmp_path, status)["alpha"] == "error"


def test_a_diocese_run_counts_for_its_own_parishes_only(tmp_path):
    report, status = _full_run(tmp_path, date(2026, 12, 13))
    status = _patch(tmp_path, report, status, ["alpha"], full_run=True)
    assert _second_run(tmp_path, status) == {"alpha": "error", "beta": "ok"}


def test_date_reading_cases():
    assert extract_date_from_string("Sunday 4th October 27th Sunday in Ordinary Time") == date(2026, 10, 4)
    assert extract_date_from_string("Sunday 26th September 26th Sunday in Ordinary Time") == date(2027, 9, 26)
    assert extract_date_from_string("Sunday 27th September 26th Sunday in Ordinary Time") == date(2026, 9, 27)
    assert extract_date_from_string("SUNDAY 27 SEPTEMBER 2026th") == date(2026, 9, 27)
    notice = "World Youth Day Seoul, Korea (27th July - 10th Aug. 2027)"
    assert date(2010, 7, 27) not in heading_dates_in_text(notice + "\n")
    assert extract_date_from_slug("20 December 10am") is None
    assert extract_date_from_slug("20 December 10.30") is None


def _proven(tmp_path, text, name="bulletin.pdf"):
    return proven_current(_pdf(tmp_path / "f.pdf", text), "https://example.ie/" + name, T)[0]


@pytest.mark.parametrize("text", [
    "St Mary Parish Newsletter\n6th September 2026\nChristmas draw 20th December 2026",
    "Sunday 6th September\nBingo Sunday 20th December",
    "Parish of St Mary\nChristmas draw\n20th December 2026",
    "Mass Times\nThe parish meeting is on 20th December 2026",
])
def test_a_notice_date_is_not_proof(tmp_path, text):
    assert _proven(tmp_path, text) is False
    assert _proven(tmp_path, text, "Newsletter-20-12-2026.pdf") is (not text.startswith(("St Mary", "Sunday")))


@pytest.mark.parametrize("text", [
    "St Mary Parish Newsletter\n20th December 2026\nChristmas draw 6th September 2026",
    "Parish Newsletter\nSunday 20th December 2026",
    "Fourth Sunday of Advent, 20th December 2026",
    "19th / 20th December 2026",
])
def test_a_heading_date_is_proof(tmp_path, text):
    assert _proven(tmp_path, text) is True


def test_a_christmas_timetable_line_is_not_the_masthead(tmp_path):
    front = "Parish of St Mary\nOur Lady's\nWelcome\nParish Office\nFr John\nMass Times\n"
    paper = front + "SUNDAY MASSES - 27 DECEMBER"
    assert _proven(tmp_path, paper, "Newsletter-20-December-2026.pdf") is True
    assert _proven(tmp_path, "Sat/Sunday 20th & 21st December", "Newsletter-20-December-2026.pdf") is True
    assert _proven(tmp_path, "Parish Newsletter\nSunday 27th December 2026", "Newsletter-20-12-2026.pdf") is False
