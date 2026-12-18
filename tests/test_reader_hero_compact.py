from pathlib import Path

from scripts import site_polish


def test_reading_assets_include_hero_only_holding_pages_without_viewer_javascript():
    html = ('<html><head></head><body><main class="page"><header class="header has-hero">'
            '<a class="back-link" href="/dioceses/raphoe/">Back</a><h1>Gweedore</h1>'
            '</header></main></body></html>')
    for path in ("parishes/raphoe/gweedore.html", "dioceses/raphoe/index.html"):
        out = site_polish.apply(html, path)
        assert '/assets/reader.css?v=20261218b' in out
        assert 'reader.js' not in out
        assert 'href="/dioceses/raphoe/">Back</a>' in out
        assert site_polish.apply(out, path) == out
    assert 'reader.css' not in site_polish.apply(html, "unrelated/index.html")


def test_reader_css_keeps_hero_banners_in_flow_without_changing_home_slider():
    css = (Path(__file__).resolve().parents[1] / "docs/assets/reader.css").read_text()
    assert ':is(#christmas-banner,#events-banner){position:relative;' in css
    assert 'white-space:normal' in css
    assert '--pp-desktop-hero-photo-height:360px' in css
    assert '.hero-slider{height:var(--pp-desktop-hero-photo-height)}' in css
    assert 'min-height:var(--pp-desktop-hero-photo-height)' in css
    assert 'body .hero-slider{height:clamp(155px,26vw,228px);min-height:0}' in css


def test_previously_polished_page_migrates_once_without_moving_seasonal_bars():
    html = ('<html><head><link rel="stylesheet" href="/assets/reader.css?v=20261217c">'
            '</head><body><main class="page"><header class="header has-hero">'
            '<div id="christmas-banner"><a href="/christmas/raphoe/">Christmas</a></div>'
            '<a class="back-link" href="/dioceses/raphoe/">Back</a><h1>Gweedore</h1>'
            '<div id="events-banner"><a href="/events/raphoe/">Events</a></div>'
            '</header></main></body></html>')
    result = site_polish.reader_layout(html, "parishes/raphoe/gweedore.html")
    assert result == (html.replace("20261217c", "20261218b")
                      .replace('<a class="back-link"', '<div class="pp-hero-photo"><a class="back-link"')
                      .replace('<div id="events-banner"', '</div><div id="events-banner"'))
    assert site_polish.reader_layout(result, "parishes/raphoe/gweedore.html") == result
