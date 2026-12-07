import json
from pathlib import Path

from scripts import add_holding_pages as hp


def _site(tmp_path: Path) -> Path:
    (tmp_path / "dioceses" / "raphoe").mkdir(parents=True)
    (tmp_path / "parishes" / "raphoe").mkdir(parents=True)
    (tmp_path / "parishes" / "raphoe" / "ardara.html").write_text("<html>real</html>")
    (tmp_path / "parishes" / "raphoe" / "holy-cross-church.html").write_text("<html>real</html>")
    (tmp_path / "dioceses" / "raphoe" / "index.html").write_text(
        '<a class="parish-link" href="../../parishes/raphoe/ardara.html" target="_blank" rel="noopener noreferrer">Ardara</a>'
        '<a class="parish-link" href="https://x.ie/b.pdf" target="_blank" rel="noopener noreferrer">Dunfanaghy</a>'
        '<ul class="intro-names"><li><a href="https://www.facebook.com/gd" target="_blank" rel="noopener noreferrer">Gaoth Dobhair (Gweedore)</a></li></ul>'
    )
    return tmp_path


def test_holding_page_made_and_linked(tmp_path):
    site = _site(tmp_path)
    status = tmp_path / "s.json"
    status.write_text(json.dumps({"parishes": {"holy-cross-church": {"display_name": "Dunfanaghy", "outcome": "ok"}}}))
    hp.main(str(site), str(status))
    page = (site / "dioceses" / "raphoe" / "index.html").read_text()
    assert 'href="../../parishes/raphoe/ardara.html"' in page
    assert 'href="../../parishes/raphoe/holy-cross-church.html">Dunfanaghy' in page
    assert 'href="../../parishes/raphoe/gaoth-dobhair-gweedore.html">Gaoth Dobhair' in page
    held = (site / "parishes" / "raphoe" / "gaoth-dobhair-gweedore.html").read_text()
    assert "bulletins@parishpress.ie" in held and "facebook.com/gd" in held and "has-hero" in held
    assert "noindex" not in held
    assert (site / "parishes" / "raphoe" / "ardara.html").read_text() == "<html>real</html>"
    hp.main(str(site), str(status))  # safe to run again
    assert 'gaoth-dobhair-gweedore.html">Gaoth' in (site / "dioceses" / "raphoe" / "index.html").read_text()
