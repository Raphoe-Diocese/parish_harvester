"""Christmas Masses from the lists dioceses publish, parish websites and webcam timetables (Frank, 23/12/2026: "Check all the diocese websites")."""
from datetime import date
import copy
import json
from pathlib import Path

import pytest

from scripts import check_christmas_curated as check, enrich_site, mass_times_page as page
from scripts.listing_completeness import card_rows, plain
from tests.mass_page import seen_other_days
from tests.test_mass_times_page_2026_12_22 import TODAY, entry

ROOT = Path(__file__).resolve().parents[1]
NAMES = {k: {"diocese": "Limerick Diocese", "display_name": n} for k, n in
         {"raheen": "Mungret - Crecora - Raheen", "adare": "Adare (bulletin with Croagh)", "croom": "Croom"}.items()}
SOURCES = {"limerick": {"url": "https://www.limerickdiocese.org/christmas", "name": "Limerick Diocese's own list", "dated": "2026-12-17"},
           "cam": {"url": "https://webcam.example.ie/croom", "name": "Croom webcam timetable", "dated": "2026-12-23", "webcam": True}}


def mass(day, time, time_24, church="", kind="Mass", **more):
    return {"date": f"2026-12-{day}", "time": time, "time_24": time_24, "church": church, "kind": kind, "note": "", **more}


def table(tmp_path, rows, lists=SOURCES):
    file = tmp_path / "lists.json"
    file.write_text(json.dumps({"year": 2026, "lists": lists, "parishes": {f"limerick/{k}": {"from": "limerick", **row} for k, row in rows.items()}}), encoding="utf-8")
    return file


def data(*entries):
    return {"by_diocese": {"Limerick": list(entries)}, "slug_for": {}}


def built(tmp_path, rows, *entries, lists=SOURCES):
    d = data(*entries)
    added = enrich_site.add_lists(tmp_path, NAMES, d, 2026, table(tmp_path, rows, lists))
    return added, d["by_diocese"]["Limerick"], page.diocese_page("Limerick", "limerick", d["by_diocese"]["Limerick"], [], today=TODAY, year=2026, radio=False)


def seen(out, slot):
    """What stands under Christmas Eve or Christmas Day on the only card."""
    heading = "Christmas Eve" if slot == "eve" else "Christmas Day"
    return [plain(line) for head, line, *_ in card_rows(out) if head.startswith(heading)]


def test_a_parish_we_have_no_newsletter_for_gets_its_masses_from_the_diocese(tmp_path):
    row = {"services": [mass(25, "11am", "11:00", "Raheen"), mass(24, "8pm", "20:00", "Mungret"), mass(24, "5pm", "17:00", "Raheen"), mass(26, "10am", "10:00", "Raheen")],
           "confessions": [mass(24, "12 noon", "12:00", "Raheen", "Confessions")]}
    added, (only,), out = built(tmp_path, {"raheen": row})
    assert added == 1 and only["name"] == "Mungret - Crecora - Raheen"
    assert only["times"] == {"eve": ["Raheen: Mass, 5pm", "Mungret: Mass, 8pm"], "day": ["Raheen: Mass, 11am"]}
    assert [text.split(":")[0] for _, text in only["items"]] == ["Sat 26 Dec", "Confessions, Thu 24 Dec"]
    assert 'From the <a href="https://www.limerickdiocese.org/christmas">Limerick Diocese&#x27;s own list, 17/12/2026</a>' in out
    assert "newsletter of" not in out and "1 parish with times so far" in out


def test_the_parishs_own_newsletter_speaks_first_and_the_list_fills_only_the_day_it_leaves_empty(tmp_path):
    own = entry("croom", "Croom", ["Mass, 7pm"], folder="limerick")
    row = {"services": [mass(24, "6pm", "18:00", "Croom"), mass(25, "10am", "10:00", "Croom")]}
    added, entries, out = built(tmp_path, {"croom": row}, own)
    assert added == 0 and len(entries) == 2
    assert seen(out, "eve") == ["Mass, 7pm"] and seen(out, "day") == ["Croom: Mass, 10am"]
    assert "See the newsletter" in out and "Limerick Diocese&#x27;s own list" in out


def test_a_list_adds_nothing_to_a_newsletter_that_gives_both_days(tmp_path):
    own = entry("croom", "Croom", ["Mass, 7pm"], ["Mass, 11am"], folder="limerick")
    added, entries, out = built(tmp_path, {"croom": {"services": [mass(24, "6pm", "18:00", "Croom"), mass(25, "10am", "10:00", "Croom")]}}, own)
    assert (added, entries) == (0, [own]) and "own list" not in out


