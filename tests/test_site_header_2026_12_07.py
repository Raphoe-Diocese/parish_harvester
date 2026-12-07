"""Site header (scripts/site_header.py): idempotent, one per page, all 26 dioceses."""
import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
spec = importlib.util.spec_from_file_location("site_header", REPO / "scripts" / "site_header.py")
sh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sh)

from harvester.hero_slides import HERO_SLIDES

HOME = ('<html><head></head><body>\n<div class="topbar">\n<div class="topbar-inner">'
        '<div class="brand">Parish Press</div>\n<p class="topbar-tagline">Weekly parish newsletters, free to read.</p>'
        '</div>\n</div>\n<main>x</main></body></html>')
EVENTS = '<html><head></head><body>\n  <div class="topbar"><a href="/">Parish Press</a> · Irish Catholic Bulletins</div>\n<main>y</main></body></html>'


def test_all_26_diocese_links():
    out = sh.apply(HOME, "index.html")
    keys = {s.diocese_key for s in HERO_SLIDES if s.diocese_key}
    assert len(keys) == 26
    assert keys == sh.SLUGS
    for k in keys:
        assert f'href="/dioceses/{k}/"' in out


def test_idempotent_and_single_header():
    once = sh.apply(HOME, "index.html")
    twice = sh.apply(once, "index.html")
    assert once == twice
    assert twice.count('id="pp-site-header"') == 1
    assert twice.count('id="pp-site-header-font"') == 1


def test_old_strips_removed():
    for src, rel in ((HOME, "index.html"), (EVENTS, "events/raphoe/index.html")):
        out = sh.apply(src, rel)
        assert 'class="topbar"' not in out
        assert "free to read" not in out
        assert "Irish Catholic Bulletins" not in out
        assert "<main>" in out


def test_weekly_email_target():
    assert 'href="/dioceses/raphoe/#pp-signup"' in sh.apply(EVENTS, "events/raphoe/index.html")
    assert "#pp-signup" not in sh.apply(HOME, "index.html")


def test_redirect_and_pdf_pages_skipped():
    assert not sh.wanted("parishes/raphoe/x-pdf.html")
    assert sh.apply('<html><head><meta http-equiv="refresh" content="0"></head><body>r</body></html>', "a.html").count("pp-site-header") == 0
