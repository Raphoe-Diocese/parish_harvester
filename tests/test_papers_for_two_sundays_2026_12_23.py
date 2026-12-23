"""One paper for two or three Sundays: before Christmas most parishes bring out no other until January.

On Sunday 27/12/2026 the paper of 20/12 stays up when the harvest finds nothing newer and the paper is listed, by exact file,
as one that gives that Sunday too (parishes/also_for_later_sundays.json). Its own date is shown.
"""
import asyncio
import json
import re
from datetime import date
from pathlib import Path

import pytest
from reportlab.pdfgen import canvas

from harvester import keep_this_week
from harvester.bulletin_freshness import apply_freshness_safety_net, build_mega_stitch_results, pdf_sha256, pdf_text_sha256
from harvester.fetcher import FetchResult
from harvester.keep_this_week import NO_PROOF_ERROR, another_document, is_read_paper, refuse_other_documents, keep_papers_for_this_sunday_too, papers_for_this_sunday_too, result_is_read_paper
from harvester.report import _result_to_report_entry, generate_report
from harvester.report_quality import reject_future_dated_downloads
from harvester.stitcher import stitch_mega_pdf
from ocr import bulletin_layout as layout, parish_pages
from scripts import also_for_later_sundays as tool
from scripts import put_in_parish_paper as put_in_tool

T = date(2026, 12, 27)
WEEK, LAST = T.isoformat(), "2026-12-20"
STANDING = ("Priest on duty Father Murphy Presbytery Main Street telephone office hours weekday mornings\n"  # stands in every paper
            "Baptisms Saturday afternoons weddings six months notice sacristan webcam safeguarding contact")
OLD = "Parish of Somewhere\n20th December 2026\nFourth Sunday of Advent\nSunday 27th Mass 10am\nNo newsletter until 10th January 2027"


def _pdf(path: Path, text: str, standing: bool = True) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(path), pagesize=(595, 842), pageCompression=0)
    for i, line in enumerate((text + ("\n" + STANDING + "\nNotices of the parish" * 8 if standing else "")).split("\n")):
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


def _stale(refused=None, why="date_behind_of_target"):
    """What fetch_parish hands back for an old paper: refused, the download gone, the paper itself kept aside."""
    return _result(is_stale=True, stale_reason=why, error=f"Stale bulletin rejected for mega PDF (bulletin date unknown, {why})", refused_path=refused)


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
                  _result(status="ok", error="", file_path=_pdf(root / "saved.pdf", OLD + "\nSaved again")),     # one line put right
                  _result(is_stale=True, stale_reason="date_behind_of_target", file_path=paper),
                  _stale(paper), _stale(_pdf(root / "x/a.pdf", OLD)), _stale(None, "unchanged_pdf_from_prior_week")):
        kept, result = _keep(found, parish)
        assert kept == ["a"] and result.status == "ok" and not result.is_stale and result.url == row["url"], found
        assert Path(result.file_path).read_bytes() == paper.read_bytes()
        assert result.diagnosis["kept_evidence"]["last_pdf_sha256"] == row["last_pdf_sha256"] and result.diagnosis["kept_evidence"]["last_pdf_week"] == WEEK


OLDER = "Parish of Somewhere\n13th December 2026\nThird Sunday of Advent\nToy appeal, choir practice Tuesday, thanks to the flower arrangers"
CAROLS = "Parish of Somewhere\nCarols on Sunday 20th December at the crib\nHappy Christmas to everybody at home and far away\nMass times over Christmas"


