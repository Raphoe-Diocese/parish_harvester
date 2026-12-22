"""Raphoe, 20/12/2026: an empty web page went out as the newsletter."""
from pathlib import Path

import pytest

from harvester import bulletin_freshness, fetcher, report


def test_a_note_after_the_page_address_is_not_part_of_it():
    for name in ("raphoe_diocese", "derry_diocese"):
        for entry in fetcher.parse_evidence_file(name, Path("parishes")):
            assert " " not in (entry.bulletin_page or ""), entry.key


def _picture(path: Path) -> Path:
    from pypdf import PdfWriter

    writer = PdfWriter()
    writer.add_blank_page(300, 300)
    with open(path, "wb") as handle:
        writer.write(handle)
    return path


@pytest.mark.parametrize("words, refused", [
    ("Raphoe\nSORRY, NO POSTS FOUND\n\u00a9 2026 Parish of Raphoe", True),
    ("404. That\u2019s an error. The requested URL was not found on this server.", True),
    ("Raphoe Parish Newsletter\nSunday 20 December 2026\nMass 9am", False),
    ("Sunday 20 December 2026\nThe parish office is temporarily unavailable over Christmas", False),
    ("Sunday 20 December 2026\nThe church hall is under maintenance. Access denied to the car park", False),
    ("", False),
])
def test_picture_of_an_empty_page_is_refused(monkeypatch, tmp_path, words, refused):
    monkeypatch.setattr(bulletin_freshness, "_ocr_first_page_text", lambda _path: words)
    assert bool(report._pdf_error_page_reason(_picture(tmp_path / "a.pdf"))) is refused
