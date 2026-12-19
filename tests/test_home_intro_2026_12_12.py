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
        assert "Parish newsletters we have found, with their Mass times and notices, from the dioceses of Ireland." in intro
        assert 'class="pp-find-btn" href="#" data-pp-find>' in intro and 'Find your parish</a>' in intro
        assert 'class="pp-find-ico"' in intro  # magnifying-glass icon so it reads as a search (Frank 12/12/2026)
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