def test_finding_nothing_is_no_proof(parish):
    """20/12/2026: the harvest came back empty from 113 parishes that had a paper the week before; 72 had a new one."""
    _paper, _status, _row, root = parish
    asked = []
    look = lambda keys, sunday: asked.append(keys) or []  # noqa: E731
    nothing = lambda: (_result(), _result(error="HTTP 403"), _result(status="skipped", error="off"), _result(status="html_link", error=""),  # noqa: E731
                       _stale(_pdf(root / "o.pdf", OLDER)), _result(status="ok", error="", file_path=_pdf(root / "older.pdf", OLDER)),  # the wrong file was picked
                       _stale(), _stale(_pdf(root / "c.pdf", CAROLS)), _stale(_pdf(root / "n.pdf", "Parish of Somewhere\n3rd January 2027"), "date_ahead_of_target"),
                       _result(error="Too many pages: 40 pages (max 16)"), _result(error=NO_PROOF_ERROR))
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
    for answer in (_result(), _result(status="ok", error="", file_path=_pdf(root / "y/a.pdf", CAROLS))):
        assert _keep(none(), parish, look_again=look(answer))[0] == []           # the page does not work, or gives something else
    # A second run of the same week never takes down what the first one proved, unless something else is there now.
    status.write_text(json.dumps({"target_date": WEEK, "parishes": {"a": dict(row, last_pdf_week=WEEK)}}))
    assert _keep(_result(), parish)[0] == ["a"]
    for other in (_result(error=NO_PROOF_ERROR), _stale(_pdf(root / "n.pdf", CAROLS)),
                  _result(status="ok", error="", file_path=_pdf(root / "h.pdf", "Parish of Somewhere\n27th December 2026\nThe Holy Family"))):
        assert _keep(other, parish)[0] == [], other


def test_the_harvest_keeps_the_refused_paper_aside(tmp_path, monkeypatch):
    """Looking further replaces the download; which paper was refused must still be known afterwards."""
    from types import SimpleNamespace

    from harvester import fetcher

    paper = _pdf(tmp_path / "raw/a.pdf", OLD)
    before = paper.read_bytes()

    async def none(*a, **k):
        paper.unlink(missing_ok=True)
        return None
    monkeypatch.setattr(fetcher, "_stale_rescue_from_discovery", none)
    entry = SimpleNamespace(key="a", display_name="A", pattern="F", content_type="pdf", bulletin_page="", example_url="", website="")
    got = asyncio.run(fetcher._recover_stale_bulletin(_result(status="ok", error="", url="https://a.ie/x.pdf", file_path=paper), entry, T, paper, None, {}, {}))
    assert got.is_stale and not paper.exists() and got.refused_path.read_bytes() == before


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
    _kept, result = _keep(_stale(parish[0]), parish)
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


def test_words_a_person_typed_stay_with_their_paper(tmp_path, monkeypatch, capsys):
    """Scans that a person typed stay up for 27/12: the Sunday run reads every page again and would lose those words."""
    docs, status = tmp_path / "docs", tmp_path / "parish_status.json"
    (docs / "mega_pdf").mkdir(parents=True)
    (docs / "mega_pdf" / "raphoe_mega_bulletin.pages.json").write_text(json.dumps({"parishes": {k: {"display_name": k} for k in ("a", "b", "bad", "last")}}))
    status.write_text(json.dumps({"target_date": WEEK, "parishes": {
        "a": {"last_pdf_sha256": "a" * 64}, "b": {"last_pdf_sha256": "n" * 64}, "c": {"last_pdf_sha256": "c" * 64},
        "bad": {"last_pdf_sha256": "d" * 64}, "last": {"last_pdf_sha256": "e" * 64}}}))
    for key, sha, diocese in (("a", "a", "raphoe"), ("b", "b", "raphoe"), ("c", "c", "derry"), ("bad", "d", "raphoe"), ("last", "e", "raphoe")):
        put_in_tool.note_typed(diocese, key, sha * 64, f"<p>{key} typed</p>", put_in_tool.typed_json(status))
    put = []

    def put_words(diocese, key, words, *_):
        if key == "bad":
            raise ValueError("the words have 1 pages, the paper has 2")
        put.append((diocese, key, words))
    monkeypatch.setattr(put_in_tool, "put_words", put_words)
    assert put_in_tool.typed_again("raphoe", docs, status) == ["a", "last"]      # b has a newer paper, c is in another diocese
    assert put == [("raphoe", "a", "<p>a typed</p>"), ("raphoe", "last", "<p>last typed</p>")]
    assert "::warning::raphoe/bad" in capsys.readouterr().out                    # and one that fails does not stop the next
    held = json.loads(Path("parishes/words_by_a_person.json").read_text(encoding="utf-8"))["papers"]
    assert all(re.fullmatch(r"[0-9a-f]{64}", sha) and put_in_tool.LABEL.search(note["words"]) and "/" in note["paper"] for sha, note in held.items())
    # the copy the page is made from knows that the paper is for this Sunday too
    (tmp_path / "also_for_later_sundays.json").write_text(json.dumps({WEEK: {"a": {"sha256": "a" * 64, "printed": LAST}}}))
    (tmp_path / "work").mkdir()
    assert papers_for_this_sunday_too(WEEK, put_in_tool._copy(status, str(tmp_path / "work"))) == {"a": LAST}
    assert "scripts.put_in_parish_paper typed" in (Path(__file__).parent.parent / ".github/workflows/ocr-bulletin.yml").read_text()


