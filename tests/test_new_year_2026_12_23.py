"""New Year and Epiphany Masses take the place of the Christmas ones on St Stephen's Day, by the reader's own calendar, without a rebuild."""
import re
import subprocess
from datetime import date
from pathlib import Path

import pytest

from scripts import changed_days, enrich_site, mass_times_page as page, site_header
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
    assert '<p class="lead" data-from="2026-12-26" data-until="2027-01-06" hidden><a href="/new-year/meath/">' in page.diocese_page("Meath", "meath", entries, [], today=TODAY, year=2026, radio=False)


def test_a_holy_hour_is_not_a_new_year_mass():
    """Dalkey's only New Year line is a holy hour: it is shown, but the parish does not count as one with New Year Masses."""
    dalkey = [entry("dalkey", "Dalkey", items=[("cservice", "Thu 31 Dec: Service, 5–6pm (Holy Hour)"), ("cservice", "Sun 27 Dec: Mass, 11am")])]
    rivermount = [entry("rivermount", "Rivermount", items=[("cservice", "Thu 31 Dec: Service, 4pm (sundown service)")])]
    both = [entry("palmerstown", "Palmerstown", items=[("cservice", "Thu 31 Dec: Service, 5pm (sunset service)"), ("cservice", "Thu 31 Dec: Mass, 10am")])]
    assert [page.has_new_year(g, TODAY, 2026) for g in (dalkey, rivermount, both)] == [False, False, True]
    titles = [re.search(r"<h2>([^<]+)</h2>", page.later_on_parish_page(g, today=TODAY, year=2026, name="Dublin", slug="dublin"))[1] for g in (dalkey, rivermount, both)]
    assert titles == ["Masses after Christmas", "After Christmas", "New Year and Epiphany Masses"]
    assert "1 parish with times so far" in page.new_year_diocese_page("Dublin", "dublin", [*dalkey, *rivermount, *both], today=TODAY, year=2026)


def test_a_morning_mass_on_5_january_is_no_vigil():
    def heading(*items):
        return re.search(r'<h4 class="day">([^<]+)', page.card([entry("navan", "Navan", items=[("cmass", x) for x in items])], today=TODAY, year=2026, later=True))[1].strip()
    assert heading("Tue 5 Jan: Mass, 7pm") == "Epiphany vigil" and heading("Tue 5 Jan: Mass, 10am") == heading("Tue 5 Jan: Mass, 10am", "Tue 5 Jan: Vigil Mass, 7pm") == "Tuesday 5 January"


def test_joined_parishes_say_one_mass_once():
    """Camus, Clonleigh and Leckpatrick print one timetable; one of them gives the church's road as well."""
    times = (["Sacred Heart Church: Mass, 5pm", "St Mary's Church: Mass, 6pm"], ["Sacred Heart Church: Mass, 10am"])
    camus = entry("camus", "Camus", *times, items=[("cservice", "Fri 1 Jan: Sacred Heart Church: Mass, 10am"), ("cservice", "Wed 6 Jan: St Mary's Church: Mass, 10am")])
    clonleigh = entry("clonleigh", "Clonleigh", *times, items=[("cservice", "Fri 1 Jan: Sacred Heart Church, Derry Rd: Mass, 10am"), ("cservice", "Wed 6 Jan: Sacred Heart Church: Mass, 10am")])
    (group,) = page.parishes([camus, clonleigh])
    out = page.card(group, today=TODAY, year=2026, later=True)
    first, last = out.split("Epiphany")
    assert first.count("10am") == 1 and "Derry Rd" in first and last.count("10am") == 2                                                             # the fuller name stays; two churches are two Masses


