"""GAMEPLAN 14g: weekly count of which reader did each page."""

from __future__ import annotations

from ocr import reader_count as rc


def test_page_counts_split_pdf_text_and_sparse_reader() -> None:
    assert rc.page_counts("Tier0+Gemini fallback (gemini-x)", 20, [3, 7], "Gemini fallback (gemini-x)") == {
        "PDF text": 18,
        "Gemini": 2,
    }
    assert rc.page_counts("Tier0-text", 12, [], None) == {"PDF text": 12}
    # No reader answered: the sparse pages are left to the Tesseract fill.
    assert rc.page_counts("Tier0-text", 5, [0, 1], None) == {"PDF text": 3, rc.NO_READER: 2}
    # A whole-PDF reader read every page.
    assert rc.page_counts("Mistral", 9, None, None) == {"Mistral": 9}
    assert rc.page_counts("OCR.space fallback", 4, None, None) == {"OCR.space": 4}


def test_record_replaces_a_reread_and_summarises_the_week(tmp_path) -> None:
    rc.record(tmp_path, "2026-11-29", "kerry", {"PDF text": 10, "Gemini": 5})
    rc.record(tmp_path, "2026-11-29", "kerry", {"PDF text": 12, "Groq": 3})  # re-read
    rc.record(tmp_path, "2026-11-29", "raphoe", {"PDF text": 30})
    data = rc.load(tmp_path)
    pages, dioceses = rc.week_totals(data, "2026-11-29")
    assert pages == {"PDF text": 42, "Groq": 3}
    assert dioceses == {"PDF text": 2, "Groq": 1}
    text = rc.summary_markdown(data, "2026-11-29")
    assert "week of 29/11/2026 (45 pages)" in text
    assert "| PDF text | 42 | 93% | 2 |" in text


def test_only_eight_weeks_are_kept(tmp_path) -> None:
    for day in range(1, 11):
        rc.record(tmp_path, f"2026-10-{day:02d}", "kerry", {"PDF text": 1})
    weeks = sorted(rc.load(tmp_path)["weeks"])
    assert weeks[0] == "2026-10-03" and len(weeks) == 8


def test_diocese_from_mega_pdf_name() -> None:
    assert rc.diocese_from_pdf("/tmp/x/down_and_connor_mega_bulletin.pdf") == "down_and_connor"
