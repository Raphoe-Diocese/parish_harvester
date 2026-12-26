"""A newsletter that is not in: what the pages say before and after six on a Sunday (Frank, 25/12/2026)."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from scripts import add_holding_pages as hp
from scripts import diocese_links as dl
from scripts import inject_signup_box, not_in_yet, site_header

ROOT = Path(__file__).resolve().parent.parent
SITE = [("site", "https://www.savalparish.com/")]


def _shown(page: str, moment: str) -> str:
    """The words of *page* that a reader sees at *moment*, by the site's own script (docs/assets/season.js)."""
    script = """
const fs = require("fs"), vm = require("vm"); const [page, moment] = JSON.parse(fs.readFileSync(0));
const box = {}; vm.runInNewContext(fs.readFileSync("docs/assets/season.js", "utf8"), {globalThis: box, Date, Math});
// Any box of a group on show hides the later sentence (the site's CSS).
const out = page.replace(/((?:<(\\w+)[^>]*data-from[^>]*>[^<]*<\\/\\2>)+)(<span class="pp-dl-later">([^<]*)<\\/span>)?/g, (whole, boxes, tag, _, later) => {
  for (const [, attrs, yet] of boxes.matchAll(/<\\w+([^>]*)>([^<]*)<\\/\\w+>/g)) {
    const el = {hidden: / hidden/.test(attrs), getAttribute: n => (attrs.match(new RegExp(n + '="([^"]*)"')) || [])[1] || null};
    box.ppSeason.endOld({querySelectorAll: () => [el]}, new Date(moment));
    if (!el.hidden) return yet;
  }
  return later || "";
});
console.log(out);"""
    done = subprocess.run(["node", "-e", script], input=json.dumps([page, moment]), capture_output=True, text=True, cwd=ROOT, check=True)
    return re.sub(r"<[^>]+>", "", done.stdout)


def test_no_promise_at_any_hour(monkeypatch):
    """Frank, 26/12/2026: "Stop giving readers false hope"."""
    monkeypatch.setattr(hp, "WEEK", ["2026-12-27"])
    page = hp.holding_page("Saval", "dromore", "", links=SITE)
    top = page[page.index("<header"):page.index("</header>")]
    for moment in ("2026-12-27T17:59:00Z", "2026-12-27T18:00:00Z", "2027-01-03T10:00:00Z"):
        assert "We couldn't find this week's newsletter." in _shown(top, moment)
    assert "Not in yet" not in page and "after six" not in page and "it will appear here" not in page
    assert "no newsletter" not in page.lower(), "it could be online"


def test_six_is_irish_time_in_summer_too():
    assert not_in_yet.until_six("2026-12-27") == ("2026-12-27T00:00Z", "2026-12-27T18:00Z")
    assert not_in_yet.until_six("2027-07-04") == ("2027-07-03T23:00Z", "2027-07-04T17:00Z")
    assert not_in_yet.by_the_clock("") == "We couldn't find this week's newsletter."


def test_a_parish_that_was_never_here_gets_no_false_hope(monkeypatch):
    monkeypatch.setattr(hp, "WEEK", ["2026-12-27"])
    page = hp.holding_page("Eglish", "armagh", "", links=[("site", "https://eglish.ie/")], never=True)
    assert "We haven't found this parish's newsletter online." in page and "Not in yet" not in page and "it will appear here" not in page
    assert 'id="pp-tell-us"' in page and "please tell us" in page and "See this week's newsletters from the other parishes in Armagh" in page
    assert inject_signup_box.add_box(page, "armagh", "Armagh", ("armagh/eglish", "Eglish")) == page, "nobody signs up for what never comes"
    known = hp.holding_page("Lordship", "armagh", "", links=[("facebook", "https://facebook.com/x")], never=True)
    assert "This parish shares its news on Facebook." in known and "pp-tell-us" not in known, "we know where it is"
    late = hp.holding_page("Saval", "dromore", "", links=SITE)
    assert 'id="pp-signup"' in inject_signup_box.add_box(late, "dromore", "Dromore", ("dromore/saval", "Saval"))


