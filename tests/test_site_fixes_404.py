"""Item 3: a branded docs/404.html that the deploy keeps."""
import importlib.util
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


b404 = _load("build_404")
site_header = _load("site_header")
PAGE = (REPO / "docs" / "404.html").read_text(encoding="utf-8")


def test_committed_page_matches_generator():
    assert PAGE == b404.build()


def test_page_wording_and_links():
    assert "We couldn&#x27;t find that page" in PAGE
    assert '<a href="/">' in PAGE
    assert 'href="#dioceses"' in PAGE and 'id="dioceses"' in PAGE
    assert 'id="nf-search"' in PAGE
    for slug in site_header.SLUGS:
        assert f'href="/dioceses/{slug}/"' in PAGE
    assert 'class="pp-footer"' in PAGE
    assert "<h1>" in PAGE and PAGE.count("<h1>") == 1


def test_all_links_are_absolute_or_anchors():
    for href in re.findall(r'href="([^"]*)"', PAGE):
        assert href.startswith(("/", "#")), href
    for src in re.findall(r'src="([^"]*)"', PAGE):
        assert src.startswith("/"), src


def test_site_header_is_added_at_deploy():
    out = site_header.apply(PAGE, "404.html")
    assert 'id="pp-site-header"' in out
    assert site_header.wanted("404.html")


def test_deploy_workflow_refuses_to_ship_without_404():
    wf = (REPO / ".github" / "workflows" / "deploy-pages.yml").read_text(encoding="utf-8")
    assert "_site/404.html" in wf
    assert "cp -a docs/. _site/" in wf
