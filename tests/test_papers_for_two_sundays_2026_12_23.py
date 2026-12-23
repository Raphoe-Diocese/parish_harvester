"""One paper for two or three Sundays: before Christmas most parishes bring out no other until January.

On Sunday 27/12/2026 the paper of 20/12 stays up when the harvest finds nothing newer and the paper is listed, by exact file,
as one that gives that Sunday too (parishes/also_for_later_sundays.json). Its own date is shown.
"""
import json
import re
import subprocess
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
from scripts import put_in_parish_paper as put_in_tool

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


def _keep(result, parish, **more):
    paper, status, _row, root = parish
    results = [result]
    kept = keep_papers_for_this_sunday_too(results, T, root / "raw", status, root / "docs", **more)
    return list(kept), results[0]


def _result(**more):
    return FetchResult(**{"key": "a", "display_name": "A", "status": "error", "url": "https://a.ie/", "error": "timed out", **more})


def _stale(day, why="date_behind_of_target"):
    """What fetch_parish hands back for an old paper: refused, and the file gone because it looked further."""
    return _result(is_stale=True, stale_reason=why, error=f"Stale bulletin rejected for mega PDF (bulletin date {day}, {why})",
                   diagnosis={"bulletin_date": day, "stale_reason": why})


def _says_no_other(parish):
    listed = parish[3] / "also_for_later_sundays.json"
    held = json.loads(listed.read_text())
    held[WEEK]["a"]["no_other"] = "No newsletter until 10th January 2027"
    listed.write_text(json.dumps(held))


def test_the_list_is_by_exact_file_and_by_sunday(parish):
    _paper, status, row, root = parish
    assert papers_for_this_sunday_too(WEEK, status) == {"a": LAST} and papers_for_this_sunday_too("2027-01-03", status) == {}
    assert is_read_paper("a", row["last_pdf_sha256"], WEEK, status) and not is_read_paper("a", "0" * 64, WEEK, status)
    assert not is_read_paper("a", row["last_pdf_sha256"], "2027-01-03", status) and not is_read_paper("b", row["last_pdf_sha256"], WEEK, status)
    status.write_text(json.dumps({"parishes": {"a": dict(row, last_pdf_sha256="1" * 64)}}))
    assert papers_for_this_sunday_too(WEEK, status) == {}                       # the parish has another paper now
    (root / "also_for_later_sundays.json").unlink()
    assert papers_for_this_sunday_too(WEEK, status) == {}


def test_a_paper_that_is_still_the_newest_there_stays(parish):
    paper, _status, row, root = parish
    for found in (_result(status="ok", error="", file_path=_pdf(root / "same.pdf", OLD)),                       # the same words again
                  _result(status="ok", error="", file_path=_pdf(root / "saved.pdf", OLD + "\nSaved once more")),  # the same Sunday's, saved again
                  _result(is_stale=True, stale_reason="date_behind_of_target", file_path=paper),
                  _stale(LAST), _stale("unknown", "unchanged_pdf_from_prior_week"), _stale("unknown", "unchanged_pdf_text_from_prior_week")):
        kept, result = _keep(found, parish)
        assert kept == ["a"] and result.status == "ok" and not result.is_stale and result.url == row["url"], found
        assert Path(result.file_path).read_bytes() == paper.read_bytes()
        assert result.diagnosis["kept_evidence"]["last_pdf_sha256"] == row["last_pdf_sha256"] and result.diagnosis["kept_evidence"]["last_pdf_week"] == WEEK


