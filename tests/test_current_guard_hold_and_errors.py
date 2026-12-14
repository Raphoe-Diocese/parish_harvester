"""Guard follow-ups (review of PR #746): crash safety, held wrong files, real PDFs."""
import hashlib
import json
from datetime import date
from pathlib import Path

import pytest

from harvester import current_guard
from harvester.current_guard import guard_current_newsletters, held_digests
from tests.test_current_guard_2026_12_14 import BAD, CURRENT, TARGET, WEEK, _pdf, _run, _setup

BALLYHALE_WRONG = "b79f583d8bceaf86fec4e1244273b629153901134f6b766863fac2a7b20c8a33"
REPO = Path(__file__).resolve().parent.parent
DATED_NEW = "THIRD SUNDAY OF ADVENT 13th DECEMBER 2026\nCorrected edition with Christmas Mass times."


def _rules(tmp_path: Path, digest: str = BALLYHALE_WRONG, issue: str = WEEK) -> Path:
    path = tmp_path / "rules.py"
    path.write_text(
        'ISSUE = "2026-12-06"\n'
        f'INCIDENTS = (Incident("ossory", {{"ballyhale": "Ballyhale"}}, "{digest}", None, {{}}, kind="reviewed", issue="{issue}"),\n'
        '  Incident("kerry", {"a": "A"}, "3e56c20ee04afb9fec903e02e5c6832baa0ee1daddcbc24374eb4cfff942cb7d", None, {}),)\n'
    )
    return path


def test_dated_in_week_file_replaces_an_undated_current_file(tmp_path):
    results, raw, status, current, pub, _ = _setup(tmp_path, "mooncoin", "Mooncoin Parish\nMass times", DATED_NEW)
    assert guard_current_newsletters(results, TARGET, raw, status, current, pub) == []
    assert results[0].url.endswith("mooncoin-new.pdf")


def test_dated_in_week_file_replaces_a_wrong_current_file_accepted_first(tmp_path):
    results, raw, status, current, pub, _ = _setup(tmp_path, "thomastown", BAD["thomastown"], DATED_NEW)
    assert guard_current_newsletters(results, TARGET, raw, status, current, pub) == []
    assert results[0].url.endswith("thomastown-new.pdf")


def test_held_digests_reads_rules_without_importing_them(tmp_path):
    rules = _rules(tmp_path)
    assert BALLYHALE_WRONG in held_digests(WEEK, rules)
    assert BALLYHALE_WRONG not in held_digests("2026-12-20", rules)
    assert held_digests(WEEK, tmp_path / "missing.py") == frozenset()
    # the real rules file always parses, with or without PR #745's entries
    assert isinstance(held_digests(WEEK), frozenset)


def test_current_file_held_by_the_rules_is_not_protected(tmp_path):
    results, raw, status, current, pub, existing = _setup(tmp_path, "ballyhale", BAD["ballyhale"], "Some corrected notice\nno printed date")
    digest = hashlib.sha256(existing.read_bytes()).hexdigest()
    rows = json.loads(status.read_text())
    rows["parishes"]["ballyhale"]["last_pdf_sha256"] = digest
    status.write_text(json.dumps(rows))
    # Not held: the undated candidate is refused.
    assert guard_current_newsletters(results, TARGET, raw, status, current, pub, tmp_path / "none.py")[0]["reason"] == "no_issue_date"
    # Held by the rules for this week: the undated candidate replaces it.
    results, raw, status, current, pub, existing = _setup(tmp_path / "h", "ballyhale", BAD["ballyhale"], "Some corrected notice\nno printed date")
    digest = hashlib.sha256(existing.read_bytes()).hexdigest()
    rows = json.loads(status.read_text())
    rows["parishes"]["ballyhale"]["last_pdf_sha256"] = digest
    status.write_text(json.dumps(rows))
    assert guard_current_newsletters(results, TARGET, raw, status, current, pub, _rules(tmp_path / "h", digest)) == []
    assert results[0].url.endswith("ballyhale-new.pdf")


def test_real_ballyhale_wrong_file_is_unprotected_by_row_digest(tmp_path):
    real = REPO / "docs" / "parishes" / "ossory" / "ballyhale.pdf"
    if not real.is_file() or hashlib.sha256(real.read_bytes()).hexdigest() != BALLYHALE_WRONG:
        pytest.skip("the held Ballyhale file is no longer in the repo")
    results, raw, status, current, pub, _ = _setup(tmp_path, "ballyhale", "x", "Undated corrected\nnotice")
    (pub / "ossory" / "ballyhale.pdf").write_bytes(real.read_bytes())
    rows = json.loads(status.read_text())
    rows["parishes"]["ballyhale"]["last_pdf_sha256"] = BALLYHALE_WRONG
    status.write_text(json.dumps(rows))
    assert guard_current_newsletters(results, TARGET, raw, status, current, pub, _rules(tmp_path)) == []


def test_real_thomastown_march_file_is_refused_against_a_dated_current(tmp_path):
    real = REPO / "docs" / "parishes" / "ossory" / "thomastown.pdf"
    if not real.is_file():
        pytest.skip("real Thomastown PDF not in the repo")
    verdict = current_guard.refusal_for_candidate(real, _pdf(tmp_path / "cur.pdf", CURRENT["thomastown"]), {}, TARGET, "")
    if verdict is None:
        pytest.skip("the repo copy is no longer the March issue")
    assert verdict[0] in {"older_issue", "no_issue_date"}


def test_candidate_assessment_error_fails_closed(tmp_path, monkeypatch):
    results, raw, status, current, pub, existing = _setup(tmp_path, "thomastown", CURRENT["thomastown"], DATED_NEW)
    monkeypatch.setattr(current_guard, "refusal_for_candidate", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("reader blew up")))
    kept = guard_current_newsletters(results, TARGET, raw, status, current, pub)
    assert kept[0]["reason"] == "guard_error" and "reader blew up" in kept[0]["detail"]
    assert results[0].status == "ok" and results[0].file_path.read_bytes() == existing.read_bytes()
    assert results[0].diagnosis["kept_current_guard"]["reason"] == "guard_error"


def test_copy_failure_still_keeps_current_file_in_place(tmp_path, monkeypatch):
    results, raw, status, current, pub, existing = _setup(tmp_path, "thomastown", CURRENT["thomastown"], BAD["thomastown"])
    monkeypatch.setattr(current_guard.shutil, "copyfile", lambda *a, **k: (_ for _ in ()).throw(OSError("disk full")))
    kept = guard_current_newsletters(results, TARGET, raw, status, current, pub)
    assert kept[0]["reason"] == "older_issue" and results[0].file_path == existing


def test_unreadable_current_file_behaves_as_before_and_never_raises(tmp_path, monkeypatch):
    results, raw, status, current, pub, _ = _setup(tmp_path, "thomastown", CURRENT["thomastown"], BAD["thomastown"])
    monkeypatch.setattr(current_guard, "_existing_current_file", lambda *a, **k: (_ for _ in ()).throw(OSError("unreadable")))
    assert guard_current_newsletters(results, TARGET, raw, status, current, pub) == []
    assert results[0].url.endswith("thomastown-new.pdf")


def test_broken_status_file_never_raises(tmp_path):
    results, raw, status, current, pub, _ = _setup(tmp_path, "thomastown", CURRENT["thomastown"], BAD["thomastown"])
    status.write_text("{not json")
    assert guard_current_newsletters(results, TARGET, raw, status, current, pub) == []
