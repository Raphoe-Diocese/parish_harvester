"""The one gate (harvester/gate.py): three proofs before a file is published (15/12/2026).

The four real failures of 13/12/2026 and four correct current-week newsletters, as short
text fixtures (tests/fixtures/gate_texts.json, cut from the real files; no PDFs).
Each is judged as a PDF with a text layer, the way harvest and deploy see it.
"""
import json
from datetime import date
from pathlib import Path

import fitz
import pytest

from harvester import gate

TARGET = date(2026, 12, 13)
FIXTURES = json.loads((Path(__file__).parent / "fixtures" / "gate_texts.json").read_text(encoding="utf-8"))
BAD = {k: v for k, v in FIXTURES.items() if v["expect"] != "good"}
GOOD = {k: v for k, v in FIXTURES.items() if v["expect"] == "good"}


def _pdf(tmp_path: Path, text: str) -> Path:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_textbox(fitz.Rect(40, 40, 555, 800), text, fontsize=9)
    path = tmp_path / "f.pdf"
    doc.save(path)
    return path


def _judge(tmp_path, fx, *, deploy):
    return gate.judge(key=fx["key"], target=TARGET, pdf=_pdf(tmp_path, fx["text"]), name=fx["name"],
                      diocese_name=fx["diocese_name"], url=fx["url"], deploy=deploy)


@pytest.mark.parametrize("name", sorted(GOOD))
@pytest.mark.parametrize("deploy", [False, True])
def test_correct_current_week_newsletters_are_never_held(tmp_path, name, deploy):
    v = _judge(tmp_path, GOOD[name], deploy=deploy)
    assert v.reasons == [] and not v.held_under("hold")
    assert v.printed_date == "2026-12-13"


@pytest.mark.parametrize("name", ["thomastown_march", "mooncoin_accounts", "sutton_diocesan"])
@pytest.mark.parametrize("deploy", [False, True])
def test_wrong_files_are_held_on_positive_evidence_at_harvest_and_deploy(tmp_path, name, deploy):
    fx = BAD[name]
    v = _judge(tmp_path, fx, deploy=deploy)
    assert v.positive and v.positive[0]["code"] == fx["expect"] or fx["expect"] in {r["code"] for r in v.positive}
    assert v.held_under("publish") and v.held_under("hold")  # held whatever the undated policy


def test_thomastown_reason_is_the_printed_march_date(tmp_path):
    v = _judge(tmp_path, BAD["thomastown_march"], deploy=False)
    assert v.printed_date == "2026-03-17" and "2026-03-17" in v.positive[0]["detail"]


def test_sutton_is_the_diocesan_safeguarding_newsletter_not_its_own(tmp_path):
    v = _judge(tmp_path, BAD["sutton_diocesan"], deploy=False)
    assert [r["code"] for r in v.positive] == ["diocesan_safeguarding_newsletter"]
    assert "NEWSLETTER DECEMBER 2026" in v.positive[0]["evidence"]


def test_mooncoin_is_an_accounts_page(tmp_path):
    # Mooncoin's PDF is a picture: the gate reads the parish -ocr.html text instead.
    fx = BAD["mooncoin_accounts"]
    v = gate.judge(key=fx["key"], target=TARGET, text=fx["text"], name=fx["name"], diocese_name=fx["diocese_name"], deploy=True)
    assert "accounts_page" in {r["code"] for r in v.positive}


def test_undated_issue_has_no_in_week_date_so_it_is_held_by_policy_only(tmp_path):
    """Ballyhale's January text with no dated web address (its real URL is positive evidence now,
    see tests/test_gate_review_fixes.py). Its printed text has no year ("Second Sunday Of Christmas"). At harvest there is no
    positive proof (the never-replace-current rule keeps the 13/12 file, see
    test_gate_never_replace_current). At deploy it cannot prove its week: held under HOLD."""
    fx = BAD["undated_example"]
    assert _judge(tmp_path, fx, deploy=False).reasons == []
    v = _judge(tmp_path, fx, deploy=True)
    assert [r["code"] for r in v.unproven] == ["no_readable_date"] and not v.positive
    assert v.held_under("hold") and not v.held_under("publish")


def test_undated_policy_is_one_named_constant(tmp_path, monkeypatch):
    v = _judge(tmp_path, BAD["undated_example"], deploy=True)
    monkeypatch.setattr(gate, "UNDATED_POLICY", "publish")
    assert not v.held
    monkeypatch.setattr(gate, "UNDATED_POLICY", "hold")
    assert v.held


def test_default_undated_policy_is_publish():
    """15/12/2026: "hold" hid 44 current-week files, 32 of them correct (see gate.py)."""
    assert gate.UNDATED_POLICY == "publish"


@pytest.mark.parametrize("policy,expect_held", [("publish", False), ("hold", True)])
@pytest.mark.parametrize("name", ["undated_example"])
def test_undated_policy_both_settings(tmp_path, monkeypatch, policy, name, expect_held):
    monkeypatch.setattr(gate, "UNDATED_POLICY", policy)
    v = _judge(tmp_path, BAD[name], deploy=True)
    assert v.held is expect_held and v.held_under(policy) is expect_held
    assert _judge(tmp_path, BAD[name], deploy=False).held is False  # harvest time ignores the policy


@pytest.mark.parametrize("policy", ["publish", "hold"])
def test_positive_proof_is_held_under_either_policy(tmp_path, monkeypatch, policy):
    monkeypatch.setattr(gate, "UNDATED_POLICY", policy)
    assert _judge(tmp_path, BAD["thomastown_march"], deploy=True).held


def test_no_readable_text_is_unproven_not_positive(tmp_path):
    fx = GOOD["haroldscross_good"]
    blank = fitz.open()
    blank.new_page()
    path = tmp_path / "blank.pdf"
    blank.save(path)
    v = gate.judge(key=fx["key"], target=TARGET, pdf=path, name=fx["name"], diocese_name=fx["diocese_name"], deploy=True)
    assert [r["code"] for r in v.unproven] == ["no_readable_text"] and not v.positive
    assert gate.judge(key=fx["key"], target=TARGET, pdf=path, name=fx["name"], diocese_name=fx["diocese_name"]).reasons == []


def test_another_parishs_masthead_is_held(tmp_path):
    fx = GOOD["aghaviller_good"]  # a real Aghaviller issue, offered as if it were Kilmacow's
    text = "Parish of Aghaviller Newsletter Third Sunday of Advent 13th December 2026 Mass times and notices for the week."
    v = gate.judge(key="kilmacow", target=TARGET, pdf=_pdf(tmp_path, text), name="Kilmacow", diocese_name=fx["diocese_name"])
    assert [r["code"] for r in v.positive] == ["other_parish"]


def test_the_report_row_carries_the_gate_reasons(tmp_path):
    from harvester.report import _result_to_report_entry  # noqa: F401  (kept_current flows through it)

    fx = BAD["thomastown_march"]
    v = _judge(tmp_path, fx, deploy=False)
    record = v.as_record()
    assert record["held"] and record["reasons"][0]["proof"] == "date"
