"""The back-to-top arrow goes on every page (Frank, 30/12/2026)."""
from scripts import site_polish


def test_every_page_gets_it_once(tmp_path):
    (tmp_path / "events").mkdir()
    (tmp_path / "events" / "index.html").write_text("<html><head></head><body><p>x</p></body></html>", encoding="utf-8")
    (tmp_path / "404.html").write_text("<html><head></head><body></body></html>", encoding="utf-8")
    google = tmp_path / "googlec1.html"
    google.write_text("<body></body>", encoding="utf-8")
    site_polish.main(tmp_path)
    site_polish.main(tmp_path)
    for rel in ("events/index.html", "404.html"):
        assert (tmp_path / rel).read_text(encoding="utf-8").count("/assets/to-top.js") == 1
    assert "to-top" not in google.read_text(encoding="utf-8")
