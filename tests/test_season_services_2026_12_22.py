"""Readers go through every newsletter for its Christmas Masses; the machine only lets through what is printed.

Real cases of 22/12/2026: a dawn novena Mass of another parish, a confession time taken for a Mass, the right time beside the
wrong church, a weekday that belongs to last year, a timetable shared by four parishes, a timetable inside a picture.
"""
from datetime import date
import json
import sys
from pathlib import Path

import fitz
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from scripts import check_christmas_curated as check, season_services as ss  # noqa: E402

LINES = ["Navan Parish", "Sunday 20th December 2026", "Christmas Eve, Thursday 24th December", "St Mary's Church 6.00pm and 9.00pm",
         "St Oliver's 7 00pm", "Christmas Day", "St Mary's Church 8am, 11am & 12 noon", "Confessions after 10am Mass", "x " * 300,
         "Office open 9.30am"]
TEXT = " ".join(LINES)


def row(line):
    return ([x.strip() for x in line.split("|")] + [""] * 7)[:7]


def read(*lines, parish="Navan", **more):
    return ss.services_of([row(x) for x in lines], LINES, TEXT, parish, **more)


@pytest.mark.parametrize("clock, text, printed", [
    ("18:00", "All Saints 6 00pm and Midnight", "6 00pm"), ("00:00", "6 00pm and Midnight", "midnight"), ("24:00", "12. 00 am Mass", "12. 00 am"),
    ("18:00", "Thur 24 Dec 18:00", "18:00"), ("12:00", "Midday Mass", "midday"), ("12:00", "12 Midnight", ""), ("19:00", "7.00 am", ""),
    ("07:00", "7.30am and 7am", "7am"), ("19:00", "Dec 27th 7th", ""), ("12:00", "at 12.30pm", ""), ("10:00", "10 & 11.30", "10")])
def test_a_time_is_found_the_way_it_is_printed(clock, text, printed):
    assert ss._printed_time(clock, text) == printed


def test_a_mass_is_taken_with_its_printed_line_as_proof():
    services, confessions, left = read("E|18:00|St Mary's Church|Mass|3|", "E|19:00|St Oliver's|Vigil Mass|4|", "C|12:00|St Mary's|Mass|6|choir")
    assert not left and not confessions
    assert [(s["date"], s["time_24"], s["time"], s["church"], s["kind"]) for s in services] == [
        ("2026-12-24", "18:00", "6.00pm", "St Mary's Church", "Mass"), ("2026-12-24", "19:00", "7 00pm", "St Oliver's", "Vigil Mass"),
        ("2026-12-25", "12:00", "12 noon", "St Mary's", "Mass")]
    assert "St Mary's Church 6.00pm and 9.00pm" in services[0]["source"] and services[2]["note"] == "choir"


@pytest.mark.parametrize("line, why", [
    ("E|20:00|St Mary's Church|Mass|3|", "that time is not printed there"),
    ("E|18:00|St Patrick's|Mass|3|", "the church is not named near that time"),
    ("E|18:00|St Mary's Church|Mass|3|UNSURE", "reader not sure"),
    ("E|??:??|St Mary's Church|Mass|3|", "cannot be read"),
    ("E|18:00|St Mary's Church|Mass|99|", "cannot be read")])
def test_what_is_not_printed_or_not_certain_is_left_out(line, why):
    services, _, left = read(line)
    assert not services and left == [f"{line.rstrip('|') + '|' if line.endswith('|') else line}: {why}"]


def test_the_parishs_own_name_is_not_repeated_but_a_shared_newsletter_must_name_the_church():
    line = "E|18:00|Navan|Mass|3|"
    assert read(line)[0][0]["church"] in ("", "Navan")
    services, _, left = read("E|18:00|-|Mass|3|", shared=True)
    assert not services and "several parishes share this newsletter" in left[0]


def test_a_none_line_says_nothing_and_the_same_mass_is_kept_once():
    services, _, left = read("S|none|St Mary's|Mass|6|", "E|18:00|St Mary's Church|Mass|3|", "E|18:00|St Mary's Church|Mass|3|")
    assert len(services) == 1 and not left


@pytest.fixture()
def paper(tmp_path):
    """A typed page in two columns, where straight-across reading gives the wrong church."""
    doc = fitz.open()
    sheet = doc.new_page(width=842, height=595)
    for x, words in ((50, ["St Comgall's", "Christmas Eve 6pm & 9pm", "Christmas Day 9am"]), (480, ["St MacNissi's", "Christmas Eve 9pm", "Christmas Day 10am"])):
        for i, text in enumerate(words):
            sheet.insert_text((x, 100 + 30 * i), text, fontsize=12, fontname="cour")
    path = tmp_path / "paper.pdf"
    doc.save(path)
    return path


def test_the_second_look_keeps_the_columns_and_checks_the_heading(paper):
    lines = ss.layout_lines(paper, 1)
    at = {word: next(i for i, x in enumerate(lines) if word in x) for word in ("Comgall", "Eve", "Day")}
    good = f"E|21:00|St MacNissi's|Mass|1:{at['Eve']}@1:{at['Comgall']}|"
    services, _, left = read(good, pdf=paper)
    assert not left and services[0]["pdf_quote"] == "St MacNissi's … Christmas Eve 6pm & 9pm" or services[0]["pdf_quote"].startswith("St MacNissi's")
    assert services[0]["pdf_page"] == 1 and services[0]["pdf_verified"] is True
    _, _, left = read(f"E|21:00|St Patrick's|Mass|1:{at['Eve']}@1:{at['Comgall']}|", pdf=paper)
    assert left and "the church is not named there" in left[0]
    _, _, left = read(f"C|11:00|St Comgall's|Mass|1:{at['Day']}@1:{at['Comgall']}|", pdf=paper)
    assert left and "that time is not printed there" in left[0]
    shown = ss.laid_out(paper)
    assert "St Comgall's" in shown and "St MacNissi's" in shown and f"1:{at['Eve']}|" in shown


