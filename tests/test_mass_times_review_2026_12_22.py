"""Faults the referee and the code reviewer found in the new Christmas pages before they went live (22/12/2026)."""
from datetime import date
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from scripts import check_christmas_curated as check, enrich_site, mass_times_page as page, season_services as season  # noqa: E402
from tests.mass_page import seen, seen_other_days  # noqa: E402
from tests.test_mass_times_page_2026_12_22 import TODAY, diocese, entry  # noqa: E402


# ── The order of the day ────────────────────────────────────────────────
@pytest.mark.parametrize("printed, on_the_eve, on_the_day", [
    ("7.00", 19 * 60, 7 * 60), ("10.30", 10 * 60 + 30, 10 * 60 + 30), ("8 00pm", 20 * 60, 20 * 60), ("17:00", 17 * 60, 17 * 60),
    ("6-7pm", 18 * 60, 18 * 60), ("10.30am to 1pm", 630, 630), ("11 - 1.30pm", 11 * 60, 11 * 60), ("6.30-7.15pm", 1110, 1110)])
def test_a_time_is_put_in_its_right_place_however_it_is_printed(printed, on_the_eve, on_the_day):
    assert (page._minutes(printed, True), page._minutes(printed)) == (on_the_eve, on_the_day)


def test_bare_evening_times_come_after_the_morning_ones_on_christmas_eve():
    out = diocese(entry("aghaviller", "Aghaviller", ["Knockmoylan: Mass, 7.00", "Newmarket: Mass, 5.30pm", "Hugginstown: Mass, 6 00pm", "Newmarket: Mass, 10.00am"]))
    assert [x.split(": ")[0] + " " + x.rsplit(", ", 1)[1] for x in seen(out)] == [
        "Newmarket 10am", "Newmarket 5:30pm", "Hugginstown 6pm", "Knockmoylan 7:00"]


@pytest.mark.parametrize("printed, clock, shown", [
    ("7.30", "19:30", "7:30pm"), ("6", "18:00", "6pm"), ("11 00", "11:00", "11am"), ("8 00pm", "20:00", "8pm"), ("17:00", "17:00", "5pm"),
    ("12", "12:00", "12 noon"), ("7.30pm", "19:30", "7.30pm"), ("after 10am Mass", "10:00", "after 10am Mass"), ("6pm-6.45pm", "18:00", "6pm-6.45pm"),
    ("9", "", "9"), ("7.30", "18:00", "7.30"), ("11", "10:00", "11"), ("18.30", "18:30", "6:30pm")])  # the printed clock always wins
def test_a_time_printed_without_am_or_pm_is_written_out(printed, clock, shown):
    assert enrich_site._cur_time({"time": printed, "time_24": clock}) == shown


# ── Which Masses stand on which card ────────────────────────────────────
def test_two_parishes_that_name_no_church_never_share_a_card():
    lines = ["Mass, 6pm", "Mass, 9pm"], ["Mass, 10am"]
    out = diocese(entry("alpha", "Alpha", *lines), entry("beta", "Beta", *lines))
    assert out.count('<article class="px"') == 2


def test_a_shared_card_keeps_what_only_one_of_the_two_newsletters_prints():
    lines = ["Rathcormac: Mass, 9pm", "Maugherow: Mass, 7pm"], ["Maugherow: Mass, 12 noon"]
    out = diocese(entry("drumcliffe", "Drumcliffe", *lines), entry("maugherow", "Maugherow", *lines, items=[("cservice", "Sun 27 Dec: Maugherow: Mass, 12 noon")]))
    assert out.count('<article class="px"') == 1
    assert seen_other_days(out) == ["Holy Family Sunday Sunday 27 December: Maugherow: Mass, 12 noon"]


def test_a_newer_carol_service_does_not_hide_the_mass_an_earlier_newsletter_gave():
    new = entry("navan", "Navan", ["Carol service, 4pm"], date_uk="20/12/2026")
    old = entry("navan", "Navan", ["St Mary's: Mass, 6pm"], ["St Mary's: Mass, 11am"], date_uk="13/12/2026")
    assert seen(diocese(new, old)) == ["Carol service, 4pm", "St Mary's: Mass, 6pm", "St Mary's: Mass, 11am"]


