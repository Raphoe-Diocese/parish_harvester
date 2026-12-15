"""14/12/2026: a late pickup replaced correct 13/12/2026 Ossory newsletters with
a January 2025 issue (Ballyhale), the 17/03/2026 issue (Thomastown) and a parish
accounts page (Mooncoin). The guard keeps the current-week file instead."""
import json
from datetime import date
from pathlib import Path

import fitz

from harvester.gate import guard_current_newsletters
from harvester.fetcher import FetchResult
from harvester.parish_status import build_parish_status
from harvester.report import _result_to_report_entry

TARGET = date(2026, 12, 13)
WEEK = TARGET.isoformat()

CURRENT = {
    "thomastown": "THIRD SUNDAY OF ADVENT 13th DECEMBER 2026\nA SUNDAY OF JOY. This weekend we celebrate Gaudete Sunday.",
    "ballyhale": "Third Sunday Of Advent - Gaudete Sunday\nAnniversary Mass 7.30 p.m. Una and Maurice Curtin\n9 a.m. Brigid O'Shea",
    "mooncoin": "Mooncoin Parish Newsletter\nThird Sunday of Advent\nMass times and notices this week.",
}
BAD = {
    "thomastown": "St. Patrick's Day - 17th MARCH 2026\nGreetings and Prayerful Good Wishes for a Happy St Patrick's Day.",
    "ballyhale": "Second Sunday Of Christmas\nAnniversary Mass 7.30 p.m. Stella O'Neill\nSunday 5th January 2025",
    "mooncoin": "Mooncoin Parish Accounts\nIncome and expenditure for the year\nCollections 41,200  Expenses 38,950",
}


