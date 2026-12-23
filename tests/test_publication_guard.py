import json
from datetime import date
from pathlib import Path

import fitz
import pytest

from harvester import parish_scan, recipe_brain
from harvester.bulletin_freshness import future_sunday_heading, issue_date_from_pages
from scripts import offload_pdfs
from scripts.publication_guard import guard

TARGET = date(2026, 12, 6)


def make_pdf(path, text):
    with fitz.open() as doc:
        doc.new_page().insert_text((50, 50), text)
        doc.save(path)


def test_next_sunday_waits_for_updated_harvest(tmp_path, monkeypatch):
    folder = tmp_path / "parishes/meath"
    folder.mkdir(parents=True)
    file = folder / "test.pdf"
    text = "Parish Newsletter\nSunday 13th December 2026"
    make_pdf(file, text)
    original = file.read_bytes()
    for part in ("", "-pdf", "-ocr"):
        (folder / f"test{part}.html").write_text(text)
    assert guard(tmp_path, {"target_date": "2026-12-06"}) == {"meath/test": "Following edition"}
    assert not file.exists()
    assert all(text not in page.read_text() for page in folder.glob("*.html"))
    file.write_bytes(original)
    class Sunday(date):
        @classmethod
        def today(cls):
            return cls(2026, 12, 13)
    monkeypatch.setattr("scripts.publication_guard.date", Sunday)
    assert not guard(tmp_path, {"target_date": "2026-12-13"})
    assert file.read_bytes() == original
    assert not future_sunday_heading("Sunday 6th December 2026\nConcert Sunday 13th December 2026", TARGET)


def test_wrong_fallback_keeps_namesake_status(tmp_path):
    folder = tmp_path / "parishes/armagh"
    folder.mkdir(parents=True)
    main = folder / "donaghmore.html"
    main.write_text('<a href="https://donaghmoreparish.org/a.pdf">here</a>')
    row = {"diocese": "Dromore Diocese", "outcome": "ok"}
    guard(tmp_path, {"target_date": TARGET.isoformat(), "parishes": {"donaghmore": row}})
    assert row["outcome"] == "ok"
    assert "donaghmoreparish.org" not in main.read_text()


def test_missing_download_keeps_text(tmp_path):
    folder = tmp_path / "parishes/meath"
    folder.mkdir(parents=True)
    page = folder / "test.html"
    page.write_text('<a href="test.pdf">Download</a><div id="panel-pdf"><iframe data-pdf-url="test.pdf"></iframe></div><div id="panel-ocr">Fáilte</div>')
    status = {"target_date": TARGET.isoformat()}
    assert guard(tmp_path, status) == {"meath/test": "PDF unavailable"}
    assert "Fáilte" in page.read_text() and "test.pdf" not in page.read_text()
    assert not guard(tmp_path, status)


def test_dated_filename_cannot_override_heading(tmp_path, monkeypatch):
    pdf = tmp_path / "sample.pdf"
    make_pdf(pdf, "Parish Newsletter\nSunday 13th December 2026")
    monkeypatch.setattr(recipe_brain, "_http_get", lambda url, **kw: (200, "application/pdf", pdf.read_bytes(), url))
    assert not recipe_brain.prove_this_week_file("https://example.ie/06-12-2026.pdf", {TARGET})


def test_scan_survives_probe_error_and_preserves_manual_skip(tmp_path, monkeypatch):
    root = tmp_path / "recipes"
    root.mkdir()
    recipe = root / "example.json"
    initial = {"parish_key": "test", "start_url": "https://example.ie", "skip": True, "reason": "incorrect parish"}
    recipe.write_text(json.dumps(initial))
    def probe(url, dates):
        if url == "https://example.ie":
            raise TimeoutError("no response")
        return {"url": url, "date": "2026-12-06", "kind": "pdf"}
    monkeypatch.setattr(parish_scan, "prove_this_week_file", probe)
    result = parish_scan.run_parish_scan(recipes_dir=root, apply=True, today=TARGET)
    assert result["probe_errors"] and result["wins"] == 1 and not result["taught"]
    assert json.loads(recipe.read_text()) == initial


