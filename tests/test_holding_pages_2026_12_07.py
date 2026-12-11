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


def test_missing_parish_page_and_click_counter(tmp_path):
    site = _site(tmp_path)
    page = site / "dioceses" / "raphoe" / "index.html"
    page.write_text(page.read_text() + '<ul id="parish-grid" class="parish-grid">'
                    '<li class="parish-item" data-name="ardara"><a class="parish-link" href="../../parishes/raphoe/ardara.html">Ardara</a></li></ul>')
    (site / "parishes" / "raphoe" / "ardara.html").write_text("<html><body>real</body></html>")
    missing = tmp_path / "m.json"
    missing.write_text(json.dumps({"parishes": [
        {"key": "aughnish", "name": "Aughnish (Ramelton)", "diocese": "raphoe"},
        {"key": "gweedore", "name": "Gweedore (Derrybeg)", "diocese": "raphoe"}]}))
    hp.process_diocese(site, "raphoe", {})
    assert hp.add_missing_parishes(site, missing) == 1      # Gweedore already named on the page
    out = page.read_text()
    assert out.index('data-name="ardara"') < out.index('data-name="aughnish (ramelton)"')
    assert (site / "parishes" / "raphoe" / "aughnish.html").exists()
    assert not (site / "parishes" / "raphoe" / "gweedore.html").exists()
    hp.add_click_beacon(site)
    real = (site / "parishes" / "raphoe" / "ardara.html").read_text()
    assert real.count('id="pp-outreach-click"') == 1 and "outreach_click" in real
    hp.add_click_beacon(site)
    assert (site / "parishes" / "raphoe" / "ardara.html").read_text().count('pp-outreach-click') == 1


def test_dromore_links_repair_wrong_diocese_and_keep_status(tmp_path):
    dioc = tmp_path / "dioceses" / "dromore"
    pages = tmp_path / "parishes" / "dromore"
    clogher = tmp_path / "parishes" / "clogher"
    for folder in (dioc, pages, clogher):
        folder.mkdir(parents=True)
    index = dioc / "index.html"
    index.write_text(
        '<ul class="intro-names"><li>Dromore — no newsletter online since 08/11/2026</li>'
        '<li>Saval</li><li>Newry</li><li>Unknown</li></ul>'
        '<a class="parish-link" href="../../parishes/dromore/dromore.html">Dromore</a>'
        '<a class="parish-link" href="../../parishes/dromore/saval.html">Saval</a>'
        '<a class="parish-link" href="../../parishes/dromore/newry.html">Newry</a>'
    )
    wrong = "<title>Dromore Parish Newsletter | Clogher | Parish Press</title>"
    (pages / "dromore.html").write_text(wrong)
    (clogher / "dromore.html").write_text(wrong)
    (pages / "newry.html").write_text("<title>Newry</title>")
    (pages / "saval.html").write_text(
        '<a href="https://www.dromorediocese.org/parishes/" target="_blank">the parish website</a>'
    )
    hp.process_diocese(tmp_path, "dromore")
    before = index.read_text()
    assert '<li><a href="../../parishes/dromore/dromoreparish.html">Dromore</a> — no newsletter online since 08/11/2026</li>' in before
    assert '<li><a href="../../parishes/dromore/saval.html">Saval</a></li>' in before
    assert '<li><a href="../../parishes/dromore/newry.html">Newry</a></li>' in before
    assert "<li>Unknown</li>" in before
    assert 'class="parish-link" href="../../parishes/dromore/dromoreparish.html"' in before
    assert "Open the latest Dromore newsletter (original PDF)" in (pages / "dromoreparish.html").read_text()
    assert "No newsletter here this week" not in (pages / "dromoreparish.html").read_text()
    assert 'href="http://www.stcolmans.org/"' in (pages / "dromoreparish.html").read_text()
    assert 'url=dromoreparish.html' in (pages / "dromore.html").read_text()
    assert (clogher / "dromore.html").read_text() == wrong
    assert 'href="https://www.savalparish.com/"' in (pages / "saval.html").read_text()
    (pages / "dromoreparish.html").write_text("<title>Real current Dromore newsletter</title>")
    hp.process_diocese(tmp_path, "dromore")
    assert index.read_text() == before
    assert (pages / "dromoreparish.html").read_text() == "<title>Real current Dromore newsletter</title>"


