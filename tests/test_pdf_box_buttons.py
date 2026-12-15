"""Open PDF / Download are proper 44px buttons in the PDF box header."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

from ocr.generate_bulletin_pages import pdf_inpage_viewer_css, pdf_inpage_viewer_html

JS = Path("docs/assets/pdf-inpage-viewer.js").read_text(encoding="utf-8")
BTN = "a.pdf-open-newtab"
BTN2 = "a.pdf-force-download"


class PdfBoxButtonTests(unittest.TestCase):
    def test_static_markup_keeps_classes_and_order(self) -> None:
        html_out = pdf_inpage_viewer_html("../mega_pdf/kerry_mega_bulletin.pdf")
        toolbar = html_out.split('class="pdf-inpage-toolbar"', 1)[1].split("pdf-inpage-status", 1)[0]
        self.assertIn('class="pdf-inpage-backup"', toolbar)
        self.assertLess(toolbar.index('class="pdf-open-newtab"'), toolbar.index('class="pdf-force-download"'))
        self.assertIn(">Open PDF</a>", toolbar)
        self.assertIn(">Download</a>", toolbar)
        self.assertIn('target="_blank"', toolbar)
        self.assertIn("download=", toolbar)

    def test_generator_css_makes_44px_teal_buttons(self) -> None:
        css = pdf_inpage_viewer_css()
        self.assertIn(BTN, css)
        self.assertIn(BTN2, css)
        self.assertIn("min-height:44px", css)
        self.assertIn("min-width:44px", css)
        self.assertIn("justify-content:space-between", css)
        self.assertIn("flex-wrap:nowrap", css)
        self.assertIn("focus-visible", css)
        self.assertIn("background:#166678", css)

    def test_js_injects_one_style_block_scoped_to_toolbar(self) -> None:
        self.assertIn('id = "pp-pdf-toolbar-style"', JS)
        self.assertIn('getElementById("pp-pdf-toolbar-style")', JS)
        self.assertIn("ensureToolbarButtonStyles();", JS.split("function buildViewer", 1)[1])
        block = JS.split("function ensureToolbarButtonStyles", 1)[1].split("function buildViewer", 1)[0]
        self.assertIn("min-height:44px", block)
        self.assertIn("min-width:44px", block)
        self.assertIn("space-between", block)
        self.assertIn("focus-visible", block)
        # Every rule is scoped to the toolbar so nothing else on the page changes.
        for sel in re.findall(r'"([^"{]+)\{', block):
            self.assertTrue(".pdf-inpage-toolbar" in sel or ".pdf-inpage-viewer .pdf-inpage-status" in sel, sel)
        # Wins over the generated pages' inline `.pdf-inpage-backup a` rule.
        self.assertIn("html body .pdf-inpage-toolbar", block)

    def test_status_strip_is_menu_teal_with_amber_error(self) -> None:
        css = pdf_inpage_viewer_css()
        block = JS.split("function ensureToolbarButtonStyles", 1)[1].split("function buildViewer", 1)[0]
        for text in (css, block):
            self.assertIn(".pdf-inpage-status{background:#166678", text.replace(" {{", "{").replace(": ", ":"))
            self.assertIn("is-error", text)
            self.assertIn("#ffd89a", text)
        self.assertNotIn("#1f3d3c", css)
        self.assertNotIn("#1f3d3c", JS)
        set_status = JS.split("function setStatus", 1)[1].split("function pdfFilename", 1)[0]
        self.assertIn('classList.toggle("is-error"', set_status)
        self.assertNotIn("#7f1d1d", set_status)

    def test_js_markup_keeps_hooks(self) -> None:
        build = JS.split("function buildViewer", 1)[1].split("function unloadIframe", 1)[0]
        self.assertIn('class="pdf-open-newtab"', build)
        self.assertIn('class="pdf-force-download"', build)
        self.assertIn('target="_blank" rel="noopener noreferrer">Open PDF</a>', build)
        self.assertIn(">Download</a>", build)


if __name__ == "__main__":
    unittest.main()
