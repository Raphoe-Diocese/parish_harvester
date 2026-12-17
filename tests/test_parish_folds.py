from pathlib import Path
from tempfile import TemporaryDirectory
from scripts import site_header, site_polish


def test_directory_and_finder():
    statuses = {}
    with TemporaryDirectory() as tmp:
        site = Path(tmp)
        for slug, kind in (("killala", "top"), ("down_and_connor", "bottom")):
            folder = site / "dioceses" / slug
            folder.mkdir(parents=True)
            href = f"../../parishes/{slug}/ballycastle.html"
            entry = f'<li><a class="pp-dl-n" href="{href}">Ballycastle</a></li>'
            (folder / "index.html").write_text(f"<!--pp-dl:{kind}-->{entry}<!--/pp-dl:{kind}-->")
        statuses = site_header.published_status(site)
    assert statuses == {"/parishes/killala/ballycastle.html": "current",
                        "/parishes/down_and_connor/ballycastle.html": "missing"}


def test_closed_lists_keep_links_and_reader():
    page = """<html><head></head><body>
<!--pp-dl:top--><section id="pp-this-week"><h2>This week's newsletters</h2>
<p class="pp-dl-sub">Tap your parish</p>
<ul class="pp-dl-list"><li><a class="pp-dl-n" href="a.html">A</a>
<a class="pp-dl-pdf" href="a.pdf">PDF</a></li></ul></section><!--/pp-dl:top-->
<section class="diocese-intro"><ul class="intro-names"><li>Gaoth Dobhair</li></ul></section>
<div id="panel-pdf"></div><div id="panel-ocr"></div>
<section class="parish-section"><h2>Parishes</h2><ul id="parish-grid"></ul></section>
<!--pp-dl:bottom--><section id="pp-no-newsletter"><ul class="pp-dl-list">
<li><a class="pp-dl-n" href="b.html">B</a></li></ul></section><!--/pp-dl:bottom-->
</body></html>"""
    rel = "dioceses/killala/index.html"
    out = site_polish.apply(page, rel)
    assert site_polish.apply(out, rel) == out
    assert out.count('<details class="pp-fold"') == out.count("</details>") == 3
    assert "Tap your parish" not in out
    for part in ('Choose your parish (1)', 'Not available this week', 'Gaoth Dobhair',
                 'href="a.html"', 'href="a.pdf"', 'href="b.html"', 'href="#panel-ocr"',
                 'href="#panel-pdf"', 'id="pp-no-newsletter"'):
        assert out.count(part) == 1
    assert out.index("Not available this week") < out.index('id="panel-pdf"')
