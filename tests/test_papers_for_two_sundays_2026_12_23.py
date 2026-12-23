"""One paper for two or three Sundays: before Christmas most parishes bring out no other until January.

On Sunday 27/12/2026 the paper of 20/12 stays up when the harvest finds nothing newer and the paper is listed, by exact file,
as one that gives that Sunday too (parishes/also_for_later_sundays.json). Its own date is shown.
"""
import json
import re
from datetime import date
from pathlib import Path

import pytest
from reportlab.pdfgen import canvas

from harvester import keep_this_week
from harvester.bulletin_freshness import apply_freshness_safety_net, build_mega_stitch_results, pdf_sha256, pdf_text_sha256
from harvester.fetcher import FetchResult
from harvester.keep_this_week import is_read_paper, keep_papers_for_this_sunday_too, papers_for_this_sunday_too, result_is_read_paper
from harvester.report import _result_to_report_entry, generate_report
from harvester.report_quality import reject_future_dated_downloads
from harvester.stitcher import stitch_mega_pdf
from ocr import bulletin_layout as layout, parish_pages
from scripts import also_for_later_sundays as tool

T = date(2026, 12, 27)
WEEK, LAST = T.isoformat(), "2026-12-20"
OLD = "Parish of Somewhere\n20th December 2026\nFourth Sunday of Advent\nSunday 27th Mass 10am\nNo newsletter until 10th January 2027"


def _pdf(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(path), pagesize=(595, 842), pageCompression=0)
    for i, line in enumerate((text + "\n" + "Notices of the parish\n" * 12).split("\n")):
        c.drawString(60, 760 - 20 * i, line)
    c.showPage()
    c.save()
    return path


@pytest.fixture
def parish(tmp_path):
    """A parish whose accepted paper of 20/12 is published, and is listed for 27/12 too."""
    paper = _pdf(tmp_path / "docs/raphoe/a.pdf", OLD)
    status = tmp_path / "parish_status.json"
    row = {"outcome": "ok", "url": "https://a.ie/201226.pdf", "last_pdf_week": LAST, "last_pdf_sha256": pdf_sha256(paper),
           "last_pdf_text_sha256": pdf_text_sha256(paper), "last_pdf_first_seen": LAST}
    status.write_text(json.dumps({"target_date": LAST, "parishes": {"a": row}}))
    (tmp_path / "also_for_later_sundays.json").write_text(json.dumps({WEEK: {"a": {"sha256": row["last_pdf_sha256"], "printed": LAST, "why": "Sunday 27th 10am"}}}))
    return paper, status, row, tmp_path


def _keep(result, parish):
    paper, status, _row, root = parish
    results = [result]
    kept = keep_papers_for_this_sunday_too(results, T, root / "raw", status, root / "docs")
    return kept, results[0]


def _result(**more):
    return FetchResult(**{"key": "a", "display_name": "A", "status": "error", "url": "https://a.ie/", "error": "timed out", **more})


def test_the_list_is_by_exact_file_and_by_sunday(parish):
    _paper, status, row, root = parish
    assert papers_for_this_sunday_too(WEEK, status) == {"a": LAST} and papers_for_this_sunday_too("2027-01-03", status) == {}
    assert is_read_paper("a", row["last_pdf_sha256"], WEEK, status) and not is_read_paper("a", "0" * 64, WEEK, status)
    assert not is_read_paper("a", row["last_pdf_sha256"], "2027-01-03", status) and not is_read_paper("b", row["last_pdf_sha256"], WEEK, status)
    status.write_text(json.dumps({"parishes": {"a": dict(row, last_pdf_sha256="1" * 64)}}))
    assert papers_for_this_sunday_too(WEEK, status) == {}                       # the parish has another paper now
    (root / "also_for_later_sundays.json").unlink()
    assert papers_for_this_sunday_too(WEEK, status) == {}


def test_nothing_newer_found_keeps_the_paper(parish):
    paper, _status, row, root = parish
    for found in (_result(), _result(status="skipped", error=""), _result(status="html_link"),
                  _result(status="ok", error="", file_path=_pdf(root / "same.pdf", OLD)),                       # the same words again
                  _result(status="ok", error="", file_path=_pdf(root / "older.pdf", "Parish of Somewhere\n13th December 2026\nThird Sunday of Advent")),
                  _result(status="ok", is_stale=True, stale_reason="date_behind_of_target", file_path=paper)):
        kept, result = _keep(found, parish)
        assert kept == ["a"] and result.status == "ok" and not result.is_stale and result.url == row["url"], found
        assert Path(result.file_path).read_bytes() == paper.read_bytes()
        assert result.diagnosis["kept_evidence"]["last_pdf_sha256"] == row["last_pdf_sha256"] and result.diagnosis["kept_evidence"]["last_pdf_week"] == WEEK


