from datetime import date, datetime
import json

import fitz
import pytest

from harvester import pickup_checks as checks
from scripts.reader_history import arrival_hint


SUNDAY = date(2026, 12, 13)


def test_closed_by_thursday():
    assert checks.in_window(SUNDAY, datetime(2026, 12, 16, 23, 59))
    assert not checks.in_window(SUNDAY, datetime(2026, 12, 17))
    assert not checks.in_window(SUNDAY, datetime(2026, 12, 12))


def test_arrival_history():
    days = ("2026-11-22", "2026-11-29", "2026-12-06")
    history = {d: d + "T12:00:00+00:00" for d in days}
    assert "Sunday" in arrival_hint(history, SUNDAY)
    history.pop(days[0])
    assert not arrival_hint(history, SUNDAY)


def test_book_must_only_add_approved_pages(tmp_path, monkeypatch):
    monkeypatch.setattr(checks, "in_window", lambda target: True)

    def book(name, rows):
        pdf = tmp_path / (name + ".pdf")
        index = pdf.with_suffix(".pages.json")
        entries = {}
        with fitz.open() as doc:
            for key, pages in rows.items():
                start = len(doc) + 1
                for text in pages:
                    doc.new_page().insert_text((50, 50), text)
                entries[key] = dict(start_page=start, end_page=len(doc))
            doc.save(str(pdf))
        index.write_text(json.dumps(dict(date=str(SUNDAY), pdf=pdf.name, parishes=entries)))
        return index

    old = book("old", {"a": ["one", "two"]})
    good = book("good", {"b": ["fresh"], "a": ["one", "two"]})
    checks.verify_book(old, good, SUNDAY, {"a", "b"})
    for new in (old, book("short", {"a": ["one"], "b": ["fresh"]}),
                book("changed", {"a": ["one", "other"], "b": ["fresh"]}),
                book("missing", {"b": ["fresh"]})):
        with pytest.raises(ValueError):
            checks.verify_book(old, new, SUNDAY, {"a", "b"})
    with pytest.raises(ValueError):
        checks.verify_book(old, good, SUNDAY, {"a"})
    with pytest.raises(ValueError):
        checks.require_previous({"a": {"outcome": "ok"}}, {"b"})


def test_killaraght_date_variants_keep_both_sources():
    from scripts.enrich_site import _merge_published_notices

    def event(key, day, hour):
        return dict(date=date(2026, 12, 20),
                    text=f"Christmas Carol Concert, Killaraght Church Sunday, {day} at {hour}pm.",
                    parishes=[dict(key=key, href=key)])

    a, b = event("a", "20th Dec", 7), event("b", "20 December", 7)
    assert len(_merge_published_notices([a, b])[0]["parishes"]) == 2
    assert len(_merge_published_notices([a, event("c", "20 December", 8)])) == 2


def test_recovery_report_keeps_leads_separate():
    from scripts.weekly_recovery import changes
    old = dict(target_date="2026-12-06", parishes={"a": dict(outcome="ok")})
    new = dict(target_date=str(SUNDAY), parishes={"a": dict(outcome="skipped"), "b": dict(outcome="ok")})
    scan = dict(target_date=str(SUNDAY), rows=[
        dict(parish=k, verdict="candidate_verified_masthead") for k in ("a", "a", "b")])
    result = changes(old, new, [["B", "D", "/parishes/d/b.html", "", "missing"]], scan)
    assert result["lost"] == ["a"] and result["gained"] == ["b"]
    assert result["review_only"] == {"skipped": ["a"]}
    assert result["downloaded_but_missing_in_finder"] == ["b"]