def test_remote_html_and_outdated_pdf_stay_local(tmp_path, monkeypatch):
    site, files = tmp_path / "site", tmp_path / "files"
    site.mkdir()
    for name in ("ok", "stale", "html"):
        (site / f"{name}.pdf").write_bytes(b"%PDF-good")
    base = "https://files.example.org"
    offload_pdfs.stage(site, files, base)
    class Response:
        status = 200
        def __init__(self, url):
            self.url = url
        def geturl(self):
            return self.url
        def __enter__(self):
            return self
        def __exit__(self, *exc):
            pass
        def read(self, n):
            return {"ok.pdf": b"%PDF-good", "stale.pdf": b"%PDF-last", "html.pdf": b"<html>"}[Path(self.url).name]
    monkeypatch.setattr(offload_pdfs, "urlopen", lambda url, **kw: Response(url))
    offload_pdfs.apply(site, files, base, verify=True)
    assert sorted(p.name for p in site.glob("*.pdf")) == ["html.pdf", "stale.pdf"]


def test_announced_gap_is_not_a_new_sunday_issue():
    from harvester.bulletin_freshness import old_issue_from_pages
    front = ("Sunday 6 December 2026 – Second Sunday in Advent - Vol. 14 No. 6\n"
             "The next newsletter will issue on Sunday 20 December 2026\n"
             "Sunday 13 December: Third Sunday of Advent")
    assert old_issue_from_pages([front], date(2026, 12, 13), TARGET) == TARGET
    assert old_issue_from_pages([front], TARGET, TARGET) is None


def test_generated_event_cannot_reintroduce_a_missing_pdf(tmp_path):
    from scripts.publication_guard import verify_generated_readers
    parish = tmp_path / "parishes/example"
    parish.mkdir(parents=True)
    (parish / "current.html").write_text("<p>Parish newsletter</p>")
    events = tmp_path / "events/example"
    events.mkdir(parents=True)
    page = events / "index.html"
    page.write_text('<a href="/parishes/example/current.pdf#page=2">Original</a>')
    assert verify_generated_readers(tmp_path) == [
        "events/example/index.html: missing parish PDF /parishes/example/current.pdf"
    ]
    make_pdf(parish / "current.pdf", "Weekly bulletin")
    assert verify_generated_readers(tmp_path) == []


def test_sunday_headings_through_two_year_boundaries():
    from datetime import timedelta
    for week in range(60):
        harvest = TARGET + timedelta(weeks=week)
        following = harvest + timedelta(weeks=1)
        for printed, early in ((harvest, False), (following, True)):
            heading = printed.strftime("Parish Newsletter\nSunday %d %B %Y")
            assert future_sunday_heading(heading, harvest) is early, (printed, harvest)

@pytest.mark.parametrize("heading", [
    "Parish Newsletter\nSunday 20th December 2026",
    "Parish Bulletin – Sunday 20 December 2026",
    "St Mary’s Parish Newsletter\nSunday 20 December 2026",
    "Saint John the Baptist Parish Bulletin – Sunday 20 December 2026",
])
def test_explicit_issue_two_sundays_ahead(tmp_path, heading):
    folder = tmp_path / "parishes/meath"
    folder.mkdir(parents=True)
    file = folder / "test.pdf"
    make_pdf(file, heading + "\nPrevious collection: Sunday 6 December 2026")
    assert guard(tmp_path, {"target_date": TARGET.isoformat()}) == {"meath/test": "Following edition"}
    assert not file.exists()
    assert not future_sunday_heading(heading, date(2026, 12, 20))


def test_future_concert_is_not_a_printed_issue_date():
    assert not future_sunday_heading(
        "Parish Newsletter\nConcert on Sunday 20 December 2026", TARGET
    )


