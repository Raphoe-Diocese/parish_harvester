"""03/12/2026: a midweek one-diocese re-harvest must not lose Sunday's finds."""

import hashlib
import json
from datetime import date

from harvester.fetcher import FetchResult
from harvester.report import keep_this_weeks_downloads


def _setup(tmp_path, *, week="2026-11-29", same_bytes=True):
    bulletins = tmp_path / "Bulletins"
    current = bulletins / "current"
    current.mkdir(parents=True)
    pdf = b"%PDF-1.4 sunday issue"
    (bulletins / "mohill.pdf").write_bytes(pdf if same_bytes else b"%PDF-1.4 other")
    report = {
        "target_date": "2026-11-29",
        "downloaded": [{
            "parish": "mohill", "display_name": "Mohill", "url": "https://x/29.pdf", "file": "mohill.pdf",
            "file_type": "pdf", "last_pdf_week": week, "last_pdf_sha256": hashlib.sha256(pdf).hexdigest(),
        }],
    }
    path = bulletins / "report.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    return path, current


def test_failed_rerun_keeps_sundays_file(tmp_path):
    path, current = _setup(tmp_path)
    results = [
        FetchResult(key="mohill", display_name="Mohill", status="error", error="Total timeout exceeded"),
        FetchResult(key="other", display_name="Other", status="error", error="x"),
    ]
    assert keep_this_weeks_downloads(results, path, date(2026, 11, 29), current) == ["mohill"]
    assert results[0].status == "ok" and results[0].file_path == current.parent / "mohill.pdf"
    assert results[0].url == "https://x/29.pdf"
    assert results[1].status == "error"


def test_stale_rerun_next_issue_keeps_sundays_file(tmp_path):
    path, current = _setup(tmp_path)
    results = [FetchResult(key="mohill", display_name="Mohill", status="ok", is_stale=True,
                           stale_reason="Bulletin date 2026-12-06 is later than harvest target")]
    assert keep_this_weeks_downloads(results, path, date(2026, 11, 29), current) == ["mohill"]
    assert results[0].is_stale is False


def test_not_kept_for_another_week_or_changed_file(tmp_path):
    path, current = _setup(tmp_path, week="2026-11-22")
    results = [FetchResult(key="mohill", display_name="Mohill", status="error")]
    assert keep_this_weeks_downloads(results, path, date(2026, 11, 29), current) == []
    path, current = _setup(tmp_path / "b", same_bytes=False)
    results = [FetchResult(key="mohill", display_name="Mohill", status="error")]
    assert keep_this_weeks_downloads(results, path, date(2026, 11, 29), current) == []
    assert keep_this_weeks_downloads(results, path, date(2026, 12, 6), current) == []