def test_a_timetable_inside_a_picture_is_taken_only_with_its_printed_words():
    words = "Christmas Mass Schedule Church of the Holy Child, Whitehall Christmas Eve, Thursday 24th December 6pm Vigil Mass"
    services, _, left = read(f"E|18:00|Church of the Holy Child, Whitehall|Vigil Mass|eye:3||{words}")
    assert not left and services[0]["pdf_quote"] == words and services[0]["pdf_page"] == 3
    assert "not in the printed words" in read(f"E|19:00|Church of the Holy Child|Mass|eye:3||{words}")[2][0]
    assert "church is not in the printed words" in read(f"E|18:00|St Patrick's|Mass|eye:3||{words}")[2][0]


def test_a_weekday_that_does_not_fit_the_date_is_left_out():
    services, _, left = read("S|18:00|-|Mass|eye:1||ST STEPHEN'S DAY (Saturday 25th) 6.00 pm")
    assert not services and "weekday and date do not go together" in left[0]


def test_the_checker_reads_a_church_by_its_telling_words():
    assert check.church_named("St Mary's, Stewartstown", check.fold("St Mary’s Church, Stewartstown"))
    assert not check.church_named("St Mary's, Stewartstown", check.fold("St Mary’s Church, Coalisland"))
    assert not check.church_named("Church", check.fold("the parish hall"))


def test_a_reading_replaces_the_old_entry_but_never_one_checked_by_eye(tmp_path, monkeypatch):
    docs, data = tmp_path / "docs", tmp_path / "data"
    folder = docs / "parishes" / "meath"
    folder.mkdir(parents=True)
    data.mkdir()
    for key in ("navan", "trim"):
        (folder / f"{key}-ocr.html").write_text("".join(f"<p>{x}</p>" for x in LINES), encoding="utf-8")
    (data / "meath.json").write_text(json.dumps({"diocese": "meath", "edition": "2026-12-13", "parishes": {
        "navan": {"newsletter_date": "2026-12-13", "status": "complete", "services": []},
        "trim": {"newsletter_date": "2026-12-20", "status": "complete", "checked_by": "read by eye", "services": [{"kept": True}]}}}), encoding="utf-8")
    root = tmp_path / "root"
    (root / "parishes").mkdir(parents=True)
    rows = {k: {"outcome": "ok", "diocese": "Meath Diocese", "display_name": k.title(), "bulletin_date_uk": "20/12/2026", "bulletin_date": "2026-12-20",
                "last_pdf_week": "2026-12-20", "last_pdf_sha256": k} for k in ("navan", "trim")}
    (root / "parishes" / "parish_status.json").write_text(json.dumps({"parishes": rows}), encoding="utf-8")
    monkeypatch.setattr(ss, "ROOT", root)
    lists = tmp_path / "read"
    lists.mkdir()
    (lists / "a.txt").write_text("== navan\nE|18:00|St Mary's Church|Mass|3|\n== trim\nE|18:00|St Mary's Church|Mass|3|\n", encoding="utf-8")
    left = ss.take([lists], docs, data, checked_by="read in full")
    out = json.loads((data / "meath.json").read_text(encoding="utf-8"))["parishes"]
    assert out["navan"]["newsletter_date"] == "2026-12-20" and out["navan"]["services"][0]["time_24"] == "18:00"
    assert out["trim"]["services"] == [{"kept": True}] and "by eye" in left["trim"][0]


def test_a_receipt_is_refused_when_one_line_is_not_printed(tmp_path, monkeypatch):
    docs, data, root = tmp_path / "docs", tmp_path / "data", tmp_path / "root"
    folder = docs / "parishes" / "meath"
    folder.mkdir(parents=True)
    data.mkdir()
    (root / "parishes").mkdir(parents=True)
    (folder / "navan-ocr.html").write_text("".join(f"<p>{x}</p>" for x in LINES), encoding="utf-8")
    status = {"navan": {"outcome": "ok", "diocese": "Meath Diocese", "bulletin_date_uk": "20/12/2026", "last_pdf_sha256": "a"}}
    (root / "parishes" / "parish_status.json").write_text(json.dumps({"parishes": status}), encoding="utf-8")
    monkeypatch.setattr(ss, "ROOT", root)
    services, _, _ = read("E|18:00|St Mary's Church|Mass|3|")
    entry = {"newsletter_date": "2026-12-20", "status": "complete", "services": services, "confessions": []}
    receipts = tmp_path / "receipts.json"
    receipts.write_text('{"rows": {}}', encoding="utf-8")

    def attempt():
        (data / "meath.json").write_text(json.dumps({"diocese": "meath", "edition": "2026-12-20", "parishes": {"navan": entry}}), encoding="utf-8")
        return ss.receipt(docs, data, receipts, today=date(2026, 12, 22))

    entry["services"][0]["time"], good = "6.45pm", entry["services"][0]["time"]
    assert attempt() == 1 and json.loads(receipts.read_text())["rows"] == {}
    entry["services"][0]["time"] = good
    assert attempt() == 0 and list(json.loads(receipts.read_text())["rows"]) == ["meath/navan"]
