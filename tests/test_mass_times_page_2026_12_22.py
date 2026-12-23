"""The Christmas Mass times pages as a reader sees them (Frank, 22/12/2026: "get the Christmas Masses, get that nailed").

Before, each line carried the checkers' own notes, some parishes stood there twice, and the page was 180,000 pixels long on a phone.
"""
from datetime import date
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from scripts import listing_completeness as audit, mass_times_page as page  # noqa: E402
from tests.mass_page import seen, seen_other_days  # noqa: E402

TODAY = date(2026, 12, 22)


def entry(key, name, eve=(), day=(), *, folder="meath", date_uk="20/12/2026", items=(), **more):
    def urls(lines, slot):
        return [f"/parishes/{folder}/{key}.html#pp-source-{slot}{n}" for n in range(len(lines))]
    return {"key": key, "name": name, "folder": folder, "href": f"/parishes/{folder}/{key}.html", "date_uk": date_uk, "curated": True,
            "times": {"eve": list(eve), "day": list(day)}, "time_urls": {"eve": urls(eve, 1), "day": urls(day, 2)},
            "items": list(items), "item_urls": urls(items, 3), **more}


def diocese(*entries, missing=()):
    return page.diocese_page("Meath", "meath", list(entries), list(missing), today=TODAY, year=2026, radio=False)


@pytest.mark.parametrize("printed, shown", [
    ("6.00 p.m.", "6pm"), ("7:30 pm", "7:30pm"), ("12.00 noon", "12 noon"), ("noon", "12 noon"), ("Midday", "12 noon"), ("12.00pm", "12 noon"),
    ("12 midnight", "Midnight"), ("Midnight", "Midnight"), ("9:30-10am", "9:30–10am"), ("8.45", "8:45")])
def test_every_way_of_printing_a_time_reads_the_same(printed, shown):
    assert page.nice_time(printed) == shown


@pytest.mark.parametrize("note, kept", [
    ("no Christmas times found in the 06/12 newsletter", ""), ("time_24 is the Mass time", ""), ("printed twice; signed Mass", "signed Mass"),
    ("carols from 7:30pm", "carols from 7:30pm"), ("Polish Mass", "in Polish"), ("see the schedule on page 3", "")])
def test_only_notes_a_churchgoer_can_use_are_shown(note, kept):
    assert page.reader_note(note) == kept


@pytest.mark.parametrize("line, rows", [
    ("St Mary's, Navan: Family Mass, 6.00pm (carols from 5.30pm)", [("6pm", "St Mary's, Navan", "Family Mass", "carols from 5.30pm")]),
    ("Christmas Vigil Mass, 9pm", [("9pm", "", "", "")]),
    ("Vigil Mass. 7.00 p.m.", [("7pm", "", "", "")]),
    ("Clar: 6:30pm & 9:00pm", [("6:30pm", "Clar", "", ""), ("9pm", "Clar", "", "")]),
    ("St Mary's Church 6pm & 9pm", [("6pm", "St Mary's Church", "", ""), ("9pm", "St Mary's Church", "", "")]),
    ("Midnight Mass, 9pm", [("9pm", "", "Midnight Mass", "")]),       # a "Midnight Mass" at 9pm must keep its name
    ("Midnight Mass, 12 midnight", [("Midnight", "", "", "")])])
def test_a_line_becomes_time_church_kind_and_note(line, rows):
    assert [(r["t"], r["place"], r["kind"], r["note"]) for r in page.split_line(line)] == rows


def test_words_that_do_not_fit_are_shown_as_printed_and_never_guessed():
    line = "Direendarragh: Next Mass will take place on Thursday 24th December at 6pm"
    assert page.split_line(line) == [{"raw": line, "sort": 18 * 60}]


def test_masses_stand_in_order_of_time_with_midnight_last_and_each_time_opens_its_printed_line():
    out = diocese(entry("ennis", "Ennis", ["Friary: Mass, 8pm", "Cathedral: Midnight Mass, 12 midnight", "Cathedral: Mass, 7.40am"], ["Friary: Mass, 10am"]))
    assert seen(out) == ["Cathedral: Mass, 7:40am", "Friary: Mass, 8pm", "Cathedral: Mass, Midnight", "Friary: Mass, 10am"]
    assert '<a href="/parishes/meath/ennis.html#pp-source-10">8pm</a>' in out
    assert '<a href="/parishes/meath/ennis.html#pp-source-12">7:40am</a>' in out


