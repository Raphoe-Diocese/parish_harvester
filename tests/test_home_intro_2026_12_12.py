"""Home page intro: new wording, Find button, all 26 diocese links (12/12/2026)."""
import importlib.util
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
spec = importlib.util.spec_from_file_location("site_header", REPO / "scripts" / "site_header.py")
sh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sh)

from harvester import site_builder

AZ_NAMES = [
    "Achonry", "Ardagh & Clonmacnoise", "Armagh", "Cashel & Emly", "Clogher", "Clonfert", "Cloyne",
    "Cork & Ross", "Derry", "Down & Connor", "Dromore", "Dublin", "Elphin", "Ferns", "Galway", "Kerry",
    "Kildare & Leighlin", "Killala", "Killaloe", "Kilmore", "Limerick", "Meath", "Ossory", "Raphoe",
    "Tuam", "Waterford & Lismore",
]


def _intro_of_builder() -> str:
    page = site_builder._landing_page(
        [{"key": "raphoe", "name": "Raphoe", "dot": "x", "updated": "13/12/2026", "ready_count": 1, "total_count": 2}]
    )
    m = re.search(r'<div class="intro pp-welcome.*?</div>', page, re.S)
    assert m
    return m.group(0)


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s)


def test_builder_and_site_header_intro_match():
    assert _norm(_intro_of_builder()) == _norm(sh.WELCOME)


def test_new_wording_and_old_paragraph_gone():
    for intro in (_intro_of_builder(), sh.WELCOME):
        assert "This week&#39;s parish newsletters from all over Ireland" in intro
        assert "Mass times, notices and parish news from all 26 dioceses, gathered every Sunday and free to read." in intro
        assert 'class="pp-find-btn" href="#" data-pp-find>Find your parish<' in intro
        assert "Or choose your diocese:" in intro
        assert "please check the newsletter or the parish before travelling" in intro
        assert "still growing" in intro
        assert 'href="mailto:bulletins@parishpress.ie"' in intro
        assert "work in progress" not in intro
        assert "Welcome to Parish Press" not in intro


def test_all_26_diocese_links_in_az_order_and_pages_exist():
    for intro in (_intro_of_builder(), sh.WELCOME):
        links = re.findall(r'<li><a href="(/dioceses/[^"]+/)">([^<]+)</a></li>', intro)
        assert len(links) == 26
        names = [n.replace("&amp;", "&") for _, n in links]
        assert names == AZ_NAMES
        assert names == sorted(names, key=str.lower)
        for href, _ in links:
            assert (REPO / "docs" / href.strip("/") / "index.html").exists(), href


def test_site_header_replaces_older_intro_once():
    old = ('<html><head></head><body><main><div class="intro pp-welcome">\n<h1>Welcome to Parish Press</h1>'
           '<p>old</p></div><p class="section-title">x</p></main></body></html>')
    once = sh.apply(old, "index.html")
    assert "pp-intro-v2" in once and "Welcome to Parish Press" not in once
    assert sh.apply(once, "index.html") == once
    assert once.count("pp-welcome-css") == 1


def test_home_search_and_dioceses_come_before_the_slideshow():
    """Frank 12/12/2026: readers reach Find your parish and the A-Z dioceses before the photos."""
    page = ('<html><head></head><body>\n<section class="hero-slider" data-hero-slider><div>slides</div></section>\n'
            '<div id="christmas-banner" class="pp-home-xmas" style="x">Christmas</div>\n'
            '<main class="content">\n    ' + sh.WELCOME + '\n    <p class="section-title">Dioceses</p>\n</main></body></html>')
    out = sh.apply(page, "index.html")
    assert out.index("pp-intro-v2") < out.index('<section class="hero-slider"')
    assert out.index("pp-home-top") < out.index("pp-intro-v2")
    assert out.count("pp-intro-v2") == 1 and out.count('class="pp-find-btn"') == 1
    assert '<p class="section-title">Dioceses</p>' in out
    assert sh.apply(out, "index.html").count("pp-home-top") == 1  # running twice changes nothing


def test_other_pages_keep_their_layout():
    page = ('<html><head></head><body><section class="hero-slider" data-hero-slider></section>'
            '<main class="content"><div class="intro">x</div></main></body></html>')
    assert "pp-home-top" not in sh.apply(page, "dioceses/raphoe/index.html")