def test_a_newer_paper_always_wins(parish):
    root = parish[3]
    for n, words in enumerate(("Parish of Somewhere\n27th December 2026\nThe Holy Family", "Parish of Somewhere\nChristmas greetings to all\nMass times over Christmas",
                               "Parish of Somewhere\n27th December 2026 & 3rd January 2027")):
        kept, result = _keep(_result(status="ok", error="", file_path=_pdf(root / f"new{n}.pdf", words)), parish)
        assert kept == [] and result.file_path.name == f"new{n}.pdf", words
    kept, _ = _keep(_result(status="ok", error="", file_path=parish[0], diagnosis={"source": "parish_upload"}), parish)
    assert kept == []                                                            # what a parish uploads itself is its own proof


def test_a_paper_that_was_taken_down_or_a_parish_that_is_off_is_not_kept(parish, monkeypatch):
    _paper, status, row, _root = parish
    monkeypatch.setattr(keep_this_week, "taken_down", lambda pdf: True)
    assert _keep(_result(), parish)[0] == []
    monkeypatch.setattr(keep_this_week, "taken_down", lambda pdf: False)
    status.write_text(json.dumps({"parishes": {"a": dict(row, outcome="disabled")}}))
    assert _keep(_result(), parish)[0] == []


def test_a_kept_paper_passes_every_later_gate(parish, monkeypatch):
    """The harvest's last check, the report, the gate before the books and the books themselves."""
    _paper, status, row, root = parish
    monkeypatch.setattr(keep_this_week, "person_read_json", lambda path=None: root / "none.json")
    monkeypatch.setattr(keep_this_week, "later_sundays_json", lambda path=None: root / "also_for_later_sundays.json")
    _kept, result = _keep(_result(), parish)
    assert result_is_read_paper(result, WEEK)
    apply_freshness_safety_net([result], T, retry_queue_path=root / "retry.json")
    assert result.status == "ok" and not result.is_stale
    current = root / "current"
    where, entry = _result_to_report_entry(result, current, T)
    assert where == "downloaded" and entry["last_pdf_sha256"] == row["last_pdf_sha256"] and entry["last_pdf_week"] == WEEK
    assert (entry["bulletin_date"], entry["bulletin_date_uk"]) == (LAST, "20/12/2026")       # not "10th January 2027"
    generate_report([result], root / "raw", current, root / "report.json", root / "report.txt", T)   # the harvest's own report
    whole = json.loads((root / "report.json").read_text())
    assert whole["downloaded"][0]["bulletin_date"] == LAST and whole["downloaded"][0]["last_pdf_sha256"] == row["last_pdf_sha256"]
    assert reject_future_dated_downloads(whole, current_dir=current) == 0 and whole["stale_rejected"] == []
    report = {"target_date": WEEK, "downloaded": [entry]}
    stubs = build_mega_stitch_results(report, current, T)
    assert [s.key for s in stubs] == ["a"] and report["downloaded"] == [entry]
    stitch_mega_pdf(stubs, current, root / "b", T, output_path=root / "book.pdf")
    assert json.loads((root / "book.pages.json").read_text())["parishes"]["a"]["start_page"] == 1
    # a paper of 20/12 that is not listed is kept out, as ever
    plain = _pdf(current / "a.pdf", "Parish of Somewhere\n20th December 2026\nFourth Sunday of Advent")
    assert build_mega_stitch_results({"target_date": WEEK, "downloaded": [dict(entry, last_pdf_sha256=pdf_sha256(plain))]}, current, T) == []


