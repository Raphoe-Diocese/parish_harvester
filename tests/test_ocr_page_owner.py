"""Regression coverage for named churches mentioned on another parish's pages."""

import json

from pypdf import PdfWriter

from ocr import generate_bulletin_pages as pages
from ocr import parish_pages


def test_viewer_uses_page_owner_for_mastheads_and_derived_reader_outputs(tmp_path, monkeypatch):
    pdf = tmp_path / "down_and_connor_mega_bulletin.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=595, height=842)
    writer.add_blank_page(width=595, height=842)
    writer.write(pdf)
    pdf.with_suffix(".pages.json").write_text(json.dumps({"parishes": {
        "drumbo_stitcher_key": {"display_name": "Drumbo & Carryduff", "start_page": 1, "end_page": 2},
    }}))
    fragment = (
        '<p class="page-label">Page 1</p>'
        '<p>Drumbo &amp; Carryduff</p><h3>Holy Family</h3>'
        '<p>Prayer to St Michael the Archangel</p>'
        '<h4>St Michael the Archangel</h4>'
        '<p>Christmas Eve Mass 6pm and 9pm</p>'
        '<p class="page-label">Page 2</p>'
        '<p>Christmas Day Mass 9am and 11am</p>'
    )
    entries = [
        ("drumbo", "Drumbo & Carryduff"),
        ("holy_family", "Holy Family"),
        ("st_michael", "St Michael the Archangel"),
    ]
    monkeypatch.setattr(pages, "BULLETINS_DIR", tmp_path)
    monkeypatch.setattr(pages, "SUMMARIES_DIR", tmp_path / "summaries")
    monkeypatch.setattr(pages, "DIFFS_DIR", tmp_path / "diffs")
    monkeypatch.setattr(pages, "extract_ocr_fragment", lambda *args, **kwargs: fragment)
    monkeypatch.setattr("ocr.sparse_page_ocr.polish_ocr_html_from_pdf", lambda html, path: html)
    monkeypatch.setattr(pages, "parse_parish_links", lambda path: [
        (name, "https://example.org/" + key) for key, name in entries
    ])
    monkeypatch.setattr(pages, "_load_parish_entries", lambda *args: entries)
    monkeypatch.setattr(pages, "_find_previous_viewer_path", lambda *args: None)
    monkeypatch.setattr(pages, "_write_parish_bulletin_pages", lambda *args: None)
    monkeypatch.setattr(pages, "_write_source_receipt", lambda *args: None)
    monkeypatch.setattr(pages, "_update_bulletins_index", lambda *args, **kwargs: None)
    monkeypatch.setenv("PARISH_AI_SUMMARIES_DISABLE", "1")
    extracted = []
    errors = []
    monkeypatch.setattr(pages, "extract_events_with_status", lambda *args, **kwargs: (
        extracted.append(args[0]) or ([], None, None)
    ))
    monkeypatch.setattr(pages, "write_events_json", lambda *args, **kwargs: errors.append(kwargs.get("error")))
    result = pages.write_viewer_page("down_and_connor", "2026-12-06", pdf, tmp_path / "raw.html")
    html = result.read_text()
    assert 'data-parish-name="Drumbo &amp; Carryduff"' in html
    assert 'data-parish-name="Holy Family"' not in html
    assert 'data-parish-name="St Michael the Archangel"' not in html
    assert "Prayer to St Michael the Archangel" in html
    assert len(extracted) == 1
    assert "Christmas Eve Mass 6pm and 9pm" in extracted[0]
    assert "Christmas Day Mass 9am and 11am" in extracted[0]
    assert errors.count("parish_text_missing") == 2


def test_same_size_mega_pdf_is_not_enough_to_reuse_another_copy_index(tmp_path, monkeypatch):
    pdf_name = "raphoe_mega_bulletin.pdf"
    staged = tmp_path / pdf_name
    staged.write_bytes(b"%PDF-copyA")
    public = tmp_path / "docs" / "mega_pdf"
    public.mkdir(parents=True)
    (public / pdf_name).write_bytes(b"%PDF-copyB")
    (public / staged.with_suffix(".pages.json").name).write_text(json.dumps({
        "parishes": {"raphoe": {"start_page": 1, "end_page": 1}}
    }))
    monkeypatch.setattr(parish_pages, "DOCS_DIR", public.parent)
    assert parish_pages.load_mega_page_index(staged) == {}
