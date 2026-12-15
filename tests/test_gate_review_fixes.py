"""Opus review fixes for the one gate (15/12/2026): B1 B2 S1 S2 S4, Fable's F1-F4."""
import json
from datetime import date
from pathlib import Path

import pytest

from harvester import bulletin_freshness as bf
from harvester import gate
from harvester.fetcher import FetchResult
from harvester.gate import guard_current_newsletters, refusal_for_candidate
from harvester.parish_status import build_parish_status
from harvester.report import _result_to_report_entry
from scripts import withhold_misfiled_kerry as w
from tests.test_gate import BAD, FIXTURES, GOOD, TARGET, _judge, _pdf
from tests.test_gate_deploy import WEEK, _site
from tests.test_gate_never_replace_current import BAD as BADTXT, CURRENT, _run, _setup
from tests.test_gate_never_replace_current import WEEK as WEEKISO

REPO = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------- B1 Donore Avenue

def test_donore_avenue_is_a_good_case_and_is_not_held_by_its_collection_line(tmp_path):
    assert "donoreavenue_good" in GOOD
    assert "Collections for Sunday 6 December 2026" in GOOD["donoreavenue_good"]["text"]
    for deploy in (False, True):
        fx = dict(GOOD["donoreavenue_good"], url="")  # the text alone, not the ?bulletin_date= in its web address
        v = gate.judge(key=fx["key"], target=TARGET, pdf=_pdf(tmp_path, fx["text"]), name=fx["name"],
                       diocese_name=fx["diocese_name"], url="", deploy=False)
        assert v.positive == []
        v = gate.judge(key=fx["key"], target=TARGET, text=fx["text"], name=fx["name"],
                       diocese_name=fx["diocese_name"], url="", deploy=deploy)
        assert v.positive == []
    assert bf.old_issue_from_pages([GOOD["donoreavenue_good"]["text"]], TARGET) is None


def test_collection_dates_are_not_issue_dates():
    front = "St Teresa's Parish\nCollections for Sunday 6 December 2026\nFirst Collection: 60"
    assert "6 December" not in bf.strip_collection_phrases(front)
    assert bf.old_issue_from_pages([front], TARGET) is None
    for phrase in ("Collections from Sunday 6 December 2026", "Collection last Sunday 6 December 2026"):
        assert bf.old_issue_from_pages([f"Parish\n{phrase}"], TARGET) is None
    # a real issue date on another line still counts
    assert bf.old_issue_from_pages(["Newsletter Sunday 29th November 2026\nCollections for Sunday 6 December 2026"], TARGET) == date(2026, 11, 29)


def test_front_page_naming_the_target_sundays_title_is_never_held_on_date():
    # No printed date, only the date recorded at harvest (06/12): the Gaudete title wins.
    recorded = date(2026, 12, 6)
    assert bf.old_issue_from_pages(["Parish\nSecond Sunday of Advent"], TARGET, recorded) == recorded
    assert bf.old_issue_from_pages(["Parish\nThird Sunday of Advent"], TARGET, recorded) is None
    assert bf.old_issue_from_pages(["Parish\nGaudete Sunday - THIRD SUNDAY OF ADVENT"], TARGET, recorded) is None
    assert bf.front_names_target_sunday("Third Sunday of Advent", TARGET)
    assert not bf.front_names_target_sunday("Next Sunday is the Third Sunday of Advent", TARGET)
    assert not bf.front_names_target_sunday("Second Sunday of Advent", TARGET)
    # 22nd must not count as 2nd (18/01/2026 is the 2nd Sunday in Ordinary Time)
    assert bf.front_names_target_sunday("2nd Sunday in Ordinary Time", date(2026, 1, 18))
    assert not bf.front_names_target_sunday("22nd Sunday in Ordinary Time", date(2026, 1, 18))


def test_a_paper_with_a_printed_old_date_is_not_rescued_by_next_sundays_title():
    """Newtownforbes (6th December2026) lists Third Sunday of Advent intentions: still old."""
    front = "Fr Jude Bistu 6th December2026\nTHIRD SUNDAY OF ADVENT Mass Intentions Sat 12th Dec"
    assert bf.old_issue_from_pages([front], TARGET) == date(2026, 12, 6)


