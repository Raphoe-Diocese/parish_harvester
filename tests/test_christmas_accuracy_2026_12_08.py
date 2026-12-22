"""Accuracy rules for Christmas times and events (Frank 08/12/2026): nothing uncertain is shown."""
import html
import importlib.util
import json
import re
import sys
from datetime import date
from pathlib import Path

import pytest
from scripts.mass_times_page import CARE_MORE, CARE_TEXT  # noqa: E402
from tests.mass_page import seen  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


es = _load("enrich_site")
audit = _load("audit_christmas_events")
TODAY = date(2026, 12, 8)


def _site(tmp_path, ocr, row=None, key="ballyroan"):
    folder = tmp_path / "parishes" / "achonry"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{key}-ocr.html").write_text(ocr)
    (folder / f"{key}.html").write_text("<html><head></head><body></body></html>")
    (tmp_path / "index.html").write_text("<html><head></head><body></body></html>")
    row = {"outcome": "ok", "display_name": "Ballyroan", "diocese": "Achonry Diocese",
           "bulletin_date_uk": "06/12/2026", **(row or {})}
    return tmp_path, {"parishes": {key: row}}


GOOD = ("<p>Christmas Masses 2026</p><p>Christmas Eve: St Mary's Church 6pm &amp; 9pm</p>"
        "<p>Christmas Day: St Mary's Church 10am</p>")


def test_recent_cutoff_is_two_sundays():
    assert es.recent_cutoff(date(2026, 12, 8)) == date(2026, 11, 29)
    assert es.recent_cutoff(date(2026, 12, 13)) == date(2026, 12, 6)  # a Sunday counts as the latest


def test_clear_line_is_shown_with_date_and_link(tmp_path):
    site, status = _site(tmp_path, GOOD)
    es.build_christmas(site, status, TODAY)
    page = (site / "christmas" / "achonry" / "index.html").read_text()
    assert CARE_TEXT in page and CARE_MORE in page
    assert "From the newsletter of 06/12/2026" in page
    assert [line.rsplit(", ", 1)[1] for line in seen(page)[:2]] == ["6pm", "9pm"]
    broadcast = (site / "christmas" / "achonry" / "broadcast" / "index.html").read_text()
    assert "noindex" in broadcast and "Copy all as plain text" in broadcast
    assert "Christmas Mass times — Achonry — for broadcast and print" in broadcast


def test_stale_newsletter_is_not_shown(tmp_path):
    site, status = _site(tmp_path, GOOD, {"bulletin_date_uk": "15/11/2026"})
    data = es.christmas_entries(site, status, TODAY, link=False)
    assert not data["by_diocese"] and "older than" in data["review"][0]["whole"]


@pytest.mark.parametrize("ocr", [
    "<p>Christmas Eve: St Mary's Church 9.30</p>",                       # no am/pm
    "<p>Christmas Masses</p><p>Christmas Eve: Confessions 10am to 12 noon</p>",
    "<p>Christmas Masses</p><p>Wednesday 24th December: St Mary's Church 6pm</p>",  # last year's weekday
    "<p>Christmas Masses 2025</p><p>Christmas Eve: St Mary's Church 6pm</p>",       # wrong year
    "<p>Christmas Masses</p><p>Christmas Day: St Mary's Church 9pm</p>",            # evening on Christmas Day
])
def test_uncertain_lines_are_held_back_not_shown(tmp_path, ocr):
    site, status = _site(tmp_path, ocr)
    data = es.christmas_entries(site, status, TODAY, link=False)
    shown = [ln for v in data["by_diocese"].values() for e in v for ls in e["times"].values() for ln in ls]
    assert shown == []


def test_spaced_ocr_time_is_not_repaired_on_the_public_list(tmp_path):
    site, status = _site(tmp_path, "<p>Christmas Masses</p><p>Christmas Eve: St Mary's Church 6 .3 0 pm</p>")
    data = es.christmas_entries(site, status, TODAY, link=False)
    shown = [ln for v in data["by_diocese"].values() for e in v for ls in e["times"].values() for ln in ls]
    assert shown == []


def test_one_day_is_all_or_nothing(tmp_path):
    ocr = "<p>Christmas Masses</p><p>Christmas Eve: St Mary's Church 6pm, Our Lady's Church 9.30</p>"
    site, status = _site(tmp_path, ocr)
    data = es.christmas_entries(site, status, TODAY, link=False)
    assert not data["by_diocese"]


