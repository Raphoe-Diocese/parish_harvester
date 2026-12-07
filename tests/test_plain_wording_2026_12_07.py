"""Plain wording (Frank 07/12/2026): no mega/collated/stitch/OCR words readers see."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import reword_pages  # noqa: E402
import add_holding_pages  # noqa: E402

OLD_DIOCESE = (
    "<title>Raphoe Collated Bulletin — 06/12/2026</title>"
    "<h1>Raphoe Collated Bulletin</h1><p class=\"meta\">This week&#x27;s bulletin — 06/12/2026.</p>"
    '<a class="download-link-top pdf-force-download" href="x.pdf" download>Download PDF</a>'
    "<h2>Bulletin — Original PDF Version</h2><h2>Bulletin — OCR Extracted Plain Text</h2>"
    "<p>This collated bulletin is a large file.</p>"
)


def test_reword_diocese_page():
    out = reword_pages.reword(OLD_DIOCESE, True, False)
    assert "<title>Raphoe parish newsletters – 06/12/2026 | Parish Press</title>" in out
    assert "<h1>Raphoe parish newsletters</h1>" in out
    assert "This week's newsletters — 06/12/2026." in out
    assert ">Download all (PDF)</a>" in out
    assert "Text version" in out and "Original PDF" in out
    for word in ("ollated", "OCR", "Mega"):
        assert word not in out
    assert reword_pages.reword(out, True, False) == out  # safe to run again


def test_reword_parish_page():
    page = '<a class="download-link-top" href="a.pdf">Download PDF</a><a>← Back to Raphoe Diocese bulletin</a>' \
           "<p>Bulletin for X. Part of the Raphoe Diocese collated bulletin.</p>"
    out = reword_pages.reword(page, False, True)
    assert "Download (PDF)" in out
    assert "← Back to Raphoe newsletters</a>" in out
    assert "Also in the Raphoe Diocese newsletters." in out


def test_holding_page_facebook_and_nothing_online_wording():
    fb = add_holding_pages._where_they_post("https://www.facebook.com/x")
    assert "their Facebook page" in fb and "can't collect" in fb
    body = add_holding_pages._holding_body("Burt", "Raphoe", "../x.html", "", False)
    assert "stitch" not in body.lower() and "collated" not in body.lower()
