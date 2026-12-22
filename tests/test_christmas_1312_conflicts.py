"""Seven parishes whose 13/12/2026 newsletter was compared with their checked 06/12/2026 Christmas times.

Frank (14/12/2026): keep published Christmas Mass times unless a newer newsletter updates them.
Updated to the 13/12 issue: Ballyhaunis, Castlegar, Gartan/Termon (Coole 4:30pm).
Left at 06/12 because the 13/12 issue prints the same times (the probe's differences were noise from
other parishes' lists, a neighbour's schedule, or a schedule that is an image in the PDF):
Ballinhassig, Carrickmacross, Duagh, Termonfechin.
"""
import json
from pathlib import Path

# As checked that week. The live files in parishes/christmas_2026 move on when a newer newsletter prints its times.
CUR = Path(__file__).resolve().parent / "fixtures" / "issue_2026_12_13" / "checked"


def _entry(folder, key):
    return json.loads((CUR / f"{folder}.json").read_text(encoding="utf-8"))["parishes"][key]


def _times(entry):
    return sorted((s["date"], s["time_24"], s["church"]) for s in entry["services"])


def test_ballyhaunis_uses_the_13_12_schedule():
    e = _entry("tuam", "ballyhaunisannagh")
    assert e["newsletter_date"] == "2026-12-13" and e["status"] == "complete" and not e["held"]
    assert [(s["date"], s["time_24"]) for s in e["services"]] == [
        ("2026-12-24", "18:00"), ("2026-12-24", "21:00"), ("2026-12-25", "10:00"),
        ("2026-12-25", "12:00"), ("2026-12-26", "12:00"), ("2026-12-26", "19:30")]
    assert e["confessions"][0]["time_24"] == "18:00" and e["confessions"][0]["date"] == "2026-12-20"


def test_castlegar_gains_christmas_day_masses():
    e = _entry("galway", "castlegar")
    assert e["newsletter_date"] == "2026-12-13" and not e["held"]
    assert _times(e) == [("2026-12-24", "19:00", "Castlegar"), ("2026-12-25", "09:00", "Coolough"),
                         ("2026-12-25", "10:00", "Castlegar")]


def test_gartan_termon_coole_moves_to_4_30pm_and_the_rest_is_unchanged():
    e = _entry("raphoe", "drive-1kna8f6t54")
    assert e["newsletter_date"] == "2026-12-13"
    coole = [s for s in e["services"] if s["church"].endswith("Coole")]
    assert [(s["time"], s["time_24"], s["source"]) for s in coole] == [("4:30pm", "16:30", "Coole Christmas Eve: 4:30pm")]
    assert len(e["services"]) == 9
    assert {s["time_24"] for s in e["services"] if "Kilmacrenan" in s["church"]} == {"18:30", "22:00", "11:00"}


def test_parishes_whose_13_12_issue_repeats_the_same_times_are_left_alone():
    for folder, key, n in (("cork_and_ross", "ballinhassig", 7), ("clogher", "carrickmacross", 7),
                           ("kerry", "duagh", 3), ("armagh", "termonfechin", 2)):
        e = _entry(folder, key)
        assert e["newsletter_date"] == "2026-12-06", key
        assert len(e["services"]) == n, key
