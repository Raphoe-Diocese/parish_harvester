"""GAMEPLAN C2: PDFs served from a free Cloudflare Pages project (offline)."""
import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "offload_pdfs", Path(__file__).resolve().parents[1] / "scripts" / "offload_pdfs.py"
)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

BASE = "https://files.parishpress.ie"


def _site(tmp_path: Path) -> Path:
    site = tmp_path / "_site"
    (site / "mega_pdf").mkdir(parents=True)
    (site / "parishes" / "raphoe").mkdir(parents=True)
    (site / "dioceses" / "raphoe").mkdir(parents=True)
    (site / "mega_pdf" / "raphoe_mega_bulletin.pdf").write_bytes(b"%PDF-1.7 mega")
    (site / "mega_pdf" / "dublin_mega_bulletin.pdf").write_bytes(b"%PDF-" + b"x" * 64)
    (site / "parishes" / "raphoe" / "ardara.pdf").write_bytes(b"%PDF-1.7 ardara")
    (site / "dioceses" / "raphoe" / "index.html").write_text(
        '<a class="pdf-force-download" href="/mega_pdf/raphoe_mega_bulletin.pdf?d=2026-11-29&amp;h=1" download>'
        '<div data-pdf-src="/mega_pdf/raphoe_mega_bulletin.pdf?d=2026-11-29"></div>'
        '<a href="/mega_pdf/dublin_mega_bulletin.pdf">big</a>'
        '<a href="https://example.ie/bulletin.pdf">elsewhere</a>'
    )
    (site / "parishes" / "raphoe" / "ardara.html").write_text(
        "<iframe src='ardara.pdf#page=1'></iframe><a href=\"../../parishes/raphoe/ardara.pdf\">pdf</a>"
    )
    (site / "search-index.json").write_text(json.dumps([{"pdf": "/parishes/raphoe/ardara.pdf"}]))
    return site


def test_stage_then_apply_moves_small_pdfs_and_links(tmp_path, monkeypatch):
    monkeypatch.setattr(mod, "MAX_BYTES", 40)  # Dublin's file counts as too big
    site, files = _site(tmp_path), tmp_path / "_files"

    staged = mod.stage(site, files, BASE + "/")
    assert sorted(staged) == ["/mega_pdf/raphoe_mega_bulletin.pdf", "/parishes/raphoe/ardara.pdf"]
    assert (files / "parishes" / "raphoe" / "ardara.pdf").read_bytes() == b"%PDF-1.7 ardara"
    assert "Access-Control-Allow-Origin: *" in (files / "_headers").read_text()
    manifest = json.loads((files / "manifest.json").read_text())
    assert manifest["base"] == BASE
    assert {f["url"] for f in manifest["files"]} == {
        f"{BASE}/mega_pdf/raphoe_mega_bulletin.pdf",
        f"{BASE}/parishes/raphoe/ardara.pdf",
    }
    # Staging alone changes nothing on the site.
    assert (site / "parishes" / "raphoe" / "ardara.pdf").exists()
    assert BASE not in (site / "dioceses" / "raphoe" / "index.html").read_text()

    assert mod.apply(site, files, BASE) == 5
    diocese = (site / "dioceses" / "raphoe" / "index.html").read_text()
    assert f'href="{BASE}/mega_pdf/raphoe_mega_bulletin.pdf?d=2026-11-29&amp;h=1"' in diocese
    assert f'data-pdf-src="{BASE}/mega_pdf/raphoe_mega_bulletin.pdf?d=2026-11-29"' in diocese
    assert 'href="/mega_pdf/dublin_mega_bulletin.pdf"' in diocese  # too big: stays
    assert 'href="https://example.ie/bulletin.pdf"' in diocese
    parish = (site / "parishes" / "raphoe" / "ardara.html").read_text()
    assert f"src='{BASE}/parishes/raphoe/ardara.pdf#page=1'" in parish
    assert f'href="{BASE}/parishes/raphoe/ardara.pdf"' in parish
    assert BASE in (site / "search-index.json").read_text()
    assert not (site / "parishes" / "raphoe" / "ardara.pdf").exists()
    assert not (site / "mega_pdf" / "raphoe_mega_bulletin.pdf").exists()
    assert (site / "mega_pdf" / "dublin_mega_bulletin.pdf").exists()


def test_files_address_must_be_https(tmp_path):
    with pytest.raises(SystemExit):
        mod.stage(_site(tmp_path), tmp_path / "_files", "http://files.parishpress.ie")


def test_clipboard_keeps_public_links_working_after_pdf_offload(tmp_path, monkeypatch):
    monkeypatch.setattr(mod, "MAX_BYTES", 40)
    site, files = _site(tmp_path), tmp_path / "_files"
    broadcast = site / "christmas/raphoe/broadcast/index.html"
    broadcast.parent.mkdir(parents=True)
    broadcast.write_text(
        '<a class="jump" href="/parishes/raphoe/ardara.pdf?d=2026-12-06&amp;h=2#page=4">PDF</a>'
        '<textarea id="pp-plain">Source: https://www.parishpress.ie/parishes/raphoe/ardara.pdf?d=2026-12-06&amp;h=2#page=4\n'
        'Source: https://www.parishpress.ie/mega_pdf/dublin_mega_bulletin.pdf\n'
        'Source: https://example.ie/parishes/raphoe/ardara.pdf\n</textarea>'
        '<p>https://www.parishpress.ie/parishes/raphoe/ardara.pdf</p>'
    )
    mod.stage(site, files, BASE)
    mod.apply(site, files, BASE)
    text = broadcast.read_text()
    assert text.count(BASE + '/parishes/raphoe/ardara.pdf?d=2026-12-06&amp;h=2#page=4') == 2
    assert 'https://www.parishpress.ie/mega_pdf/dublin_mega_bulletin.pdf' in text
    assert 'https://example.ie/parishes/raphoe/ardara.pdf' in text
    assert '<p>https://www.parishpress.ie/parishes/raphoe/ardara.pdf</p>' in text


def test_broadcast_gate_rejects_stale_clipboard_pdf_origin(tmp_path):
    site = _site(tmp_path)
    path = site / "christmas/raphoe/broadcast/index.html"
    path.parent.mkdir(parents=True)
    path.write_text(
        '<a class="jump" href="https://files.parishpress.ie/parishes/raphoe/ardara.pdf#page=1">PDF</a>'
        '<textarea id="pp-plain">Source: https://www.parishpress.ie/parishes/raphoe/ardara.pdf#page=1</textarea>'
    )
    assert mod.verify_christmas_clipboards(site)
    path.write_text(path.read_text().replace("www.parishpress.ie", "files.parishpress.ie"))
    assert not mod.verify_christmas_clipboards(site)
