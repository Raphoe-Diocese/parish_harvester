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


def test_committed_diocesan_shells(tmp_path):
    """Use real viewer markup, without modifying or depending on the weekly PDFs."""
    from scripts import diocese_links
    checked = []
    docs = Path(__file__).resolve().parents[1] / "docs"
    for src in sorted((docs / "dioceses").glob("*/index.html")):
        page = src.read_text(encoding="utf-8")
        if 'id="panel-pdf"' not in page or 'id="parish-grid"' not in page:
            continue
        rel = src.relative_to(docs)
        index = tmp_path / rel
        index.parent.mkdir(parents=True)
        a = tmp_path / "parishes" / src.parent.name / "a.html"
        b = a.with_name("b.html")
        items = [diocese_links.Item("A", a, diocese_links.Page("week", pdf="a.pdf")),
                 diocese_links.Item("B", b, diocese_links.Page("none"))]
        page = diocese_links.strip_marks(page)
        page = diocese_links._insert_top(page, diocese_links._top_html(index, items, ""))
        page = diocese_links._insert_bottom(page, diocese_links._bottom_html(index, items),
                                            page.index('id="parish-grid"'))
        out = site_polish.apply(page, rel.as_posix())
        assert 'Choose your parish (1)' in out, rel
        assert 'Not available this week' in out, rel
        assert out.count('class="parish-link"') == page.count('class="parish-link"'), rel
        assert out.count('class="ocr-parish-masthead"') == page.count('class="ocr-parish-masthead"'), rel
        assert out.count('class="pp-dl-pdf"') == 1, rel
        assert 'href="#panel-pdf"' in out and 'href="#panel-ocr"' in out, rel
        checked.append(src.parent.name)
    if (docs / "dioceses" / "raphoe" / "index.html").exists():
        assert len(checked) >= 26, checked


def test_group_search_uses_published_path_and_current_pdf(tmp_path):
    from scripts import diocese_links as links
    index = tmp_path / "dioceses" / "example" / "index.html"
    index.parent.mkdir(parents=True)
    for (folder, old), key in links.GROUP_PAGES.items():
        prefix = f"/parishes/{folder}/"
        group = prefix + old + ".html"
        parish = prefix + key + ".html"
        for path in (group, parish):
            page = tmp_path / path.lstrip("/")
            page.parent.mkdir(parents=True, exist_ok=True)
            holding = '<meta name="pp-holding-page">' if path == group else '<h1>Parish</h1>'
            page.write_text(holding)
        grid = ('<ul id="parish-grid" class="parish-grid"><li class="parish-item" data-name="a">'
                f'<a class="parish-link" href="../..{group}">Parish</a></li></ul>')
        assert links.prefer_current_group_page(tmp_path, index, grid, {}, "") == grid
        rows = [['x', 'y', parish]]
        site_header.align_group_results(rows, {group: "missing"})
        assert rows[0][2] == group
        page.with_suffix(".pdf").touch()
        changed = links.prefer_current_group_page(tmp_path, index, grid, {}, "")
        assert f'href="../..{parish}"' in changed
        rows = [['x', 'y', parish]]
        site_header.align_group_results(rows, {parish: "current", group: "missing"})
        assert rows[0][2] == parish