def test_a_mass_the_newsletter_leaves_out_stands_beside_its_own(tmp_path):
    """St Joseph & St Benildus's newsletter gives only the 8pm Mass; the diocese's list has the 5pm Children's Mass too."""
    own = entry("croom", "Croom", ["Croom: Mass, 8pm"], ["Croom: Mass, 11am"], folder="limerick")
    row = {"services": [mass(24, "5pm", "17:00", "Croom", add=True), mass(24, "8pm", "20:00", "Croom"), mass(25, "9am", "09:00", "Croom")]}
    _, entries, out = built(tmp_path, {"croom": row}, own)
    assert entries[1]["adds"] == ["eve"] and entries[1]["times"] == {"eve": ["Croom: Mass, 5pm"], "day": []}
    assert seen(out, "eve") == ["Croom: Mass, 5pm", "Croom: Mass, 8pm"] and seen(out, "day") == ["Croom: Mass, 11am"]


def test_times_picked_out_by_machine_give_way_to_the_printed_list(tmp_path):
    guess = {**entry("croom", "Croom", ["Mass, 4pm"], ["Mass, 1pm"], folder="limerick"), "curated": False, "date_uk": "13/12/2026"}
    _, _, out = built(tmp_path, {"croom": {"services": [mass(24, "6pm", "18:00", "Croom")]}}, guess)
    assert seen(out, "eve") == ["Croom: Mass, 6pm"] and seen(out, "day") == ["Mass, 1pm"]  # the list says nothing of the day


def test_a_list_newer_than_the_newsletter_never_hides_what_the_newsletter_prints(tmp_path):
    """A carol service and a neighbour's Mass in the newsletter of 20/12 stay above the Mass a webcam timetable of 23/12 gives."""
    own = entry("croom", "Croom", ["Carol service, 4pm"], folder="limerick")
    _, _, out = built(tmp_path, {"croom": {"from": "cam", "services": [mass(24, "6pm", "18:00")]}}, own)
    assert seen(out, "eve") == ["Carol service, 4pm", "Mass, 6pm"]
    neighbours = {**entry("croom", "Croom", ["Adare: Mass, 7pm"], folder="limerick"), "guests": ["Adare"]}
    _, _, out = built(tmp_path, {"croom": {"from": "cam", "services": [mass(24, "6pm", "18:00", "Croom")]}}, neighbours)
    assert seen(out, "eve") == ["Croom: Mass, 6pm", "Adare: Mass, 7pm"] and "Nearby, from the same newsletter" in out


def test_a_newer_newsletter_wins_over_the_list_even_before_a_person_has_read_it(tmp_path):
    row = {"services": [mass(24, "6pm", "18:00", "Croom"), mass(25, "10am", "10:00", "Croom")]}
    newer = {**entry("croom", "Croom", ["Mass, 4pm"], folder="limerick"), "curated": False}  # of 20/12, the list is of 17/12
    _, _, out = built(tmp_path, {"croom": row}, newer)
    assert seen(out, "eve") == ["Mass, 4pm"] and seen(out, "day") == ["Croom: Mass, 10am"]


def test_a_timetable_a_person_read_off_a_picture_is_not_replaced(tmp_path):
    seen_by_eye = {**entry("croom", "Croom", ["Mass, 7pm"], ["Mass, 11am"], folder="limerick"), "curated": False, "publisher_schedule": "https://croom.example.ie/christmas.jpg"}
    _, entries, _ = built(tmp_path, {"croom": {"services": [mass(24, "6pm", "18:00", "Croom"), mass(25, "10am", "10:00", "Croom")]}}, seen_by_eye)
    assert entries == [seen_by_eye] and entries[0]["times"] == {"eve": ["Mass, 7pm"], "day": ["Mass, 11am"]}


