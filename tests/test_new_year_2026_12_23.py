"""New Year and Epiphany Masses take the place of the Christmas ones on St Stephen's Day, by the reader's own calendar, without a rebuild."""
import re
import subprocess
from datetime import date
from pathlib import Path

import pytest

from scripts import enrich_site, mass_times_page as page, site_header
from tests.test_mass_times_page_2026_12_22 import entry

ROOT = Path(__file__).resolve().parents[1]
TODAY = date(2026, 12, 23)
BOTH = (("cmass", "Sat 26 Dec: St Mary's: Mass, 10am"), ("cmass", "Sun 27 Dec: St Mary's: Mass, 11am"), ("cmass", "Thu 31 Dec: St Mary's: Mass, 7pm"), ("cmass", "Fri 1 Jan: St Brigid's: Mass, 12 noon"),
        ("cconf", "Confessions, Thu 24 Dec: 12 noon"), ("cmass", "Wed 6 Jan: St Mary's: Mass, 10am"))


def test_each_day_goes_when_it_is_over():
    here = [entry("navan", "Navan", ["Mass, 6pm"], ["Mass, 11am"], items=BOTH)]
    out = page.card(here, today=TODAY, year=2026, later=True)
    days = re.findall(r'<div data-until="([\d-]+)"><h4 class="day">([^<]+)', out)
    assert days == [("2026-12-26", "St Stephen&#x27;s Day "), ("2026-12-27", "Holy Family Sunday "), ("2026-12-31", "New Year&#x27;s Eve "), ("2027-01-01", "New Year&#x27;s Day "), ("2027-01-06", "Epiphany ")]
    assert re.match(r'<article class="px"[^>]* data-until="2027-01-06">', out) and "6pm" not in out and "Confessions" not in out                 # Christmas itself is not in it
    assert "See the newsletter" in out and "20/12/2026" in out
    assert "data-until" not in page.card(here, today=TODAY, year=2026)                                                                            # the Christmas card is as it was


def test_a_newer_newsletter_speaks_for_its_day():
    old = entry("navan", "Navan", items=[("cmass", "Fri 1 Jan: Mass, 10am"), ("cmass", "Wed 6 Jan: Mass, 10am")])
    new = entry("navan", "Navan", items=[("cmass", "Fri 1 Jan: Mass, 12 noon")], date_uk="27/12/2026")
    (group,) = page.parishes([old, new])
    out = page.card(group, today=date(2026, 12, 28), year=2026, later=True)
    first, last = out.split("Epiphany")
    assert "12 noon" in first and "10am" not in first and "10am" in last and "27/12/2026" in out and "20/12/2026" in out


def test_the_diocese_page_and_the_page_for_all_of_ireland():
    entries = [entry("navan", "Navan", items=BOTH), entry("trim", "Trim", items=BOTH[:2]), entry("kells", "Kells", ["Mass, 6pm"]), entry("athboy", "Athboy", items=[("cconf", "Confessions, Thu 31 Dec: 6pm")])]
    out = page.new_year_diocese_page("Meath", "meath", entries, today=TODAY, year=2026)
    assert "1 parish with times so far" in out and out.index("Navan") < out.index("Between Christmas and New Year") < out.index("Trim") and "Kells" not in out and "Athboy" not in out
    assert '<section data-until="2026-12-27"><h2>Between' in out                                                                                  # St Stephen's Day and the Sunday are over then
    everywhere = page.new_year_ireland_page([("Kerry", "kerry", []), ("Meath", "meath", entries)], today=TODAY, year=2026)
    assert "from 1 parishes" not in everywhere and "from 1 parish " in everywhere and "none yet" in everywhere and '<a href="/new-year/meath/">Meath <small>1 parish</small>' in everywhere
    assert '<p class="lead" data-from="2026-12-26" hidden><a href="/new-year/meath/">' in page.diocese_page("Meath", "meath", entries, [], today=TODAY, year=2026, radio=False)


HOME = '<html><head></head><body><div class="topbar"><div>x</div></div><main>m</main></body></html>'
PARISH = '<html>\n<head>\n</head><body><header class="header">h</header><h2 class="section-heading">Original PDF</h2></body></html>'


@pytest.fixture
def site(tmp_path):
    for folder in ("parishes/meath", "dioceses/meath"):
        (tmp_path / folder).mkdir(parents=True)
    (tmp_path / "index.html").write_text(HOME)
    (tmp_path / "dioceses/meath/index.html").write_text(PARISH)
    for key in ("navan", "kells"):
        (tmp_path / f"parishes/meath/{key}.html").write_text(PARISH)
    entries = [entry("navan", "Navan", ["Mass, 6pm"], ["Mass, 11am"], items=BOTH), entry("kells", "Kells", ["Mass, 6pm"])]
    dioceses = [("Meath", "meath", entries)]
    late = enrich_site.build_new_year(tmp_path, dioceses, today=TODAY, year=2026)
    enrich_site.add_christmas_to_parish_pages(tmp_path, dioceses, today=TODAY, year=2026)
    enrich_site._add_home_banner(tmp_path, 2026, 2, sum(late.values()))
    enrich_site._add_diocese_banners(tmp_path, 2026, {"meath": ("Meath", 2)}, late)
    assert late == {"meath": 1}
    return tmp_path


