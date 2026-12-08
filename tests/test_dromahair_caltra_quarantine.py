import json
from pathlib import Path

from pypdf import PdfReader
from reportlab.pdfgen import canvas

from scripts.withhold_misfiled_kerry import apply


KEY = "dromahair"
DIGEST = "307c08d6283081b6e278e0fe4c7d7a4116a0efc30ba4a196c54ed8f3346212af"
WRONG = "Our Lady of Lourdes Church Caltra. ahascraghcaltraparish@gmail.com"
RIGHT = "Dromahair Killargue Newtownmanor Parish Newsletter 6th December 2026"


def _write(root, path, text):
    p = root / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return p


def test_wrong_caltra_copy_is_removed_only_from_kilmore(tmp_path):
    wrong = _write(tmp_path, "parishes/kilmore/dromahair-ocr.html", "<p>" + WRONG + "</p>")
    authentic_caltra = _write(tmp_path, "parishes/elphin/ahascragh-ocr.html", "<p>" + WRONG + "</p>")
    viewer = _write(tmp_path, "parishes/kilmore/dromahair.html", "<p>" + WRONG + "</p>")
    combined_ocr = _write(
        tmp_path, "bulletins/kilmore-2026-12-06-ocr.html",
        '<div><header class="ocr-parish-masthead" data-parish-name="Dromahair"></header><p>' + WRONG
        + '</p><header class="ocr-parish-masthead" data-parish-name="Another"></header>'
        '<p class="page-label">Page 3</p><p>Another parish</p></div>'
    )
    index = _write(tmp_path, "mega_pdf/kilmore_mega_bulletin.pages.json", json.dumps({
        "date": "2026-12-06", "parishes": {KEY: {"start_page": 1, "end_page": 2},
                                          "another": {"start_page": 3, "end_page": 3}},
    }))
    pdf = index.with_name("kilmore_mega_bulletin.pdf")
    document = canvas.Canvas(str(pdf))
    for line in (WRONG, WRONG, "Another parish"):
        document.drawString(55, 755, line)
        document.showPage()
    document.save()
    status = {"parishes": {k: {"outcome": "ok", "last_pdf_sha256": DIGEST}
                           for k in (KEY, "ahascragh")}}
    assert apply(tmp_path, status) == {KEY}
    assert not wrong.exists() and "churchtv.ie/dromahair/" in viewer.read_text()
    assert authentic_caltra.is_file() and status["parishes"]["ahascragh"]["outcome"] == "ok"
    assert WRONG not in combined_ocr.read_text() and "Page 1" in combined_ocr.read_text()
    assert json.loads(index.read_text())["parishes"] == {"another": {"start_page": 1, "end_page": 1}}
    assert len(PdfReader(pdf).pages) == 1


def test_verified_dromahair_copy_is_not_withheld(tmp_path):
    p = _write(tmp_path, "parishes/kilmore/dromahair-ocr.html", "<p>" + RIGHT + "</p>")
    status = {"parishes": {KEY: {"outcome": "ok", "last_pdf_sha256": "different"}}}
    assert apply(tmp_path, status) == set()
    assert p.is_file()