def test_gate_texts_comment_no_longer_says_all_five_extra_holds_are_wrong():
    src = (REPO / "harvester" / "gate.py").read_text(encoding="utf-8")
    assert "all 5 are wrong" not in src and "FALSE hold (donoreavenue" in src


# ---------------------------------------------------------------- B2 an error never stops the deploy

def test_date_reader_error_publishes_that_parish_and_never_stops_the_deploy(tmp_path, monkeypatch, capsys):
    site, status = _site(tmp_path, {"thomastown": ("ossory", BAD["thomastown_march"]),
                                    "rathdowney": ("ossory", GOOD["rathdowney_good"])})

    def boom(*a, **k):
        raise RuntimeError("date reader blew up")

    monkeypatch.setattr(bf, "issue_date_from_pages", boom)
    held = w.apply(site, status)  # the whole deploy-time entry point
    out = capsys.readouterr().out
    assert held == set()
    assert out.count("::warning::gate could not judge") == 2 and "date reader blew up" in out
    for key in ("thomastown", "rathdowney"):
        assert (site / "parishes" / "ossory" / f"{key}.pdf").is_file()
        assert status["parishes"][key]["outcome"] == "ok"


def test_a_failing_gate_still_applies_the_reviewed_incident_holds(tmp_path, monkeypatch, capsys):
    site, status = _site(tmp_path, {"rathdowney": ("ossory", GOOD["rathdowney_good"])})
    monkeypatch.setattr(w, "INCIDENTS", (object(),))
    monkeypatch.setattr(w, "OLD_INCIDENTS", ())
    monkeypatch.setattr(w, "EARLY_INCIDENTS", ())
    monkeypatch.setattr(w, "REVIEWED", ())
    monkeypatch.setattr(w, "apply_incident", lambda s, st, inc: {"reviewed_key"})
    monkeypatch.setattr(w, "apply_gate", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("gate down")))
    assert w.apply(site, status) == {"reviewed_key"}
    assert "::warning::the gate failed" in capsys.readouterr().out


# ---------------------------------------------------------------- S1 week filter and circuit breaker

def test_gate_judges_only_rows_for_the_target_week(tmp_path):
    site, status = _site(tmp_path, {"thomastown": ("ossory", BAD["thomastown_march"]),
                                    "rathdowney": ("ossory", GOOD["rathdowney_good"])})
    status["target_date"] = "2026-12-20"  # files are one week behind the status (mid-harvest)
    assert set(w.gate_verdicts(site, status)) == set()
    assert w.apply_gate(site, status) == set()
    status["target_date"] = WEEK
    assert set(w.gate_verdicts(site, status)) == {"thomastown", "rathdowney"}


def test_circuit_breaker_holds_only_positive_non_date_reasons_and_raises_an_error(tmp_path, capsys):
    files = {f"wrongweek{i}": ("ossory", BAD["thomastown_march"]) for i in range(gate.MAX_DEPLOY_HOLDS)}
    files["sutton"] = ("dublin", BAD["sutton_diocesan"])  # 16 holds: one is not a date reason
    files["rathdowney"] = ("ossory", GOOD["rathdowney_good"])
    site, status = _site(tmp_path, files)
    held = w.apply_gate(site, status)
    out = capsys.readouterr().out
    assert held == {"sutton"}
    assert "::error::gate would hold 16 parish files" in out
    assert (site / "parishes" / "ossory" / "wrongweek0.pdf").is_file()  # a date-only hold is published
    assert not (site / "parishes" / "dublin" / "sutton.pdf").exists()
    assert status["parishes"]["sutton"]["held_by_gate"]["reasons"][0]["code"] == "diocesan_safeguarding_newsletter"
    assert "held_by_gate" not in status["parishes"]["wrongweek0"]


def test_at_the_cap_everything_is_still_held(tmp_path, capsys):
    files = {f"wrongweek{i}": ("ossory", BAD["thomastown_march"]) for i in range(gate.MAX_DEPLOY_HOLDS)}
    site, status = _site(tmp_path, files)
    assert len(w.apply_gate(site, status)) == gate.MAX_DEPLOY_HOLDS
    assert "::error::" not in capsys.readouterr().out


# ---------------------------------------------------------------- S2 old files prove themselves old

def _status_row(key):
    return json.loads((REPO / "parishes" / "parish_status.json").read_text(encoding="utf-8"))["parishes"][key]