def test_one_church_is_named_once_and_the_audit_still_finds_it():
    out = diocese(entry("tara", "Hill of Tara", ["St Patrick's: Mass, 6pm", "St Patrick's: Mass, 9pm"], ["St Patrick's: Mass, 11am"]))
    assert out.count("St Patrick&#x27;s") == 2 and "<small>" not in out  # under the parish's name, and for the audit
    assert [r.text for r in audit.formatted_rows(out, "meath", "mass", "reader")] == [
        "St Patrick's: Mass, 6pm", "St Patrick's: Mass, 9pm", "St Patrick's: Mass, 11am"]


def test_neighbours_with_one_timetable_share_a_card_and_all_count():
    lines = ["Clogherhead: Mass, 5.30pm", "Tenure: Mass, 4pm"], ["Tenure: Mass, 11.30am"]
    group = [entry(k, n, *lines) for k, n in (("clogherhead", "Clogherhead"), ("monasterboice", "Monasterboice"), ("termonfechin", "Termonfechin"))]
    out = diocese(*group, entry("navan", "Navan", ["Mass, 6pm"], ["Mass, 9am"]))
    assert out.count('<article class="px"') == 2 and "4 parishes with times so far." in out
    title = re.search(r"<h3>(.*?Termonfechin.*?)</h3>", out)[1]
    assert re.sub("<[^>]+>", "", title) == "Clogherhead, Monasterboice and Termonfechin"
    assert re.findall(r'href="([^"]+)"', title) == [f"/parishes/meath/{k}.html" for k in ("clogherhead", "monasterboice", "termonfechin")]
    rows = audit.formatted_rows(out, "meath", "mass", "reader")
    assert sum("termonfechin" in r.keys for r in rows) == 3  # found once each, under every one of the three names
    ireland = page.ireland_page([("Meath", "meath", [*group])], today=TODAY, year=2026)
    assert "from 3 parishes across Ireland" in ireland


def test_a_day_with_no_times_says_so_without_claiming_there_is_no_mass():
    out = diocese(entry("kilgarvan", "Kilgarvan", ["Mass, 6pm"]), missing=[("Rathowen", "/parishes/ardagh/rathowen.html")])
    assert "We found no Christmas Day times in this newsletter." in out
    assert "No times found yet for these parishes" in out and "That does not mean there are none." in out
    assert '<a href="/parishes/ardagh/rathowen.html">Rathowen</a>' in out
    assert not re.search(r"\bno mass", re.sub("<[^>]+>", " ", out), re.I)


def test_days_gone_by_drop_out_and_later_days_are_folded_away():
    items = [("cconf", "Confessions, Mon 21 Dec: Penitential service, 7pm"), ("cconf", "Confessions, Wed 23 Dec: Confession, 10.30am"),
             ("cservice", "St Stephen's Day: Mass, 12 noon"), ("cservice", "Fri 1 Jan: Mass, 11am"), ("cservice", "Wed 6 Jan: Mass, 10am")]
    out = diocese(entry("navan", "Navan", ["Mass, 6pm"], ["Mass, 9am"], items=items))
    assert seen_other_days(out) == [
        "Confessions, Wednesday 23 December: Confessions, 10:30am", "St Stephen's Day Saturday 26 December: Mass, 12 noon",
        "New Year's Day Friday 1 January: Mass, 11am", "Epiphany Wednesday 6 January: Mass, 10am"]
    assert "Monday 21 December" not in out
    before, after = out.index("Confessions and services before Christmas"), out.index("After Christmas")
    assert before < out.index("Wednesday 23 December") < after < out.index("New Year&#x27;s Day")


def test_the_newest_newsletter_speaks_and_an_older_one_only_fills_the_gap():
    old = entry("arklow", "Arklow", ["Mass, 5pm"], ["Mass, 8.30am"], date_uk="29/11/2026", newer_note=True)
    new = entry("arklow", "Arklow", ["Mass, 6pm"], date_uk="20/12/2026")
    out = diocese(old, new)
    assert out.count('<article class="px"') == 1 and seen(out) == ["Mass, 6pm", "Mass, 8:30am"]
    assert "From the newsletter of 20/12/2026." in out and "From the newsletter of 29/11/2026." in out
    assert "A newer one is out" in out


