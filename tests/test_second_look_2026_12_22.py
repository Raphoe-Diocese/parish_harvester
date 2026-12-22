"""A re-run of 20/12/2026 swapped current newsletters for old ones.

Fixtures are cut down from the addresses and first lines of that trial re-run.
"""

import json
from datetime import date

import fitz
import pytest

from harvester.fetcher import FetchResult
from harvester.keep_this_week import NO_PROOF_ERROR, keep_this_weeks_good, proven_current

T = date(2026, 12, 20)
SITE = "https://example.ie/"
CURRENT = "Parish Newsletter\nSunday 20th December 2026"


def _pdf(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open()
    doc.new_page().insert_text((30, 40), text, fontsize=10)
    path.write_bytes(doc.tobytes() + b"\n%" + b"x" * 3000)
    return path


def _run(tmp_path, old, new, *, status_week="2026-12-20"):
    """old/new are (url, first-page text); old None means no accepted file."""
    status = tmp_path / "parish_status.json"
    row = {"outcome": "ok", "last_pdf_week": "2026-12-20", "url": old[0]} if old else {"outcome": "failed"}
    row["full_run_week"] = status_week
    status.write_text(json.dumps({"target_date": status_week, "parishes": {"p": row}}))
    pub = tmp_path / "docs"
    if old:
        _pdf(pub / "d" / "p.pdf", old[1])
    result = FetchResult(key="p", display_name="P", status="ok", url=new[0],
                         file_path=_pdf(tmp_path / "new.pdf", new[1]), file_type="pdf")
    results = [result]
    keep_this_weeks_good(results, T, tmp_path / "raw", status, pub)
    got = results[0]
    if got.status != "ok":
        return "refused", got
    return ("kept" if got.url != new[0] else "new"), got


# key: (old address, old text, new address, new text, rule)
CASES = {
    "avoca": ("Avoca-Parish-Notices-4-Advent-20-12-26.pdf", CURRENT,
              "uploads/2024/07/Holiday-Mass-Schedule-July-2024.pdf", "Parish of Avoca\nHoliday Mass Schedule July 2024", "A"),
    "nenagh": ("nenagh-parish-newsletter-20-december-2026.pdf", CURRENT,
               "nenagh-parish-newsletter-divine-mercy-sunday-2026.pdf", "Mass Times\nSat 11 - Sun 19 April", "A"),
    "kenmare": ("53-Sunday-20th-December-2026-4th-Sunday-in-Advent.pdf", CURRENT,
                "uploads/2025/04/HOLY-WEEK-MASS-TIMES-for-Website.pdf", "Kenmare Parish\nHOLY THURSDAY", "A"),
    "enniskerry": ("uploads/2026/12/Decenber-Newsletter-20262.pdf", "PARISH LINK December",
                   "uploads/2026/10/October-Newsletter-2026.pdf", "PARISH LINK October", "B"),
    "mountrath": ("Mountrath%20Parish%20Newsletter%2020th%20Dec.%202026._48.pdf", "Parish Programme",
                  "Mountrath%20Parish%20Newsletter%2027th%20Sapt.2026_b5.pdf",
                  "Sunday 27th September 26th Sunday in Ordinary Time", "A"),
    "bantry": ("pdf/20th_December_2026.pdf", CURRENT,
               "pdf/Christmas_Schedule_2026.pdf", "Bantry Family of Parishes\nChristmas 2026", "A"),
    "carrickparish": ("_files/ugd/18d125_46bc.pdf", CURRENT,
                      "_files/ugd/18d125_bac4.pdf", "Mass Times\nDay Mass Time Location", "A"),
    "newtownforbes": ("Clonguish%20Newsletter%2020.12.20261731.pdf", "St. Mary's Parish, Clonguish",
                      "Clonguish%20Newsletter%2013.12.20261730.pdf", "St. Mary's Parish, Clonguish", "B"),
    "lurganstpeters": ("St.Peter_Bulletin-20th-December-2026.pdf", "ST PETER'S PARISH",
                       "St.Paul_Bulletin-20th-December-2026.pdf", "SAINT PAUL'S PARISH", "A"),
    "castlegar": ("st4hka.st-columba.pdf?bulletin_date=2026-12-20", CURRENT,
                  "q67rpd.st-columba.pdf?bulletin_date=2026-12-20", "27th Dec 2026\nThe Holy Family", "A"),
    "kilmorewest": ("50%20Newsletter%2014th%20to%2020th%20of%20December%202026.pdf", "St. Luke Newsletter",
                    "51%20Newsletter%2021st%20to%2027th%20of%20December%202026.pdf", "St. Luke Newsletter", "B"),
    "shankill": ("december%2020th%202026%20newsletter%20p1.jpg", "St. Anne's",
                 "december%2020th%202026%20newsletter%20p2.jpg", "Christmas Triduum Card", "A"),
    # Sutton's Christmas timetable prints no issue date, so rule B keeps the old file.
    "sutton": ("s/Safeguarding-Newsletter-December-2026.pdf", "Safeguarding Newsletter December 2026",
               "s/Christmas-Timetable-2026_V1.pdf", "Christmas 2026\nMonday 21st Dec.", "B"),
}


@pytest.mark.parametrize("key", CASES)
def test_rerun_keeps_the_accepted_file(tmp_path, key):
    old_url, old_text, new_url, new_text, rule = CASES[key]
    decision, got = _run(tmp_path, (SITE + old_url, old_text), (SITE + new_url, new_text))
    assert decision == "kept"
    assert got.diagnosis["rule"] == rule
    assert got.diagnosis["refused_url"] == SITE + new_url


@pytest.mark.parametrize("old, new", [
    # cappatagle
    (("Cappataggle-13th-December.pdf?bulletin_date=2026-12-13", "Sunday 13th December 2026"),
     ("Cappataggle-20th-December.pdf?bulletin_date=2026-12-20", CURRENT)),
    # stjohns: the 13/12 paper prints Monday 14 December
    (("NL50-13-12-2026.pdf", "Parish Newsletter\nSunday 14th December 2026"),
     ("NL51-20-12-2026.pdf", "Remembering Our Loved Ones")),
    # limavadyparish: a prayer
    (("The%20Act%20of%20Consecration.pdf", "Act of Consecration to the Immaculate Heart of Mary"),
     ("Newsletter-20-December-2026.pdf", CURRENT)),
    # parishofmaghera: last week's picture
    (("935065800_n.jpg", "SUNDAY 13TH DECEMBER 2026\nPARISH OF MAGHERA"),
     ("937566011_n.jpg", "SUNDAY 20TH DECEMBER 2026\nPARISH OF MAGHERA")),
    # drive-1jmslbrliw: a printed web page from a test-parish address
    (("unassigned/raphoe/test-parish/bulletin.pdf", "SORRY, NO POSTS FOUND"),
     ("Newsletter-20-December-2026.pdf", CURRENT)),
])
def test_rerun_takes_a_proven_file_over_an_unproven_one(tmp_path, old, new):
    decision, got = _run(tmp_path, (SITE + old[0], old[1]), (SITE + new[0], new[1]))
    assert decision == "new"
    assert got.diagnosis["second_look"].startswith("replaced")


@pytest.mark.parametrize("url, text", [
    ("The%20Act%20of%20Consecration.pdf", "Act of Consecration to the Immaculate Heart of Mary"),
    ("935065800_n.jpg", "SUNDAY 13TH DECEMBER 2026"),
    ("unassigned/raphoe/test-parish/bulletin.pdf", "SORRY, NO POSTS FOUND"),
    ("Safeguarding-Newsletter-20-12-2026.pdf", CURRENT),
    ("uploads/2026/12/20/bulletin.pdf?bulletin_date=2026-12-20", "Mass Times"),
    ("Newsletter-20-12-2026.pdf", "Sunday 13th December 2026"),
])
def test_not_proven_current(tmp_path, url, text):
    assert proven_current(_pdf(tmp_path / "f.pdf", text), SITE + url, T)[0] is False


def test_rerun_gains_only_a_proven_file(tmp_path):
    decision, got = _run(tmp_path, None, (SITE + "bulletin.pdf", "Mass Times"))
    assert decision == "refused" and got.error == NO_PROOF_ERROR and got.file_path is None
    assert _run(tmp_path, None, (SITE + "bulletin.pdf", CURRENT))[0] == "new"


def test_first_run_of_a_week_is_unchanged(tmp_path):
    decision, got = _run(tmp_path, None, (SITE + "bulletin.pdf", "Mass Times"), status_week="2026-12-13")
    assert decision == "new" and not got.diagnosis
