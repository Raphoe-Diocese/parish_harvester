import pytest

from harvester import site_builder
from scripts.canonical_mega_links import update_links
from scripts import offload_pdfs


@pytest.mark.parametrize(("public", "stem"), [
    ("ardagh-and-clonmacnoise", "ardagh"),
    ("galway-kilmacduagh-and-kilfenora", "galway"),
    ("down-and-connor", "down_and_connor"),
])
def test_diocese_pdf_text_and_viewer_use_canonical_asset_names(monkeypatch, tmp_path, public, stem):
    monkeypatch.setattr(site_builder, "BULLETINS_DIR", tmp_path)
    week = "2026-12-06"
    for suffix in ("-pdf", "-ocr"):
        (tmp_path / f"{stem}-{week}{suffix}.html").touch()
    assert site_builder._mega_pdf_url(public, same_origin=True, week=week) == (
        f"/mega_pdf/{stem}_mega_bulletin.pdf?d={week}"
    )
    assert site_builder._pdf_standalone_url(public, week) == f"/bulletins/{stem}-{week}-pdf.html"
    assert site_builder._ocr_standalone_url(public, week) == f"/bulletins/{stem}-{week}-ocr.html"


@pytest.mark.parametrize(("public", "stem"), [
    ("ardagh-and-clonmacnoise", "ardagh"),
    ("galway-kilmacduagh-and-kilfenora", "galway"),
])
def test_public_snapshot_links_survive_cloudflare_offload(tmp_path, public, stem):
    site = tmp_path / "_site"
    files = tmp_path / "_files"
    mega = site / "mega_pdf"
    mega.mkdir(parents=True)
    page = site / "dioceses" / public / "index.html"
    page.parent.mkdir(parents=True)
    old = f"{public.replace('-', '_')}_mega_bulletin"
    asset = f"{stem}_mega_bulletin"
    cache = "?d=2026-12-06&amp;h=20261208T1732"
    page.write_text(
        f'<iframe data-pdf-url="/mega_pdf/{old}.pdf{cache}"></iframe>'
        f'<div data-pdf-src="../../mega_pdf/{old}.pdf{cache}#page=2"></div>'
        f'<a href="/mega_pdf/{old}.pdf{cache}" download="{old}.pdf">Download</a>'
        f'<img src="/mega_pdf/{old}_p1.jpg{cache}">'
        f'<a href="https://example.org/mega_pdf/{old}.pdf">External PDF</a>',
        encoding="utf-8",
    )
    (mega / f"{asset}.pdf").write_bytes(b"%PDF- test")
    (mega / f"{asset}_p1.jpg").write_bytes(b"preview")
    assert update_links(site) == 1
    assert update_links(site) == 0
    cdn = "https://parishpress-files.pages.dev"
    assert offload_pdfs.stage(site, files, cdn) == [f"/mega_pdf/{asset}.pdf"]
    assert offload_pdfs.apply(site, files, cdn) == 3
    actual = page.read_text(encoding="utf-8")
    assert actual.count(f'{cdn}/mega_pdf/{asset}.pdf{cache}') == 3
    assert f'{cdn}/mega_pdf/{asset}.pdf{cache}#page=2' in actual
    assert f'download="{asset}.pdf"' in actual
    assert f'src="/mega_pdf/{asset}_p1.jpg{cache}"' in actual
    assert f'https://example.org/mega_pdf/{old}.pdf' in actual
    assert not (mega / f"{asset}.pdf").exists()
    assert (files / "mega_pdf" / f"{asset}.pdf").is_file()


def test_no_rewrite_to_missing_canonical_pdf(tmp_path):
    path = tmp_path / "index.html"
    source = '<a href="/mega_pdf/ardagh_and_clonmacnoise_mega_bulletin.pdf">Download</a>'
    path.write_text(source, encoding="utf-8")
    assert update_links(tmp_path) == 0
    assert path.read_text(encoding="utf-8") == source


def test_manifest_parish_page_uses_public_route_not_asset_stem(tmp_path):
    import json

    from harvester.manifest_builder import build_manifest

    report = tmp_path / "Bulletins" / "report.json"
    report.parent.mkdir()
    report.write_text('{"target_date": "2026-12-06"}', encoding="utf-8")
    out = tmp_path / "docs" / "manifest.json"
    out.parent.mkdir()
    build_manifest(report, ["ardagh_diocese", "galway_diocese"], out)
    dioceses = json.loads(out.read_text(encoding="utf-8"))["dioceses"]
    for stem, slug in [
        ("ardagh", "ardagh-and-clonmacnoise"),
        ("galway", "galway-kilmacduagh-and-kilfenora"),
    ]:
        entry = dioceses[f"{stem}_diocese"]
        assert entry["mega_pdf"] == entry["parish_page"]
        assert entry["parish_page"].endswith(f"/dioceses/{slug}/")
