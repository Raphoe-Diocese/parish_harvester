import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "inject_site_stats", Path(__file__).resolve().parents[1] / "scripts" / "inject_site_stats.py"
)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def _site(tmp_path):
    (tmp_path / "dioceses" / "dublin").mkdir(parents=True)
    (tmp_path / "index.html").write_text("<html><head><title>x</title></head><body></body></html>")
    (tmp_path / "dioceses" / "dublin" / "index.html").write_text("<html><HEAD></HEAD><body></body></html>")
    (tmp_path / "fragment.html").write_text("<div>no head</div>")
    return tmp_path


def test_adds_counter_once_to_every_page(tmp_path):
    site = _site(tmp_path)
    assert mod.inject(site, "parishpress") == 2
    text = (site / "index.html").read_text()
    assert 'data-goatcounter="https://parishpress.goatcounter.com/count"' in text
    assert text.index("goatcounter") < text.index("</head>")
    assert "/assets/site-stats.js" in text
    assert mod.inject(site, "parishpress") == 0  # never twice
    assert "goatcounter" not in (site / "fragment.html").read_text()


def test_no_code_means_no_counter(tmp_path):
    site = _site(tmp_path)
    assert mod.inject(site, "") == 0
    assert "goatcounter" not in (site / "index.html").read_text()


def test_bad_code_stops_the_deploy(tmp_path):
    with pytest.raises(SystemExit):
        mod.inject(_site(tmp_path), "https://evil/x")


def test_later_pages_get_the_counter_from_the_remembered_code(tmp_path):
    site = _site(tmp_path)
    mod.inject(site, "parishpress")
    (site / "christmas").mkdir()
    (site / "christmas" / "index.html").write_text("<html><head></head><body></body></html>")
    assert mod.inject_remembered(site) == 1
    assert "data-goatcounter=" in (site / "christmas" / "index.html").read_text()
    assert mod.inject_remembered(tmp_path / "nowhere") == 0


def test_final_pass_refreshes_old_stats_and_includes_generated_directory(tmp_path):
    site = _site(tmp_path)
    mod.inject(site, "parishpress")
    home = site / "index.html"
    home.write_text(home.read_text().replace(mod._STATS_URL, "/assets/site-stats.js"))
    directory = site / "directory"
    directory.mkdir()
    late = directory / "index.html"
    late.write_text("<html><head></head><body></body></html>")

    assert mod.inject_remembered(site) == 2
    for page in (home, late):
        text = page.read_text()
        assert text.count("data-goatcounter=") == 1
        assert text.count(mod._STATS_URL) == 1
    assert mod.inject_remembered(site) == 0
