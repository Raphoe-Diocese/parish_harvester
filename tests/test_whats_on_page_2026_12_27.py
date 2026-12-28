"""The Raphoe "What's on" page shows the saved list; everyone else is shown as before."""
import json
from datetime import date

import pytest

from scripts import enrich_site as es
from scripts import whats_on as w

TODAY = date(2026, 12, 27)
QUIZ = "TABLE QUIZ NIGHT in the hall on Tuesday 29th December 2026 at 9.00."
CRIBS = "Cribs on display in the church. The display will end on 6 January."
BINGO = "Bingo every Tuesday night in the Market Hall at 8.30pm."
OTHER = "Coffee Morning on Wednesday 30th December 2026 at 11am in the parish hall. All welcome."


@pytest.fixture(autouse=True)
def usual_method(monkeypatch):
    """These tests are about the usual method: every other diocese, and Raphoe if its cards cannot be made.
    Raphoe's own cards are tested in test_whats_on_cards_2026_12_28.py."""
    monkeypatch.setattr(es, "CARD_DIOCESES", ())


def _site(root, ardara=(QUIZ, CRIBS, BINGO, OTHER)):
    for folder, key, lines in (("raphoe", "ardara", ardara), ("derry", "derrykey", (OTHER,))):
        (root / "parishes" / folder).mkdir(parents=True, exist_ok=True)
        (root / "parishes" / folder / f"{key}-ocr.html").write_text(
            "".join(f"<p>{line}</p>" for line in lines), encoding="utf-8")


def _status(week="2026-12-27"):
    return {"parishes": {
        key: {"outcome": "ok", "display_name": key.title(), "diocese": diocese, "last_pdf_week": when}
        for key, diocese, when in (("ardara", "Raphoe Diocese", week), ("derrykey", "Derry Diocese", "2026-12-27"))}}


def _picked(tmp_path, monkeypatch):
    directory = tmp_path / "picked"
    directory.mkdir()
    source = lambda line: [{"parish": "ardara", "newsletter": "2026-12-27", "lines": [line]}]
    (directory / "raphoe.json").write_text(json.dumps({
        "schema_version": 1, "diocese": "raphoe", "newsletters": {"ardara": "2026-12-27"},
        "events": [{"date": "2026-12-29", "sources": source(QUIZ)},
                   {"date": "2026-12-27", "until": "2027-01-06", "sources": source(CRIBS)},
                   {"weekly": ["tuesday"], "sources": source(BINGO)}]}), encoding="utf-8")
    monkeypatch.setattr(es, "WHATS_ON_DIR", directory)
    return directory


def _raphoe(site, today=TODAY, week="2026-12-27"):
    es.build_events(site, _status(week), today)
    return (site / "events/raphoe/index.html").read_text(), (site / "events/raphoe/broadcast/index.html").read_text()


def test_saved_list_is_shown_with_weekly_heading_and_sources(tmp_path, monkeypatch):
    _picked(tmp_path, monkeypatch)
    _site(tmp_path / "site")
    page, broadcast = _raphoe(tmp_path / "site")
    for text in (page, broadcast):
        assert "TABLE QUIZ" in text and "Cribs on display" in text and "Every week" in text
        assert text.index("Every week") < text.index("Bingo every Tuesday")
        assert "Coffee Morning" not in text  # the saved list replaces the usual picking
        assert "/parishes/raphoe/ardara-ocr.html" in text


def test_past_items_drop_off_by_date(tmp_path, monkeypatch):
    _picked(tmp_path, monkeypatch)
    _site(tmp_path / "site")
    page, _ = _raphoe(tmp_path / "site", date(2026, 12, 30))
    assert "TABLE QUIZ" not in page and "Wednesday 30/12/2026" in page and "Bingo" in page
    page, _ = _raphoe(tmp_path / "site", date(2027, 1, 7), "2026-12-27")
    assert "Cribs on display" not in page


def test_newer_newsletter_uses_the_usual_method(tmp_path, monkeypatch):
    _picked(tmp_path, monkeypatch)
    _site(tmp_path / "site")
    page, _ = _raphoe(tmp_path / "site", week="2027-01-03")
    assert "Coffee Morning" in page and "Every week" not in page


def test_changed_words_use_the_usual_method(tmp_path, monkeypatch):
    _picked(tmp_path, monkeypatch)
    _site(tmp_path / "site", ardara=(OTHER,))
    page, _ = _raphoe(tmp_path / "site")
    assert "Coffee Morning" in page and "TABLE QUIZ" not in page


def test_other_dioceses_are_byte_identical(tmp_path, monkeypatch):
    def pages(name, directory):
        monkeypatch.setattr(es, "WHATS_ON_DIR", directory)
        _site(tmp_path / name)
        es.build_events(tmp_path / name, _status(), TODAY)
        return {str(p.relative_to(tmp_path / name)): p.read_bytes()
                for p in (tmp_path / name).rglob("*.html") if "raphoe" not in p.parts and p.name != "ardara-ocr.html"}

    without = pages("a", tmp_path / "none")
    with_list = pages("b", _picked(tmp_path, monkeypatch))
    assert "events/derry/index.html" in without and without == with_list


def test_owner_rules():
    for text in ("Alcoholics Anonymous AA Local Meetings: Sundays", "Al-Anon: Local meetings",
                 "Bereavement Support Group meets Monday", "Parents’ Liturgy Group meets Thursday 7th January",
                 "LOTTO RESULTS. This week's numbers are 05", "Next draw will take place on Friday",
                 "Men's Rosary at the Market Square",
                 "Join our choir for Christmas Masses, practices on Wednesday"):
        assert w.owner_leaves_out(text, TODAY), text
    for text in (QUIZ, CRIBS, BINGO, "Groups in the Pastoral Centre start back", "Raffle and table quiz"):
        assert not w.owner_leaves_out(text, TODAY), text
    assert not w.owner_leaves_out("Choir practice for Christmas Masses", date(2026, 12, 9))


def test_the_committed_list_keeps_the_owner_rules():
    data = json.loads((es.WHATS_ON_DIR / "raphoe.json").read_text(encoding="utf-8"))
    for event in data["events"]:
        for source in event["sources"]:
            assert source["newsletter"] == data["newsletters"][source["parish"]]
            assert not w.owner_leaves_out(" ".join(source["lines"]), TODAY)