@pytest.mark.parametrize("deploy", [False, True])
def test_ballyhale_real_url_is_an_old_upload_even_with_no_text(tmp_path, deploy):
    url = _status_row("ballyhale")["url"]
    assert "/wp-content/uploads/2025/01/" in url
    fx = FIXTURES["ballyhale_jan2025"]
    v = gate.judge(key="ballyhale", target=TARGET, text=fx["text"], name="Ballyhale", diocese_name=fx["diocese_name"], url=url, deploy=deploy)
    assert [r["code"] for r in v.positive] == ["date_outside_week"] and "01/2025" in v.positive[0]["detail"]
    v = gate.judge(key="ballyhale", target=TARGET, text="", name="Ballyhale", diocese_name=fx["diocese_name"], url=url, deploy=deploy)
    assert [r["code"] for r in v.positive] == ["date_outside_week"]  # image-only file: the web address still proves it


def test_upload_path_dates():
    assert gate.upload_path_date("https://x.ie/wp-content/uploads/2026/12/a.pdf", TARGET) is None
    assert gate.upload_path_date("https://x.ie/wp-content/uploads/2026/10/a.pdf", TARGET) is None  # 43 days: within 60
    assert gate.upload_path_date("https://x.ie/wp-content/uploads/2026/09/a.pdf", TARGET) == date(2026, 9, 30)
    assert gate.upload_path_date("https://x.ie/wp-content/uploads/2025/12/a.pdf", TARGET) == date(2025, 12, 31)
    assert gate.upload_path_date("https://x.ie/files/a.pdf", TARGET) is None


def test_an_in_week_printed_date_beats_an_old_upload_folder(tmp_path):
    fx = GOOD["ayrfield_good"]
    v = gate.judge(key="ayrfield", target=TARGET, pdf=_pdf(tmp_path, fx["text"]), name=fx["name"], diocese_name=fx["diocese_name"],
                   url="https://x.ie/wp-content/uploads/2025/01/old-folder.pdf", deploy=True)
    assert v.positive == [] and v.printed_date == "2026-12-13"


def test_a_clearly_printed_old_date_is_positive_however_old(tmp_path):
    antrim = "St Patrick's Parish Antrim\nNewsletter Sunday 12 November 2017\nMass times and notices"
    assert bf.old_issue_from_pages([antrim], TARGET) == date(2017, 11, 12)
    v = gate.judge(key="antrim", target=TARGET, pdf=_pdf(tmp_path, antrim), name="Antrim", diocese_name="Down and Connor Diocese")
    assert v.printed_date == "2017-11-12" and v.positive[0]["code"] == "date_outside_week"
    # a date merely recorded at harvest is still ignored when implausibly old
    assert bf.old_issue_from_pages(["Parish news"], TARGET, date(2012, 10, 7)) is None


# ---------------------------------------------------------------- S4 one date decision

def test_harvest_refusal_uses_the_verdict_date_and_does_not_read_the_date_again(tmp_path, monkeypatch):
    from tests.test_gate_never_replace_current import _pdf as writer

    cand = writer(tmp_path / "cand.pdf", BADTXT["thomastown"])
    existing = writer(tmp_path / "cur.pdf", CURRENT["thomastown"])
    verdict = gate.judge(key="thomastown", target=TARGET, pdf=cand)
    seen = []
    real = bf.saved_bulletin_issue_date

    def spy(path, *a, **k):
        seen.append(Path(path).name)
        return real(path, *a, **k)

    monkeypatch.setattr(bf, "saved_bulletin_issue_date", spy)
    monkeypatch.setattr(bf, "old_issue_for_mega", lambda *a, **k: (_ for _ in ()).throw(AssertionError("date read twice")))
    refusal = refusal_for_candidate(cand, existing, {}, TARGET, "", verdict)
    assert refusal[0] == "older_issue" and refusal[2] == date(2026, 3, 17)
    assert "cand.pdf" not in seen


# ---------------------------------------------------------------- F1 an undated incumbent does not block

