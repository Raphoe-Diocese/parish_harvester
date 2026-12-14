import hashlib
import json
from dataclasses import replace

import fitz
import pytest

from scripts.withhold_misfiled_kerry import REVIEWED, apply_incident


def make_pdf(path, labels):
    with fitz.open() as pdf:
        for label in labels:
            pdf.new_page().insert_text((50, 50), label)
        pdf.save(path)


@pytest.mark.parametrize("case", ["hold", "previous", "new_file", "next_week", "new_book"])
def test_reviewed_copies(tmp_path, case):
    rule = REVIEWED[-1 if case == "previous" else 0]
    key, = rule.names
    folder = tmp_path / "parishes" / rule.diocese
    folder.mkdir(parents=True)
    single = folder / f"{key}.pdf"
    make_pdf(single, ["first", "second"])
    rule = replace(rule, digest=hashlib.sha256(single.read_bytes()).hexdigest())
    if case == "new_file":
        make_pdf(single, ["corrected"])
    reader, text, viewer = [folder / f"{key}{suffix}.html" for suffix in ("", "-ocr", "-pdf")]
    for path in (reader, text, viewer):
        path.write_text('<h1>Test</h1><span class="title-line">Test</span>')
    book = tmp_path / "mega_pdf" / f"{rule.diocese}_mega_bulletin.pdf"
    book.parent.mkdir()
    make_pdf(book, ["first", "different" if case == "new_book" else "second", "neighbour"])
    index = book.with_suffix(".pages.json")
    index.write_text(json.dumps({"date": rule.issue, "parishes": {
        key: {"start_page": 1, "end_page": 2}, "other": {"start_page": 3, "end_page": 3}}}))
    row = {"outcome": "ok"}
    status = {"target_date": "2026-12-20" if case == "next_week" else rule.issue,
              "parishes": {key: row}}
    for _ in range(2):
        apply_incident(tmp_path, status, rule)
    moved = case in ("hold", "previous")
    ranges = json.loads(index.read_text())["parishes"]
    assert (key not in ranges) == moved
    assert ranges["other"]["start_page"] == (1 if moved else 3)
    with fitz.open(book) as pages:
        assert len(pages) == (1 if moved else 3)
        assert "neighbour" in pages[-1].get_text()
    if case == "previous":
        assert single.exists() and row["outcome"] == "stale"
        for path in (reader, text, viewer):
            assert path.read_text().count("06/12/2026") == 1
    elif case in ("hold", "new_book"):
        assert not single.exists() and not text.exists()
        assert reader.read_text() == viewer.read_text() and row["outcome"] == "failed"
    else:
        assert single.exists() and text.exists() and row["outcome"] == "ok"


def test_new_source_does_not_make_an_old_reader_current(tmp_path):
    rule = next(r for r in REVIEWED if "iskaheenparish" in r.names)
    folder = tmp_path / "parishes" / rule.diocese
    folder.mkdir(parents=True)
    single = folder / "iskaheenparish.pdf"
    make_pdf(single, ["Second Sunday of Advent"])
    rule = replace(rule, digest=hashlib.sha256(single.read_bytes()).hexdigest())
    reader = single.with_suffix(".html")
    reader.write_text("<h1>Iskaheen</h1>")
    row = {"outcome": "ok", "bulletin_date": "2026-12-13"}
    status = {"target_date": rule.issue, "parishes": {"iskaheenparish": row}}
    apply_incident(tmp_path, status, rule)
    assert "This copy is from 06/12/2026" in reader.read_text()
    assert "online yet" not in reader.read_text()
    assert row["outcome"] == "stale"
    assert row["bulletin_date"] == "2026-12-13"