def test_a_shared_link_does_not_call_an_earlier_paper_this_weeks(tmp_path):
    from scripts import enrich_site

    folder = tmp_path / "parishes/raphoe"
    folder.mkdir(parents=True)
    row = lambda day: {"outcome": "ok", "display_name": "Ardara", "diocese": "Raphoe Diocese", "bulletin_date": day, "bulletin_date_uk": layout.format_uk_date(day)}  # noqa: E731
    for key in ("ardara", "inver"):
        (folder / f"{key}.html").write_text("<html><head><title>x</title></head><body><h1>x</h1></body></html>")
    enrich_site.improve_pages(tmp_path, {"target_date": WEEK, "parishes": {"ardara": row(LAST), "inver": row(WEEK)}})
    said = [re.search(r'<meta name="description" content="([^"]*)"', (folder / f"{key}.html").read_text())[1] for key in ("ardara", "inver")]
    assert said[0].startswith("The latest Ardara parish newsletter we have found (20/12/2026)")
    assert said[1].startswith("This week&#x27;s Ardara parish newsletter we have found (27/12/2026)")


NEWS = "Parish of Somewhere\nParish office hours and the names of our priests\nThe crib stays up until Candlemas and the choir sings again\nLotto numbers drawn were four eleven nineteen twenty nobody won\nCollections last weekend came to a good sum and many thanks to all\nPlease pray for the sick of the parish and for everybody who minds them at home"


