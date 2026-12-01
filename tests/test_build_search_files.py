import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "build_search_files", Path(__file__).resolve().parents[1] / "scripts" / "build_search_files.py"
)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def _site(tmp_path):
    for rel in ("index.html", "dioceses/dublin/index.html", "parishes/clogher/ballybay.html",
                "bulletins/dublin-ocr.html", "audit/report.html", "embed-examples.html"):
        page = tmp_path / rel
        page.parent.mkdir(parents=True, exist_ok=True)
        page.write_text("<html><head><title>t</title></head><body></body></html>")
    return tmp_path


def test_sitemap_lists_public_pages_only(tmp_path):
    site = _site(tmp_path)
    assert mod.build(site) == 4
    xml = (site / "sitemap.xml").read_text()
    assert "<loc>https://www.parishpress.ie/</loc>" in xml
    assert "<loc>https://www.parishpress.ie/dioceses/dublin/</loc>" in xml
    assert "parishes/clogher/ballybay.html" in xml
    assert "audit" not in xml and "embed-examples" not in xml
    robots = (site / "robots.txt").read_text()
    assert "Sitemap: https://www.parishpress.ie/sitemap.xml" in robots
    assert "Disallow: /audit/" in robots


def test_verification_tag_on_home_page_only_once(tmp_path):
    site = _site(tmp_path)
    code = "abcDEF1234567890_-xyzXYZ123"
    mod.build(site, code)
    mod.build(site, code)
    home = (site / "index.html").read_text()
    assert home.count("google-site-verification") == 1
    assert "google-site-verification" not in (site / "dioceses/dublin/index.html").read_text()


def test_whole_meta_tag_pasted_is_refused(tmp_path):
    with pytest.raises(SystemExit):
        mod.build(_site(tmp_path), '<meta name="google-site-verification" content="abc">')


def test_bing_tag_always_on_home_page(tmp_path):
    site = _site(tmp_path)
    mod.build(site)
    mod.build(site)
    home = (site / "index.html").read_text()
    assert home.count('name="msvalidate.01"') == 1
    assert mod.BING_SITE_VERIFICATION in home
