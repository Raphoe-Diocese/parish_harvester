"""GAMEPLAN 13 gold sets: a freshness or OCR change may not lower these scores.

The files in tests/gold/ were hand-checked on 02/12/2026. When a change
raises a score, raise the floor here in the same commit.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

GOLD = Path(__file__).resolve().parent / "gold"

# Hits out of 60 rows: 51 on 02/12/2026, 58 after the heading tidy-up, 59
# on 03/12 with week ranges ("28th Nov. ’26 – 6th Dec. ’26"). Still missed:
# Cookstown "Su n day 2 9 th November 2 0 2 6".
FRESHNESS_DATES_FLOOR = 59


def freshness_dates_score() -> tuple[int, list[str]]:
    from harvester.bulletin_freshness import issue_date_from_pages

    rows = json.loads((GOLD / "freshness_dates.json").read_text(encoding="utf-8"))["rows"]
    hits = 0
    misses: list[str] = []
    for row in rows:
        got, _ = issue_date_from_pages(row["pages"], date.fromisoformat(row["target"]))
        if (got.isoformat() if got else None) == row["expected"]:
            hits += 1
        else:
            misses.append(f"{row['id']}: got {got}, expected {row['expected']}")
    return hits, misses


def test_freshness_dates_gold_set_does_not_drop() -> None:
    hits, misses = freshness_dates_score()
    assert hits >= FRESHNESS_DATES_FLOOR, "\n".join(misses)


def test_heading_date_spellings_from_the_gold_set() -> None:
    from harvester.bulletin_freshness import _line_issue_date

    for line in (
        "First Sunday of Advent Year B  29th November, 2026",
        "1st Sunday of Advent      29th. November 2026",
        "29Nov 2026",
        "29/11/2026",
        "November 28th & 29th 2026 – First Sunday of Advent",
        "S unday, 29th November, 2026 – 1st Sunday of Advent",
    ):
        assert _line_issue_date(line) == date(2026, 11, 29), line
    # A Mass-times week is not an issue date.
    assert _line_issue_date("30th Nov – 5thDec 2026") is None


# Mean word accuracy (0-1) of clean_ocr_line on tests/gold/ocr_lines.json:
# 0.946 on 02/12/2026 before the fixes it found, 0.996 after ("walkin" left).
OCR_LINES_FLOOR = 0.995


def ocr_lines_score() -> tuple[float, list[str]]:
    import difflib

    from ocr.convert_bulletin import clean_ocr_line

    rows = json.loads((GOLD / "ocr_lines.json").read_text(encoding="utf-8"))["rows"]
    total = 0.0
    wrong: list[str] = []
    for row in rows:
        got = clean_ocr_line(row["raw"])
        want = row["expected"]
        total += difflib.SequenceMatcher(None, got.split(), want.split()).ratio()
        if got != want:
            wrong.append(f"{got!r} != {want!r}")
    return total / len(rows), wrong


def test_ocr_lines_gold_set_does_not_drop() -> None:
    score, wrong = ocr_lines_score()
    assert score >= OCR_LINES_FLOOR, "\n".join(wrong)


def test_undated_url_row_gets_the_printed_date(tmp_path, monkeypatch) -> None:
    """Carnlough (03/12/2026): kept as this week's, but its row had no date."""
    from reportlab.pdfgen import canvas

    from harvester import bulletin_freshness as bf

    current = tmp_path / "current"
    current.mkdir()
    pdf = current / "carnlough.pdf"
    c = canvas.Canvas(str(pdf))
    c.drawString(72, 760, "Parishes of Carnlough & Tickmacreevan (Glenarm)")
    c.drawString(72, 740, "1st Sunday of Advent, Year B 29th November 2026")
    c.drawString(72, 720, "Mass times: Saturday 6:30 p.m., Sunday 11:15 a.m.")
    c.save()
    monkeypatch.setattr(bf, "_parish_status_row", lambda key, status_path=None: None)
    report = {
        "downloaded": [
            {
                "parish": "carnlough",
                "display_name": "Carnlough",
                "url": "https://example.filesusr.com/ugd/61186b_8fe25c11.pdf",
                "file": "carnlough.pdf",
                "file_type": "pdf",
            }
        ]
    }
    bf.reclassify_stale_downloaded_in_report(report, date(2026, 11, 29), current_dir=current)
    row = report["downloaded"][0]
    assert row["bulletin_date"] == "2026-11-29"
    assert row["bulletin_date_uk"] == "29/11/2026"


def test_weekend_ranges_name_this_sunday_but_monday_mass_lists_do_not() -> None:
    from harvester.bulletin_freshness import _issue_range_start

    assert _issue_range_start("Sat. 28th Nov. 2026 – Sun. 6th Dec. 2026") == date(2026, 11, 29)
    assert _issue_range_start("29 Nov – 5 Dec 2026") == date(2026, 11, 29)
    assert _issue_range_start("Newsletter: 28th Nov. ’26 –  6th Dec. ’26") == date(2026, 11, 29)
    # Next week's Mass list printed in last Sunday's paper.
    assert _issue_range_start("30th Nov – 5thDec 2026") is None