def test_the_days_after_christmas_come_from_the_list_only_where_no_newsletter_speaks_of_them(tmp_path):
    own = entry("croom", "Croom", ["Mass, 7pm"], folder="limerick", items=[("cservice", "Sat 26 Dec: Mass, 9am"), ("cconf", "Confessions, Thu 24 Dec: Confessions, 11am")])
    row = {"services": [mass(25, "10am", "10:00", "Croom"), mass(26, "11am", "11:00", "Croom"), mass(27, "12 noon", "12:00", "Croom")],
           "confessions": [mass(24, "3pm", "15:00", "Croom", "Confessions"), mass(23, "5pm", "17:00", "Croom", "Confessions")]}
    out = built(tmp_path, {"croom": {"from": "cam", **row}}, own)[2]  # the list is newer than the newsletter
    # (the test helper writes "Mass" for any line that names its church: the heading says these are confessions)
    assert seen_other_days(out) == ["Confessions, Wednesday 23 December: Croom: Mass, 5pm", "Confessions, Christmas Eve Thursday 24 December: Confessions, 11am",
                                    "St Stephen's Day Saturday 26 December: Mass, 9am", "Holy Family Sunday Sunday 27 December: Croom: Mass, 12 noon"]


@pytest.mark.parametrize("note, shown", [("Polish Mass", "in Polish"), ("Irish Mass", "in Irish"), ("Syro Malabar rite", "Syro-Malabar Mass"),
                                         ("Irish and English", "Irish and English"), ("Latin Mass; carols first", "in Latin, carols first")])
def test_a_mass_in_another_language_is_not_written_as_two_masses(note, shown):
    assert page.reader_note(note) == shown


def test_a_diocese_this_site_does_not_cover_is_left_alone(tmp_path):
    file = table(tmp_path, {})
    raw = json.loads(file.read_text(encoding="utf-8"))
    raw["parishes"]["salford/bury"] = {"from": "limerick", "name": "Bury", "services": [mass(24, "6pm", "18:00")]}
    file.write_text(json.dumps(raw), encoding="utf-8")
    d = data()
    assert enrich_site.add_lists(tmp_path, NAMES, d, 2026, file) == 0 and list(d["by_diocese"]) == ["Limerick"]


def test_a_webcam_timetable_is_never_passed_off_as_the_whole_list(tmp_path):
    row = {"from": "cam", "services": [mass(24, "6pm", "18:00", camera="17:55"), mass(25, "11am", "11:00", camera="10:55")]}
    _, _, out = built(tmp_path, {"croom": row})
    assert "Croom webcam timetable, 23/12/2026</a>. It lists the Masses shown online, so there may be others." in out
    assert enrich_site.WEBCAM_NOTE not in built(tmp_path, {"croom": {**row, "from": "limerick"}})[2]


def test_each_mass_opens_the_page_it_was_read_from(tmp_path):
    row = {"services": [mass(24, "6pm", "18:00", "Croom", url="https://croom.example.ie/christmas"), mass(25, "10am", "10:00", "Croom")]}
    _, (only,), _ = built(tmp_path, {"croom": row})
    assert only["time_urls"] == {"eve": ["https://croom.example.ie/christmas"], "day": ["https://www.limerickdiocese.org/christmas"]}


def test_a_group_of_parishes_with_one_page_opens_that_page(tmp_path):
    (tmp_path / "parishes/limerick").mkdir(parents=True)
    (tmp_path / "parishes/limerick/shared.html").write_text("x", encoding="utf-8")
    row = {"name": "Adare, Croagh & Kilfinny", "page": "shared", "services": [mass(24, "6pm", "18:00", "Adare")]}
    _, (only,), _ = built(tmp_path, {"adare": row})
    assert (only["name"], only["href"]) == ("Adare, Croagh & Kilfinny", "/parishes/limerick/shared.html")
    _, (only,), _ = built(tmp_path, {"adare": {"services": row["services"]}})
    assert (only["name"], only["href"]) == ("Adare", "https://www.limerickdiocese.org/christmas")  # no page of its own here


@pytest.mark.parametrize("text", ["", "[]", "{", '{"lists": 3, "parishes": []}', '{"lists": {"a": 1}, "parishes": {"limerick/croom": {"from": "a"}}}',
                                  '{"lists": {"a": {"url": "https://a.ie", "name": "A", "dated": "soon"}}, "parishes": {"croom": 4, "limerick/croom": {"from": "a", "services": 1}}}'])
def test_a_spoilt_list_never_stops_the_site(tmp_path, text):
    file = tmp_path / "bad.json"
    file.write_text(text, encoding="utf-8")
    d = data()
    assert enrich_site.add_lists(tmp_path, NAMES, d, 2026, file) == 0 and d["by_diocese"]["Limerick"] == []