def test_plain_status_links_require_a_unique_exact_existing_local_grid_name(tmp_path):
    (tmp_path / "one.html").touch()
    (tmp_path / "two.html").touch()
    a = '<a class="parish-link" href="../../parishes/{}/{}.html">{}</a>'
    page = ("".join((a.format("raphoe", "one", "A &amp; B"), a.format("raphoe", "one", "Twin"),
                     a.format("raphoe", "two", "Twin"), a.format("clogher", "one", "Other Diocese"),
                     a.format("raphoe", "missing", "Missing"))) +
            '<ul class="intro-names"><li>A &amp; B — pending</li><li>AB</li><li>Twin</li>'
            '<li>Other Diocese</li><li>Missing</li></ul>')
    result = hp._link_plain_status_names(page, tmp_path, "raphoe")
    assert '<li><a href="../../parishes/raphoe/one.html">A &amp; B</a> — pending</li>' in result
    for name in ("AB", "Twin", "Other Diocese", "Missing"):
        assert f"<li>{name}</li>" in result


def test_ballon_rathoe_uses_diocesan_parish_profile_not_school(tmp_path):
    diocese = tmp_path / "dioceses" / "kildare-and-leighlin"
    parishes = tmp_path / "parishes" / "kildare_and_leighlin"
    diocese.mkdir(parents=True)
    parishes.mkdir(parents=True)
    index = diocese / "index.html"
    index.write_text('<a class="parish-link" href="https://rathoens.wordpress.com/">Ballon Rathoe</a>')
    names = {"ballonrathoe": ["ballonrathoe"]}
    hp.process_diocese(tmp_path, "kildare-and-leighlin", names)
    page = parishes / "ballonrathoe.html"
    repaired = page.read_text()
    assert "Open the 6 December 2026 parish PDF" in repaired
    assert 'href="https://www.kandle.ie/parish/ballon-rathoe/"' in repaired
    assert ">the diocesan parish profile</a>" in repaired
    assert "rathoens.wordpress.com" not in repaired
    hp.process_diocese(tmp_path, "kildare-and-leighlin", names)
    assert page.read_text() == repaired
    page.write_text('<p>Current bulletin references <a href="https://rathoens.wordpress.com/" target="_blank">the parish website</a>.</p>')
    hp.process_diocese(tmp_path, "kildare-and-leighlin", names)
    assert "rathoens.wordpress.com" in page.read_text()  # never alter original bulletin content

def test_missing_dromore_bookmark_gets_redirect_without_overwriting_valid_page(tmp_path):
    directory = '<a class="parish-link" href="../../parishes/dromore/dromoreparish.html">Dromore</a>'
    out = tmp_path / "parishes" / "dromore"
    hp._repair_dromore_links(directory, out, "dromore")
    legacy = out / "dromore.html"
    assert "url=dromoreparish.html" in legacy.read_text()
    legacy.write_text("<title>Dromore Parish Newsletter | Dromore | Parish Press</title>")
    hp._repair_dromore_links(directory, out, "dromore")
    assert legacy.read_text() == "<title>Dromore Parish Newsletter | Dromore | Parish Press</title>"


def test_verified_original_is_only_added_to_holding_page(tmp_path):
    page = tmp_path / "dromahair.html"
    source = "https://www.churchtv.ie/wp-content/uploads/2021/02/Dromahair-Newsletter-06-12-2026.pdf"
    page.write_text(hp.holding_page("Dromahair", "kilmore", "https://www.churchtv.ie/dromahair/"))
    hp._add_verified_original(page, source)
    new = page.read_text()
    assert source in new and "6 December 2026 parish PDF" in new
    assert "No newsletter here this week" not in new
    hp._add_verified_original(page, source)
    assert page.read_text() == new
    page.write_text("<h1>Already harvested bulletin</h1>")
    hp._add_verified_original(page, source)
    assert page.read_text() == "<h1>Already harvested bulletin</h1>"