def test_the_new_year_pages_say_so_when_it_is_over(tmp_path):
    entries = [entry("navan", "Navan", items=BOTH)]
    for out in (page.new_year_diocese_page("Meath", "meath", entries, today=TODAY, year=2026), page.new_year_ireland_page([("Meath", "meath", entries)], today=TODAY, year=2026)):
        inside, after = out.split('<p class="lead" data-from="2027-01-07" hidden>')
        assert "New Year and the Epiphany are over" in after and "times so far" not in after and "across Ireland so far" not in after and '<div data-until="2027-01-06"><p class="lead">' in inside
        assert out.count("<div") == out.count("</div>")
        assert "2027-01-06" in shown(out, date(2027, 1, 6), tmp_path) and not [x for x in shown(out, date(2027, 1, 7), tmp_path) if x]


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
    christmas, new_year, over = date(2026, 12, 25), date(2026, 12, 26), date(2027, 1, 7)
    assert shown(home, christmas, tmp_path) == ["christmas-banner", "/christmas/"] and shown(home, new_year, tmp_path) == ["christmas-banner", "/new-year/"]
    diocese = (site / "dioceses/meath/index.html").read_text()
    assert shown(diocese, new_year, tmp_path) == ["christmas-banner", "/new-year/meath/"] and shown(home, over, tmp_path) == shown(diocese, over, tmp_path) == []   # no empty red bar
    assert "New Year and Epiphany Masses: 1 parish →" in home
    before, after = shown(parish, christmas, tmp_path), shown(parish, new_year, tmp_path)
    assert "pp-christmas" in before and "pp-new-year" not in before and "pp-new-year" in after and "pp-christmas" not in after
    assert shown(parish, date(2027, 1, 2), tmp_path) == ["pp-new-year", "2027-01-06"] and shown(parish, date(2027, 1, 7), tmp_path) == []              # only the Epiphany is left, then nothing
    assert 'id="pp-new-year"' not in (site / "parishes/meath/kells.html").read_text() and parish.count("/assets/pp.css") == 1
    menu = site_header.header_html("meath", TODAY)  # as built before Christmas
    assert shown(menu, christmas, tmp_path)[0] == "2026-12-25" and shown(menu, new_year, tmp_path) == ["2027-01-06"]


def test_after_the_epiphany_nothing_is_built(tmp_path):
    assert enrich_site.build_new_year(tmp_path, [("Meath", "meath", [entry("navan", "Navan", items=BOTH)])], today=date(2027, 1, 7), year=2026) == {} and not (tmp_path / "new-year").exists()