def test_finding_nothing_is_no_proof(parish):
    """20/12/2026: the harvest came back empty from 113 parishes that had a paper the week before; 72 had a new one."""
    _paper, _status, _row, root = parish
    older = lambda: _pdf(root / "older.pdf", "Parish of Somewhere\n13th December 2026\nThird Sunday of Advent")  # noqa: E731
    unplaced = lambda: _pdf(root / "poster.pdf", "Parish of Somewhere\nChristmas greetings to all")  # noqa: E731
    asked = []
    look = lambda keys, sunday: asked.append(keys) or []  # noqa: E731
    nothing = lambda: (_result(), _result(error="HTTP 403"), _result(status="skipped", error="off"), _result(status="html_link", error=""),  # noqa: E731
                       _stale("2026-12-13"), _result(status="ok", error="", file_path=older()),   # an older one than ours: the wrong file was picked
                       _stale("2027-01-03", "date_ahead_of_target"),                              # something newer that was refused
                       _result(is_stale=True, stale_reason="x", file_path=unplaced()), _result(error="Too many pages: 40 pages (max 16)"))
    for found in nothing():
        kept, result = _keep(found, parish, look_again=look)
        assert kept == [] and result is found, found
    assert asked == []
    _says_no_other(parish)                                                       # but the paper's own words settle it
    for found in nothing():
        assert _keep(found, parish)[0] == ["a"], found


def test_a_page_that_has_none_for_this_sunday_is_asked_for_our_own_paper(parish):
    paper, status, row, root = parish
    none = lambda: _result(error="Recipe replay failed: HTTP-scrape listing https://a.ie/ — no dated bulletin PDF matching ['x']")  # noqa: E731
    asked = []

    def look(answer):
        return lambda keys, sunday: asked.append((keys, sunday)) or [answer]
    assert _keep(none(), parish)[0] == []                                        # nobody asked: not known
    kept, result = _keep(none(), parish, look_again=look(_result(status="ok", error="", file_path=_pdf(root / "x/a.pdf", OLD))))
    assert kept == ["a"] and asked == [(["a"], date(2026, 12, 20))] and Path(result.file_path).read_bytes() == paper.read_bytes()
    assert "gives this Sunday's Masses too, and its page still gives that paper" in result.diagnosis["second_look"]
    for answer in (_result(), _result(status="ok", error="", file_path=_pdf(root / "y/a.pdf", "Parish of Somewhere\n20th December 2026\nAnother paper"))):
        assert _keep(none(), parish, look_again=look(answer))[0] == []           # the page does not work, or gives something else
    # A second run of the same week never takes down what the first one proved, and a newer paper still wins.
    status.write_text(json.dumps({"target_date": WEEK, "parishes": {"a": dict(row, last_pdf_week=WEEK)}}))
    assert _keep(_result(), parish)[0] == ["a"]
    assert _keep(_stale("2027-01-03", "date_ahead_of_target"), parish)[0] == []
    assert _keep(_result(status="ok", error="", file_path=_pdf(root / "n.pdf", "Parish of Somewhere\n27th December 2026\nThe Holy Family")), parish)[0] == []


def test_a_newer_paper_always_wins(parish):
    root = parish[3]
    _says_no_other(parish)
    for n, words in enumerate(("Parish of Somewhere\n27th December 2026\nThe Holy Family", "Parish of Somewhere\nChristmas greetings to all\nMass times over Christmas",
                               "Parish of Somewhere\n27th December 2026 & 3rd January 2027")):
        kept, result = _keep(_result(status="ok", error="", file_path=_pdf(root / f"new{n}.pdf", words)), parish)
        assert kept == [] and result.file_path.name == f"new{n}.pdf", words
    kept, _ = _keep(_result(status="ok", error="", file_path=parish[0], diagnosis={"source": "parish_upload"}), parish)
    assert kept == []                                                            # what a parish uploads itself is its own proof