def test_no_newer_newsletter_is_promised_when_there_is_none_here():
    """Fairview 23/12/2026: its newsletter of 20 December is not online, and the card said a newer one was out."""
    out = diocese(entry("fairview", "Fairview", ["Mass, 6pm"], ["Mass, 9.30am"], date_uk="13/12/2026", newer_note=True, newer_here=False))
    assert "A newer one is out" not in out and "We don't have a newer one, so please <a href=" in out


def test_the_page_finds_a_parish_by_its_town_and_by_any_of_its_churches():
    out = page.ireland_page([("Raphoe", "raphoe", [entry("steunanscathedral", "St Eunans Cathedral", ["Mass, 6pm"], folder="raphoe")]),
                             ("Meath", "meath", [entry("navan", "Navan", ["St Oliver's: Mass, 7pm", "St Mary's: Mass, 6pm"])])], today=TODAY, year=2026)
    words = re.findall(r'data-k="([^"]*)"', out)
    assert "letterkenny" in words[0] and "raphoe" in words[0]
    assert "st olivers" in words[1] and "st marys" in words[1]
    assert '<label for="px-find">Your parish, church or town</label>' in out
    assert "The whole list on one page" in out and page.CARE_TEXT in out


def test_the_main_find_box_knows_the_town_too():
    import site_header
    assert site_header._town("/parishes/raphoe/steunanscathedral.html") == "Letterkenny"
    assert site_header._town("/parishes/meath/navan.html") == "" and site_header._town("/dioceses/raphoe/#pp-gweedore") == ""


def test_the_share_button_has_its_own_place_on_these_pages():
    out = diocese(entry("navan", "Navan", ["Mass, 6pm"]))
    assert out.count('id="pp-share-here"') == 1
    script = (ROOT / "docs/assets/share.js").read_text(encoding="utf-8")
    assert 'getElementById("pp-share-here")' in script


def test_fonts_and_styles_come_from_our_own_site():
    css = (ROOT / "docs/assets/pp.css").read_text(encoding="utf-8")
    for url in re.findall(r"url\(([^)]+)\)", css):
        assert url.startswith("/assets/fonts/") and (ROOT / "docs" / url.lstrip("/")).is_file()
    assert (ROOT / "docs/assets/fonts/SOURCE-SANS-OFL.txt").is_file()


def test_a_parish_with_no_newsletter_gets_its_masses_from_the_neighbours_that_prints_them(tmp_path):
    """Portroe has no newsletter here, but Nenagh's prints Portroe's Masses: 99 parishes were listed as "no times found" beside their own times."""
    from scripts import enrich_site
    site = tmp_path / "site"
    (site / "parishes/killaloe").mkdir(parents=True)
    (site / "parishes/killaloe/portroe.html").write_text("x", encoding="utf-8")
    table = tmp_path / "pairs.json"
    table.write_text('{"parishes": {"killaloe/portroe": {"from": "killaloe/nenagh", "churches": ["Portroe"]},'
                     ' "killaloe/puckane": {"from": "killaloe/nenagh", "churches": ["Puckane", "Carrig"]},'
                     ' "killaloe/toomevara": {"from": "killaloe/nenagh", "churches": ["Toomevara"]},'
                     ' "killaloe/silvermines": {"from": "killaloe/nenagh", "churches": ["Silvermines"]},'
                     ' "killaloe/lorrha": {"from": "killaloe/borrisokane", "churches": ["Lorrha"]}}}', encoding="utf-8")
    nenagh = entry("nenagh", "Nenagh (St Mary's)", ["Portroe: Family Mass, 5.30pm", "Puckane: Mass, 6.30pm", "Carrig: Mass, 8pm", "Silvermines: Mass, 8pm"],
                   ["Portroe: Mass, 10am"], folder="killaloe", items=[("cservice", "St Stephen's Day: Portroe: Mass, 11am"), ("cservice", "St Stephen's Day: Carrig: Mass, 9am")])
    own = entry("silvermines", "Silvermines", ["Mass, 7pm"], folder="killaloe")
    names = {"portroe": "Portroe", "puckane": "Puckane (bulletin with Nenagh)", "toomevara": "Toomevara", "silvermines": "Silvermines", "lorrha": "Lorrha"}
    parishes = {k: {"diocese": "Killaloe Diocese", "display_name": n} for k, n in names.items()}
    data = {"by_diocese": {"Killaloe": [nenagh, own]}, "slug_for": {"Killaloe": "killaloe"}}
    assert enrich_site.add_neighbours(site, parishes, data, 2026, table) == 2  # no line for Toomevara, own times at Silvermines, no Lorrha source
    got = {e["key"]: e for e in data["by_diocese"]["Killaloe"][2:]}
    assert got["portroe"]["times"] == {"eve": ["Portroe: Family Mass, 5.30pm"], "day": ["Portroe: Mass, 10am"]}
    assert got["portroe"]["time_urls"]["day"] == ["/parishes/killaloe/nenagh.html#pp-source-20"]
    assert [t for _, t in got["portroe"]["items"]] == ["St Stephen's Day: Portroe: Mass, 11am"]
    assert got["portroe"]["href"] == "/parishes/killaloe/portroe.html"
    assert (got["puckane"]["name"], got["puckane"]["href"]) == ("Puckane", "/parishes/killaloe/nenagh.html")  # no page of its own
    out = page.diocese_page("Killaloe", "killaloe", data["by_diocese"]["Killaloe"], [], today=TODAY, year=2026, radio=False)
    assert "From the Nenagh newsletter of 20/12/2026, which prints these too." in out
    assert "We found no Christmas Day times for this parish in that newsletter." in out
    assert "4 parishes with times so far." in out


