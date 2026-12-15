"""Item 2: internal Back links open in the same tab."""
import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
spec = importlib.util.spec_from_file_location("site_polish", REPO / "scripts" / "site_polish.py")
sp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sp)

from ocr.generate_bulletin_pages import render_bulletin_viewer_shell  # noqa: F401  (generator still importable)

OLD = '<a class="back-link" href="../../dioceses/dublin/index.html" target="_blank" rel="noopener noreferrer">← Back to Dublin</a>'
OTHER = '<a href="https://x.ie/" target="_blank" rel="noopener noreferrer">out</a>'


def test_internal_back_link_loses_target():
    out = sp.back_links_same_tab(OLD + OTHER)
    assert out.startswith('<a class="back-link" href="../../dioceses/dublin/index.html">← Back to Dublin</a>')
    assert OTHER in out


def test_external_back_link_keeps_target():
    ext = '<a class="back-link" href="https://example.org/" target="_blank" rel="noopener noreferrer">x</a>'
    assert sp.back_links_same_tab(ext) == ext


def test_generators_write_no_blank_back_links():
    src = (REPO / "ocr" / "generate_bulletin_pages.py").read_text(encoding="utf-8")
    for line in src.splitlines():
        if 'class="back-link"' in line and "<a " in line:
            assert "_blank" not in line and "{blank}" not in line, line