def test_its_page_shows_its_own_date_and_says_it_is_for_this_sunday_too():
    head = '<header class="ocr-parish-masthead" data-parish-name="A"><h2>A</h2></header>'
    page = head + "<p>20 December 2026 (4th Sunday of Advent)</p><p>Raffle results</p>"
    assert "Raffle results" not in layout.withhold_stale_issue_bodies(page, WEEK)
    marked = layout.mark_seen(head, WEEK, LAST)
    assert layout.also_printed(marked, WEEK) == LAST and "20/12/2026" in marked and "27/12/2026" not in marked
    assert layout.mark_seen(marked, WEEK, LAST) == marked and layout.also_printed(layout.mark_seen(marked, WEEK), WEEK) == ""
    assert "Raffle results" in layout.withhold_stale_issue_bodies(page.replace(head, marked), WEEK)
    assert "Raffle results" not in layout.withhold_stale_issue_bodies(page.replace(head, marked), "2027-01-03")
    shown, words, iso = parish_pages.parish_page_date_bits(WEEK, LAST, "Malahide", "Dublin Archdiocese", also=True)
    assert (shown, iso) == ("20/12/2026", LAST) and words.startswith("The bulletin of 20/12/2026 for Malahide. It is for this Sunday too, 27/12/2026.")
    assert "not this Sunday" in parish_pages.parish_page_date_bits(WEEK, LAST, "Malahide", "Dublin Archdiocese")[1]
    book = '<p class="page-label">Page 1</p><h2 class="b-title">Malahide</h2><p>20 December 2026</p><p>Raffle results</p>'
    built = lambda names: layout.structure_ocr_html(book, parish_entries=[("malahide", "Malahide")], bulletin_date=WEEK, seen_names=names)  # noqa: E731
    assert "Raffle results" in built({"Malahide": LAST}) and "20/12/2026" in built({"Malahide": LAST}) and "Raffle results" not in built({})


def test_the_list_is_made_from_what_was_read_in_each_paper(tmp_path, capsys):
    status = {"target_date": LAST, "parishes": {k: {"outcome": "ok", "last_pdf_week": LAST, "last_pdf_sha256": k * 64} for k in "abcd"}}
    status["parishes"]["d"]["last_pdf_week"] = "2026-12-13"
    path = tmp_path / "parish_status.json"
    path.write_text(json.dumps(status))
    mass = lambda day, kind="Mass": {"date": day, "time": "10am", "church": "St Mary's", "kind": kind}  # noqa: E731
    how = {"newsletter_date": LAST, "checked_by": "read in full from this newsletter"}
    (tmp_path / "read").mkdir()
    (tmp_path / "read/raphoe.json").write_text(json.dumps({"diocese": "raphoe", "parishes": {
        "a": {**how, "services": [mass(WEEK)]}, "b": {**how, "services": [mass(WEEK)]}, "c": {**how, "services": [mass("2026-12-25"), mass(WEEK, "Carol service")]},
        "d": {**how, "services": [mass(WEEK)]}, "e": {**how, "checked_by": "the parish website", "services": [mass(WEEK)]}}}))
    (tmp_path / "pages/raphoe").mkdir(parents=True)
    (tmp_path / "pages/raphoe/a-ocr.html").write_text("<p>Sunday 27th December 10am</p>")
    (tmp_path / "pages/raphoe/b-ocr.html").write_text("<p>Sunday 20th December 10am</p>")          # another paper than the one that was read
    run = lambda *words: tool.main(list(words), path, tmp_path / "read", tmp_path / "pages")  # noqa: E731
    run(WEEK)
    made = lambda: json.loads((tmp_path / "also_for_later_sundays.json").read_text())[WEEK]  # noqa: E731
    assert list(made()) == ["a"] and made()["a"] == {"sha256": "a" * 64, "printed": LAST, "why": "Masses of Sunday 27/12/2026: 10am St Mary's"}
    assert "not b:" in capsys.readouterr().out
    run(WEEK, "--read", "c", "No newsletter until 10th January")
    run(WEEK)                                                                   # what a person saw stays
    assert list(made()) == ["a", "c"] and made()["c"]["by"] == "a person"
    status["parishes"]["c"]["last_pdf_sha256"] = "f" * 64                       # until that parish has another paper
    path.write_text(json.dumps(status))
    run(WEEK)
    assert list(made()) == ["a"]
    with pytest.raises(SystemExit):
        run(WEEK, "--read", "d", "x")                                           # no paper of this week
    with pytest.raises(SystemExit):
        run("2026-12-26")


def test_the_list_that_is_kept_is_whole():
    held = json.loads(Path("parishes/also_for_later_sundays.json").read_text(encoding="utf-8"))
    for day, rows in held.items():
        if day == "about":
            continue
        assert date.fromisoformat(day).weekday() == 6
        for key, row in rows.items():
            assert re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) and row["why"].strip(), key
            assert 0 < (date.fromisoformat(day) - date.fromisoformat(row["printed"])).days <= 14, key