@pytest.mark.parametrize("words, why", [
    ("Feast of the Holy Family 27th December 2026", ""),                          # the date on the front
    ("Masses this week\nMonday 28th December 10am\nFriday 1st January 11am", ""),  # undated, but it names the days to come
    ("Mountrath\nSun. 27th September 2026\n26th Sunday in Ordinary Time\nSunday 2nd January rota", "its front is dated 27/09/2026"),
    ("Mountrath\nSat. 26th Sept. Sun. 27th Sept.\n26th Sunday in Ordinary Time\nMon. 28th Sept. 10am", "its front is dated 27/09/2026"),
    ("Mass Schedule 27 December 2025\nSunday 28th Dec: Masses as normal\nMonday 29th Dec 11am", "another year"),
    ("Parish Newsletter\n27th December 2020\nSunday 27th 10am, Monday 28th 9am", "another year (27/12/2020)"),            # the same days as in 2026
    ("Parish Newsletter\n20th December 2020\nMonday 21st 9am Thursday 24th 6pm Sunday 27th 10am", "its front is dated 20/12/2020"),
    ("Mass Schedule for Christmas\nWednesday 24th December 6pm\nThursday 25th December 11am\nSunday 28th December 11am", "another year"),
    ("Assumption of the Blessed Virgin Mary 15.08.21", "names no day from this week on"),
    ("Newsletter Saturday 24th January\nSunday 25th January 11am", "names no day from this week on"),   # last January's: no year on it
    ("An Nollaig\nD\u00e9 Domhnaigh 27\u00fa 11:00r.n.", ""),                              # Irish, and no month beside the day
    ("Our Masses\nSunday 27th 10am Monday 28th 9am", ""),
    ("Our Masses\nSaturday December 26th 6pm and Sunday December 27th 11am", ""),
    ("Our Masses\nSunday 10am and Sunday 3.30pm, Saturday 9 a.m.", "names no day from this week on"),       # hours are not days
    # What the referee of 23/12/2026 found refused: an anniversary, a double issue put up late, an Irish date without a year.
    ("Parish Newsletter\nSunday 27th December\nAnniversaries: Mary Byrne, died 24th December 2019", ""),
    ("Parish Newsletter\nSunday 27th December\nAnniversaries\nMary Byrne 24/12/2019", ""),
    ("Parish Newsletter\n27th December\nAnniversaries\nMary Byrne 24/12/2020", ""),
    ("20th December 2026\nFourth Sunday of Advent\nSunday 27th December Mass 11am", ""),
    ("20th December 2026\nFourth Sunday of Advent\nCollection for the crib 27th December", "its front is dated 20/12/2026"),
    ("An Teaghlach Naofa\n27 Nollaig\nAifreann 11:00r.n.", ""),
])
def test_what_is_not_this_sundays_newsletter(tmp_path, words, why):
    """Asked on 23/12/2026 for the papers of 27/12, the harvest took a paper of 2021, last Christmas's page, a rota, a form."""
    got = another_document(_pdf(tmp_path / "a.pdf", words + "\n" + NEWS.split("\n", 1)[1]), "https://a.ie/a.pdf", T)
    assert (why in got) if why else got == "", got


@pytest.mark.parametrize("words, why", [
    ("Parish Newsletter\nSunday 3rd January 2026\nMonday 4th January 10am", ""),      # 2026 for 2027: the slip of every New Year
    ("Parish Newsletter\nSunday 3rd January\nAnniversaries\nJohn Walsh 1st January 2015", ""),
    ("Parish Newsletter\nSunday 4th January 2026\nMonday 5th January 10am", "another year (04/01/2026)"),   # last January's
    ("Nuachtlitir\nD\u00e9 Domhnaigh 3 Ean\u00e1ir\nAifreann 11:00r.n.", ""),
])
def test_the_first_sunday_of_the_year(tmp_path, words, why):
    got = another_document(_pdf(tmp_path / "a.pdf", words + "\n" + NEWS.split("\n", 1)[1], standing=False), "https://a.ie/a.pdf", date(2027, 1, 3))
    assert (why in got) if why else got == "", got


def test_a_rota_or_an_empty_page_is_not_a_newsletter(tmp_path):
    last = _pdf(tmp_path / "last.pdf", NEWS + "\n" + OLD)
    rota = _pdf(tmp_path / "rota.pdf", "Rota for ministers of the word\nJanuary 3rd\n" + "\n".join(f"Reader{chr(97 + i)} Surname{chr(97 + i)} vigil{chr(97 + i)} sunday{chr(97 + i)} late{chr(97 + i)}" for i in range(22)), standing=False)
    assert another_document(rota, "https://a.ie/rota.pdf", T, last) == "it has hardly a word in common with this parish's newsletter"
    assert another_document(rota, "https://a.ie/rota.pdf", T) == ""               # nothing to compare it with
    from reportlab.pdfgen import canvas

    c = canvas.Canvas(str(tmp_path / "none.pdf"))
    c.drawString(60, 700, "This newsletter has not been uploaded yet. Please try again later, thank you.")
    c.save()
    assert another_document(tmp_path / "none.pdf", "https://a.ie/271226.pdf", T) == "it says that nothing has been uploaded yet"