def test_a_newer_line_we_could_not_split_hides_an_earlier_mass_only_when_it_is_a_mass():
    old = entry("navan", "Navan", ["St Mary's: Mass, 6pm"], date_uk="13/12/2026")
    carols = entry("navan", "Navan", ["Carols by candlelight at 4pm"], date_uk="20/12/2026")
    assert "St Mary's: Mass, 6pm" in seen(diocese(carols, old))
    for line in ("Vigil Mass at 5pm in St Mary's with the choir", "Midnight in St Mary's Church and 9pm at Kilcoo", "St Mary's 5pm and Kilcoo 8pm"):
        assert "St Mary's: Mass, 6pm" not in seen(diocese(entry("navan", "Navan", [line], date_uk="20/12/2026"), old)), line


def test_the_same_mass_under_two_names_is_one_line():
    out = diocese(entry("shankill", "Shankill", ["Mass, 6pm", "Children's Mass, 6pm (procession at 5.15pm)", "Mass, 9pm", "Mass, 9pm"]))
    assert seen(out) == ["Children's Mass, 6pm (procession at 5.15pm)", "Mass, 9pm"]
    # a carol service at the hour of the Mass is not that Mass
    assert len(seen(diocese(entry("a", "A", ["Carol service, 7pm", "Mass, 7pm"])))) == 2


def test_the_parish_comes_first_and_its_neighbours_after_it():
    kinsale = entry("kinsale", "Kinsale", ["Ballygarvan: Mass, 5.30pm", "Friary Church: Mass, 9pm", "Parish Church: Mass, 6.30pm"], ["Belgooly: Mass, 10am"],
                    own=["Friary Church", "Parish Church"])
    out = diocese(kinsale)
    assert seen(out) == ["Parish Church: Mass, 6:30pm", "Friary Church: Mass, 9pm", "Ballygarvan: Mass, 5:30pm", "Belgooly: Mass, 10am"]
    assert out.count('<p class="near">Nearby, from the same newsletter</p>') == 2
    assert '<p class="miss">We found none for this parish.</p><p class="near">' in out  # Christmas Day: only a neighbour's
    assert 'data-z="ballygarvan belgooly"' in out and "ballygarvan" not in out.split('data-k="')[1].split('"')[0]


def test_a_neighbours_church_is_never_said_to_be_the_parishs_own():
    out = diocese(entry("emly", "Emly", ["Cullen: Mass, 6pm", "Cullen: Mass, 8pm"], ["Cullen: Mass, 10am"], guests=["Cullen"]))
    assert seen(out) == ["Cullen: Mass, 6pm", "Cullen: Mass, 8pm", "Cullen: Mass, 10am"]
    assert "Cullen" not in out.split("<h3>")[1].split('<h4 class="day">')[0] and "data-c=" not in out


def test_the_find_box_falls_back_on_a_neighbours_card():
    script = (ROOT / "docs/assets/mass-times.js").read_text(encoding="utf-8")
    assert 'getAttribute("data-z")' in script and script.index("if (!hits.length) cards.forEach") < script.index("else others(q, mine, shown)")


# ── Masses printed in a neighbour's newsletter ──────────────────────────
def _data(*entries):
    return {"by_diocese": {"Dublin": list(entries)}, "slug_for": {"Dublin": "dublin"}}


def _table(tmp_path, parishes, own=None):
    file = tmp_path / "table.json"
    file.write_text(json.dumps({"parishes": parishes, "own": own or {}}), encoding="utf-8")
    return file


NAMES = {k: {"diocese": "Dublin Archdiocese", "display_name": k.title()} for k in ("donaghmede", "ayrfield", "rialto", "ballymoney")}


