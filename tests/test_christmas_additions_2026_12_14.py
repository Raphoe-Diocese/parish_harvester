"""Christmas Mass times from the 13/12/2026 newsletters that list more than the earlier checked issue (14/12/2026).

Frank (14/12/2026): "keep Christmas Mass times that have been published, as they will be correct unless a newer
newsletter updates them". For these parishes the 13/12/2026 issue prints Christmas Masses that the 06/12/2026
(or 30/11/2026) review did not have, so the curated entry is now the 13/12/2026 issue, every quote checked
against that issue's text by scripts/check_christmas_curated.py.
"""
import importlib.util
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


cc = _load("check_christmas_curated")

# key -> (diocese folder, "DD time_24 church" for every Mass in the entry, in file order)
# (24 = Christmas Eve, 25 = Christmas Day, 26 = St Stephen's Day)
ADDED = {
    "annaghdowncorrandulla": ("tuam", [
        "24 19:00 Annaghdown Church",
        "25 10:00 Annaghdown Church",
    ]),
    "blackrockroad": ("cork_and_ross", [
        "24 18:00 Saint Joseph’s (SMA)",
        "24 20:00 Saint Joseph’s (SMA)",
        "25 10:00 Saint Joseph’s (SMA)",
        "25 12:00 Saint Joseph’s (SMA)",
    ]),
    "bohernabreena": ("dublin", [
        "24 17:00 Holy Rosary Church",
        "24 18:30 St. Anne’s Church",
        "24 19:00 St. Martin’s de Porres",
        "24 21:00 St. Martin’s de Porres",
        "25 08:30 St. Anne’s Church",
        "25 10:30 Holy Rosary Church",
        "25 12:00 St. Martin de Porres",
        "26 11:00 St. Martin’s",
    ]),
    "carlowcathedral": ("kildare_and_leighlin", [
        "24 18:15 Cathedral",
        "24 22:00 Cathedral",
        "25 08:30 Cathedral",
        "25 11:00 Cathedral",
    ]),
    "castledergparish": ("derry", [
        "24 17:00 Aghyaran",
        "24 18:00 Drumquin",
        "24 18:15 Castlederg",
        "24 19:30 Drumnabey",
        "25 09:30 Dregish",
        "25 09:30 Aghyaran",
        "25 11:00 Castlederg",
        "25 11:00 Drumquin",
    ]),
    "castleknock": ("dublin", [
        "24 18:00 ",
        "24 21:00 ",
        "25 10:00 ",
        "25 12:00 ",
        "26 10:00 ",
    ]),
    "cloghanbanagher": ("ardagh", [
        "24 09:30 St. Mary’s Church",
        "24 18:30 St. Rynagh’s Church",
        "24 20:00 St. Mary’s Church",
        "25 09:30 St. Mary’s Church",
        "25 11:00 St. Rynagh’s Church",
    ]),
    "cloonclare": ("kilmore", [
        "24 18:00 St Clare’s",
        "24 21:00 Mullies",
        "25 10:00 Glencar",
        "25 11:30 St Clare’s",
    ]),
    "donagh": ("clogher", [
        "24 18:00 St. Mary’s, Glennan",
        "24 20:00 St. Patrick’s, Corracrin",
        "25 09:00 St. Mary’s, Glennan",
        "25 11:00 St. Patrick’s, Corracrin",
    ]),
    "dunshaughlin": ("meath", [
        "24 17:00 Dunshaughlin Church",
        "24 21:00 Dunshaughlin Church",
        "24 20:00 Culmullen",
        "25 09:00 Dunshaughlin Church",
        "25 12:00 Dunshaughlin Church",
        "25 10:30 Culmullen",
    ]),
    "ennis": ("killaloe", [
        "24 16:30 Cathedral",
        "24 17:00 St. Joseph’s",
        "24 17:30 Cloughleigh",
        "24 18:30 Cathedral",
        "24 19:00 St. Joseph’s",
        "24 20:00 Friary",
        "24 20:30 Cloughleigh",
        "24 21:00 Cathedral",
        "25 07:45 Poor Clares",
        "25 08:00 Cathedral",
        "25 08:45 Ennis Hospital",
        "25 09:30 Cathedral",
        "25 10:00 St. Joseph’s",
        "25 10:30 Friary",
        "25 11:00 Cloughleigh",
        "25 11:30 Cathedral",
        "25 11:45 St. Joseph’s",
    ]),
    "firhouse": ("dublin", [
        "24 18:00 ",
        "24 21:00 ",
        "25 09:30 ",
        "25 11:30 ",
        "26 10:00 ",
    ]),
    "glenavyandkilleadparish": ("down_and_connor", [
        "24 20:00 St Joseph’s",
        "25 09:00 St Joseph’s",
        "24 20:00 Mater Dei",
        "25 11:00 Mater Dei",
        "25 09:00 St James",
    ]),
    "kilmacow": ("ossory", [
        "24 18:00 ",
        "25 10:00 ",
        "26 10:00 ",
    ]),
    "kilronan": ("ardagh", [
        "24 19:00 Ballyfarnon",
        "24 21:00 Keadue",
        "25 10:00 Arigna",
    ]),
    "knocknacarra": ("galway", [
        "24 16:00 ",
        "24 18:00 ",
        "24 21:00 ",
        "25 09:30 ",
        "25 10:45 ",
        "25 12:00 ",
    ]),
    "loughshoreparishes": ("down_and_connor", [
        "24 17:00 Star of the Sea, Whitehouse",
        "24 19:00 St Mary’s, Greencastle",
        "25 09:30 St Colman’s, Greenisland",
        "25 11:00 St James’, Whiteabbey",
    ]),
    "louisburghkilgeever": ("tuam", [
        "24 18:00 Killeen",
        "24 19:30 Louisburgh",
        "24 20:00 Lecanvey",
        "25 10:00 Killeen",
        "25 11:30 Louisburgh",
    ]),
    "miltownmalbay": ("killaloe", [
        "24 16:45 Coore",
        "24 19:00 Miltown",
        "24 21:15 Quilty",
        "25 09:15 Moy",
        "25 11:00 Mullagh",
        "25 12:15 Miltown",
    ]),
    "parishofbright": ("down_and_connor", [
        "24 18:30 St Patrick’s, Legamaddy",
        "24 20:30 St Joseph’s, Killough",
        "25 10:00 St Patrick’s, Legamaddy",
    ]),
    "st-mary-of-the-visitation-church-killybegs": ("raphoe", [
        "24 18:00 ",
        "24 20:00 ",
        "24 22:00 ",
        "25 09:00 ",
        "25 11:00 ",
    ]),
    "stcanices": ("ossory", [
        "24 17:30 St. Canice’s",
        "24 19:30 St. Canice’s",
        "25 10:00 St. Canice’s",
        "25 11:30 St. Canice’s",
    ]),
    "stjohns": ("ossory", [
        "24 10:30 St. John’s",
        "24 18:00 St. John’s",
        "24 21:00 St. John’s",
        "24 19:00 Dunmore",
        "24 20:00 Johnswell",
        "25 08:00 St. John’s",
        "25 11:30 St. John’s",
        "25 10:00 Johnswell",
        "25 11:00 Dunmore",
    ]),
    "stpaulswaterford": ("waterford_and_lismore", [
        "24 19:00 Butlerstown",
        "24 20:00 St. Paul’s",
        "25 08:30 St. Paul’s",
        "25 10:00 Butlerstown",
        "25 11:30 St. Paul’s",
        "26 10:30 St. Paul’s",
        "26 12:00 Butlerstown",
    ]),
    "stteresasparish": ("down_and_connor", [
        "24 17:00 Church of the Holy Spirit",
        "24 20:00 St Teresa’s",
        "25 10:00 St Teresa’s",
        "25 10:00 St Matthias’",
    ]),
    "termonmaguirc": ("armagh", [
        "24 18:00 St Colmcille’s",
        "24 19:30 St Mary’s",
        "24 21:00 St Oliver Plunkett’s",
        "25 10:00 St Mary’s",
        "25 11:30 St Colmcille’s",
    ]),
}

