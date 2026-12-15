"""Holds and older-issue banners decided on 15/12/2026 (audit/2026-12-15 candidates).

Each case is built from the real published file in docs/parishes. A rule is pinned to exact bytes,
so once the OCR run slices a different file the real-file check skips (it cannot prove anything
about bytes that are no longer there); the rule-shape checks always run.
"""
import hashlib
import shutil
from datetime import date
from pathlib import Path

import fitz
import pytest
from pypdf import PdfReader, PdfWriter

from scripts.withhold_misfiled_kerry import INCIDENTS, OLD_INCIDENTS, REVIEWED, apply_incident

DOCS = Path(__file__).resolve().parent.parent / "docs" / "parishes"
# key: (folder, kind, printed date, text of the real file that the decision rests on)
CASES = {
    "carrickparish": ("down_and_connor", "reviewed", None, "Mass Times Day Mass Time Location Sunday 9.30am"),
    "kilbrideandbarndarrig": ("dublin", "reviewed", None, "PARISH NEWSLETTER Wicklow & Rathnew"),
    "ratoath": ("meath", "reviewed", None, "RATOATH CHURCH ACCOUNT"),
    "sacredheart": ("waterford_and_lismore", "reviewed", None, "Welcome to the Website for the Sacred Heart Parish"),
    "killanny": ("clogher", "previous", date(2021, 5, 16), "Sunday 16th May"),
    "nenagh": ("killaloe", "previous", date(2026, 4, 12), "Divine Mercy Sunday 2026"),
    "clonskeagh": ("dublin", "previous", date(2026, 10, 18), "Sunday 18th October 29th Sunday in Ordinary Time"),
    "magheraparishderry": ("derry", "previous", date(2026, 11, 29), "today (Sunday) 29 November"),
}
# Reviewed on 15/12 and left alone: file text that shows it is the parish's own current newsletter.
LEFT = {
    "antrimparish": ("down_and_connor", "13th DECEMBER 2026 THE THIRD SUNDAY OF ADVENT"),  # header still says April 2017
    "ballinora": ("cork_and_ross", "Family of Parishes of: Ballincollig | Ballinora"),  # joint bulletin
    "ballindinekilvine": ("tuam", "Mass Intentions 12th December - 20th December 2026"),
    "kilmoremoy": ("killala", "www.ballinaparish.org"),  # Kilmoremoy is Ballina's canonical name
}


def pdf_text(path):
    with fitz.open(path) as pdf:
        return " ".join(" ".join(p.get_text().split()) for p in pdf)


@pytest.mark.parametrize("key", CASES)
def test_rule_shape(key):
    folder, kind, printed, _ = CASES[key]
    rules = [r for r in REVIEWED if key in r.names and r.diocese == folder]
    assert len(rules) == 1, "one reviewed row per parish"
    rule, = rules
    assert (rule.kind, rule.issue, rule.printed) == (kind, "2026-12-13", printed)
    assert len(rule.digest) == 64 and rule.sources[key].startswith("http")


@pytest.mark.parametrize("key", CASES)
def test_real_file_is_held_or_bannered(tmp_path, key):
    folder, kind, printed, phrase = CASES[key]
    rule, = [r for r in REVIEWED if key in r.names and r.diocese == folder]
    real = DOCS / folder / f"{key}.pdf"
    if not real.is_file() or hashlib.sha256(real.read_bytes()).hexdigest() != rule.digest:
        pytest.skip("the published file has been replaced since 15/12/2026")
    assert phrase in pdf_text(real)
    site = tmp_path / "parishes" / folder
    site.mkdir(parents=True)
    for name in (f"{key}.pdf", f"{key}.html", f"{key}-ocr.html", f"{key}-pdf.html"):
        if (DOCS / folder / name).is_file():
            shutil.copy(DOCS / folder / name, site / name)
    # A combined PDF whose pages are the real pages, plus a neighbour that must survive.
    book = tmp_path / "mega_pdf" / f"{folder}_mega_bulletin.pdf"
    book.parent.mkdir()
    neighbour = tmp_path / "neighbour.pdf"
    with fitz.open() as pdf:
        pdf.new_page().insert_text((50, 50), "neighbour")
        pdf.save(neighbour)
    writer = PdfWriter()  # stitched with pypdf, as the real combined PDFs are
    writer.append(PdfReader(real))
    writer.append(PdfReader(neighbour))
    count = len(writer.pages) - 1
    with book.open("wb") as stream:
        writer.write(stream)
    book.with_suffix(".pages.json").write_text(
        '{"date": "2026-12-13", "parishes": {"%s": {"start_page": 1, "end_page": %d}, '
        '"other": {"start_page": %d, "end_page": %d}}}' % (key, count, count + 1, count + 1))
    row = {"outcome": "ok", "bulletin_date": "2026-12-13"}
    status = {"target_date": "2026-12-13", "parishes": {key: row}}
    apply_incident(tmp_path, status, rule)
    with fitz.open(book) as pdf:
        assert len(pdf) == 1 and "neighbour" in pdf[0].get_text()  # the parish's own pages left the combined PDF
    page = (site / f"{key}.html").read_text(encoding="utf-8")
    if kind == "reviewed":
        assert row["outcome"] == "failed" and 'name="pp-holding-page"' in page
        assert not (site / f"{key}.pdf").exists() and not (site / f"{key}-ocr.html").exists()
    else:
        assert row["outcome"] == "stale" and f"{printed:%d/%m/%Y}" in page
        assert (site / f"{key}.pdf").exists()


@pytest.mark.parametrize("key", LEFT)
def test_left_alone(key):
    folder, phrase = LEFT[key]
    assert not [r for r in INCIDENTS + OLD_INCIDENTS + REVIEWED if key in r.names], "reviewed on 15/12 and left alone"
    real = DOCS / folder / f"{key}.pdf"
    if real.is_file():
        assert phrase in pdf_text(real)