def shown(html_text, day, tmp_path):
    """What season.js leaves visible on *day*: the text of every box and link that carries a date."""
    boxes = re.findall(r'<(\w+)([^>]*\bdata-(?:from|until)="[^>]*)>', html_text)
    rows = [{k: v for k, v in re.findall(r'(data-from|data-until|id|href)="([^"]*)"', attrs)} | {"hidden": bool(re.search(r"\shidden(?:\s|$)", attrs))} for _, attrs in boxes]
    code = (ROOT / "docs/assets/season.js").read_text(encoding="utf-8")
    script = tmp_path / "run.js"
    script.write_text(code + f"""
const rows = {str(rows).replace("True", "true").replace("False", "false")};
const boxes = rows.map(r => ({{ hidden: r.hidden, r, getAttribute: n => r[n] === undefined ? null : r[n] }}));
globalThis.ppSeason.endOld({{ querySelectorAll: () => boxes }}, new Date({day.year}, {day.month - 1}, {day.day}, 9, 0));
console.log(JSON.stringify(boxes.filter(b => !b.hidden).map(b => b.r.href || b.r.id || b.r["data-until"])));""", encoding="utf-8")
    import json
    return json.loads(subprocess.run(["node", str(script)], capture_output=True, text=True, check=True).stdout)


def test_the_switch_on_st_stephens_day(site, tmp_path):
    home, parish = (site / "index.html").read_text(), (site / "parishes/meath/navan.html").read_text()
    christmas, new_year = date(2026, 12, 25), date(2026, 12, 26)
    assert shown(home, christmas, tmp_path) == ["/christmas/"] and shown(home, new_year, tmp_path) == ["/new-year/"] and shown(home, date(2027, 1, 7), tmp_path) == []
    assert shown((site / "dioceses/meath/index.html").read_text(), new_year, tmp_path) == ["/new-year/meath/"]
    assert "New Year and Epiphany Masses: 1 parish →" in home
    before, after = shown(parish, christmas, tmp_path), shown(parish, new_year, tmp_path)
    assert "pp-christmas" in before and "pp-new-year" not in before and "pp-new-year" in after and "pp-christmas" not in after
    assert shown(parish, date(2027, 1, 2), tmp_path) == ["pp-new-year", "2027-01-06"] and shown(parish, date(2027, 1, 7), tmp_path) == []              # only the Epiphany is left, then nothing
    assert 'id="pp-new-year"' not in (site / "parishes/meath/kells.html").read_text() and parish.count("/assets/pp.css") == 1
    menu = site_header.header_html("meath")
    assert shown(menu, christmas, tmp_path)[0] == "2026-12-25" and shown(menu, new_year, tmp_path) == ["2027-01-06"]


def test_after_the_epiphany_nothing_is_built(tmp_path):
    assert enrich_site.build_new_year(tmp_path, [("Meath", "meath", [entry("navan", "Navan", items=BOTH)])], today=date(2027, 1, 7), year=2026) == {} and not (tmp_path / "new-year").exists()


@pytest.mark.parametrize("meta, today, says", [
    ("The newsletter of 20/12/2026 for Coolaney. We found no newer one, and it covers this Sunday too, 27/12/2026.", "2026-12-30", ""),        # nine days after 20/12, but it is for 27/12 as well
    ("The newsletter of 20/12/2026 for Coolaney. We found no newer one, and it covers this Sunday too, 27/12/2026.", "2027-01-05", "9 days old"),
    ("This week's newsletter for Navan — 20/12/2026.", "2026-12-28", ""), ("This week's newsletter for Navan — 20/12/2026.", "2026-12-29", "9 days old"), ("Generated 2026-12-20", "2027-01-01", "12 days old"), ("No date", "2027-01-01", "")])
def test_a_newsletter_for_two_sundays_is_not_called_old(meta, today, says):
    """From 29/12/2026 a red box would have said so on the pages of some 300 newsletters that cover 27/12 too."""
    import json
    source = (ROOT / "ocr/generate_bulletin_pages.py").read_text(encoding="utf-8")
    code = source.split("// ── Self-Check: Is this week's bulletin available?")[1].split("}})();")[0]
    code = code[code.index("(function()"):].replace("{{", "{").replace("}}", "}").replace("\\\\", "\\") + "})();"
    run = f"""
const put = [], page = {{firstChild: null, insertBefore(b) {{ put.push(b.innerHTML); }}}};
const document = {{querySelector: q => q === ".meta" ? {{textContent: {json.dumps(meta)}}} : page, createElement: () => ({{style: {{}}}})}};
const Real = Date; globalThis.Date = class extends Real {{ constructor(...a) {{ super(...(a.length ? a : ["{today}T12:00:00"])); }} }};
{code}
console.log(put.join(""));"""
    out = subprocess.run(["node", "-e", run], capture_output=True, text=True, check=True).stdout
    assert (says in out and "check with the parish" in out) if says else not out.strip()
