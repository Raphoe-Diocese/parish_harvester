"""Item 1: no "Open PDF" / "Download" buttons with href="" when there is no PDF."""
import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
spec = importlib.util.spec_from_file_location("site_polish", REPO / "scripts" / "site_polish.py")
sp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sp)

from ocr.generate_bulletin_pages import pdf_inpage_viewer_html

PAGE = (
    '<header><a class="download-link-top pdf-force-download" href="" download="bulletin.pdf">Download (PDF)</a></header>\n'
    '<div class="pdf-inpage-toolbar">\n<div class="pdf-inpage-backup">\n'
    '  <a class="pdf-open-newtab" href="" target="_blank" rel="noopener noreferrer">Open PDF</a>\n'
    '  <a class="pdf-force-download" href="" download="bulletin.pdf">Download</a>\n</div></div>\n'
    '<div class="top"><a class="download-link" href="">Open PDF</a></div>\n'
    '<a href="">keep me</a>'
)


def test_generator_omits_buttons_without_pdf():
    out = pdf_inpage_viewer_html("")
    assert 'href=""' not in out
    assert "Open PDF" not in out and ">Download<" not in out


def test_generator_keeps_buttons_with_pdf():
    out = pdf_inpage_viewer_html("../mega_pdf/kerry_mega_bulletin.pdf")
    assert ">Open PDF</a>" in out and ">Download</a>" in out


def test_deploy_script_removes_only_empty_buttons():
    out = sp.apply(PAGE, "parishes/x/y-pdf.html")
    assert "Open PDF" not in out and "Download" not in out
    assert "pdf-inpage-backup" not in out
    assert '<a href="">keep me</a>' in out


def test_deploy_script_keeps_real_buttons_and_is_idempotent():
    real = '<a class="pdf-open-newtab" href="/a.pdf" target="_blank">Open PDF</a><a class="download-link" href="/a.pdf">Open PDF</a>'
    assert sp.apply(real, "x.html") == real
    once = sp.apply(PAGE, "x.html")
    assert sp.apply(once, "x.html") == once
