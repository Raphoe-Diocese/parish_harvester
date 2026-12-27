"""PREVIEW card layout for the Raphoe "What's on" page (scripts/whats_on_page.py)."""
import json
import re
from datetime import date
from pathlib import Path

import pytest

from scripts import enrich_site as es
from scripts import whats_on_page as page

ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2026, 12, 27)
DATA = json.loads((es.WHATS_ON_DIR / page.FILE_NAME).read_text(encoding="utf-8"))


def _status():
    return {"parishes": {
        key: {"outcome": "ok", "display_name": key, "diocese": "Raphoe Diocese",
              "last_pdf_week": "2026-12-27", "bulletin_date_uk": date.fromisoformat(day).strftime("%d/%m/%Y")}
        for key, day in DATA["newsletters"].items()}}


def _copy_of_newsletters(site):
    (site / "parishes" / "raphoe").mkdir(parents=True)
    for key in DATA["newsletters"]:
        name = f"parishes/raphoe/{key}-ocr.html"
        (site / name).write_bytes((ROOT / "docs" / name).read_bytes())
    return _status()


def test_words_are_copied_and_labels_are_printed_in_them(tmp_path):
    _copy_of_newsletters(tmp_path)
    for row in DATA["cards"] + DATA["lotto"]:
        for source in row["sources"]:
            text = (tmp_path / f"parishes/raphoe/{source['parish']}-ocr.html").read_text(encoding="utf-8")
            printed = es._paragraphs(text, fix=False)
            assert all(line in printed for line in source["lines"])
        for field in ("heading", "time", "place", "club"):
            assert (not row.get(field) or row[field] == row.get("pdf_heading")
                    or page.printed(row[field], row)), row[field]


def test_lotto_numbers_are_printed_in_the_newsletter_and_name_no_winners(tmp_path):
    es.build_events(tmp_path, _copy_of_newsletters(tmp_path), TODAY)
    assert len(DATA["lotto"]) == 4 and all(row["numbers"] for row in DATA["lotto"])
    box = (tmp_path / "events/raphoe/index.html").read_text(encoding="utf-8").split('<aside class="wo-lotto">')[1]
    box = box.split("</aside>")[0]
    for row in DATA["lotto"]:
        key = row["sources"][0]["parish"]
        text = " ".join(es._paragraphs((tmp_path / f"parishes/raphoe/{key}-ocr.html").read_text(encoding="utf-8"), fix=False))
        for field in page.LOTTO_PRINTED:
            assert row[field] in text and row[field] in " ".join(row["sources"][0]["lines"])
        assert row["numbers"] in box
    for name in ("Donnell", "Britton", "Shane Boyle", "Groddy", "Teish", "McGlynn", "Noeline"):
        assert name not in box


def test_links_that_leave_the_site_open_in_a_new_tab(tmp_path):
    out = page.outside_links_in_new_tab(
        '<a href="https://example.org/x" rel="nofollow">a</a><a href="//www.parishpress.net/">b</a>'
        '<a href="https://www.parishpress.ie/events/">c</a><a href="/parishes/x.html">d</a><a href="#top">e</a>')
    assert out == ('<a href="https://example.org/x" target="_blank" rel="noopener">a</a>'
                   '<a href="//www.parishpress.net/" target="_blank" rel="noopener">b</a>'
                   '<a href="https://www.parishpress.ie/events/">c</a><a href="/parishes/x.html">d</a><a href="#top">e</a>')
    es.build_events(tmp_path, _copy_of_newsletters(tmp_path), TODAY)
    shown = (tmp_path / "events/raphoe/index.html").read_text(encoding="utf-8")
    assert page.outside_links_in_new_tab(shown) == shown


def test_no_aa_or_al_anon():
    assert not re.search(r"\bAl-Anon\b|Alcoholics Anonymous|\bAA\b", json.dumps(DATA))


def test_past_items_drop_off():
    quiz = {"date": "2026-12-29"}
    assert page.when(quiz, date(2026, 12, 29)) and page.when(quiz, date(2026, 12, 30)) is None
    holy_hours = {"dates": ["2026-12-30", "2027-01-01"]}
    assert page.when(holy_hours, date(2026, 12, 31))[0] == date(2027, 1, 1)
    assert page.when(holy_hours, date(2027, 1, 2)) is None
    assert page.when({"date": "2026-12-27", "until": "2027-01-06"}, date(2027, 1, 7)) is None


def test_page_has_filters_cards_and_lotto(tmp_path):
    es.build_events(tmp_path, _copy_of_newsletters(tmp_path), TODAY)
    shown = (tmp_path / "events/raphoe/index.html").read_text(encoding="utf-8")
    assert re.findall(r'<button type="button" data-group="(\w+)"', shown) == ["all", "community", "church", "trips"]
    assert shown.count('<details class="wo-card"') > 40
    assert "Adoration and prayer" in shown and shown.count(">Graveyard Services<") == 1
    assert "resumes Monday 4th January" in shown and 'id="pp-share-here"' in shown
    assert "Every week" in shown and "Lotto and club draws" in shown
    assert '<div class="wo-filters" role="group" aria-label="Show" hidden>' in shown  # no script, no dead buttons
    broadcast = (tmp_path / "events/raphoe/broadcast/index.html").read_text(encoding="utf-8")
    assert "wo-card" not in broadcast