def test_who_was_ever_here(monkeypatch, tmp_path):
    (tmp_path / "parishes").mkdir()
    (tmp_path / "parishes/where_found.json").write_text(json.dumps({"parishes": {
        "real": {"2026-12-13": "https://real.ie/uploads/13-12.pdf"},
        "page": {"2026-12-13": "https://page.ie/newsletter/"},
        "front": {"2026-11-08": "https://www.kilmorediocese.ie/"},
        "photo": {"2026-11-08": "https://achonrydiocese.org/wp-content/uploads/2013/03/cloonacool.jpg"}}}))
    monkeypatch.setattr(not_in_yet, "ROOT", tmp_path)
    not_in_yet._real_places.cache_clear()
    try:
        assert [key for key in ("real", "page", "front", "photo", "nobody") if not_in_yet.was_ever_here(key)] == ["real", "page"]
        assert not_in_yet.was_ever_here("new", {"outcome": "ok"}) and not_in_yet.was_ever_here("late", {"last_pdf_week": "2026-12-20"})
    finally:
        not_in_yet._real_places.cache_clear()


def _diocese(tmp_path, monkeypatch):
    monkeypatch.setattr(hp, "WEEK", ["2026-12-27"])
    site = tmp_path / "site"
    folder = site / "parishes/raphoe"
    folder.mkdir(parents=True)
    (folder / "annagry.html").write_text("<html><head></head><body><header><h1>Annagry</h1></header></body></html>")
    (folder / "annagry.pdf").write_bytes(b"%PDF-1.4")
    (folder / "glenfin.html").write_text(hp.holding_page("Glenfin", "raphoe", "", links=[("site", "https://glenfin.ie/")]))
    (folder / "killymard.html").write_text(hp.holding_page("Killymard", "raphoe", "", links=[], never=True))
    index = site / "dioceses/raphoe/index.html"
    index.parent.mkdir(parents=True)
    items = "".join(f'<li class="parish-item" data-name="{k}"><a class="parish-link" href="../../parishes/raphoe/{k}.html">{k.title()}</a></li>'
                    for k in ("annagry", "glenfin", "killymard"))
    index.write_text(f'<html><head></head><body><div class="page"><header><h1>Raphoe</h1></header><section id="pp-signup"></section><section><ul id="parish-grid" class="parish-grid">{items}</ul></section></div></body></html>')
    status = tmp_path / "status.json"
    status.write_text(json.dumps({"target_date": "2026-12-27", "parishes": {}}))
    dl.main(str(site), str(status))
    return site, index.read_text(encoding="utf-8")


def test_the_diocese_list_says_the_same(tmp_path, monkeypatch):
    site, page = _diocese(tmp_path, monkeypatch)
    before, after = _shown(page, "2026-12-27T16:00:00Z"), _shown(page, "2026-12-27T20:00:00Z")
    assert "not in yet" not in before.lower() and "after six" not in before
    assert "We couldn&#39;t find this week&#39;s newsletter for these parishes." in after and "ot in yet" not in after
    apart = page[page.index("Newsletters we don&#39;t have"):]
    assert "killymard.html" in apart and "glenfin.html" not in apart[: apart.index("</section>")]
    assert "Glenfin not found this week" in before and "Glenfin not found this week" in after and "Killymard no newsletter here" in before
    dl.main(str(site), str(tmp_path / "status.json"))
    assert (site / "dioceses/raphoe/index.html").read_text(encoding="utf-8") == page, "safe to run again"


def test_the_search_box_knows_all_three(tmp_path, monkeypatch):
    site, _ = _diocese(tmp_path, monkeypatch)
    assert [site_header._never_here(site, f"/parishes/raphoe/{key}.html") for key in ("annagry", "glenfin", "killymard")] == [False, False, True]
    assert re.search(r'id="pp-site-header" role="banner" data-yet="20\d\d-\d\d-\d\dT\d\d:00Z/20\d\d-\d\d-\d\dT\d\d:00Z"', site_header.header_html("raphoe"))
    assert "'Not found this week':p.status==='never'?'No newsletter here'" in site_header.JS
    assert "Not in yet" not in site_header.JS and "Not here yet" not in site_header.JS


def test_the_mark_of_a_parish_we_never_had_leaves_the_page_open_to_christmas_and_new_year(monkeypatch):
    from scripts.enrich_site import _FIRST_SECTION

    monkeypatch.setattr(hp, "WEEK", ["2026-12-27"])
    page = hp.holding_page("Eglish", "armagh", "", links=[("site", "https://eglish.ie/")], never=True)
    assert ' data-never="1"' in page and _FIRST_SECTION.search(page), "their Mass times are put in at this place"
