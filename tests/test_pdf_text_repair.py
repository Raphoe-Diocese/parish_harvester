from datetime import date

from harvester.bulletin_freshness import _tidy_heading_date_text, issue_date_from_pages
from harvester.pdf_text_repair import restore_verified_fadas
from ocr.text_extract import prefer_pymupdf_page_lines


def test_repair_only_the_fadas_confirmed_by_an_independent_reader():
    line = "LØitheoiri / go lØir / Ørsted / LØIR / GØIS"
    source = "Léitheoiri, go léir, Ørsted, LÉIR"
    assert restore_verified_fadas(line, source) == "Léitheoiri / go léir / Ørsted / LÉIR / GØIS"


def test_ambiguous_spelling_is_left_unchanged():
    assert restore_verified_fadas("lØir", "lØir léir") == "lØir"
    assert restore_verified_fadas("lØir", "") == "lØir"


def test_preserve_richer_page_structure_when_repair_is_corroborated():
    independent = [["léir"]]
    pypdf = [["Go lØir: a longer legible notice that keeps the rest of the paragraph in its printed order."]]
    assert prefer_pymupdf_page_lines(independent, pypdf) == [
        ["Go léir: a longer legible notice that keeps the rest of the paragraph in its printed order."]
    ]


def test_split_ordinal_is_repaired_only_for_a_date_heading():
    assert _tidy_heading_date_text("Sunday 6 th December, 2026") == "Sunday 6th December 2026"
    assert issue_date_from_pages(["Sunday 6 th December 2026"], date(2026, 12, 6))[0] == date(2026, 12, 6)