def test_the_harvest_turns_it_away_before_it_decides_what_stays(parish):
    """The listed paper says that no other comes out, and the harvest brought home a paper of September: ours stays."""
    _paper, status, _row, root = parish
    _says_no_other(parish)
    found = _result(status="ok", error="", file_path=_pdf(root / "raw/a.pdf", "Parish of Somewhere\nSunday 27th September 2026\n" + NEWS))
    good = _result(key="b", status="ok", error="", file_path=_pdf(root / "raw/b.pdf", "Parish of Elsewhere\nSunday 27th December 2026\n" + NEWS))
    sent = _result(key="c", status="ok", error="", file_path=found.file_path, diagnosis={"source": "parish_upload"})
    refused = refuse_other_documents([found, good, sent], T, root / "docs")
    assert list(refused) == ["a"] and found.is_stale and not good.is_stale and not sent.is_stale
    assert _keep(found, parish)[0] == ["a"]
    source = Path("main.py").read_text(encoding="utf-8")
    assert source.index("refuse_other_documents(results") < source.index("keep_this_weeks_good(results") < source.index("keep_papers_for_this_sunday_too(results")


def test_a_file_named_for_this_sunday_is_enough_when_its_words_are_rubbish(tmp_path):
    """Clonduff, Chapelizod, Castlepollard, 20/12/2026: real newsletters whose own words name no day."""
    paper = _pdf(tmp_path / "p.pdf", "thE UJ 2 IFtn E I u C o I c U o o i oC tu o ai\n" + NEWS)
    assert another_document(paper, "https://a.ie/uploads/2026/12/newsletter.pdf", T) == "it names no day from this week on"
    for name in ("Sunday-27th-December-2026.pdf", "Newsletter-Dec-27th-2.pdf", "271226.pdf", "27122026-Notices-4.pdf"):
        assert another_document(paper, f"https://a.ie/uploads/2026/12/{name}", T) == "", name
    earlier = _pdf(tmp_path / "e.pdf", "Weekday Masses\nSaturday 5th December 7pm\nSunday 6th December 11am\nTuesday 8th December 7pm\n" + NEWS)
    assert another_document(earlier, "https://www.mayo.ie/getmedia/x/Islandeady-Glenisland-27-12-2026.pdf", T) == "its days are before this week"


