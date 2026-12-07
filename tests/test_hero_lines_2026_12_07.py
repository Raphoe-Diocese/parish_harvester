import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import enrich_site as es  # noqa: E402
import reword_pages as rw  # noqa: E402

PAGE = (
    '<html><head><title>x</title></head><body><header class="header has-hero" style="">'
    '<a class="back-link" href="../../index.html">← Back to home</a><h1>R</h1>'
    '<a class="hero-text-link" href="#panel-ocr">Read the text version</a></header>'
    '<section id="pp-signup">s</section></body></html>'
)


def test_lines_go_inside_hero_once():
    t = es._put_in_hero(PAGE, '<div id="christmas-banner" class="hero-line">c</div>', top=True)
    t = es._put_in_hero(t, '<div id="events-banner" class="hero-line">e</div>', top=False)
    t = es._put_in_hero(t, "", top=False)  # CSS is added only once
    head_end = t.index("</header>")
    assert t.index('id="christmas-banner"') < t.index("Read the text version") < t.index('id="events-banner"') < head_end
    assert t.index("back-link") < t.index('id="christmas-banner"')
    assert t.count('id="pp-hero-lines-css"') == 1


def test_no_hero_returns_none():
    assert es._put_in_hero("<html><head></head><body></body></html>", "x", top=True) is None


def test_reword_newsletter_not_bulletin():
    out = rw.reword('<p title="Search bulletin text">Bulletin PDF pages bulletins@parishpress.ie</p>'
                    '<a href="/bulletins/x">Open bulletin</a><script>var bulletin=1</script>', False, False)
    assert "Search newsletter text" in out and "Newsletter PDF pages" in out
    assert "bulletins@parishpress.ie" in out and 'href="/bulletins/x"' in out and "var bulletin=1" in out


def test_reword_home_card_and_unfinished():
    card = ('<span class="live-card-ready">🟡 Bulletins available</span><span class="live-card-count">12/24 available</span>'
            '<p class="intro-wip">This page is unfinished. We will make small improvements.</p>')
    out = rw.reword(card, True, False)
    assert "12 of 24 parishes" in out and "unfinished" not in out and "🟡" not in out


def test_css_replaced_not_skipped_and_christmas_pill_one_line():
    old = PAGE.replace("</head>", '<style id="pp-hero-lines-css">.old{}</style></head>')
    t = es._add_hero_css(old)
    assert t.count('id="pp-hero-lines-css"') == 1 and ".old{}" not in t
    assert es._add_hero_css(t) == t
    css = es.HERO_LINES_CSS
    assert "white-space:nowrap" in css and "text-overflow:ellipsis" in css and "calc(100% - 36px)" in css
    assert "padding-bottom:14px" in css and "margin:0 0 22px" in css and "margin:18px auto 0" in css


def test_christmas_text_in_the_diocese(tmp_path):
    d = tmp_path / "dioceses" / "raphoe"
    d.mkdir(parents=True)
    (d / "index.html").write_text(PAGE, encoding="utf-8")
    assert es._add_diocese_banners(tmp_path, 2026, {"raphoe": ("Raphoe", 17)}) == 1
    t = (d / "index.html").read_text(encoding="utf-8")
    assert "Christmas 2026 in the diocese: Mass times &amp; events from 17 parishes" in t
    assert "Raphoe:" not in t