@pytest.mark.parametrize("meta, today, says", [
    ("The newsletter of 20/12/2026 for Coolaney. We found no newer one, and it covers this Sunday too, 27/12/2026.", "2026-12-30", ""),        # nine days after 20/12, but it is for 27/12 as well
    ("The newsletter of 20/12/2026 for Coolaney. We found no newer one, and it covers this Sunday too, 27/12/2026.", "2027-01-05", "9 days old"),
    ("Latest bulletin we have for Navan: 13/12/2026 (not this Sunday 27/12/2026). Also in the Meath newsletters.", "2026-12-28", "15 days old"),      # it is not for the 27th
    ("Latest bulletin we have for Navan: 20/12/2026 (not this Sunday 27/12/2026). Also in the Meath newsletters.", "2026-12-28", ""),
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


OLD = ["Thu 31 Dec: Mass, 7pm", "Fri 1 Jan: Mass, 11am", "Tue 5 Jan: Vigil Mass, 7pm", "Wed 6 Jan: St Mary's: Mass, 10am", "Wed 6 Jan: St Mary's: Mass, 7pm"]


def left(*lines, old=OLD, sunday=date(2026, 12, 27)):
    """Which of the older newsletter's lines (a, b, c ...) stay on the site beside a newer newsletter that prints *lines*."""
    letters = "abcdefgh"[:len(old)]
    parts = {"times": {}, "items": [("cservice", x) for x in old], "item_urls": list(letters), "extra": [("", x, u) for x, u in zip(old, letters)]}
    out = changed_days.without_changed_days(parts, list(lines), 2026, sunday)
    assert [x[1] for x in out["items"]] == [x[1] for x in out["extra"]] == [old[letters.index(u)] for u in out["item_urls"]]
    return "".join(out["item_urls"])


def test_an_older_time_goes_when_the_newer_newsletter_names_the_day():
    """Between the harvest of 27/12 and the reading of those newsletters nobody has looked at them yet: a changed or cancelled Mass may not stay."""
    assert left("Christmas greetings to all") == left() == "abcde"                                                   # it does not name the days: all stay, and the card says a newer one is out
    assert left("Tue 5 Jan: NO VIGIL MASS. Wed 6 Jan: 7pm") == "abe"                                                 # the vigil is off, and the Epiphany has the evening Mass only
    assert left("Tuesday 5th January at 7pm &", "Wednesday the Feast of the Epiphany at 10am and 7pm") == "abcde"
    assert left("New Year's Eve and New Year's Day", "Mass at 11am") == "bcde"
    assert left("There will be Mass at 12 noon on New Year's Day") == "acde"
    assert left("Mass on New Year's Day at 11.00 a.m.") == left("Mass at 11.00 a.m. on New Year's Day. The office opens on Monday at 10am") == "abcde"
    assert left("The parish office opens again on Wednesday 6th January at 9.30am") == "abcde"                        # that is no Mass time
    assert left("Friday 1st January", "12 noon", "People of the parish") == left("1/1/2027 Mass 12 noon") == "acde"
    assert left("Vigil Mass of the Epiphany: 6.30pm", "Epiphany (Holy Day): 10am") == "abd"
    assert left("Epiphany - Holy Day of Obligation", "Vigil: 7pm. 7.30am; 10am") == "abcd"                            # "Vigil" under the Epiphany is the evening before


@pytest.mark.parametrize("words", [
    "Friday 1st January: No 11am Mass today.", "Friday 1st January: No 11am Mass. Mass at 12 noon.", "Friday 1st January: Mass at 11.00am is cancelled.",
    "New Year's Day: there is no 11.00am Mass in St Mary's.", "Mon 28th December to Saturday 2nd January: Mass at 12 noon daily", "There will be no Mass on Friday.",
])
def test_an_hour_in_a_sentence_that_takes_it_away_is_no_hour(words):
    """Found by the reviewer: "No 11am Mass today" kept the 11am Mass, because the hour is printed there."""
    assert left(words, old=["Fri 1 Jan: St Mary's: Mass, 11am"]) == ""
    assert left("Friday 1st January: Mass at 11am in St Mary's", words, old=["Wed 6 Jan: Mass, 11am"]) == "a"         # it says nothing of the Epiphany


MARY, TEN, EVE, VIGIL = ["Fri 1 Jan: St Mary's: Mass, 10am"], ["Fri 1 Jan: Mass, 10am"], ["Thu 31 Dec: Mass, 7pm", "Fri 1 Jan: Mass, 10am"], ["Tue 5 Jan: Vigil Mass, 7pm", "Wed 6 Jan: Mass, 10am"]


@pytest.mark.parametrize("old, stays, page_lines", [
    # days that are joined share their "No Mass"
    (EVE, "", "No Mass on 31st December and 1st January."), (EVE, "", "There will be no Mass on 31st December or 1st January."), (EVE, "", "No Masses on Thursday 31st December, Friday 1st January."),
    (EVE, "ab", "Mass Times: Thurs 31st Dec 7pm, Fri 1st Jan 10am, Sat 2nd Jan 6pm"), (EVE, "a", "Masses on New Year's Eve 7pm and New Year's Day 12 noon"),
    # each hour goes with its own church, whichever of the two is printed first
    (MARY, "", "New Year's Day: St Brigid's 10am, St Mary's 12 noon."), (MARY, "", "Friday 1st January: St Mary's 12 noon, St Brigid's 10am"), (MARY, "", "Fri 1st Jan: St Brigid's 10am St Mary's 12noon"),
    (MARY, "a", "New Year's Day: St Mary's 10am, St Brigid's 12 noon."), (MARY, "a", "Friday 1st January: St Brigid's 12 noon, St Mary's 10am"), (MARY, "a", "Friday 1st January: 10am St Mary's, 12 noon St Brigid's"),
    (MARY, "", "Friday 1st January: 10am St Brigid's, 12 noon St Mary's"), (MARY, "", "Friday 1st January: 10am in St Brigid's and 12 noon in St Mary's"), (MARY, "", "Friday 1st January/12 noon/St Brigid's, 10am"),
    (MARY, "a", "Friday 1st January/St Mary's/10am/St Brigid's/12 noon"), (MARY, "", "Friday 1st January/St Mary's/12 noon/St Brigid's/10am"),
    (MARY, "a", "Friday 1st January/10am/St Mary's/12 noon/St Brigid's"), (MARY, "", "Friday 1st January/10am/St Brigid's/12 noon/St Mary's"),
    (MARY, "a", "St Mary's/Friday 1st January 10am/St Brigid's/Friday 1st January 12 noon"), (MARY, "", "St Mary's/Friday 1st January 12 noon/St Brigid's/Friday 1st January 12.30pm"),
    (["Tue 5 Jan: St. Senan's: Vigil Mass, 7pm"], "a", "Tuesday 5th of January Vigil Mass St./Senan's 7pm, Marshalstown 7:30pm"), (["Thu 31 Dec: Louth: Mass, 7.30pm"], "a", "Thurs 31st (New Year's Eve) Kilkerley. 10am & Louth 7.30pm (Adoration at 7pm)"),
    # an hour that is taken away, and one that is not
    (TEN, "", "Fri 1 Jan: Mass 12 noon (not 10am)"), (TEN, "", "Fri 1 Jan: 12 noon instead of 10am"), (TEN, "", "Mass on New Year's Day is changed from 10am to 12 noon"), (TEN, "", "Friday 1st January: Mass 12 noon. No 10am."),
    (TEN, "", "Friday 1st January: No 10am; Mass at 12 noon"), (TEN, "", "No Mass on Friday 1st January at 10am"), (TEN, "", "There will not be a 10am Mass on New Year's Day"), (TEN, "", "Friday 1st January: no morning Mass, Mass at 7pm"),
    (TEN, "a", "Friday 1st January 10am Mass, no evening Mass"), (TEN, "a", "Friday 1st January: Mass 10am, no 7.30pm Mass"), (MARY, "a", "Friday 1st January: St Mary's 10am, no Mass in St Brigid's"),
    # the hours of another day are not this day's, nor is "Friday 1pm" the first
    (TEN, "", "Friday 1st January 12 noon/Saturday 10am"), (TEN, "", "Fri 1st Jan: 12 noon, Sat 2nd Jan: 10am"), (TEN, "a", "Lunch club every Friday 1 pm"), (MARY, "a", "Friday 1st January/10am Mary Murphy (Anniv.)/Saturday 2nd January/6pm John Ryan"),
    (VIGIL, "", "Epiphany: Vigil 6pm, 11am"), (VIGIL, "ab", "Feast of the Epiphany: Vigil 7pm, 10am"), (VIGIL, "ab", "Wednesday 6th January, Feast of the Epiphany:/Tuesday Vigil: 7.00 pm; Wednesday: 10.00 am"),
    (VIGIL, "b", "No Vigil Mass for the Epiphany. Mass on the day 10am"), (["Fri 1 Jan: Mass, 12 noon"], "a", "Aifreann Lá Caille, 1ú Eanáir: 10am"), (TEN, "a", ""),
])
def test_which_older_times_stay(old, stays, page_lines):
    """Two reviews' examples. "/" parts the lines of the newer newsletter."""
    assert left(*page_lines.split("/"), old=old) == stays


def test_the_same_hour_in_another_church_is_another_mass():
    old = ["Fri 1 Jan: St Mary's: Mass, 10am", "Fri 1 Jan: St Brigid's, Kilgarvan: Mass, 12 noon", "Fri 1 Jan: Mass, 10am"]
    assert left("Friday 1st January", "St Mary's 12 noon", "St Brigid's 10am", old=old) == "c"
    assert left("Friday 1st January", "St Mary's 10am", "Kilgarvan 12 noon", old=old) == left("New Year's Day: 10am and 12 noon", old=old) == "abc"


@pytest.mark.parametrize("flagged", [False, True])
def test_the_newer_newsletter_is_asked_wherever_older_times_are_kept(tmp_path, flagged):
    """Both ways an older reading stays on the site: carried over by itself, and marked to be kept until a newer one has times."""
    import json
    folder = tmp_path / "docs/parishes/achonry"
    folder.mkdir(parents=True)
    (folder / "ballyroan.html").write_text("<html><head></head><body></body></html>")
    (folder / "ballyroan-ocr.html").write_text("<p>The Holy Family</p><p>Tuesday 5th January: no vigil Mass.</p><p>Wednesday 6th January: 7pm</p>")

    def service(day, time, clock):
        return {"day": "other", "date": day, "time": time, "time_24": clock, "church": "St Mary's Church", "kind": "Mass", "note": "", "source": f"{day} {time}"}
    read = {"newsletter_date": "2026-12-20", "status": "partial", "confessions": [], "held": [],
            "services": [service("2027-01-01", "11am", "11:00"), service("2027-01-05", "7pm", "19:00"), service("2027-01-06", "10am", "10:00"), service("2027-01-06", "7pm", "19:00")]}
    if flagged:
        read |= {"keep_until_newer": True, "evidence": {"issue": "2026-12-20"}}
    (tmp_path / "read").mkdir()
    (tmp_path / "read/achonry.json").write_text(json.dumps({"diocese": "achonry", "edition": "2026-12-20", "parishes": {"ballyroan": read}}))
    status = {"parishes": {"ballyroan": {"outcome": "ok", "display_name": "Ballyroan", "diocese": "Achonry Diocese", "bulletin_date_uk": "27/12/2026"}}}
    (e,) = enrich_site.christmas_entries(tmp_path / "docs", status, date(2026, 12, 28), link=False, curated_dir=tmp_path / "read")["by_diocese"]["Achonry"]
    assert [x[1].split(" (from")[0] for x in e["items"]] == ["Fri 1 Jan: St Mary's Church: Mass, 11am", "Wed 6 Jan: St Mary's Church: Mass, 7pm"] and e["newer_note"] and len(e["item_urls"]) == len(e["extra"]) == 2
