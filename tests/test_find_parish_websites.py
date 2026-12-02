import importlib.util
import json
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("find_parish_websites", ROOT / "scripts" / "find_parish_websites.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

CARD = """<html><body>
<nav><a href="https://ferns.ie/">Home</a><a href="https://www.trocaire.org/">Trócaire</a>
<a href="https://shop.example-diocese-shop.ie/">Shop</a></nav>
<h1>Adamstown</h1><p>Website: <a href="http://saintabbans.com/">saintabbans.com</a></p>
<p><a href="https://www.facebook.com/adamstownparish">Facebook</a>
<a href="https://ferns.ie/wp-content/uploads/map.pdf">Map</a></p>
</body></html>"""


def test_card_gives_the_parish_site_not_furniture_or_social():
    links = mod.outside_links(CARD, "https://ferns.ie/adamstown/")
    hosts = {mod.host(h) for h, _ in links}
    assert "facebook.com" not in hosts and "ferns.ie" not in hosts and "trocaire.org" not in hosts
    furniture = {"shop.example-diocese-shop.ie"}
    assert mod.pick_card_site(links, "Adamstown", furniture) == "http://saintabbans.com/"


def test_shared_directory_needs_the_parish_name_in_the_address():
    links = [("https://www.lurganparish.com/", "Lurgan"), ("https://www.tullylish.com/", "Tullylish")]
    assert mod.pick_card_site(links, "Tullylish", set(), shared=True) == "https://www.tullylish.com/"
    assert mod.pick_card_site(links, "Annaclone", set(), shared=True) == ""


def test_search_results_only_count_with_the_parish_name():
    page = ('<a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.facebook.com%2Fx">fb</a>'
            '<a href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.otherparish.ie%2Fnews">other</a>'
            '<a href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fahamlishparish.ie%2Fnewsletter%2F">ok</a>')
    results = mod.search_result_links(page)
    assert results[0] == "https://www.facebook.com/x"
    assert mod.pick_search_site(results, "Ahamlish") == "https://ahamlishparish.ie/"
    assert mod.pick_search_site(results, "Ballintubber") == ""


def test_name_words_skip_common_words():
    assert mod.name_words("St Mary’s Clonallon (Burren)") == ["clonallon", "burren"]


def test_targets_only_parishes_without_their_own_site(tmp_path):
    contacts = tmp_path / "ferns_diocese_contacts.json"
    contacts.write_text(json.dumps({
        "adamstown": {"display_name": "Adamstown", "website": "https://ferns.ie/adamstown/",
                      "diocese_card": "https://ferns.ie/diocese-of-ferns-parishes/"},
        "bree": {"display_name": "Bree", "website": "https://breeparish.ie/",
                 "diocese_card": "https://ferns.ie/diocese-of-ferns-parishes/"},
        "found": {"display_name": "Found", "website": "https://ferns.ie/found/",
                  "diocese_card": "https://ferns.ie/diocese-of-ferns-parishes/"},
    }), encoding="utf-8")
    missing = tmp_path / "missing.json"
    missing.write_text(json.dumps({"parishes": [{"key": "gweedore", "name": "Gweedore", "diocese": "raphoe"}]}))
    rows = mod.targets([contacts], {"found": {"outcome": "ok"}}, missing)
    assert rows[-1] == {"key": "gweedore", "name": "Gweedore", "diocese": "raphoe", "card": "", "shared": False}
    rows = rows[:-1]
    assert [r["key"] for r in rows] == ["adamstown"]
    assert rows[0]["card"] == "https://ferns.ie/adamstown/" and rows[0]["diocese"] == "ferns"


def test_scanner_and_harvest_read_found_websites(tmp_path, monkeypatch):
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    import batch_bulletin_probe as probe
    from harvester import discovery_fallback, site_discovery

    found = tmp_path / "found_websites.json"
    found.write_text(json.dumps({"parishes": {
        "adamstown": {"website": "https://saintabbans.com/", "display_name": "Adamstown"},
        "doon": {"website": "https://doonparish.ie/"},
    }}), encoding="utf-8")
    leads = probe.found_website_leads({"downloaded": [{"parish": "doon"}]}, found)
    assert [(l["matched_parish"], l["url"]) for l in leads] == [("adamstown", "https://saintabbans.com/")]

    monkeypatch.setattr(site_discovery, "FOUND_WEBSITES", found)
    assert site_discovery.found_website_for("adamstown") == "https://saintabbans.com/"
    assert site_discovery.found_website_for("nobody") == ""

    ledger = tmp_path / "ledger.json"
    ledger.write_text(json.dumps({"target_date": "2026-12-06", "rows": [{
        "parish": "adamstown", "verdict": "candidate_verified_masthead", "issue_date": "2026-12-06",
        "file_kind": "pdf", "document_url": "https://saintabbans.com/wp-content/uploads/news.pdf"}]}))
    url = discovery_fallback.eligible_discovery_url(
        "adamstown", date(2026, 12, 6), ["https://ferns.ie/adamstown/"], ledger_path=ledger)
    assert url == "https://saintabbans.com/wp-content/uploads/news.pdf"


def test_franks_list_keeps_own_sites_of_unfound_parishes(tmp_path):
    path = tmp_path / "list.json"
    path.write_text(json.dumps([
        {"key": "bohermeen", "name": "Bohermeen", "url": "https://www.bohermeenparish.ie/"},
        {"key": "clonakilty", "name": "Clonakilty", "url": "https://onefaith.ie/newsletter"},
        {"key": "doon", "name": "Doon", "url": "https://doonparish.ie/"},
    ]), encoding="utf-8")
    got = mod.franks_list_sites({"bohermeen": {"outcome": "failed"}, "doon": {"outcome": "ok"}}, path)
    assert list(got) == ["bohermeen"] and got["bohermeen"]["website"] == "https://www.bohermeenparish.ie/"


def test_bing_results_are_decoded_and_engines_fall_back(monkeypatch):
    import base64
    from collections import Counter
    import scripts.find_parish_websites as f

    enc = "a1" + base64.urlsafe_b64encode(b"https://www.ramelton-parish.ie/").decode().rstrip("=")
    page = (f'<li class="b_algo"><h2><a href="https://www.bing.com/ck/a?!&&p=x&u={enc}&ntb=1">Ramelton</a></h2></li>'
            '<a href="https://www.microsoft.com/privacy">x</a>')
    assert f.bing_result_links(page) == ["https://www.ramelton-parish.ie/"]

    def fake_fetch(url, timeout=15, agent=""):
        if "bing.com" in url or "mojeek.com" in url:
            raise OSError("blocked")
        return '<a href="https://duckduckgo.com/l/?uddg=https%3A%2F%2Fglenswillyparish.ie%2F">g</a>'

    monkeypatch.setattr(f, "fetch", fake_fetch)
    dead = Counter()
    assert f.web_search("glenswilly parish", dead) == ["https://glenswillyparish.ie/"]
    assert dead["bing"] == 1 and dead["mojeek"] == 1
    assert f.mojeek_result_links('<a href="https://www.mojeek.com/about">m</a><a href="https://doeparish.ie/">d</a>') == ["https://doeparish.ie/"]
