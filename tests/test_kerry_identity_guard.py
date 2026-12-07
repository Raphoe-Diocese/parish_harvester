import asyncio
import json
from datetime import date
from unittest.mock import patch

from harvester.replay import _try_wp_json_newest_media
from scripts.withhold_misfiled_kerry import DIGEST, apply


WRONG = "<p>Milltown@dioceseofkerry.ie; www.milltownlistryparish.com</p>"
MILLTOWN = '<header class="ocr-parish-masthead" id="ocr-parish-milltown" data-parish-name="Milltown"></header>'
BROSNA = '<header class="ocr-parish-masthead" id="ocr-parish-brosna" data-parish-name="Brosna"></header>'


def test_quarantine_keeps_canonical_copy_and_other_parishes(tmp_path):
    dioc = tmp_path / "dioceses" / "kerry"
    entry = tmp_path / "parishes" / "kerry"
    dioc.mkdir(parents=True)
    entry.mkdir(parents=True)
    page = dioc / "index.html"
    page.write_text(BROSNA + WRONG + MILLTOWN + WRONG + "</div>")
    for key in ("brosna", "milltownkerry"):
        (entry / f"{key}-ocr.html").write_text(WRONG)
    status = {"parishes": {key: {"outcome": "ok", "last_pdf_sha256": DIGEST}
                           for key in ("brosna", "milltownkerry")}}
    assert apply(tmp_path, status) == {"brosna"}
    assert BROSNA not in page.read_text() and MILLTOWN + WRONG in page.read_text()
    assert not (entry / "brosna-ocr.html").exists()
    assert (entry / "milltownkerry-ocr.html").is_file()
    assert status["parishes"]["brosna"]["outcome"] == "failed"
    assert status["parishes"]["milltownkerry"]["outcome"] == "ok"


def test_media_scope_keeps_attached_pdf_and_rejects_host_wide_result(tmp_path):
    own = "https://www.dioceseofkerry.ie/wp-content/uploads/Brosna-newsletter-6-December-2026.pdf"
    other = "https://www.dioceseofkerry.ie/wp-content/uploads/06.12.2026.pdf"
    pdf = b"%PDF-1.7 scoped test"
    api_payload = [{"source_url": other, "post": 783, "date": "2026-12-06"},
                   {"source_url": own, "post": 271, "date": "2026-12-06"}]

    def fetch(url, **kwargs):
        if "wp-json" in url:
            assert "&parent=271" in url
            return json.dumps(api_payload).encode(), {"content-type": "application/json"}
        assert url == own
        return pdf, {"content-type": "application/pdf"}

    def get():
        return asyncio.run(_try_wp_json_newest_media(
            "https://www.dioceseofkerry.ie/parish/brosna/", tmp_path / "brosna.pdf",
            href_patterns=[], target_date=date(2026, 12, 6), media_parent=271,
        ))

    with patch("harvester.replay._fetch_bytes_with_retries", side_effect=fetch):
        assert get() == (own, "pdf")
        api_payload.pop()
        assert get() is None


def test_pdf_and_page_links_drop_only_misfiled_pages(tmp_path):
    from pypdf import PdfReader
    from reportlab.pdfgen import canvas

    folder = tmp_path / "mega_pdf"
    folder.mkdir()
    pdf = folder / "kerry_mega_bulletin.pdf"
    doc = canvas.Canvas(str(pdf))
    for label in ("Brosna misfiled copy", "Milltown true copy", "Sneem true issue"):
        doc.drawString(70, 760, label)
        if "copy" in label:
            doc.drawString(70, 740, "milltown@dioceseofkerry.ie www.milltownlistryparish.com")
        doc.showPage()
    doc.save()
    index = folder / "kerry_mega_bulletin.pages.json"
    index.write_text(json.dumps({"date": "2026-12-06", "parishes": {
        "brosna": {"start_page": 1, "end_page": 1},
        "milltownkerry": {"start_page": 2, "end_page": 2},
        "sneem": {"start_page": 3, "end_page": 3},
    }}))
    diocese = tmp_path / "dioceses" / "kerry"
    diocese.mkdir(parents=True)
    shell = diocese / "index.html"
    shell.write_text(
        '<script type="application/json" id="parish-page-index">{"Brosna":1,"Milltown":2,"Sneem":3}</script>'
        + BROSNA + '<p class="page-label">Page 1</p>' + WRONG
        + MILLTOWN + '<p class="page-label">Page 2</p>' + WRONG + '</div>'
    )
    apply(tmp_path, {})
    assert [p.extract_text().splitlines()[0] for p in PdfReader(pdf).pages] == [
        "Milltown true copy", "Sneem true issue"
    ]
    assert json.loads(index.read_text())["parishes"]["sneem"]["start_page"] == 2
    assert '{"Milltown":1,"Sneem":2}' in shell.read_text()
    assert '<p class="page-label">Page 1</p>' in shell.read_text()
    assert BROSNA not in shell.read_text()