def test_a_paper_that_was_taken_down_or_a_parish_that_is_off_is_not_kept(parish, monkeypatch):
    _paper, status, row, _root = parish
    _says_no_other(parish)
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
    _kept, result = _keep(_stale(LAST), parish)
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
    assert (shown, iso) == ("20/12/2026", LAST) and words.startswith(
        "The bulletin of 20/12/2026 for Malahide. We found no newer one, and it covers this Sunday too, 27/12/2026.")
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
    # what the paper says of the next one, read by a person
    run(WEEK, "--none", "a", "No newsletter until 10th January")
    assert made()["a"] == {"sha256": "a" * 64, "printed": LAST, "why": "Masses of Sunday 27/12/2026: 10am St Mary's", "by": "a person",
                           "no_other": "No newsletter until 10th January"}
    run(WEEK, "--coming", "a", "Next week's newsletter will have the draw")
    run(WEEK)                                                                   # never listed again while that paper is up
    coming = lambda: json.loads((tmp_path / "also_for_later_sundays.json").read_text())[tool.COMING]  # noqa: E731
    assert made() == {} and coming() == {WEEK: {"a": {"sha256": "a" * 64, "words": "Next week's newsletter will have the draw"}}}
    assert papers_for_this_sunday_too(WEEK, path) == {} and not is_read_paper("a", "a" * 64, WEEK, path)
    run(WEEK, "--read", "a", "Sunday 27th December 10am")
    assert list(made()) == ["a"] and coming() == {}
    (tmp_path / "pages/raphoe/a-ocr.html").write_text("<p>Sunday 27th December 10am. Notices for next weekend's newsletter by Tuesday 22nd December.</p>")
    before = made()
    capsys.readouterr()
    run(WEEK, "--next")
    assert "a: Notices for next weekend's newsletter by Tuesday 22nd December" in capsys.readouterr().out and made() == before
    (tmp_path / "also_for_later_sundays.json").unlink()
    run(WEEK)
    assert made() == {} and "says that another one is coming" in capsys.readouterr().out
    (tmp_path / "pages/raphoe/a-ocr.html").write_text("<p>Sunday 27th December 10am</p>")
    run(WEEK, "--read", "a", "Sunday 27th December 10am")
    # a week later the same paper is up for 27/12: for 03/01 its front is still dated 20/12, and the list in use stays
    status["target_date"] = status["parishes"]["a"]["last_pdf_week"] = WEEK
    path.write_text(json.dumps(status))
    run("2027-01-03", "--read", "a", "Sat 2nd to Sun 3rd January")
    held = json.loads((tmp_path / "also_for_later_sundays.json").read_text())
    assert held["2027-01-03"]["a"]["printed"] == LAST and list(held[WEEK]) == ["a"]
    status["target_date"], status["parishes"]["a"]["last_pdf_week"] = LAST, LAST
    path.write_text(json.dumps(status))
    with pytest.raises(SystemExit):
        run("2026-12-26")


def test_a_paper_that_announces_another_one():
    """21 of the 432 papers first listed for 27/12/2026 said that a new one was coming for that very Sunday."""
    for words in ("ARTICLES FOR NEXT WEEKEND’S NEWSLETTER MUST BE LEFT IN BY 12 NOON ON TUESDAY 22ND DECEMBER",
                  "Any notices for next weekends Newsletter need to be in by Monday 21st December",
                  "notices for bulletin dates 27 Dec & 3 Jan are submitted no later than 2pm Monday 21 Dec",
                  "anniversary names for inclusion in the bulletin next weekend, are given by Tuesday 22nd at 11.30am",
                  "ITEMS FOR THE NEWSLETTERS OF 26TH/27TH DECEMBER AND 2nd/3RDJANUARY TO BE RECEIVED BY MONDAY",
                  "There will be a joint newsletter next weekend, 27 December, and for the weekends of 3 and 10 January",
                  "this newsletter will be published on Christmas Eve, next Thursday", "Next week we will publish an excerpt",
                  "NOTICES FOR BULLETINS SUN 27 TH & SUN 3 RD MUST BE IN BY 9AM", "Please have any newsletter notes in by 22nd December",
                  "for the parish newsletter for next Sunday 27th Dec. to be in the parish office by 12 noon"):
        assert tool.announced(words, T), words
    for words in ("There will be no newsletter for the weekends of 26th/27th December and 2nd/3rd January", "No newsletter until 10th January",
                  "There will be no Bulletin next weekend. The next Bulletin will be on the 3rd Jan 2027", "Parish Newsletter 20th & 27th December 2026",
                  "The next bulletin will be printed on weekend 9/10 January", "Newsletter Sunday 20th December 2026. Sunday 27th December Mass 10am",
                  "Items for the newsletter by 12 noon on Thursday", "This is the last newsletter for the year"):
        assert not tool.announced(words, T), words