@pytest.mark.parametrize("heading", [
    "Next parish newsletter: Sunday 20 December 2026",
    "The next parish newsletter:\nSunday 20 December 2026",
    "Parish Newsletter\nConcert on Sunday 20 December 2026",
    "Parish Newsletter\nAnnual Christmas Concert on Sunday 20 December 2026",
    "Our Christmas Concert on Sunday 20 December 2026",
    "Come along to the Christmas Carol Service on Sunday 20 December 2026",
    "Parish Newsletter\nChristmas Carol Service\nSunday 20 December 2026",
    "The parish newsletter returns on Sunday 20 December 2026",
])
def test_notice_does_not_make_an_undated_bulletin_an_advance_edition(tmp_path, heading):
    current = date(2026, 12, 13)
    next_week = date(2026, 12, 20)
    assert not future_sunday_heading(heading, current)
    assert issue_date_from_pages([heading], next_week)[0] is None
    assert issue_date_from_pages(["Parish notices", heading], next_week)[0] is None

    folder = tmp_path / "parishes/meath"
    folder.mkdir(parents=True)
    file = folder / "test.pdf"
    make_pdf(file, heading)
    original = file.read_bytes()
    assert not guard(tmp_path, {"target_date": current.isoformat()}, rules={})
    assert file.read_bytes() == original


def test_printed_saint_masthead_takes_precedence_over_a_notice():
    text = ("St Mary’s Parish Newsletter\nSunday 13 December 2026\n"
            "Next parish newsletter: Sunday 20 December 2026")
    current = date(2026, 12, 13)
    assert not future_sunday_heading(text, current)
    assert issue_date_from_pages([text], current)[0] == current
    assert future_sunday_heading(text, date(2026, 12, 6))


@pytest.mark.parametrize("notice", [
    "Concert Sunday 20 December 2026",
    "Christmas Concert Sunday 20 December",
    "Next parish newsletter: Sunday 20 December",
])
def test_a_dated_notice_does_not_swallow_the_next_masthead(notice):
    text = notice + "\nSunday 13 December 2026"
    assert issue_date_from_pages([text], date(2026, 12, 13))[0] == date(2026, 12, 13)


@pytest.mark.parametrize("heading", [
    "Sunday 20 December 2026",
    "20/12/2026",
    "20ú Nollaig 2026",
    "Sunday 20 December 2026 – Fourth Sunday of Advent",
    "Saturday 19 December 2026 – Sunday 20 December 2026",
])
def test_unambiguous_advance_dates_still_hold(heading):
    assert future_sunday_heading(heading, date(2026, 12, 13))


def test_informal_invitation_is_not_a_future_masthead():
    assert not future_sunday_heading(
        "Come hear our school choir next Sunday 20 December 2026",
        date(2026, 12, 13),
    )


@pytest.mark.parametrize("heading", [
    "Parish Newsletter\nAdvent Confessions\nSunday 20 December 2026",
    "Parish Newsletter\nChurch Cleaning\n20/12/2026",
    "Weekly Bulletin\nDentist opening hours\n19 December 2026 – 20 December 2026",
])
def test_time_under_an_unrecognised_notice_is_not_the_masthead(heading):
    assert not future_sunday_heading(heading, date(2026, 12, 13))


def test_standalone_date_directly_under_issue_title_or_volume_is_a_masthead():
    for heading in ("Weekly Bulletin\n20/12/2026", "Parish Newsletter\nVol. 12 No. 8\n20/12/2026"):
        assert future_sunday_heading(heading, date(2026, 12, 13))


def test_a_dead_link_on_the_christmas_pages_leads_to_the_parishs_page(tmp_path):
    from scripts.publication_guard import lead_to_the_page, verify_generated_readers

    for folder in ("parishes/dublin", "christmas/dublin"):
        (tmp_path / folder).mkdir(parents=True)
    (tmp_path / "parishes/dublin/malahide.html").write_text("Malahide")
    page = tmp_path / "christmas/dublin/index.html"
    page.write_text('<a href="https://www.parishpress.ie/parishes/dublin/malahide.pdf#page=1">Kinsealy</a><a href="/parishes/dublin/gone.pdf">Gone</a>')
    assert len(lead_to_the_page(tmp_path)) == 1
    assert '<a href="/parishes/dublin/malahide.html' in page.read_text() and "malahide.pdf" not in page.read_text()
    assert [line for line in verify_generated_readers(tmp_path) if "gone.pdf" in line]        # a parish without a page is still an error