def test_every_neighbour_named_in_the_table_really_prints_those_churches():
    import json
    pairs = json.loads((ROOT / "parishes/christmas_neighbours_2026.json").read_text(encoding="utf-8"))["parishes"]
    status = json.loads((ROOT / "parishes/parish_status.json").read_text(encoding="utf-8"))["parishes"]
    data = {f.stem: json.loads(f.read_text(encoding="utf-8"))["parishes"] for f in (ROOT / "parishes/christmas_2026").glob("*.json")}
    assert len(pairs) >= 100
    for place, pair in pairs.items():
        folder, key = pair["from"].split("/")
        printed = {s["church"] for s in [*data[folder][key]["services"], *data[folder][key]["confessions"]]}
        assert place.split("/")[1] in status, place
        assert set(pair["churches"]) <= printed, (place, set(pair["churches"]) - printed)


def test_only_the_menu_bar_teal_is_used():
    """Frank does not like the dark teal (11/12/2026)."""
    css = (ROOT / "docs/assets/pp.css").read_text(encoding="utf-8").lower()
    assert "--teal:#166678" in css
    assert not re.search(r"#(?:0c4350|14524f|114b4b)\b", css)


def test_the_caution_stands_above_the_find_box():
    out = page.ireland_page([("Meath", "meath", [entry("navan", "Navan", ["Mass, 6pm"])])], today=TODAY, year=2026)
    assert out.index(page.CARE_TEXT) < out.index('id="px-find"') < out.index(page.CARE_MORE)


def test_a_newsletter_filed_under_the_neighbours_name_is_shown_under_its_own_parish(tmp_path):
    """Edgeworthstown's page holds the Rathowen & Streete newsletter this week: its Masses are Rathowen's, not Edgeworthstown's."""
    from scripts import enrich_site
    table = tmp_path / "pairs.json"
    table.write_text('{"parishes": {"ardagh/rathowen": {"from": "ardagh/edgeworthstown", "churches": ["Boherquill", "Rathowen"], "whole": true}}}', encoding="utf-8")
    filed = entry("edgeworthstown", "Edgeworthstown", ["Boherquill: Mass, 6pm"], ["Rathowen: Mass, 10am"], folder="ardagh")
    data = {"by_diocese": {"Ardagh": [filed]}, "slug_for": {}}
    parishes = {"rathowen": {"diocese": "Ardagh Diocese", "display_name": "Rathowen & Streete"}}
    assert enrich_site.add_neighbours(tmp_path, parishes, data, 2026, table) == 1
    only, = data["by_diocese"]["Ardagh"]
    assert only["name"] == "Rathowen & Streete" and "printed_in" not in only
    assert only["times"] == {"eve": ["Boherquill: Mass, 6pm"], "day": ["Rathowen: Mass, 10am"]}


@pytest.mark.parametrize("line, place, time", [
    ("Confessions, Sacred Heart Church, Roscommon, 2.00 - 3.00 p.m.", "Sacred Heart Church, Roscommon", "2–3pm"),
    ("Confessions, Tenure Church, 7.30-8.30pm.", "Tenure Church", "7:30–8:30pm"), ("Mass, 6pm and 8pm", "", "6pm and 8pm")])
def test_a_church_inside_the_time_is_shown_as_the_church(line, place, time):
    row, = page.split_line(line)
    assert (row["place"], row["t"]) == (place, time)
