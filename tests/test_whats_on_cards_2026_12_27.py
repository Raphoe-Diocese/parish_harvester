"""PREVIEW card layout for the Raphoe "What's on" page (scripts/whats_on_page.py)."""
import json
import re
from datetime import date
from pathlib import Path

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
    assert sum(bool(row["numbers"]) for row in DATA["lotto"]) == 4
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