def _scan(path, typed=""):
    from PIL import Image
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas

    c = canvas.Canvas(str(path))
    c.drawImage(ImageReader(Image.new("L", (900, 1200), 200)), 0, 0, 595, 842)
    for n in range(0, len(typed), 60):
        c.drawString(20, 700 - n // 5, typed[n:n + 60])
    c.save()
    return path


def test_an_old_address_tells_on_a_scan(tmp_path, monkeypatch):
    """Avoca's holiday list of July 2024 and Kilronan's paper of January 2022 are pictures: often only the address shows their age."""
    scan = _scan(tmp_path / "scan.pdf")
    monkeypatch.setattr(keep_this_week, "_read_picture", lambda pdf: "")
    unknown = "nothing that can be read on this picture shows which Sunday it is for"
    for url, why in (("https://a.ie/wp-content/uploads/2024/07/Holiday-Mass-Schedule-July-2024.pdf", "its address is of 12/2024"),
                     ("https://a.ie/uploads/23.-.01.2022-.pub-Kilronan-2-pdf-1024x724.jpg", "its address is of 12/2022"),
                     ("https://a.ie/uploads/2026/01/x.jpg", "its address is of 01/2026"),
                     ("https://a.ie/uploads/2026/12/x.jpg", unknown), ("https://a.ie/2019/2027-calendar.pdf", unknown), ("https://a.ie/current.pdf", unknown)):
        assert another_document(scan, url, T) == why, url
    # Many parishes add every new paper to one old page of theirs, so it lands at an old address: Crossmolina, Eyrecourt.
    assert another_document(scan, "https://a.ie/uploads/2021/01/Eyrecourt-b.pdf", T, None, "https://a.ie/uploads/2021/01/Eyrecourt-a.pdf") == unknown  # not for its address
    masses = _pdf(tmp_path / "m.pdf", "Christmas Masses\nThursday 24th December 6pm\nFriday 25th December 11am\nSunday 27th December 10am\n" + NEWS)
    assert another_document(masses, "https://a.ie/uploads/2026/01/Searmanaisi.pdf", T) == ""       # Baile an Fheirtéaraigh: its days are this year's
    assert another_document(masses, "https://a.ie/uploads/2020/12/christmas.pdf", T) == "its address is of 12/2020"  # the days fell the same then


@pytest.mark.parametrize("read, why", [
    ("Diamond Jubilee Mass of Thanksgiving Friday 19th June 2026 at 6pm", "its picture is dated 06/2026"),          # Dromore
    ("Summer holiday Mass schedule July 2024 Avoca Sunday 10am", "its picture is dated 07/2024"),
    ("Parish newsletter\nMass intentions\nSunday 27th 10am Mary Byrne, died 3rd May 2019", ""),                                    # this Sunday's, with an old date on it
    ("Pansh newsletler Mass inlentions Sunday l0am", "nothing that can be read on this picture shows which Sunday it is for"),
    ("", "nothing that can be read on this picture shows which Sunday it is for")])                                 # no proof, no newsletter
def test_a_scan_must_show_which_sunday_it_is_for(tmp_path, monkeypatch, read, why):
    scan = _scan(tmp_path / "scan.pdf")
    monkeypatch.setattr(keep_this_week, "_read_picture", lambda pdf: read)
    assert another_document(scan, "https://a.ie/current.jpg", T) == why
    assert another_document(scan, "https://a.ie/Newsletter-27th-December-2026.jpg", T) == ""  # its name says so


def test_our_paper_at_its_usual_place_counts_before_what_was_found_further_on(parish):
    """The paper of 20/12 is refused for its date, the harvest looks further and brings home a rota: ours is still the newest."""
    paper, _status, _row, root = parish
    junk = lambda n: _pdf(root / f"raw/{n}.pdf", "Parish of Somewhere\nSunday 27th September 2026\n" + NEWS)  # noqa: E731
    first = _result(status="ok", error="", file_path=junk("a"), refused_path=paper)
    bare = _result(status="ok", error="", file_path=junk("b"))
    refuse_other_documents([first, bare], T, root / "docs")
    assert first.is_stale and bare.is_stale
    assert _keep(bare, parish)[0] == []                                          # its usual place was not seen: not known ...
    assert _keep(bare, parish, look_again=lambda keys, day: [_result(status="ok", error="", file_path=_pdf(root / "z/a.pdf", OLD))])[0] == ["a"]  # ... until it is asked
    assert _keep(first, parish)[0] == ["a"]
    newer = _result(status="ok", error="", file_path=_pdf(root / "raw/n.pdf", "Parish of Somewhere\n27th December 2026\nThe Holy Family\n" + NEWS), refused_path=paper)
    assert refuse_other_documents([newer], T, root / "docs") == {} and _keep(newer, parish)[0] == []   # found further on, and it is the new one


def test_the_refused_paper_is_known_when_another_one_was_found_further_on(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from harvester import fetcher

    paper = _pdf(tmp_path / "raw/a.pdf", OLD)
    before = paper.read_bytes()

    async def rescued(*a, **k):
        return _result(status="ok", error="", url="https://a.ie/other.pdf", file_path=paper)
    monkeypatch.setattr(fetcher, "_stale_rescue_from_discovery", rescued)
    entry = SimpleNamespace(key="a", display_name="A", pattern="F", content_type="pdf", bulletin_page="", example_url="", website="", ignore_https_errors=False)
    monkeypatch.setattr(fetcher, "_load_recipe_metadata", lambda *a, **k: {})
    got = asyncio.run(fetcher._guard_and_recover_ok_result(_result(status="ok", error="", url="https://a.ie/x.pdf", file_path=paper), entry, T, paper, None, {}, {}))
    assert got.url == "https://a.ie/other.pdf" and got.refused_path.read_bytes() == before
