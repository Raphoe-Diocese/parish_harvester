"""Item 5: exactly one <h1> on the home page; one on each viewer -pdf/-ocr page."""
import importlib.util
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
spec = importlib.util.spec_from_file_location("site_polish", REPO / "scripts" / "site_polish.py")
sp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sp)

from harvester import site_builder

HOME = (
    '<div class="hero-slide"><h1 class="hero-slide-title">A</h1></div>'
    '<div class="hero-slide"><h1 class="hero-slide-title">B</h1></div>'
    '<div class="intro"><h1>Welcome</h1></div>'
)
VIEWER = ('<html><head></head><body><div class="top-left"><a class="back-link" href="x">b</a>'
          '<span class="title-line">CHARLESTOWN</span></div></body></html>')


def test_builder_writes_h2_hero_titles_and_one_h1():
    page = site_builder._landing_page(
        [{"key": "raphoe", "name": "Raphoe", "dot": "x", "updated": "13/12/2026", "ready_count": 1, "total_count": 2}]
    )
    assert page.count("<h1") == 1
    assert '<h2 class="hero-slide-title">' in page and '<h1 class="hero-slide-title">' not in page


def test_deploy_fix_home_keeps_class_and_text():
    out = sp.apply(HOME, "index.html")
    assert out.count("<h1") == 1 and "<h1>Welcome</h1>" in out
    assert '<h2 class="hero-slide-title">A</h2>' in out and '<h2 class="hero-slide-title">B</h2>' in out


def test_viewer_pages_get_single_h1_with_same_text():
    for rel in ("parishes/achonry/charlestown-pdf.html", "bulletins/achonry-2026-12-13-ocr.html"):
        out = sp.apply(VIEWER, rel)
        assert len(re.findall(r"<h1\b", out)) == 1
        assert '<h1 class="title-line">CHARLESTOWN</h1>' in out
        assert "h1.title-line{margin:0}" in out
        assert sp.apply(out, rel) == out


def test_pages_that_already_have_an_h1_are_left_alone():
    page = '<h1>Own</h1><span class="title-line">x</span>'
    assert sp.apply(page, "parishes/a/b-ocr.html") == page


def test_share_does_not_change_headings_or_other_content_on_ordinary_pages():
    rel = "dioceses/raphoe/index.html"
    share_tag = '<script src="/assets/share.js?v=20261217-sitewide" defer></script>\n'
    for page in (VIEWER, VIEWER.replace("<body>", "<body><h1>Own</h1>")):
        out = sp.apply(page, rel)
        assert out.count("/assets/share.js") == 1
        assert out.replace(share_tag, "", 1) == page
        assert sp.apply(out, rel) == out
