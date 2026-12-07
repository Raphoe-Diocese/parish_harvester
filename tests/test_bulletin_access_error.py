from reportlab.pdfgen import canvas

from harvester.report import _pdf_error_page_reason
from ocr.generate_bulletin_pages import _SCRAPED_JUNK_LINE


def test_exact_forbidden_page_is_not_a_bulletin(tmp_path):
    p = tmp_path / "greencastle.pdf"
    doc = canvas.Canvas(str(p))
    doc.drawString(72, 730, "Forbidden")
    doc.save()
    assert _pdf_error_page_reason(p)
    assert _SCRAPED_JUNK_LINE.search("Forbidden")
    assert not _SCRAPED_JUNK_LINE.search("Parking is forbidden outside the church")


def test_no_text_layer_is_not_an_access_error(tmp_path):
    p = tmp_path / "image-scan.pdf"
    doc = canvas.Canvas(str(p))
    doc.rect(70, 650, 200, 150)
    doc.save()
    assert _pdf_error_page_reason(p) is None