def test_same_newsletter_under_two_parishes_is_held(tmp_path):
    site, status = _site(tmp_path, GOOD * 6)
    (site / "parishes" / "achonry" / "other-ocr.html").write_text(GOOD * 6)
    status["parishes"]["other"] = dict(status["parishes"]["ballyroan"], display_name="Other")
    data = es.christmas_entries(site, status, TODAY, link=False)
    assert not data["by_diocese"]
    assert all("same newsletter text" in r["whole"] for r in data["review"])


def test_event_must_be_one_exact_quote(tmp_path):
    ocr = ("<p>Christmas Fair in the Parish Hall on Sunday 13th December at 2pm. Everyone welcome.</p>"
           "<p>Santa visits the school on Monday 14th December 7 .3 0 pm.</p>")
    site, status = _site(tmp_path, ocr)
    data = es.event_entries(site, status, TODAY, link=False)
    texts = [ev["text"] for e in data["by_slug"].values() for ev in e["events"]]
    assert any("Christmas Fair" in t and "2pm" in t for t in texts)
    assert not any("7.30pm" in t for t in texts)


def test_events_broadcast_page_groups_by_day(tmp_path):
    site, status = _site(tmp_path, "<p>Christmas Fair in the Parish Hall on Sunday 13th December at 2pm. Everyone welcome.</p>")
    es.build_events(site, status, TODAY)
    page = (site / "events" / "achonry" / "broadcast" / "index.html").read_text()
    assert "Sunday 13/12/2026" in page and "noindex" in page and html.escape(es.ACCURACY_NOTE) in page
    assert "From the Ballyroan newsletter dated 06/12/2026" in page
    assert html.escape(es.ACCURACY_NOTE) in (site / "events" / "achonry" / "index.html").read_text()


@pytest.mark.skipif(not (ROOT / "docs" / "parishes").is_dir(), reason="no committed OCR pages")
def test_audit_of_committed_ocr_pages_has_no_mismatches(tmp_path):
    status = json.loads((ROOT / "parishes" / "parish_status.json").read_text(encoding="utf-8"))
    summary = audit.write_reports(ROOT / "docs", status, TODAY, tmp_path)
    assert summary["__total__"]["mismatches"] == 0, (tmp_path / "audit_summary.md").read_text()
    assert summary["__total__"]["christmas_shown"] > 0


def test_kenmare_christmas_eve_cites_direendarragh_in_every_output(tmp_path):
    body = (
        "<p>The amount collected at the two weekend masses was €1075.50. "
        "Templenoe: Next Mass will take place on</p>"
        "<p>Tuesday 15th December at 7pm Direendarragh: Next Mass will take place on</p>"
        "<p>Thursday 24th December at 6pm Mass Intentions: Holy Cross Church, Kenmare.</p>"
        "<p>Christmas Eve Vigil Mass at Holy Cross, Kenmare.</p>"
    )
    site, status = _site(tmp_path, body, {"display_name": "Kenmare"}, key="kenmare")
    parish = site / "parishes/achonry/kenmare.html"
    parish.write_text('<html><head></head><body><div id="panel-pdf"></div><div id="ocr-panel">' +
                      body + '</div><div class="note-box"></div></body></html>')
    es.build_christmas(site, status, TODAY)
    full = "Direendarragh: Next Mass will take place on Thursday 24th December at 6pm"
    link = "/parishes/achonry/kenmare.html?find=" + es.quote(full, safe="") + "#pp-source-3"
    for path in ("index.html", "achonry/index.html", "achonry/broadcast/index.html"):
        page = (site / "christmas" / path).read_text()
        assert "Direendarragh: Next Mass will take place on Thursday 24th December at 6pm" in re.sub(r"<[^>]+>", "", page)
        assert html.escape(link) in page
    page = (site / "christmas/achonry/broadcast/index.html").read_text()
    assert "Source: " + es.BASE + link in html.unescape(page)
    assert 'id="pp-source-3">Thursday 24th December at 6pm Mass Intentions:' in parish.read_text()


def test_bare_time_is_held_without_venue_and_wrong_year_not_reassigned():
    ocr = ("<p>Christmas Masses Christmas Eve at 6pm</p>"
           "<p>Direendarragh: Next Mass will take place on Wednesday 24th December at 6pm.</p>")
    times = es.christmas_mass_times(ocr)
    shown, held, _ = es.vet_times(ocr, times, 2026)
    assert not shown["eve"] and held
