import json
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject, NumberObject
from PIL import Image

from scripts import gortahork_early_issue as early
from scripts import enrich_site as enrich
from scripts.withhold_misfiled_kerry import EARLY_INCIDENTS, apply_incident


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def _pdf(path: Path, scans: list[Path]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    book = PdfWriter()
    for scan in scans:
        page = book.add_blank_page(width=100, height=100)
        image = DecodedStreamObject()
        image.set_data(scan.read_bytes())
        image[NameObject("/Type")] = NameObject("/XObject")
        image[NameObject("/Subtype")] = NameObject("/Image")
        image[NameObject("/Filter")] = NameObject("/DCTDecode")
        image[NameObject("/Width")] = NumberObject(20)
        image[NameObject("/Height")] = NumberObject(20)
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/XObject"): DictionaryObject({NameObject("/Im0"): book._add_object(image)})
        })
    book.write(path)
    return path


def _fixture(tmp_path, monkeypatch, *, week="2026-12-06", matching=True):
    tmp_path.mkdir(parents=True, exist_ok=True)
    scans = []
    for color in ("red", "blue", "white"):
        path = tmp_path / f"{color}.jpg"
        Image.new("RGB", (20, 20), color).save(path)
        scans.append(path)

    main_folder = tmp_path / "parishes/raphoe"
    parish_pdf = _pdf(main_folder / f"{early.KEY}.pdf", scans[:2])
    ids = tuple(early._jpeg_hashes(p)[0] for p in PdfReader(parish_pdf).pages)
    monkeypatch.setattr(early, "_JPEG_SHA", ids)
    source = '<h1>Gortahork</h1><p class="meta">Also in the Raphoe Diocese newsletters.</p><p>13ú Nollaig 2026</p>'
    main_page = _write(main_folder / f"{early.KEY}.html", f"<html><head><title>Gortahork – 06/12/2026</title></head><body>{source}</body></html>")
    for suffix in ("-ocr.html", "-pdf.html"):
        _write(main_folder / (early.KEY + suffix), f"<html><head><title>Gortahork – 06/12/2026</title></head><body>{source}</body></html>")
    index = _write(tmp_path / "mega_pdf/raphoe_mega_bulletin.pages.json", json.dumps({
        "date": week, "parishes": {
            early.KEY: {"display_name": "Gortahork", "start_page": 1, "end_page": 2},
            "other": {"display_name": "Other", "start_page": 3, "end_page": 3},
        },
    }))
    mega_pdf = _pdf(index.with_name("raphoe_mega_bulletin.pdf"), scans if matching else list(reversed(scans)))
    toc = '<a href="/mega_pdf/raphoe_mega_bulletin.pdf?d=2026-12-06&amp;source-check=2">PDF</a>'
    ocr = (
        '<header class="ocr-parish-masthead" data-parish-name="Gortahork">Gortahork</header>'
        '<p class="page-label">Page 1</p><p>13ú Nollaig 2026</p><p class="page-label">Page 2</p>'
        '<header class="ocr-parish-masthead" data-parish-name="Other">Other</header>'
        '<p class="page-label">Page 3</p><p>Current-week parish notice</p>'
    )
    readers = [
        _write(tmp_path / name, f"<div>{toc}{ocr}</div>")
        for name in ("dioceses/raphoe/index.html", "bulletins/raphoe-2026-12-06.html",
                     "bulletins/raphoe-2026-12-06-ocr.html")
    ]
    status = {"parishes": {early.KEY: {"outcome": "ok", "last_pdf_week": "2026-12-06",
              "display_name": "Gortahork", "diocese": "Raphoe Diocese"}}}
    return parish_pdf, main_page, index, mega_pdf, readers, status


def test_early_gortahork_scan_is_dated_and_absent_from_older_collection(tmp_path, monkeypatch):
    parish, main, index, combined, readers, status = _fixture(tmp_path, monkeypatch)
    original_pdf = parish.read_bytes()
    assert apply_incident(tmp_path, status, EARLY_INCIDENTS[0]) == set()
    assert parish.read_bytes() == original_pdf
    assert len(PdfReader(combined).pages) == 1
    assert json.loads(index.read_text())["parishes"] == {"other": {"display_name": "Other", "start_page": 1, "end_page": 1}}
    for reader in readers:
        s = reader.read_text()
        assert 'data-parish-name="Gortahork"' not in s
        assert "13ú Nollaig" not in s
        assert "Page 1" in s and "Current-week parish notice" in s
        assert "source-check=3" in s
    assert status["parishes"][early.KEY]["outcome"] == "upcoming"
    enrich.improve_pages(tmp_path, status)
    rendered = main.read_text()
    assert '<title>Gortahork Parish Newsletter – 13/12/2026 | Raphoe | Parish Press</title>' in rendered
    assert 'published in advance' in rendered.lower()
    assert "13ú Nollaig 2026" in rendered
    assert "06/12/2026" not in rendered
    assert "Also in the Raphoe Diocese" not in rendered


def test_early_gortahork_leaves_unproved_or_current_collection_alone(tmp_path, monkeypatch):
    for name, week, matching in (("different", "2026-12-06", False), ("current", early.ISSUE, True)):
        scope = tmp_path / name
        _, main, index, combined, readers, status = _fixture(scope, monkeypatch, week=week, matching=matching)
        original = {p: p.read_bytes() for p in (index, combined, *readers)}
        assert apply_incident(scope, status, EARLY_INCIDENTS[0]) == set()
        assert all(p.read_bytes() == data for p, data in original.items())
        if name == "current":
            assert "published in advance" not in main.read_text().lower()
