"""Diocese page <-> parish page links (scripts/diocese_links.py, Frank 15/12/2026)."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts import diocese_links as dl  # noqa: E402

INTRO = (
    '<section class="diocese-intro" aria-label="This week\'s newsletters">'
    '<p class="intro-count">3 of 6 parishes have a newsletter here this week.</p>'
    '<div class="intro-never"><h3>Newsletter on Facebook only</h3><ul class="intro-names">'
    '<li><a href="../../parishes/raphoe/fb.html">Fbville</a> — <a href="https://facebook.com/x">their Facebook page</a></li>'
    '</ul></div>'
    '<div class="intro-stale"><h3>Not posted yet this week</h3><ul class="intro-names"><li>Old Place</li></ul></div>'
    "</section>"
)
SIGNUP = '<section id="pp-signup"><form id="pp-signup-form"></form></section>'


def _grid(names):
    items = "".join(
        f'<li class="parish-item" data-name="{n.lower()}"><a class="parish-link" '
        f'href="../../parishes/raphoe/{k}.html" target="_blank" rel="noopener noreferrer">{n}</a></li>'
        for n, k in names
    )
    return f'<section class="parish-section"><ul id="parish-grid" class="parish-grid">{items}</ul></section>'


def _page(body, back="../../dioceses/raphoe/index.html"):
    return (
        f'<html><head><title>x</title></head><body><div class="page"><header class="header">'
        f'<a class="back-link" href="{back}">Back</a><h1>X Parish Newsletter</h1></header>{SIGNUP}{body}</div></body></html>'
    )


def _site(tmp_path, extra_week=0):
    site = tmp_path / "site"
    d = site / "parishes" / "raphoe"
    d.mkdir(parents=True)
    names = [("Annagry", "annagry"), ("Ardara", "ardara"), ("Fbville", "fb"),
             ("Glenfin", "glenfin"), ("Killymard", "killymard"), ("Zeta", "zeta")]
    for i in range(extra_week):
        names.append((f"Extra{i:02d}", f"extra{i:02d}"))
    for n, k in names:
        if k in ("annagry", "ardara", "zeta") or k.startswith("extra"):
            own = '<section class="parish-section"><ul id="parish-grid" class="parish-grid"><li class="parish-item" data-name="a"><a class="parish-link" href="killymard.html">Killymard</a></li></ul></section>'
            (d / f"{k}.html").write_text(_page("<p>newsletter</p>" + own), encoding="utf-8")
            (d / f"{k}.pdf").write_bytes(b"%PDF-1.4 " + k.encode())
        elif k == "glenfin":
            (d / f"{k}.html").write_text(
                _page('<p class="stale-note">This is the newsletter from 06/12/2026 — this week\'s isn\'t online yet</p>'
                      '<section class="parish-section"><ul id="parish-grid" class="parish-grid"></ul></section>'),
                encoding="utf-8")
            (d / f"{k}.pdf").write_bytes(b"%PDF-1.4 old")
        else:
            (d / f"{k}.html").write_text(
                _page('<meta name="pp-holding-page"><main class="holding"><h2>Where to look instead</h2></main>'),
                encoding="utf-8")
    (d / "annagry-ocr.html").write_text("<p>OCR text</p>", encoding="utf-8")
    index = site / "dioceses" / "raphoe"
    index.mkdir(parents=True)
    names.sort(key=lambda t: t[0].lower())
    (index / "index.html").write_text(
        '<html><head></head><body><div class="page"><header><h1>Raphoe parish newsletters</h1>'
        '<p class="meta">This week&#x27;s newsletters — 13/12/2026.</p></header>'
        + SIGNUP + INTRO + _grid(names) + "</div></body></html>",
        encoding="utf-8",
    )
    return site


def _snapshot(site, suffixes):
    return {p: p.read_bytes() for p in site.rglob("*") if p.suffix in suffixes}


def test_top_list_links_each_week_parish_and_pdf_above_signup(tmp_path):
    site = _site(tmp_path)
    dl.main(str(site))
    page = (site / "dioceses/raphoe/index.html").read_text(encoding="utf-8")
    top = re.search(r'<section class="pp-dl-wk".*?</section>', page, re.S).group(0)
    assert page.index('id="pp-this-week"') < page.index('id="pp-signup"')
    for key in ("annagry", "ardara", "zeta"):
        assert f'href="../../parishes/raphoe/{key}.html"' in top
        assert f'href="../../parishes/raphoe/{key}.pdf"' in top
    for key in ("glenfin", "killymard", "fb"):
        assert f"/{key}." not in top
    assert "couldn't find" in top and "No newsletter" not in page


def test_bottom_list_and_az_marks(tmp_path):
    site = _site(tmp_path)
    dl.main(str(site))
    page = (site / "dioceses/raphoe/index.html").read_text(encoding="utf-8")
    bottom = re.search(r'<section class="pp-dl-none".*?</section>', page, re.S).group(0)
    assert '<span class="pp-dl-later">Newsletters we couldn&#39;t find</span></h2>' in bottom
    assert "older issue, 06/12/2026" in bottom and "newsletter on Facebook only" in bottom
    assert "annagry" not in bottom
    assert page.index('id="pp-no-newsletter"') > page.index('id="parish-grid"')
    grid = re.search(r'<ul id="parish-grid".*?</ul>', page, re.S).group(0)
    assert re.search(r'killymard\.html"[^>]*>Killymard</a> <small class="pp-dl-tag">(?:<span [^>]*hidden>not in yet</span>){2}<span class="pp-dl-later">not found this week', grid)
    assert re.search(r'glenfin\.html"[^>]*>Glenfin</a> <small class="pp-dl-tag">older issue, 06/12/2026', grid)
    assert "pp-dl-tag" not in re.search(r'<li[^>]*"annagry".*?</li>', grid, re.S).group(0)


def test_scoreboard_inputs_unchanged(tmp_path):
    site = _site(tmp_path)
    before = (site / "dioceses/raphoe/index.html").read_text(encoding="utf-8")
    dl.main(str(site))
    after = (site / "dioceses/raphoe/index.html").read_text(encoding="utf-8")
    anchors = lambda t: re.findall(r'<a class="parish-link" href="[^"]*"', t)  # noqa: E731
    assert anchors(before) == anchors(after)
    for cls in ("intro-never", "intro-stale", "intro-count"):
        assert re.findall(rf'class="{cls}">(.*?)</(?:div|p)>', before, re.S) == \
            re.findall(rf'class="{cls}">(.*?)</(?:div|p)>', after, re.S)
    assert after.count('id="pp-signup-form"') == 1 and after.count("<form") == before.count("<form")
    assert "pp-feedback" not in after


def _block(page):
    m = re.search(r'<section class="pp-dl-oth".*?</section>', page, re.S)
    return m.group(0) if m else None


def test_holding_pages_get_other_newsletters_full_pages_keep_their_own_list(tmp_path):
    site = _site(tmp_path)
    dl.main(str(site))
    for key in ("annagry", "glenfin"):  # these already carry the site's own "Other parishes" list
        page = (site / f"parishes/raphoe/{key}.html").read_text(encoding="utf-8")
        assert _block(page) is None
        assert page.count('id="parish-grid"') == 1
    page = (site / "parishes/raphoe/annagry.html").read_text(encoding="utf-8")
    assert re.search(r'killymard\.html">Killymard</a> <small class="pp-dl-tag">.*?not found this week', page)
    holding = (site / "parishes/raphoe/killymard.html").read_text(encoding="utf-8")
    block = _block(holding)
    assert "Other newsletters in Raphoe this week" in block
    assert "../../dioceses/raphoe/index.html" in block
    assert holding.index("pp-other-newsletters") > holding.index("</main>")
    assert 'href="annagry.html"' in block and 'href="zeta.html"' in block
    assert 'href="glenfin.html"' not in block and 'href="killymard.html"' not in block
    assert holding.count('id="pp-signup-form"') == 1


def test_nearest_alphabetical_neighbours_first_when_many(tmp_path):
    site = _site(tmp_path, extra_week=20)
    d = site / "parishes/raphoe"
    (d / "extra10.pdf").unlink()
    (d / "extra10.html").write_text(
        _page('<meta name="pp-holding-page"><main class="holding"><h2>Where to look instead</h2></main>'),
        encoding="utf-8")
    dl.main(str(site))
    block = _block((d / "extra10.html").read_text(encoding="utf-8"))
    hrefs = re.findall(r'class="pp-dl-n" href="([^"]+)"', block)
    assert len(hrefs) == dl.NEAR
    assert set(hrefs[:2]) == {"extra09.html", "extra11.html"}
    assert "extra10.html" not in hrefs
    assert "See all 22 newsletters" in block


HEADER = (
    '<div id="pp-site-header" role="banner"><style>.pp-list{display:block}</style>'
    '<ul class="pp-list"><li><a href="/dioceses/achonry/">Achonry</a></li></ul>'
    '<ul class="pp-res"><li class="pp-none">No parish found</li></ul></div>'
)


def test_header_untouched_and_css_cannot_match_header_elements(tmp_path):
    site = _site(tmp_path)
    for p in list((site / "parishes/raphoe").glob("*.html")) + [site / "dioceses/raphoe/index.html"]:
        t = p.read_text(encoding="utf-8")
        if "-ocr" not in p.name:
            p.write_text(t.replace('<div class="page">', HEADER + '<div class="page">', 1), encoding="utf-8")
    dl.main(str(site))
    for p in list((site / "parishes/raphoe").glob("*.html")) + [site / "dioceses/raphoe/index.html"]:
        t = p.read_text(encoding="utf-8")
        if "-ocr" in p.name:
            continue
        assert HEADER in t
        css = re.search(r'<style id="pp-dl-css">(.*?)</style>', t, re.S).group(1)
        css = re.sub(r"@media[^{]*\{", "", css)
        selectors = [x for rule in re.findall(r"([^{}]+)\{[^{}]*\}", css) for x in rule.split(",")]
        assert selectors
        for sel in selectors:
            assert "pp-dl-" in sel or sel.strip().startswith("ul.parish-grid"), sel
            assert not re.search(r"\.pp-(?:list|none|res|dio|find|top|bar|in)\b", sel), sel
    # the old shared names are gone from everything we add
    new = (site / "dioceses/raphoe/index.html").read_text(encoding="utf-8")
    added = re.search(r"<!--pp-dl:top-->.*<!--/pp-dl:bottom-->", new, re.S).group(0)
    assert not re.search(r'class="pp-(?:list|none|wk|oth|n|pdf|more|sub|note|st|tag)\b', added)


def test_no_bulletin_attribute_beside_stale_note_is_older_even_with_a_pdf(tmp_path):
    site = _site(tmp_path)
    d = site / "parishes/raphoe"
    (d / "ardara.html").write_text(
        _page('<p class="stale-note" data-no-bulletin="1">There is no newsletter for this Sunday.</p>'
              '<section class="parish-section"><ul id="parish-grid" class="parish-grid"></ul></section>'),
        encoding="utf-8")
    assert (d / "ardara.pdf").is_file()
    dl.main(str(site))
    page = (site / "dioceses/raphoe/index.html").read_text(encoding="utf-8")
    top = re.search(r'<section class="pp-dl-wk".*?</section>', page, re.S).group(0)
    bottom = re.search(r'<section class="pp-dl-none".*?</section>', page, re.S).group(0)
    assert "ardara" not in top and "ardara.html" in bottom


def test_older_issue_never_shows_this_weeks_date(tmp_path):
    site = _site(tmp_path)
    d = site / "parishes/raphoe"
    (d / "ardara.html").write_text(
        _page('<p class="stale-note">This is the newsletter from 13/12/2026 — this week\'s isn\'t online yet</p>'
              '<section class="parish-section"><ul id="parish-grid" class="parish-grid"></ul></section>'),
        encoding="utf-8")
    dl.main(str(site))
    page = (site / "dioceses/raphoe/index.html").read_text(encoding="utf-8")
    assert "13/12/2026</small>" not in page and "older issue, 13/12/2026" not in page
    assert re.search(r'ardara\.html"[^>]*>Ardara</a> <small class="pp-dl-tag">older issue</small>', page)
    assert "older issue, 06/12/2026" in page  # Glenfin, genuinely earlier


def test_parish_diocese_comes_from_back_link_not_first_diocese_link(tmp_path):
    site = _site(tmp_path)
    other = site / "dioceses/achonry"
    other.mkdir()
    (other / "index.html").write_text((site / "dioceses/raphoe/index.html").read_text(encoding="utf-8")
                                      .replace("Raphoe", "Achonry").replace("raphoe", "achonry"), encoding="utf-8")
    f = site / "parishes/raphoe/killymard.html"
    t = f.read_text(encoding="utf-8").replace('<div class="page">', HEADER + '<div class="page">', 1)
    f.write_text(t, encoding="utf-8")
    dl.main(str(site))
    block = _block(f.read_text(encoding="utf-8"))
    assert "Other newsletters in Raphoe this week" in block
    # no back link at all: the folder decides
    t = f.read_text(encoding="utf-8")
    t = dl.strip_marks(t).replace('class="back-link"', 'class="x"')
    f.write_text(t, encoding="utf-8")
    dl.main(str(site))
    assert "Other newsletters in Raphoe this week" in _block(f.read_text(encoding="utf-8"))


def test_rerun_is_identical_strip_restores_and_no_pdf_or_text_change(tmp_path):
    site = _site(tmp_path)
    pdfs_ocr = _snapshot(site, {".pdf"}) | {site / "parishes/raphoe/annagry-ocr.html": (site / "parishes/raphoe/annagry-ocr.html").read_bytes()}
    originals = {p: p.read_text(encoding="utf-8") for p in site.rglob("*.html") if not p.name.endswith("-ocr.html")}
    dl.main(str(site))
    once = {p: p.read_bytes() for p in originals}
    dl.main(str(site))
    assert once == {p: p.read_bytes() for p in originals}
    for p, text in originals.items():
        assert dl.strip_marks(p.read_text(encoding="utf-8")) == text, p
    for p, data in pdfs_ocr.items():
        assert p.read_bytes() == data


def test_an_earlier_paper_that_is_for_this_sunday_too_says_which_one_it_is(tmp_path):
    """Christmas 2026: the paper of 20/12 may stand for 27/12. The list says so before anybody taps."""
    site = _site(tmp_path)
    zeta = site / "parishes/raphoe/zeta.html"
    zeta.write_text(zeta.read_text().replace("<p>newsletter</p>", '<header class="ocr-parish-masthead" data-seen-for="2026-12-13" data-also-printed="2026-12-06"></header>'))
    dl.main(str(site))
    page = (site / "dioceses/raphoe/index.html").read_text(encoding="utf-8")
    top = re.search(r'<section class="pp-dl-wk".*?</section>', page, re.S).group(0)
    assert '>Zeta <small>newsletter of 06/12/2026, for this Sunday too</small></a>' in top and top.count("<small>") == 1
    before = page
    dl.main(str(site))
    assert (site / "dioceses/raphoe/index.html").read_text(encoding="utf-8") == before