def test_the_printable_page_carries_the_list_and_never_a_neighbours_mass_under_the_wrong_name(tmp_path, monkeypatch):
    """Newspapers and radio copy from this page: it had only the newsletters' own parishes on it."""
    adare = {**entry("adare", "Adare", ["Adare: Mass, 6pm", "Croagh: Mass, 7pm"], folder="limerick"), "guests": ["Croagh"]}
    croagh = {**entry("croagh", "Croagh", ["Croagh: Mass, 7pm"], folder="limerick"), "printed_in": ("Adare", "/parishes/limerick/adare.html")}
    _, entries, _ = built(tmp_path, {"croom": {"from": "cam", "services": [mass(24, "6pm", "18:00", "Croom")]}}, adare, croagh)
    enrich_site._write_christmas_broadcast(tmp_path, "Limerick", "limerick", 2026, [enrich_site._own_masses_only(e) for e in entries])
    out = (tmp_path / "christmas/limerick/broadcast/index.html").read_text(encoding="utf-8")
    blocks = {b.split("</h2>")[0]: plain(b) for b in out.split('<div class="bp"><h2>')[1:]}
    assert "Croagh: Mass" not in blocks["Adare"] and "Croagh: Mass, 7pm" in blocks["Croagh"]
    assert "From the Adare newsletter dated" in blocks["Croagh"] and "From the Croom webcam timetable, 23/12/2026" in blocks["Croom"]
    assert "https://webcam.example.ie/croom" in out and "https://www.parishpress.iehttps" not in out


# ── The checker every list must pass before the site is built ──────────────────────────────
GOOD = {"services": [mass(24, "6.30pm", "18:30", "Croom"), mass(25, "12 noon", "12:00", "Croom")], "printed": "Croom: Christmas Eve 6.30pm; Christmas Day 12 noon"}
CAM = {"from": "cam", "services": [mass(24, "6pm", "18:00", camera="17:55")], "printed": "5.55pm Christmas Eve Mass"}


def errors(tmp_path, change=None, row=GOOD, today=date(2026, 12, 23), lists=SOURCES):
    row = copy.deepcopy(row)
    if change:
        change(row)
    return check.check_lists(table(tmp_path, {"croom": row}, lists), today, NAMES)


def test_a_row_that_says_what_was_printed_passes(tmp_path):
    assert errors(tmp_path) == [] and errors(tmp_path, row=CAM) == []


@pytest.mark.parametrize("change, says", [
    (lambda r: r["services"][0].update(time="7pm", time_24="19:00"), "is not in the printed words"),
    (lambda r: r["services"][0].update(time_24="06:30"), "is not 06:30"),
    (lambda r: r["services"][0].update(church="Manister"), "is not in the printed words"),
    (lambda r: r["services"][0].update(date="2026-11-24"), "is not in the Christmas season"),
    (lambda r: r["services"][0].update(kind="Carols"), "kind 'Carols'"),
    (lambda r: r["services"].append(dict(r["services"][0])), "given twice"),
    (lambda r: r["services"][0].update(url="http://croom.ie"), "needs an https address"),
    (lambda r: (r["services"][1].update(time="11pm", time_24="23:00"), r.update(printed="Croom 6.30pm; 11pm")), "is a misprint"),
    (lambda r: r.update(services=[]), "no Masses"), (lambda r: r.update({"from": "elsewhere"}), "from an unknown list")])
def test_a_row_that_does_not_is_refused(tmp_path, change, says):
    assert any(says in e for e in errors(tmp_path, change)), errors(tmp_path, change)


def test_a_camera_time_is_never_taken_for_a_mass_much_later(tmp_path):
    late = errors(tmp_path, lambda r: r["services"][0].update(time="6.15pm", time_24="18:15"), CAM)
    assert any("too long after the camera" in e for e in late)
    assert errors(tmp_path, lambda r: (r["services"][0].update(time="6.15pm", time_24="18:15"), r.update(printed="5.55pm Christmas Eve Mass at 6.15pm")), CAM) == []
    assert any("too long after" in e for e in errors(tmp_path, lambda r: r["services"][0].update(time="5.30pm", time_24="17:30"), CAM))


def test_a_list_from_another_year_or_an_unknown_parish_is_refused(tmp_path):
    old = {**SOURCES, "limerick": {**SOURCES["limerick"], "dated": "2025-12-17"}}
    assert any("not in this Christmas" in e for e in errors(tmp_path, lists=old))
    assert any("not in this Christmas" in e for e in errors(tmp_path, today=date(2026, 12, 16)))  # a date still to come
    assert any("not a parish we know" in e for e in check.check_lists(table(tmp_path, {"nowhere": GOOD}), date(2026, 12, 23), NAMES))