def test_a_button_with_nothing_behind_it_is_not_shown():
    covered = {"an": ({"name": "A", "href": "/a", "date_uk": "27/12/2026"}, None, "")}
    data = {"cards": [{"group": "church", "heading": "H", "date": "2026-12-28",
                       "sources": [{"parish": "an", "lines": ["H 1"]}]}], "lotto": []}
    out = page.body(data, covered, [], TODAY, "")
    assert 'data-group="church"' in out and 'data-group="trips"' not in out


def _card(**changes):
    card = {"group": "church", "heading": "H", "date": "2026-12-28",
            "sources": [{"parish": "ardara", "newsletter": DATA["newsletters"].get("ardara", "2026-12-20"), "lines": ["H"]}]}
    card.update(changes)
    return {k: v for k, v in card.items() if v is not None}


def _file(**changes):
    data = {"schema_version": 1, "newsletters": DATA["newsletters"], "cards": [_card()], "lotto": []}
    data.update(changes)
    return json.dumps({k: v for k, v in data.items() if v is not None})


@pytest.mark.parametrize("text", [
    "[]", '{"schema_version": 1}', "not json", "null",
    _file(lotto=None), _file(cards=[_card(date="28/12/2026")]), _file(cards=[_card(heading=None)]),
    _file(cards=[_card(group=None)]), _file(cards=["x"]), _file(cards=[_card(sources=None)]),
])
def test_a_bad_list_falls_back_to_the_old_layout(tmp_path, monkeypatch, capsys, text):
    lists = tmp_path / "lists"
    lists.mkdir()
    (lists / page.FILE_NAME).write_text(text, encoding="utf-8")
    (lists / "raphoe.json").write_bytes((es.WHATS_ON_DIR / "raphoe.json").read_bytes())
    monkeypatch.setattr(es, "WHATS_ON_DIR", lists)
    site = tmp_path / "site"
    es.build_events(site, _copy_of_newsletters(site), TODAY)
    shown = (site / "events/raphoe/index.html").read_text(encoding="utf-8")
    assert "wo-card" not in shown and "Every week" in shown
    assert "::warning::What's on" in capsys.readouterr().out


def test_weekly_rows_with_a_cancellation_say_so():
    for card in DATA["cards"]:
        words = " ".join(line for s in card["sources"] for line in s["lines"])
        if "weekly" in card and re.search(r"\bno (?:eucharistic )?adoration", words, re.I) and "funeral" not in words:
            assert card.get("off") or card.get("from"), card["heading"]
    frosses = {"weekly": ["tuesday"], "off": ["2026-12-29"]}
    assert page.when(frosses, TODAY)[1] == "Tuesdays, not Tue 29 Dec"
    assert page.when(frosses, date(2026, 12, 30))[1] == "Tuesdays"
    assert page.when({"weekly": [], "from": "2027-01-04"}, date(2027, 1, 5))[1] == "Resumed Mon 4 Jan"


def test_a_time_printed_for_one_week_is_not_shown_as_the_usual_time():
    card = next(c for c in DATA["cards"] if c.get("time_on"))
    assert page._time(card, TODAY) == "on Wed 6 Jan 10am – 7pm (earlier finishing time that week)"
    assert page._time(card, date(2027, 1, 7)) == ""


def test_a_jackpot_for_a_week_gone_by_is_not_shown():
    this = {"jackpot": "This weeks jackpot €4400"}
    assert page._jackpot(this, "2026-12-20", date(2026, 12, 26)) and not page._jackpot(this, "2026-12-20", TODAY)
    following = {"jackpot": "The jackpot next week is €10,000", "drawn_on": "2026-12-08"}
    assert not page._jackpot(following, "2026-12-20", TODAY)
    assert page._jackpot({"jackpot": "jackpot €13,360"}, "2026-12-20", TODAY)


def test_a_parish_with_no_card_keeps_its_usual_items(tmp_path, monkeypatch):
    lists = tmp_path / "lists"
    lists.mkdir()
    kept = dict(DATA, cards=[c for c in DATA["cards"]
                             if all(s["parish"] != "newtownkilleaparish" for s in c["sources"])])
    (lists / page.FILE_NAME).write_text(json.dumps(kept), encoding="utf-8")
    (lists / "raphoe.json").write_bytes((es.WHATS_ON_DIR / "raphoe.json").read_bytes())
    monkeypatch.setattr(es, "WHATS_ON_DIR", lists)
    site = tmp_path / "site"
    es.build_events(site, _copy_of_newsletters(site), TODAY)
    assert "Family Carers Ireland" in (site / "events/raphoe/index.html").read_text(encoding="utf-8")