def test_the_list_that_is_kept_is_whole():
    held = json.loads(Path("parishes/also_for_later_sundays.json").read_text(encoding="utf-8"))
    coming = held.pop(tool.COMING, {})
    held.pop("about")
    for day, rows in held.items():
        assert date.fromisoformat(day).weekday() == 6
        for key, row in rows.items():
            assert re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) and row["why"].strip() and row.get("no_other", "x").strip(), key
            assert 0 < (date.fromisoformat(day) - date.fromisoformat(row["printed"])).days <= 14, key
        assert not set(rows) & set(coming.get(day) or {})
    assert all(re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) and row["words"].strip() for rows in coming.values() for row in rows.values())


def test_words_a_person_typed_stay_with_their_paper(tmp_path, monkeypatch):
    """Eleven scans that a person typed stay up for 27/12: the Sunday run reads every page again and would lose those words."""
    head = '<header class="ocr-parish-masthead" data-parish-name="{0}"><h2>{0}</h2></header>\n<p class="page-label">Page {1}</p>'
    page = "<div>" + "".join(head.format(n, p) + f"<p>{n} typed</p>\n<hr>\n" for n, p in (("A &amp; Co", 4), ("B", 5), ("C", 7))) + "</div>"
    assert put_in_tool.words_on_page(page, "B") == '<p class="page-label">Page 1</p><p>B typed</p>'
    assert put_in_tool.words_on_page(page, "C") == '<p class="page-label">Page 1</p><p>C typed</p>'
    assert put_in_tool.words_on_page(page, "D") == ""
    # last week's page is cleared away before this runs, so it is taken from what was last published
    docs = tmp_path / "docs"
    (docs / "bulletins").mkdir(parents=True)
    for day, text in ((LAST, page), ("2026-12-13", "older")):
        (docs / "bulletins" / f"raphoe-{day}-ocr.html").write_text(text)
    monkeypatch.chdir(tmp_path)
    git = ["git", "-c", "user.name=t", "-c", "user.email=t"]
    for what in (["init", "-q"], ["add", "."], ["commit", "-q", "-m", "x"]):
        subprocess.run(git + what, check=True)
    for old in (docs / "bulletins").iterdir():
        old.unlink()
    (docs / "mega_pdf").mkdir()
    (docs / "mega_pdf" / "raphoe_mega_bulletin.pages.json").write_text(json.dumps(
        {"parishes": {"a": {"display_name": "A & Co"}, "b": {"display_name": "B"}, "gone": {"display_name": "D"}}}))
    status = tmp_path / "parish_status.json"
    status.write_text(json.dumps({"target_date": WEEK, "parishes": {
        "a": {"last_pdf_sha256": "a" * 64}, "b": {"last_pdf_sha256": "n" * 64}, "c": {"last_pdf_sha256": "c" * 64}, "gone": {"last_pdf_sha256": "d" * 64}}}))
    for key, sha, diocese in (("a", "a", "raphoe"), ("b", "b", "raphoe"), ("c", "c", "derry"), ("gone", "d", "raphoe")):
        put_in_tool.note_typed(diocese, key, sha * 64, put_in_tool.typed_json(status))
    put = []
    monkeypatch.setattr(put_in_tool, "put_words", lambda *what: put.append(what[:3]))
    assert put_in_tool.typed_again("raphoe", Path("docs"), status) == ["a"]      # b has a newer paper, c is in another diocese
    assert put == [("raphoe", "a", '<p class="page-label">Page 1</p><p>A &amp; Co typed</p>')]
    # the copy the page is made from knows that the paper is for this Sunday too
    (tmp_path / "also_for_later_sundays.json").write_text(json.dumps({WEEK: {"a": {"sha256": "a" * 64, "printed": LAST}}}))
    (tmp_path / "work").mkdir()
    assert papers_for_this_sunday_too(WEEK, put_in_tool._copy(status, str(tmp_path / "work"))) == {"a": LAST}
    assert "scripts.put_in_parish_paper typed" in (Path(__file__).parent.parent / ".github/workflows/ocr-bulletin.yml").read_text()
