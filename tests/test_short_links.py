import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("build_short_links", ROOT / "scripts" / "build_short_links.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

spec2 = importlib.util.spec_from_file_location("inject_site_stats", ROOT / "scripts" / "inject_site_stats.py")
inj = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(inj)


def test_every_requested_short_link_exists_and_is_noindex():
    for slug in ("donegal derry mayo sligo galway kerry clare tipperary waterford kilkenny cork limerick dublin "
                 "belfast tyrone armagh cavan meath louth wexford kildare longford roscommon offaly laois down "
                 "antrim fermanagh leitrim westmeath").split():
        text = (ROOT / "docs" / slug / "index.html").read_text(encoding="utf-8")
        assert 'content="noindex' in text and "</head>" in text


def test_targets_exist_and_pages_match_generator():
    for slug, (name, dioceses) in mod.COUNTIES.items():
        for d in dioceses:
            assert (ROOT / "docs" / "dioceses" / d / "index.html").exists()
        assert (ROOT / "docs" / slug / "index.html").read_text(encoding="utf-8") == mod.page(slug, name, dioceses)


def test_single_redirects_multi_chooses_and_counter_is_injected(tmp_path):
    one = mod.page("kerry", "Kerry", ["kerry"])
    assert 'http-equiv="refresh"' in one and 'location.replace("/dioceses/kerry/")' in one
    many = mod.page("donegal", "Donegal", ["raphoe", "derry"])
    assert "refresh" not in many and "/dioceses/raphoe/" in many and "/dioceses/derry/" in many
    (tmp_path / "donegal").mkdir()
    (tmp_path / "donegal" / "index.html").write_text(many)
    assert inj.inject(tmp_path, "parishpress") == 1
    assert "goatcounter.com/count" in (tmp_path / "donegal" / "index.html").read_text()


def test_not_in_sitemap():
    sb = importlib.util.spec_from_file_location("bsf", ROOT / "scripts" / "build_search_files.py")
    m = importlib.util.module_from_spec(sb); sb.loader.exec_module(m)
    assert not any(rx.match("donegal/index.html") for rx in m.INCLUDE)