def test_a_parish_that_has_gone_or_moved_never_stops_the_whole_site(tmp_path, capsys):
    """The live site is built from its own parish list; a row for a parish no longer on it is left out with a warning."""
    file = table(tmp_path, {"croom": GOOD, "gone": GOOD})
    assert check.check_lists(file, date(2026, 12, 23), NAMES, staged=True) == [] and "limerick/gone" in capsys.readouterr().out
    moved = {**NAMES, "croom": {"diocese": "Kerry Diocese", "display_name": "Croom"}}
    assert check.check_lists(file, date(2026, 12, 23), moved, staged=True) == []
    d = data()
    assert enrich_site.add_lists(tmp_path, moved, d, 2026, file) == 0 and d["by_diocese"]["Limerick"] == []


@pytest.mark.parametrize("bad", [{"church": 5}, {"date": 20261224}, {"note": None}, {"time_24": None}, {"date": "24/12/2026"}])
def test_one_spoilt_row_is_left_out_and_the_rest_are_shown(tmp_path, bad):
    rows = {"croom": {"services": [{**mass(24, "6pm", "18:00", "Croom"), **bad}]}, "raheen": {"services": [mass(24, "5pm", "17:00", "Raheen")]}}
    _, entries, _ = built(tmp_path, rows)
    assert [e["key"] for e in entries] == ["raheen"]


def test_every_row_we_publish_passes():
    status = json.loads((ROOT / "parishes/parish_status.json").read_text(encoding="utf-8"))["parishes"]
    file = ROOT / "parishes/christmas_lists_2026.json"
    assert check.check_lists(file, date(2026, 12, 23), status) == []
    assert len(json.loads(file.read_text(encoding="utf-8"))["parishes"]) >= 240


def test_newtown_no_longer_shows_the_masses_of_waterford_city():
    """Newtown is Kill and Kilmacthomas; a neighbour's row had put St Joseph & St Benildus's Masses on its card."""
    pairs = json.loads((ROOT / "parishes/christmas_neighbours_2026.json").read_text(encoding="utf-8"))["parishes"]
    row = json.loads((ROOT / "parishes/christmas_lists_2026.json").read_text(encoding="utf-8"))["parishes"]["waterford_and_lismore/newtownwaterford"]
    assert "waterford_and_lismore/newtownwaterford" not in pairs
    assert {(s["church"], s["time"]) for s in row["services"]} == {("Kill", "6pm"), ("Kilmacthomas", "11am")}


def test_a_list_read_in_a_newsletter_that_is_no_longer_up_leads_to_the_parishs_page(tmp_path):
    """Kinsealy's Masses stand in Malahide's newsletter of 20/12. Played through for 27/12, Malahide had none, and the dead link would
    have kept the whole site from going live."""
    lists = {**SOURCES, "limerick": {"url": "https://www.parishpress.ie/parishes/limerick/adare.pdf", "name": "Adare newsletter", "dated": "2026-12-20"}}
    row = {"raheen": {"services": [mass(25, "11am", "11:00", "Raheen")]}}
    folder = tmp_path / "parishes/limerick"
    folder.mkdir(parents=True)
    (folder / "adare.html").write_text("Adare")
    assert "https://www.parishpress.ie/parishes/limerick/adare.html" in built(tmp_path, row, lists=lists)[2]
    (folder / "adare.pdf").write_bytes(b"%PDF")
    NAMES_NOW = {**NAMES, "adare": {**NAMES["adare"], "bulletin_date": "2026-12-20"}}
    source = lambda names: enrich_site._where_it_is_now(tmp_path, names, dict(lists["limerick"]))  # noqa: E731
    assert source(NAMES_NOW).endswith("adare.pdf")                                                        # still that very newsletter
    assert source({**NAMES, "adare": {**NAMES["adare"], "bulletin_date": "2026-12-27"}}).endswith("adare.html")   # a newer one
    (folder / "adare.html").unlink()
    assert source(NAMES) == "https://www.parishpress.ie/"
    assert enrich_site._where_it_is_now(tmp_path, NAMES, dict(SOURCES["cam"])) == SOURCES["cam"]["url"]
