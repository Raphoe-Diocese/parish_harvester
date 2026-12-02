"""The Drive archive is laid out for people: Diocese/Parish/dated files."""
from __future__ import annotations

from datetime import date
from pathlib import Path

from scripts import build_drive_archive as arch

OCR_PAGE = """<html><body><div class="page"><div class="ocr-body" id="ocr-text">
<header><h2>Ardara</h2></header><p class="page-label">Page 1</p>
<p>Mass <a href="tel:1">074 95</a> Saturday 7.30pm</p><hr><h3>Recent Deaths</h3><p>Tony</p>
</div><script>var x = 1;</script></div></body></html>"""


def test_ocr_page_becomes_plain_text(tmp_path: Path) -> None:
    page = tmp_path / "ardara-ocr.html"
    page.write_text(OCR_PAGE, encoding="utf-8")
    text = arch.ocr_page_text(page)
    assert "Mass 074 95 Saturday 7.30pm" in text
    assert "RECENT DEATHS" in text
    assert "var x" not in text and "<" not in text


def test_safe_name_strips_slashes() -> None:
    assert arch.safe_name("Carrick / Meenaneary") == "Carrick Meenaneary"


def test_week_layout_by_diocese_and_parish(tmp_path: Path, monkeypatch) -> None:
    repo = tmp_path / "repo"
    (repo / "parishes").mkdir(parents=True)
    (repo / "docs" / "parishes" / "raphoe").mkdir(parents=True)
    (repo / "parishes" / "dioceses.json").write_text(
        '{"dioceses":[{"key":"raphoe","display_name":"Raphoe Diocese","pdf_filename":"raphoe_mega_bulletin.pdf"}]}'
    )
    (repo / "parishes" / "raphoe_diocese_contacts.json").write_text('{"ardara":{},"gortahork":{},"dup":{}}')
    (repo / "parishes" / "parish_status.json").write_text(
        '{"parishes":{"ardara":{"outcome":"ok","display_name":"Ardara","diocese":"Raphoe Diocese"},'
        '"dup":{"outcome":"skipped","display_name":"Ardara","diocese":"Raphoe Diocese"},'
        '"gortahork":{"outcome":"stale","display_name":"Gortahork","diocese":"Raphoe Diocese"}}}'
    )
    pages = repo / "docs" / "parishes" / "raphoe"
    (pages / "ardara.pdf").write_bytes(b"%PDF-1.4 x")
    (pages / "ardara-ocr.html").write_text(OCR_PAGE)
    mega = tmp_path / "mega"
    mega.mkdir()
    (mega / "raphoe_mega_bulletin.pdf").write_bytes(b"%PDF-1.4 m")
    monkeypatch.setattr(arch, "REPO", repo)

    out = tmp_path / "out"
    summary = arch.build_week(date(2026, 11, 29), out, mega, parish_files=True)

    d = out / "Raphoe Diocese"
    assert (d / "Ardara" / "2026-11-29 Ardara newsletter.pdf").exists()
    assert "Saturday 7.30pm" in (d / "Ardara" / "2026-11-29 Ardara newsletter - text.txt").read_text()
    assert (d / "Whole diocese each week" / "2026-11-29 Raphoe Diocese - all parishes.pdf").exists()
    contents = (d / "Contents" / "2026-11-29 Raphoe Diocese contents.txt").read_text()
    assert "Sunday 29/11/2026" in contents
    assert "Gortahork" in contents and "older newsletter" in contents
    assert contents.count("Ardara") == 1 + 1  # found line + folder name, no duplicate "not found" row
    assert (out / "Read me.txt").exists()
    assert not list(out.rglob("*.html"))
    assert summary["parish_pdfs"] == 1 and summary["whole_diocese_pdfs"] == 1