def _pdf(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open()
    page = doc.new_page()
    y = 72
    for line in text.splitlines():
        page.insert_text((60, y), line, fontsize=12)
        y += 18
    doc.save(path)
    # Real newsletters are far above the 2 KB floor the harvester applies to a saved PDF.
    with path.open("ab") as handle:
        handle.write(b"\n% " + b"." * 3000 + b"\n")
    return path


def _setup(tmp_path: Path, key: str, current_text: str, new_text: str, week: str = WEEK):
    """Published current file + a parish_status row for *week* + a fresh download."""
    pub_root = tmp_path / "docs" / "parishes"
    existing = _pdf(pub_root / "ossory" / f"{key}.pdf", current_text)
    status = tmp_path / "parish_status.json"
    status.write_text(json.dumps({"parishes": {key: {"outcome": "ok", "last_pdf_week": week, "url": f"https://x.ie/{key}-this-week.pdf"}}}))
    raw = tmp_path / "raw"
    new = _pdf(raw / f"{key}.pdf", new_text)
    results = [FetchResult(key=key, display_name=key.title(), status="ok", url=f"https://x.ie/{key}-new.pdf", file_path=new, file_type="pdf")]
    return results, raw, status, tmp_path / "current", pub_root, existing


def _run(tmp_path, key, current_text, new_text, week=WEEK):
    results, raw, status, current, pub_root, existing = _setup(tmp_path, key, current_text, new_text, week)
    kept = guard_current_newsletters(results, TARGET, raw, status, current, pub_root)
    return results[0], kept, existing


def _assert_kept(result, kept, existing, reason):
    assert [k["key"] for k in kept] == [result.key]
    assert kept[0]["reason"] == reason
    assert result.status == "ok"
    assert result.file_path.read_bytes() == existing.read_bytes()
    assert result.diagnosis["source"] == "kept_current_guard"
    assert result.url == f"https://x.ie/{result.key}-this-week.pdf"
    assert kept[0]["rejected_url"] == f"https://x.ie/{result.key}-new.pdf"


def test_thomastown_march_issue_does_not_replace_13_dec(tmp_path):
    result, kept, existing = _run(tmp_path, "thomastown", CURRENT["thomastown"], BAD["thomastown"])
    _assert_kept(result, kept, existing, "older_issue")
    assert kept[0]["rejected_issue_date"] == "2026-03-17"
    assert (tmp_path / "raw" / "_rejected_by_guard" / "thomastown.pdf").is_file()


def test_ballyhale_january_2025_issue_does_not_replace_13_dec(tmp_path):
    result, kept, existing = _run(tmp_path, "ballyhale", CURRENT["ballyhale"], BAD["ballyhale"])
    # Its printed "Sunday 5th January 2025" is a dated issue outside the week: positive evidence
    # however old (was "no_issue_date" while the reader ignored dates over 400 days old).
    _assert_kept(result, kept, existing, "older_issue")
    assert kept[0]["rejected_issue_date"] == "2025-01-05"


def test_mooncoin_accounts_page_without_issue_date_does_not_replace(tmp_path):
    result, kept, existing = _run(tmp_path, "mooncoin", CURRENT["mooncoin"], BAD["mooncoin"])
    _assert_kept(result, kept, existing, "no_issue_date")


def test_undated_new_file_is_refused_even_when_current_file_is_undated(tmp_path):
    result, kept, existing = _run(tmp_path, "mooncoin", "Mooncoin Parish\nMass times", "Some other notice\nno date here")
    _assert_kept(result, kept, existing, "no_issue_date")


def test_genuinely_newer_dated_issue_replaces(tmp_path):
    new_text = "THIRD SUNDAY OF ADVENT 13th DECEMBER 2026\nCorrected edition: Christmas Mass times added."
    results, raw, status, current, pub_root, existing = _setup(
        tmp_path, "thomastown", CURRENT["thomastown"], new_text
    )
    before = results[0].file_path.read_bytes()
    assert guard_current_newsletters(results, TARGET, raw, status, current, pub_root) == []
    assert results[0].file_path.read_bytes() == before
    assert results[0].url == "https://x.ie/thomastown-new.pdf"


def test_same_issue_redownload_is_not_a_rejection(tmp_path):
    # Byte-identical re-download: same issue, nothing to guard even with no readable date.
    results, raw, status, current, pub_root, existing = _setup(
        tmp_path, "mooncoin", "Mooncoin Parish\nMass times", "x"
    )
    results[0].file_path.write_bytes(existing.read_bytes())
    assert guard_current_newsletters(results, TARGET, raw, status, current, pub_root) == []
    assert results[0].diagnosis in (None, {}) or results[0].diagnosis.get("source") != "kept_current_guard"


def test_no_current_week_file_yet_behaves_as_before(tmp_path):
    # Last week's row (Sunday first harvest): a good new file is not judged against any current one.
    good = CURRENT["thomastown"]
    result, kept, _ = _run(tmp_path, "thomastown", CURRENT["thomastown"], good, week="2026-12-06")
    assert kept == [] and result.url.endswith("thomastown-new.pdf")
    # No status row at all.
    results, raw, status, current, pub_root, _ = _setup(tmp_path / "b", "thomastown", CURRENT["thomastown"], good)
    status.write_text(json.dumps({"parishes": {}}))
    assert guard_current_newsletters(results, TARGET, raw, status, current, pub_root) == []


def test_failed_or_stale_results_are_left_to_the_existing_keepers(tmp_path):
    results, raw, status, current, pub_root, _ = _setup(tmp_path, "thomastown", CURRENT["thomastown"], BAD["thomastown"])
    results[0].status = "error"
    assert guard_current_newsletters(results, TARGET, raw, status, current, pub_root) == []


def test_kept_file_is_visible_in_report_and_parish_status(tmp_path):
    result, kept, _ = _run(tmp_path, "thomastown", CURRENT["thomastown"], BAD["thomastown"])
    bucket, entry = _result_to_report_entry(result, tmp_path / "Bulletins" / "current", TARGET)
    assert bucket == "downloaded"
    assert entry["kept_current"]["reason"] == "older_issue"
    assert entry["kept_current"]["rejected_issue_date"] == "2026-03-17"
    report = {"target_date": WEEK, "downloaded": [entry], "failed": [], "html_links": [], "skipped": [], "stale_rejected": []}
    status = build_parish_status(report, parishes_dir=tmp_path / "parishes", consecutive_failures={}, disabled_keys=set())
    row = status["parishes"]["thomastown"]
    assert row["outcome"] == "ok" and row["kept_current"]["reason"] == "older_issue"
    assert status["kept_current_keys"] == ["thomastown"]
    assert "thomastown" not in status["actionable_keys"]


def test_wrong_file_with_no_current_week_file_is_held_not_accepted(tmp_path, monkeypatch):
    """Gate (15/12/2026): with nothing current to fall back on, a file that fails a proof is
    never accepted. It becomes a failure (holding page) and the reason is in the diagnosis.
    (With HARVEST_HOLD_NO_INCUMBENT on; the default is log only, see test_gate_review_fixes.py.)"""
    monkeypatch.setattr("harvester.gate.HARVEST_HOLD_NO_INCUMBENT", True)
    result, kept, _ = _run(tmp_path, "thomastown", CURRENT["thomastown"], BAD["thomastown"], week="2026-12-06")
    assert result.status == "error" and "date_outside_week" in result.error
    assert kept[0]["action"] == "held"
    assert result.diagnosis["gate_held"]["reasons"][0]["code"] == "date_outside_week"


def test_kept_current_record_carries_the_gate_reasons(tmp_path):
    """#746's kept_current is extended, not duplicated: it now lists the gate's evidence."""
    _result, kept, _ = _run(tmp_path, "thomastown", CURRENT["thomastown"], BAD["thomastown"])
    assert kept[0]["reason"] == "older_issue"
    assert kept[0]["reasons"][0]["code"] == "date_outside_week" and "2026-03-17" in kept[0]["reasons"][0]["detail"]


def test_held_file_is_visible_in_report_and_parish_status(tmp_path, monkeypatch):
    monkeypatch.setattr("harvester.gate.HARVEST_HOLD_NO_INCUMBENT", True)
    result, _kept, _ = _run(tmp_path, "thomastown", CURRENT["thomastown"], BAD["thomastown"], week="2026-12-06")
    # The same row generate_report writes for a failed result (harvester/report.py, "failed").
    entry = {"parish": result.key, "display_name": result.display_name, "url": result.url,
             "error": result.error, "diagnosis": result.diagnosis}
    report = {"target_date": WEEK, "downloaded": [], "failed": [entry], "html_links": [], "skipped": [], "stale_rejected": []}
    status = build_parish_status(report, parishes_dir=tmp_path / "parishes", consecutive_failures={}, disabled_keys=set())
    row = status["parishes"]["thomastown"]
    assert row["outcome"] == "failed" and row["diagnosis"]["gate_held"]["reasons"][0]["code"] == "date_outside_week"
    assert status["gate_held_keys"] == ["thomastown"]
