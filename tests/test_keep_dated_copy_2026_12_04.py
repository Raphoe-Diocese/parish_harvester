"""04/12/2026: keep this week's newsletter when the next week's is posted midweek,
even when no saved copy matches the recorded fingerprint byte-for-byte."""
from datetime import date
from pathlib import Path

import fitz

from harvester.report import _copy_dated_this_week

TARGET = date(2026, 11, 29)


def _pdf(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open()
    doc.new_page().insert_text((60, 72), text, fontsize=12)
    doc.save(path)
    return path


def test_published_copy_with_this_weeks_date_is_kept(tmp_path):
    old = _pdf(tmp_path / "Bulletins" / "swords.pdf", "Swords Parish Newsletter Sunday 4th October 2026")
    pub = _pdf(tmp_path / "docs" / "parishes" / "dublin" / "swords.pdf",
               "Swords Parish Newsletter First Sunday of Advent 29th November 2026")
    entry = {"url": "https://www.swordsparish.ie/depot/29112026.pdf"}
    assert _copy_dated_this_week(entry, [old, pub], TARGET) == pub


def test_copy_from_another_week_is_never_kept(tmp_path):
    old = _pdf(tmp_path / "docs" / "parishes" / "dublin" / "x.pdf", "Parish Newsletter Sunday 4th October 2026")
    entry = {"url": "https://example.ie/29112026.pdf"}
    assert _copy_dated_this_week(entry, [old], TARGET) is None


def test_undated_published_copy_needs_a_this_week_address(tmp_path):
    pub = _pdf(tmp_path / "docs" / "parishes" / "clogher" / "botha.pdf", "Parish of Botha. Mass times and notices.")
    assert _copy_dated_this_week({"url": "http://bothaparish.com/uploads/2026/11/29.11.2026.pdf"}, [pub], TARGET) == pub
    assert _copy_dated_this_week({"url": "http://bothaparish.com/newsletter.pdf"}, [pub], TARGET) is None
    # An undated copy that is not the published one is not enough.
    raw = _pdf(tmp_path / "Bulletins" / "botha.pdf", "Parish of Botha. Mass times and notices.")
    assert _copy_dated_this_week({"url": "http://bothaparish.com/29.11.2026.pdf"}, [raw], TARGET) is None