def test_a_parish_whose_own_newsletter_prints_only_its_neighbours_gets_its_own_masses(tmp_path):
    ayrfield = entry("ayrfield", "Ayrfield", ["Donaghmede: Mass, 5pm", "Ayrfield: Mass, 6.30pm"], ["Donaghmede: Mass, 9.30am"], folder="dublin")
    own = entry("donaghmede", "Donaghmede", ["Ayrfield: Mass, 6.30pm"], ["Ayrfield: Mass, 10.30am"], folder="dublin")
    data = _data(ayrfield, own)
    table = _table(tmp_path, {"dublin/donaghmede": {"from": "dublin/ayrfield", "churches": ["Donaghmede"], "beside": True}}, {"dublin/donaghmede": ["Donaghmede"]})
    assert enrich_site.add_neighbours(tmp_path, NAMES, data, 2026, table) == 0  # it was on the page already
    out = page.diocese_page("Dublin", "dublin", data["by_diocese"]["Dublin"], [], today=TODAY, year=2026, radio=False)
    card = out.split('data-n="donaghmede"')[1].split("</article>")[0]
    assert seen(f'<article class="px" {card}</article>') == [
        "Donaghmede: Mass, 5pm", "Ayrfield: Mass, 6:30pm", "Donaghmede: Mass, 9:30am", "Ayrfield: Mass, 10:30am"]
    # once its own newsletter prints them itself, nothing is added
    own2 = entry("donaghmede", "Donaghmede", ["Donaghmede: Mass, 6pm"], folder="dublin")
    data = _data(ayrfield, own2)
    enrich_site.add_neighbours(tmp_path, NAMES, data, 2026, table)
    assert [e for e in data["by_diocese"]["Dublin"] if e["key"] == "donaghmede"] == [own2]


def test_a_neighbours_newer_newsletter_replaces_our_older_one_and_never_the_other_way(tmp_path):
    table = _table(tmp_path, {"dublin/ballymoney": {"from": "dublin/ayrfield", "churches": ["Ballymoney"], "newer": True}})
    for own_date, eve in (("06/12/2026", ["Ballymoney: Mass, 6pm", "Ballymoney: Mass, 8pm"]), ("20/12/2026", ["Ballymoney: Mass, 6pm"])):
        data = _data(entry("ayrfield", "Ayrfield", ["Ballymoney: Mass, 6pm", "Ballymoney: Mass, 8pm"], folder="dublin"),
                     entry("ballymoney", "Ballymoney", ["Ballymoney: Mass, 6pm"], folder="dublin", date_uk=own_date))
        enrich_site.add_neighbours(tmp_path, NAMES, data, 2026, table)
        assert [e["times"]["eve"] for e in data["by_diocese"]["Dublin"] if e["key"] == "ballymoney"] == [eve]


@pytest.mark.parametrize("text", ['[1, 2]', '{"parishes": [1]}', '{"parishes": {"rialto": {"from": "x"}}}', '{"parishes": {"dublin/rialto": 7}}', '{"own": 3}',
                                  '{"parishes": {"dublin/rialto": {"from": "dublin/ayrfield"}}}', '{"parishes": {"dublin/rialto": {"from": 4, "churches": "Rialto"}}}', 'not json', ''])
def test_a_spoilt_table_never_stops_the_site(tmp_path, text):
    file = tmp_path / "table.json"
    file.write_text(text, encoding="utf-8")
    data = _data(entry("ayrfield", "Ayrfield", ["Rialto: Mass, 6pm"], folder="dublin"))
    assert enrich_site.add_neighbours(tmp_path, NAMES, data, 2026, file) == 0 and len(data["by_diocese"]["Dublin"]) == 1


def test_every_parish_on_a_shared_newsletter_has_a_church_of_its_own_in_the_table():
    table = json.loads((ROOT / "parishes/christmas_neighbours_2026.json").read_text(encoding="utf-8"))
    data = {f.stem: json.loads(f.read_text(encoding="utf-8"))["parishes"] for f in (ROOT / "parishes/christmas_2026").glob("*.json")}
    assert len(table["own"]) >= 70
    for place, own in table["own"].items():
        folder, key = place.split("/")
        near = page.near_test({"own": own})
        churches = [s["church"] for s in data[folder][key]["services"]]
        assert any(not near(c) for c in churches) or table["parishes"].get(place, {}).get("beside"), place
        assert any(c and near(c) for c in [*churches, *(s["church"] for s in data[folder][key]["confessions"])]), f"{place}: no neighbour on it"


