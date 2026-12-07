"""Recall of What's on / Christmas extraction against a hand-read answer key (07/12/2026, Frank).

tests/fixtures/raphoe_truth_2026_12_06.json was written by reading each Raphoe OCR page by hand.
Before the fix: events 24/83 (29%), Christmas times 26/36 (72%). Now: events 78/83, Christmas 36/36.
"""
from __future__ import annotations

import importlib.util
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _load(name):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


rec = _load("measure_raphoe_recall")
es = rec._enrich()
RESULT = rec.measure()


def test_event_recall_stays_high():
    assert RESULT["ev_found"] / RESULT["ev_total"] >= 0.90, RESULT["missed"]


def test_christmas_time_recall_stays_high():
    assert RESULT["xm_found"] / RESULT["xm_total"] >= 0.95, [m for m in RESULT["missed"] if m[1] == "xmas"]


def test_no_junk_events_in_raphoe():
    assert len(RESULT["junk"]) <= 1, RESULT["junk"]


def test_every_raphoe_parish_with_christmas_times_is_on_the_page():
    assert RESULT["xmas_parishes_missing"] == []


def test_date_line_in_next_paragraph_and_month_less_dates():
    html = ("<p>Poultry and Carboot sale will be held in The Railway Inn carpark</p>"
            "<p>Sunday 13th December 11am-2pm. Sellers Fee 10, Everyone Welcome</p>"
            "<p>A Quiz will take place in the Day Centre next Friday night the 11th at 8.30 p.m.</p>")
    got = es.event_items(html, date(2026, 12, 7), 2026)
    assert (date(2026, 12, 13), True) in {(d, "Carboot" in t) for d, t in got}
    assert any(d == date(2026, 12, 11) and "Quiz" in t for d, t in got)


def test_junk_stays_out():
    html = ("<p>Sunday 13th December 9:00am Mary Marley Anniversary Mass</p>"
            "<p>Monday 7th: Gardening Club (11 am)</p>"
            "<p>The next draw will take place on Sunday 20 December, in Dregish.</p>"
            "<p>Annual Church gate collection Saturday 12th and Sunday 13th December.</p>"
            "<p>Priest from India Appeal will speak at Masses next weekend, Sunday 13th December.</p>")
    assert es.event_items(html, date(2026, 12, 7), 2026) == []


def test_venue_first_christmas_schedule():
    html = ("<p>St Columba’s Church, Termon Christmas Eve: 9:00pm Christmas Day: 9:00am "
            "St Brigid’s Church, Golan Christmas Day: 9:30am St Colmcille’s Church, Glendowan Christmas Eve: 9:00pm</p>")
    t = es.christmas_mass_times(html)
    assert "St Columba’s Church, Termon: 9:00pm" in t["eve"] and "St Brigid’s Church, Golan: 9:30am" in t["day"]


def test_find_snippet_and_url():
    plain = "Mass times. Carol Service: Ard Greine Court Carol Service, on Dec 10th in the Church of Ireland"
    snip = es.find_snippet(plain, "Carol Service: Ard Greine Court Carol Service on Dec 10th")
    assert snip.startswith("Carol Service: Ard Greine")
    url = es.jump_url("/parishes/raphoe/x.html", snip, "2026-12-10")
    assert url.startswith("/parishes/raphoe/x.html?find=Carol%20Service") and url.endswith("&d=2026-12-10#panel-ocr")


def test_find_script_added_once(tmp_path):
    d = tmp_path / "parishes" / "raphoe"
    d.mkdir(parents=True)
    page = d / "x.html"
    page.write_text('<html><body><div id="panel-ocr"><div id="ocr-panel"></div></div></body></html>', encoding="utf-8")
    assert es.add_find_script(tmp_path) == 1
    first = page.read_text(encoding="utf-8")
    assert first.count('id="pp-find-highlight"') == 1 and "pp-found" in first
    assert es.add_find_script(tmp_path) == 0
    assert page.read_text(encoding="utf-8") == first