def test_undated_incumbent_does_not_block_an_in_week_candidate_but_still_blocks_an_undated_one(tmp_path):
    undated_current = "Mooncoin Parish\nMass times and notices this week"
    results, raw, status, current, pub, _ = _setup(tmp_path / "a", "mooncoin", undated_current,
                                                   "THIRD SUNDAY OF ADVENT 13th DECEMBER 2026\nCorrected edition with Christmas Mass times.")
    assert guard_current_newsletters(results, TARGET, raw, status, current, pub) == []
    assert results[0].url.endswith("mooncoin-new.pdf")
    kept = _run(tmp_path / "b", "mooncoin", undated_current, "Mooncoin Parish\nMass times, other notices")[1]
    assert kept and kept[0]["reason"] == "no_issue_date"


def test_dated_incumbent_stays_protected_from_an_older_candidate(tmp_path):
    _result, kept, _ = _run(tmp_path, "thomastown", CURRENT["thomastown"], BADTXT["thomastown"])
    assert kept[0]["action"] == "kept_current" and kept[0]["reason"] == "older_issue"


# ---------------------------------------------------------------- F2 log only at harvest, F3 proof copy

def test_default_is_log_only_for_held_no_incumbent():
    assert gate.HARVEST_HOLD_NO_INCUMBENT is False


def test_log_only_records_the_reason_in_report_and_parish_status_and_does_not_hold(tmp_path):
    result, kept, _ = _run(tmp_path, "thomastown", CURRENT["thomastown"], BADTXT["thomastown"], week="2026-12-06")
    assert result.status == "ok" and result.url.endswith("thomastown-new.pdf")
    assert kept[0]["action"] == "would_hold_log_only" and kept[0]["reason"] == "date_outside_week"
    assert not (tmp_path / "raw" / "_rejected_by_guard").exists()
    bucket, entry = _result_to_report_entry(result, tmp_path / "Bulletins" / "current", TARGET)
    assert bucket == "downloaded" and entry["gate_would_hold"]["reasons"][0]["code"] == "date_outside_week"
    report = {"target_date": WEEKISO, "downloaded": [entry], "failed": [], "html_links": [], "skipped": [], "stale_rejected": []}
    status = build_parish_status(report, parishes_dir=tmp_path / "parishes", consecutive_failures={}, disabled_keys=set())
    row = status["parishes"]["thomastown"]
    assert row["outcome"] == "ok" and row["gate_would_hold"]["log_only"] is True


def test_held_file_is_copied_to_rejected_by_guard_when_the_rule_is_on(tmp_path, monkeypatch):
    monkeypatch.setattr(gate, "HARVEST_HOLD_NO_INCUMBENT", True)
    result, kept, _ = _run(tmp_path, "thomastown", CURRENT["thomastown"], BADTXT["thomastown"], week="2026-12-06")
    assert result.status == "error" and kept[0]["action"] == "held"
    assert (tmp_path / "raw" / "_rejected_by_guard" / "thomastown.pdf").is_file()


# ---------------------------------------------------------------- F4 gold set

GOLD = json.loads((Path(__file__).parent / "fixtures" / "gate_gold.json").read_text(encoding="utf-8"))


def test_gold_set_is_the_agreed_size_and_text_only():
    kinds = [c["kind"] for c in GOLD]
    assert kinds.count("must_pass") == 50 and kinds.count("must_hold") == 4
    assert {c["key"] for c in GOLD if c["kind"] == "must_hold"} == {"thomastown", "mooncoin", "killeeshil", "newtownforbes"}
    assert sum(c["audit_class"] == "CLEAN" for c in GOLD if c["kind"] == "must_pass") == 40
    assert sum(c["audit_class"] == "RULES_ONLY" for c in GOLD if c["kind"] == "must_pass") == 10
    assert (Path(__file__).parent / "fixtures" / "gate_gold.json").stat().st_size < 1_000_000


def test_gold_set_no_false_holds_and_every_must_hold_is_held():
    false_holds, missed = [], []
    for c in GOLD:
        v = gate.judge(key=c["key"], target=TARGET, text=c["text"], name=c["name"], diocese_name=c["diocese_name"],
                       url=c["url"], deploy=True)
        held = v.held_under(gate.UNDATED_POLICY)
        if c["kind"] == "must_pass" and held:
            false_holds.append((c["key"], [r["code"] for r in v.reasons]))
        if c["kind"] == "must_hold" and not held:
            missed.append(c["key"])
    assert false_holds == [] and missed == []
