"""Once Christmas Day is past, no Christmas times are published (Frank, 30/12/2026)."""
from datetime import date

from scripts import build_search_files, enrich_site, site_header


def _build(tmp_path, monkeypatch, today):
    entry = {"key": "fernhill", "folder": "raphoe", "name": "Fernhill", "times": {"eve": [], "day": []}, "href": "/x"}
    monkeypatch.setattr(enrich_site, "christmas_entries", lambda *a, **k: {"by_diocese": {"Raphoe": [entry]}, "slug_for": {"Raphoe": "raphoe"}, "review": []})
    for name in ("write_christmas_review", "_add_home_banner", "_add_diocese_banners"):
        monkeypatch.setattr(enrich_site, name, lambda *a, **k: None)
    for name in ("add_neighbours", "add_lists", "add_christmas_to_parish_pages"):
        monkeypatch.setattr(enrich_site, name, lambda *a, **k: 0)
    monkeypatch.setattr(enrich_site, "build_new_year", lambda *a, **k: {})
    site = tmp_path / "site"
    site.mkdir()
    enrich_site.build_christmas(site, {"parishes": {}}, today)
    return site


def test_old_christmas_pages_only_send_the_reader_on(tmp_path, monkeypatch):
    site = _build(tmp_path, monkeypatch, date(2026, 12, 26))
    for rel, to in (("christmas/index.html", "/new-year/"), ("christmas/raphoe/index.html", "/new-year/raphoe/")):
        page = (site / rel).read_text(encoding="utf-8")
        assert f'url={to}"' in page and "Fernhill" not in page
    assert not list(site.glob("christmas/*/broadcast/index.html"))
    build_search_files.build(site)
    assert "christmas" not in (site / "sitemap.xml").read_text(encoding="utf-8")


def test_after_the_epiphany_they_go_home(tmp_path, monkeypatch):
    site = _build(tmp_path, monkeypatch, date(2027, 1, 8))
    assert 'url=/"' in (site / "christmas" / "index.html").read_text(encoding="utf-8")


def test_old_links_still_go_somewhere_out_of_season(tmp_path):
    (tmp_path / "dioceses" / "raphoe").mkdir(parents=True)
    enrich_site.build_christmas(tmp_path, {}, date(2027, 3, 1))
    for rel in ("christmas/index.html", "christmas/raphoe/index.html"):
        assert 'url=/"' in (tmp_path / rel).read_text(encoding="utf-8")


def test_menu_drops_christmas_once_it_is_over():
    assert "/christmas/" in site_header.header_html("", date(2026, 12, 25))
    after = site_header.header_html("", date(2026, 12, 30))
    assert "/christmas/" not in after and '<a href="/new-year/">' in after
    assert "/christmas/" not in site_header.header_html("", date(2027, 1, 3))
    assert "/new-year/" not in site_header.header_html("", date(2027, 2, 1))