# ── The strict check of every line against the newsletter ───────────────
def test_a_church_is_named_only_by_its_own_whole_words_close_together():
    assert not check.church_named("St Ann", "1st Anniversary of John Doyle")
    assert not check.church_named("St Joseph's, Ballinakill", "St Joseph's Looscaun 6pm, St Patrick's Derrybrien 7pm, St Mary's Ballinakill 8pm")
    assert not check.church_named("St Joseph's, Ballinakill", "St Joseph's Looscaun 6pm  St Mary's Ballinakill 8pm")
    assert not check.church_named("St Joseph's, Ballinakill", "St Joseph's 18.30 Ballinakill 20.00")
    assert check.church_named("St Joseph's, Ballinakill", "St Joseph's Church, Ballinakill 7pm")
    assert check.church_named("St Patrick's Fermoy", "ST.PATRICK’S FERMOY")
    assert check.church_named("Broomfield", "before Broomfield's Christmas Day Mass")
    assert not check.church_named("", "St Mary's")


HEADINGS = ("St Patrick's Church. " + "Some notice about the raffle and the draw. " * 12 + "{between}" + "More of the parish news of the week. " * 12
            + "Christmas Eve Vigil Mass at 7.00pm with the choir.")


def _errors(between, **more):
    svc = {"day": "Christmas Eve", "date": "2026-12-24", "time": "7.00pm", "time_24": "19:00", "church": "St Patrick's Church", "kind": "Mass",
           "source": "Christmas Eve Vigil Mass at 7.00pm with the choir.", "note": "", "church_source": "St Patrick's Church.", **more}
    errs = []
    check._check_service(svc, "x", False, HEADINGS.format(between=between), errs, set(), others={"St Patrick's Church", "St Colman's Church"})
    return errs


def test_a_heading_speaks_for_a_time_only_when_no_other_church_stands_between():
    assert _errors("") == []
    assert _errors("St Colman's Church. ") and "not in or near" in _errors("St Colman's Church. ")[0]
    # a church none of whose Masses was taken ends the column just the same
    assert _errors("St Brigid's Church. ") and _errors("Church of the Assumption. ") and _errors("Our Lady of Lourdes Church. ")
    assert _errors("Thanks to all who cleaned St Patrick's Church for St Stephen's Day. ") == []
    assert _errors("", church_source="St Patrick's Church. " * 0)  # no heading quoted: refused
    assert _errors("x " * 2000)  # far above it: another part of the newsletter


def test_a_doubtful_time_and_words_for_another_day_are_never_published():
    text = "Christmas Eve Mass at 7.00pm in St Mary's."
    ok = season.services_of([["E", "19:00", "St Mary's", "Mass", "0", "", ""]], [text], text)
    assert len(ok[0]) == 1
    doubtful = season.services_of([["E", "19:00?", "St Mary's", "Mass", "0", "", ""]], [text], text)
    assert doubtful[0] == [] and "not sure" in doubtful[2][0]
    wrong = season.services_of([["E", "18:00", "", "Mass", "eye:1", "", "Christmas Day 6pm"]], [text], text)
    assert wrong[0] == [] and "another day" in wrong[2][0]
    vigil = season.services_of([["S", "18:30", "", "Vigil Mass", "eye:1", "", "Sunday 27th December: 6.30pm (vigil)"]], [text], text)
    assert len(vigil[0]) == 1  # a Saturday vigil is printed under its Sunday


def test_two_churches_with_mass_at_the_one_hour_are_both_kept():
    birr = json.loads((ROOT / "parishes/christmas_2026/killaloe.json").read_text(encoding="utf-8"))["parishes"]["birr"]["services"]
    noon = [s["church"] for s in birr if (s["date"], s["time_24"]) == ("2026-12-25", "12:00")]
    assert len(noon) == 2 and any("Cadamstown" in c for c in noon)