# Not added, with the reason: the entry stays as it was.
NOT_ADDED = {
    # "WE INTEND to have a Children's Christmas Eve Mass" - an intention, not a confirmed time
    "drive-1hh7w-ew0v": "raphoe",
    # the extra "7pm" is "PRAY & PLAY in High Street", not a Mass
    "ferbane": "ardagh",
    # the Christmas confessions line says "Wednesday 24th December" (a 2025 weekday); possibly last year's schedule
    "longford": "ardagh",
    # shared Castlederg pastoral-area newsletter: filed once under castledergparish
    "drumquinparish": "derry",
    "parishofaghyaran": "derry",
}


def _parishes(folder):
    # As checked that week. The live files in parishes/christmas_2026 move on when a newer newsletter prints its times.
    return json.loads((ISSUE_13_12 / "checked" / f"{folder}.json").read_text(encoding="utf-8"))["parishes"]


def test_added_entries_are_the_13_12_issue_with_every_printed_mass():
    for key, (folder, expected) in ADDED.items():
        row = _parishes(folder)[key]
        assert row["newsletter_date"] == "2026-12-13", key
        assert not any(s.get("from_issue") for s in row["services"]), key
        got = [f"{s['date'][8:]} {s['time_24']} {s['church']}" for s in row["services"]]
        assert got == expected, key
        assert {s["day"] for s in row["services"]} <= {"Christmas Eve", "Christmas Day", "St Stephen's Day"}, key


# The 13/12/2026 issue text of each parish above (and the PDF where a row is pdf_verified), frozen from the repo
# before the 20/12/2026 harvest (commit 8facf62d78).  The live docs/parishes/ files are replaced every Sunday, so
# checking these rows against them stopped meaning "found in the 13/12 issue" once the next issue arrived.
# Email addresses are redacted and the PDFs hold only the page text.
ISSUE_13_12 = ROOT / "tests/fixtures/issue_2026_12_13"


def test_added_entries_quotes_are_found_in_the_13_12_issue_text(tmp_path):
    target = date(2026, 12, 20)
    for key, (folder, _) in ADDED.items():
        row = _parishes(folder)[key]
        assert (ISSUE_13_12 / "parishes" / folder / f"{key}-ocr.html").is_file(), key
        one = tmp_path / f"{folder}.json"
        one.write_text(json.dumps({"diocese": folder, "edition": "2026-12-13", "parishes": {key: row}}), encoding="utf-8")
        errors, _ = cc.check_file(one, ISSUE_13_12, target)
        assert not errors, (key, errors)


def test_parishes_left_alone_keep_their_earlier_review():
    for key, folder in NOT_ADDED.items():
        row = _parishes(folder)[key]
        assert row["newsletter_date"] in ("2026-12-06", "2026-11-30"), key


def test_kilronan_keadue_christmas_day_has_no_invented_time():
    row = _parishes("ardagh")["kilronan"]
    day = [s for s in row["services"] if s["day"] == "Christmas Day"]
    assert [(s["church"], s["time_24"]) for s in day] == [("Arigna", "10:00")]
    assert any("Keadue" in h["reason"] for h in row["held"])


def test_miltown_times_printed_without_am_pm_are_flagged():
    row = _parishes("killaloe")["miltownmalbay"]
    flagged = [s["time"] for s in row["services"] if "without am/pm" in s["note"]]
    assert flagged == ["4.45", "12.15"]
