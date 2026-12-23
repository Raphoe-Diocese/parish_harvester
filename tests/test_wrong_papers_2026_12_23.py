"""Wrong papers of the week of 20/12/2026: real ones put in, wrong ones down, and none of it undone by a second run."""
import hashlib
import json
import re
from datetime import date
from pathlib import Path

import pytest
from reportlab.pdfgen import canvas

from harvester import bulletin_freshness as freshness, keep_this_week, replay
from harvester.bulletin_freshness import whole_week_is_its_sunday
from harvester.fetcher import FetchResult
from harvester.keep_this_week import keep_this_weeks_good, proven_current, read_papers
from harvester.report import keep_this_weeks_downloads
from ocr import bulletin_layout as layout
from ocr.text_extract import page_text_is_garbage, prefer_pymupdf_page_lines
from scripts import put_in_parish_paper as tool

T = date(2026, 12, 20)
SUNDAY = T.isoformat()


def _pdf(path: Path, *pages: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(path), pagesize=(595, 842))
    for text in pages:
        for i, line in enumerate(text.split("\n")):
            c.drawString(60, 700 - 20 * i, line)
        c.showPage()
    c.save()
    return path


# --- the date a paper prints for itself

@pytest.mark.parametrize("line", [
    "20th December, 2026", "20 December 2026 (4th Sunday of Advent)", "20th December 2026 – Fourth Sunday of Advent",
    "20TH DECEMBER 2026 (CYCLE B)", "Saturday 19th & Sunday 20th December 2026", "Sat 19th / Sun 20th December, 2026",
])
def test_these_lines_date_a_paper(line):
    assert layout.read_parish_issue_date(f"Parish of Somewhere\n{line}\nMass times", not_after=SUNDAY) == SUNDAY


def test_a_date_of_death_is_not_the_papers_date():
    text = "Adamstown\n20th December, 2026\nWe pray for John Doyle who died on\n13 December 2026\nMass times"
    assert layout.read_parish_issue_date(text, not_after=SUNDAY) == SUNDAY


def test_last_weeks_paper_is_still_hidden():
    head = '<header class="ocr-parish-masthead" data-parish-name="A"><h2>A</h2></header>'
    page = head + "<p>13 December 2026 (3rd Sunday of Advent)</p><p>Raffle results</p>"
    assert "Raffle results" not in layout.withhold_stale_issue_bodies(page, SUNDAY)
    seen = page.replace(head, layout.mark_seen(head, SUNDAY))
    assert "Raffle results" in layout.withhold_stale_issue_bodies(seen, SUNDAY)
    assert "Raffle results" not in layout.withhold_stale_issue_bodies(seen, "2026-12-27")  # one Sunday only


@pytest.mark.parametrize("line", [
    "16th December 2026 (Christmas concert)", "Sat 12th & Sun 13th December 2026 collections: €1,234",
    "13th December 2026, 3rd Sunday of Advent"])
def test_a_notice_further_down_does_not_hide_this_weeks_paper(line):
    """Found in review, 23/12/2026: a paper with no date at its top was hidden for a line in its notices."""
    paper = "Parish of Somewhere\n" + "Notice of the week\n" * 14 + line + "\nThank you"
    assert not layout.body_should_be_hidden(paper, SUNDAY)
    assert layout.body_should_be_hidden("Parish of Somewhere\n13th December 2026, 3rd Sunday of Advent\nMass times", SUNDAY)
    assert not layout.body_should_be_hidden("Parish of Somewhere\n9th December 2026 (Christmas concert)\nMass times", SUNDAY)
    collections = "Parish of Somewhere\n13th December 2026, 3rd Sunday of Advent\nCollections: 1,234 euro. Thank you"
    assert not layout.body_should_be_hidden(collections, SUNDAY)


def test_last_weeks_sunday_still_hides_a_paper_wherever_it_stands():
    """Found in the second review, 23/12/2026: the rule above also let last week's own heading through."""
    paper = "Parish of Somewhere\n" + "Notice of the week\n" * 14 + "{} December 2026 – {} Sunday of Advent\nMass times"
    assert layout.body_should_be_hidden(paper.format("Sunday 13th", "Third"), SUNDAY)
    assert not layout.body_should_be_hidden(paper.format("Sunday 20th", "Fourth"), SUNDAY)


def test_the_diocese_page_shows_a_paper_a_person_read():
    page = '<p class="page-label">Page 1</p><h2 class="b-title">Greenhills</h2><p>20 November 2026</p><p>Raffle results</p>'
    built = lambda **more: layout.structure_ocr_html(page, parish_entries=[("greenhills", "Greenhills")], bulletin_date=SUNDAY, **more)
    assert "Raffle results" not in built() and "Raffle results" in built(seen_names={"Greenhills"})
    assert "Raffle results" not in built(seen_names={"Other"})


def test_the_page_builder_knows_which_papers_a_person_read(tmp_path, monkeypatch):
    from ocr import generate_bulletin_pages as pages

    (tmp_path / "mega_pdf").mkdir()
    (tmp_path / "mega_pdf/dublin_mega_bulletin.pages.json").write_text(json.dumps({"parishes": {"greenhills": {"display_name": "Greenhills"}}}))
    monkeypatch.setattr(pages, "DOCS_DIR", tmp_path)
    monkeypatch.setattr(pages, "_load_parish_entries", lambda *a: [("greenhills", "Greenhills")])
    page = '<p class="page-label">Page 1</p><h2 class="b-title">Greenhills</h2><p>20 November 2026</p><p>Raffle results</p>'
    built = lambda: pages.prepare_ocr_fragment("dublin", page, [("Greenhills", "https://g.ie/")], SUNDAY, parish_page_spans={})
    monkeypatch.setattr(keep_this_week, "read_papers", lambda week: {})
    assert "Raffle results" not in built()
    monkeypatch.setattr(keep_this_week, "read_papers", lambda week: {"greenhills": {"why": "a slip"}} if week == SUNDAY else {})
    assert "Raffle results" in built()


@pytest.mark.parametrize("printed, read", [
    ("Parish Newsletter 13th – 19th December  2026", "Parish Newsletter 13th December 2026"),
    ("Sunday 13th to Saturday 19th December 2026", "Sunday 13th December 2026"),
    ("20 – 26\nDecember 2026", "20 December 2026"),
    ("29th November – 5th December 2026", "29th November – 5th December 2026"),  # a notice: neither this week nor last
    ("Saturday 19th – Sunday 27th December 2026", "Saturday 19th – Sunday 27th December 2026"),
    ("14th to 20th December 2026", "14th to 20th December 2026"), ("19th & 20th December 2026", "19th & 20th December 2026"),
])
def test_a_week_from_sunday_to_saturday_is_the_paper_of_its_sunday(printed, read):
    assert whole_week_is_its_sunday(printed, T) == read


def test_last_weeks_fairview_is_not_this_weeks(tmp_path):
    words = "Fairview\nParish Newsletter 13th - 19th December 2026\nMass times"
    paper = _pdf(tmp_path / "f.pdf", words)
    assert freshness.issue_date_from_pages([words], T) == (None, "front_outside") and freshness.front_page_issue_date(words, T) is None
    assert keep_this_week._first_heading_dates([words], T) == [date(2026, 12, 13)]
    assert freshness.pdf_body_heading_verdict(paper, T).extracted_date == date(2026, 12, 13)
    # It also lists this Sunday's Masses, as many papers do: that does not make it this week's.
    both = _pdf(tmp_path / "both.pdf", words.replace("Mass times", "Sunday 20th December\nMass 9.30am and 11.30am"))
    for name in ("Sunday-13th-December-2026-Parish-Newsletter", "newsletter"):
        result = FetchResult(key="fairviewtest", display_name="F", status="ok", url=f"https://f.ie/{name}.pdf", file_path=both)
        assert freshness.freshness_verdict_for_ok_result(result, T).status != "fresh"
    assert proven_current(paper, "https://fairviewparish.ie/Sunday-13th-December-2026-Parish-Newsletter.pdf", T)[0] is False
    assert proven_current(paper, "https://fairviewparish.ie/newsletter.pdf", T)[0] is False
    assert proven_current(_pdf(tmp_path / "t.pdf", "Trim\nParish Newsletter 20th - 26th December 2026\nMass times"), "https://t.ie/n.pdf", T)[0]


def test_a_new_name_does_not_make_an_old_file_new(tmp_path, monkeypatch):
    """Moville put its paper of 13/12/2026 online again as 201226.pdf."""
    words = "Parish of Moville\nCalendar for the week ahead\nSunday 13th Today is Gaudete Sunday\nSunday 20th 11.30am Mass"
    old = _pdf(tmp_path / "old.pdf", words)
    row = {"last_pdf_week": SUNDAY, "last_pdf_sha256": hashlib.sha256(old.read_bytes()).hexdigest(), "last_pdf_first_seen": "2026-12-13"}
    monkeypatch.setattr(freshness, "_parish_status_row", lambda key, **_: row)
    verdict = lambda file, name="201226": freshness.freshness_verdict_for_ok_result(
        FetchResult(key="movilleparish", display_name="M", status="ok", url=f"https://movilleparish.com/pdf/{name}.pdf", file_path=file), T)
    assert (verdict(old).status, verdict(old).reason) == ("stale", "same_file_as_an_earlier_week")
    assert verdict(_pdf(tmp_path / "new.pdf", "Parish of Moville\nSunday 20th December 2026\nMass 10am")).status == "fresh"
    assert verdict(old, "13-20-december-2026").status == "fresh"  # a paper for two weeks says so itself
    both = _pdf(tmp_path / "both.pdf", "Parish Newsletter\n13th & 20th December 2026\nMass 10am")
    row["last_pdf_sha256"] = hashlib.sha256(both.read_bytes()).hexdigest()
    assert verdict(both).status == "fresh"
    row["last_pdf_sha256"] = hashlib.sha256(old.read_bytes()).hexdigest()
    row["last_pdf_first_seen"] = "2026-12-18"  # put up on the Friday, for this Sunday
    assert verdict(old).status == "fresh"


def test_the_christmas_paper_is_still_the_newest_in_the_break(tmp_path, monkeypatch):
    """Found in review, 23/12/2026: on the 27th the Christmas papers of the 20th would all have been turned away."""
    paper = _pdf(tmp_path / "c.pdf", "Parish of Skerries\nMass times for Christmas\nSunday 27th December Mass 10am and 12 noon")
    monkeypatch.setattr(freshness, "_parish_status_row", lambda key, **_: {
        "last_pdf_week": SUNDAY, "last_pdf_sha256": hashlib.sha256(paper.read_bytes()).hexdigest(), "last_pdf_first_seen": SUNDAY})
    result = FetchResult(key="skerriestest", display_name="S", status="ok", url="https://s.ie/latest.pdf", file_path=paper)
    assert freshness.freshness_verdict_for_ok_result(result, date(2026, 12, 27)).status == "fresh"
    no_mass = _pdf(tmp_path / "n.pdf", "Parish of Skerries\nMass times for Christmas\nThursday 24th December Mass 6pm")
    assert freshness._an_earlier_weeks_file(no_mass, "https://s.ie/latest.pdf", {
        "last_pdf_sha256": hashlib.sha256(no_mass.read_bytes()).hexdigest(), "last_pdf_first_seen": SUNDAY}, date(2026, 12, 27))
    assert [freshness.in_the_christmas_break(date(y, m, d)) for y, m, d in ((2026, 12, 20), (2026, 12, 27), (2027, 1, 3), (2027, 1, 10))] == [False, True, True, False]


def test_scanner_rubbish_is_no_words_but_spaced_letters_are():
    rubbish = [("th E UJ 2 = IF tn E I u)l! C o I c U(, o o i; U oC tu o ai l4J E 4 Lr OJ = q) - ii o tr gt aa g, lrlo gl &, c, "
                "c0 () .9 Cc E o Ot !, o.) (] o aI L {a ,q ; o = .C s ,6 o E a\": CJ irl l\\, E u -o -o '- ; E E(! o Or IJ").split()]
    # (Clonduff's own first letters, 20/12/2026: a page scanned lying on its side)
    assert prefer_pymupdf_page_lines(rubbish, rubbish) == [[]]
    names = ["Sat 26 th Dec – Sam Sample, Long Road", "Sun 27 th Dec – People of the Parish", "Sat 2 nd Jan – Una Sample, Long Road"]
    for words in (["B R I A N , H E L E N", "M A S S , A T , T E N", "J O H N , M A R Y"], names):
        assert page_text_is_garbage(words)  # so the rule below is what keeps them
        assert prefer_pymupdf_page_lines([words], [words]) == [words]


# --- papers a person read

def _read_week(tmp_path, week=SUNDAY, sha=None):
    paper = _pdf(tmp_path / "docs/dublin/greenhills.pdf", "Greenhills\n20 November 2026\nFourth Sunday of Advent")
    paper.write_bytes(paper.read_bytes() + b"%" + b" " * 3000)  # a real paper is never this small
    digest = hashlib.sha256(b"the download").hexdigest()
    status = tmp_path / "parish_status.json"
    status.write_text(json.dumps({"parishes": {"greenhills": {
        "outcome": "ok", "last_pdf_week": week, "last_pdf_sha256": digest, "full_run_week": SUNDAY, "url": "https://g.ie/n.pdf"}}}))
    tool.note_read(T, "greenhills", paper, "a slip for December", tmp_path / "read_by_a_person.json")
    noted = json.loads((tmp_path / "read_by_a_person.json").read_text())
    noted[SUNDAY]["greenhills"]["sha256"] = sha or digest
    (tmp_path / "read_by_a_person.json").write_text(json.dumps(noted))
    return status


def test_a_second_run_keeps_a_paper_a_person_read(tmp_path):
    status = _read_week(tmp_path)
    assert read_papers(SUNDAY, status) == {"greenhills": "a slip for December"}
    other = _pdf(tmp_path / "new.pdf", "Greenhills\nParish pastoral plan")
    for result in (FetchResult(key="greenhills", display_name="G", status="error", error="timeout"),
                   FetchResult(key="greenhills", display_name="G", status="ok", url="https://g.ie/plan.pdf", file_path=other)):
        results = [result]
        assert keep_this_weeks_good(results, T, tmp_path / "raw", status, tmp_path / "docs") == ["greenhills"]
        assert results[0].url == "https://g.ie/n.pdf"


def test_the_later_checks_leave_a_read_paper_alone(tmp_path, monkeypatch):
    """Found in review, 23/12/2026: the paper was kept, then dropped by the two checks that follow (Celbridge, Slane, Wexford)."""
    status = _read_week(tmp_path)
    old = json.loads(status.read_text())["parishes"]["greenhills"]["last_pdf_sha256"]
    monkeypatch.setattr(keep_this_week, "is_read_paper",
                        lambda key, digest, week, path=status, real=keep_this_week.is_read_paper: real(key, digest, week, status))
    last_week = _pdf(tmp_path / "raw" / "other.pdf", "Parish of Other\nSunday 13th December 2026\nMass times")
    results = [FetchResult(key="greenhills", display_name="G", status="error", error="timeout"),
               FetchResult(key="other", display_name="O", status="ok", url="https://o.ie/13-december-2026.pdf", file_path=last_week)]
    keep_this_weeks_good(results, T, tmp_path / "raw", status, tmp_path / "docs")
    payload = freshness.apply_freshness_safety_net(results, T, retry_queue_path=tmp_path / "queue.json")
    assert [r["key"] for r in payload["rejected_from_mega"]] == ["other"] and not results[0].is_stale
    current = tmp_path / "Bulletins/current"
    current.mkdir(parents=True)
    (current / "greenhills.pdf").write_bytes(results[0].file_path.read_bytes())
    row = {"parish": "greenhills", "url": "https://g.ie/n.pdf", "file": "greenhills.pdf", "last_pdf_week": SUNDAY, "bulletin_date": "2026-12-13"}
    for digest, dropped in ((old, 0), ("0" * 64, 1)):
        report = {"downloaded": [dict(row, last_pdf_sha256=digest)], "summary": {}}
        assert len(freshness.reclassify_stale_downloaded_in_report(report, T, current_dir=current)) == dropped


def test_a_wrong_paper_that_was_taken_down_does_not_come_back(tmp_path, monkeypatch):
    """Found in review, 23/12/2026: the copy stays in docs/ until a harvest replaces it, and a second run kept it."""
    from scripts import withhold_misfiled_kerry as down

    status = _read_week(tmp_path, sha="0" * 64)
    published = tmp_path / "docs/dublin/greenhills.pdf"
    published.write_bytes(_pdf(tmp_path / "x.pdf", "Greenhills\nSunday 20th December 2026").read_bytes() + b"%" + b" " * 3000)
    failed = lambda: [FetchResult(key="greenhills", display_name="G", status="error", error="timeout")]
    assert keep_this_weeks_good(failed(), T, tmp_path / "raw", status, tmp_path / "docs") == ["greenhills"]
    digest = hashlib.sha256(published.read_bytes()).hexdigest()
    monkeypatch.setattr(down, "REVIEWED", (down.Incident("dublin", {"greenhills": "Greenhills"}, digest, lambda _: False, {}, kind="reviewed"),))
    assert keep_this_weeks_good(failed(), T, tmp_path / "raw", status, tmp_path / "docs") == []
    rows = json.loads(status.read_text())
    same = _pdf(tmp_path / "same.pdf", "Greenhills\nSunday 20th December 2026")
    rows["parishes"]["greenhills"]["last_pdf_sha256"] = hashlib.sha256(same.read_bytes()).hexdigest()
    status.write_text(json.dumps(rows))
    for file, kept in ((same, "error"), (_pdf(tmp_path / "real.pdf", "Greenhills\nSunday 20th December 2026\nThe real one"), "ok")):
        results = [FetchResult(key="greenhills", display_name="G", status="ok", url="https://g.ie/n.pdf", file_path=file)]
        keep_this_weeks_good(results, T, tmp_path / "raw", status, tmp_path / "docs")
        assert results[0].status == kept


def test_one_diocese_run_again_does_not_bring_it_back_either(tmp_path, monkeypatch):
    """Found in the second review, 23/12/2026: this path has its own way of keeping this week's papers (Greystones, Kilquade)."""
    from scripts import withhold_misfiled_kerry as down

    current = tmp_path / "Bulletins/current"
    raw = _pdf(current / "greenhills.pdf", "Greenhills\nSunday 20th December 2026")
    published = _pdf(tmp_path / "docs/parishes/dublin/greenhills.pdf", "Greenhills\nSunday 20th December 2026\nParish Press")
    report = tmp_path / "Bulletins/report.json"
    report.write_text(json.dumps({"target_date": SUNDAY, "downloaded": [
        {"parish": "greenhills", "last_pdf_week": SUNDAY, "url": "https://g.ie/n.pdf",
         "last_pdf_sha256": hashlib.sha256(raw.read_bytes()).hexdigest()}]}))
    failed = lambda: [FetchResult(key="greenhills", display_name="G", status="error", error="timeout")]
    assert keep_this_weeks_downloads(failed(), report, T, current) == ["greenhills"]
    digest = hashlib.sha256(published.read_bytes()).hexdigest()
    monkeypatch.setattr(down, "REVIEWED", (down.Incident("dublin", {"greenhills": "Greenhills"}, digest, lambda _: False, {}, kind="reviewed"),))
    assert keep_this_weeks_downloads(failed(), report, T, current) == []


def test_a_paper_that_is_up_can_be_noted_as_read(tmp_path):
    """Nine papers of 20/12/2026 that a second harvest would have lost: their first dated line is a collection or a notice."""
    status = tmp_path / "parish_status.json"
    row = {"outcome": "ok", "last_pdf_week": SUNDAY, "last_pdf_sha256": "a" * 64}
    status.write_text(json.dumps({"target_date": SUNDAY, "parishes": {"e": row, "old": {**row, "last_pdf_week": "2026-12-13"}}}))
    tool.seen("e", "headed 20th December 2026", status)
    assert read_papers(SUNDAY, status) == {"e": "headed 20th December 2026"}
    with pytest.raises(ValueError):
        tool.seen("old", "last week's", status)


def test_the_note_is_for_one_paper_and_one_week(tmp_path):
    status = _read_week(tmp_path / "a", sha="0" * 64)  # the parish has another paper now
    assert read_papers(SUNDAY, status) == {}
    assert keep_this_weeks_good([FetchResult(key="greenhills", display_name="G", status="error")], T, tmp_path / "raw",
                                status, tmp_path / "a/docs") == []
    status = _read_week(tmp_path / "b", week="2026-12-13")
    assert read_papers(SUNDAY, status) == {} and read_papers("2026-12-27", status) == {}


def test_the_notes_in_the_repository_can_be_read():
    noted = json.loads(Path("parishes/read_by_a_person.json").read_text(encoding="utf-8"))
    status = json.loads(Path("parishes/parish_status.json").read_text(encoding="utf-8"))["parishes"]
    for week in set(noted) - {"about"}:
        assert date.fromisoformat(week).weekday() == 6
        for key, note in noted[week].items():  # a later run may bring another paper: then the note is for nobody
            assert key in status and re.fullmatch(r"[0-9a-f]{64}", note["sha256"]) and len(note["why"]) > 20, key


# --- putting one paper in

def test_a_new_parish_goes_in_at_its_a_to_z_place(tmp_path):
    rows = {"parishes": {"a": {"display_name": "Alpha", "start_page": 1, "end_page": 2},
                         "g": {"display_name": "Gamma", "start_page": 3, "end_page": 3}}}
    tool.make_room(rows, "b", "Beta")
    assert list(rows["parishes"]) == ["a", "b", "g"] and rows["parishes"]["b"]["start_page"] == 3
    book = _pdf(tmp_path / "x.pdf", "Alpha one", "Alpha two", "Gamma one")
    assert tool.swap_pages(book, rows, "b", _pdf(tmp_path / "b.pdf", "Beta one", "Beta two"), "https://b.ie/") == (3, 2, 2)
    assert [(r["start_page"], r["end_page"]) for r in rows["parishes"].values()] == [(1, 2), (3, 4), (5, 5)]
    rows = {"parishes": {"a": {"display_name": "Alpha", "start_page": 1, "end_page": 2}}}
    tool.make_room(rows, "z", "Zeta")
    assert rows["parishes"]["z"]["start_page"] == 3


def test_a_new_parishs_words_go_before_the_next_parish():
    head = '<header class="ocr-parish-masthead" data-parish-name="{0}"><h2>{0}</h2></header>\n<p class="page-label">Page {1}</p>'
    text = "<div>" + "".join(head.format(n, p) + f"<p>{n} words</p>\n<hr>\n" for n, p in (("A", 1), ("C", 2))) + "</div>"
    out = tool.swap_text(text, "B", '<p class="page-label">Page 2</p><p>B words</p>', 1, 1, 2, SUNDAY)
    assert re.findall(r"([ABC]) words", out) == ["A", "B", "C"] and [m[2] for m in tool.LABEL.finditer(out)] == ["1", "2", "3"]
    last = tool.swap_text(text, "D", '<p class="page-label">Page 3</p><p>D words</p>', 2, 1, 3, SUNDAY)
    assert re.findall(r"([ACD]) words", last) == ["A", "C", "D"] and last.endswith("</div>")


def test_a_turned_away_paper_moves_to_the_downloaded_ones(tmp_path):
    report = tmp_path / "report.json"
    report.write_text(json.dumps({"downloaded": [], "failed": [{"parish": "b"}, {"parish": "c"}], "summary": {"downloaded": 0, "failed": 2}}))
    tool.write_report_row(report, "b", {"url": "https://b.ie/n.pdf", "display_name": "Beta", "read_by_a_person": "headed 20 December"})
    got = json.loads(report.read_text())
    assert [r["parish"] for r in got["failed"]] == ["c"] and got["summary"] == {"downloaded": 1, "failed": 1}
    assert got["downloaded"][0]["second_look"] == "read by a person: headed 20 December"


def test_a_paper_goes_up_whole_or_not_at_all(tmp_path, monkeypatch):
    """Found in review, 23/12/2026: the book was changed before the diocese's pages were known to work."""
    docs, status = tmp_path / "docs", tmp_path / "status.json"
    for folder in ("mega_pdf", "bulletins", "parishes/raphoe", "dioceses/raphoe"):
        (docs / folder).mkdir(parents=True)
    book = _pdf(docs / "mega_pdf/raphoe_mega_bulletin.pdf", "Alpha paper")
    index = {"date": SUNDAY, "parishes": {"a": {"display_name": "Alpha", "start_page": 1, "end_page": 1}}}
    book.with_suffix(".pages.json").write_text(json.dumps(index))
    status.write_text(json.dumps({"target_date": SUNDAY, "parishes": {"b": {"display_name": "Beta"}}}))
    paper = _pdf(tmp_path / "b.pdf", "Beta Parish Newsletter\nSunday 20th December 2026\n"
                 + "Mass on Sunday morning at eleven in the parish church, all are welcome\n" * 8)

    def pages(diocese, day, pdf, raw, href, out_dir, **more):
        out_dir.mkdir()
        for end in (".pdf", ".html", "-ocr.html", "-pdf.html"):
            (out_dir / f"b{end}").write_text("page")
    monkeypatch.setattr(tool, "write_parish_pages_for_diocese", pages)
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    with pytest.raises(FileNotFoundError):  # the diocese's text page is missing
        tool.put_in("raphoe", "b", paper, "https://b.ie/n.pdf", "https://b.ie/", docs, status, tmp_path / "none.json")
    assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before


def test_a_lighter_copy_must_look_the_same(tmp_path):
    import io

    import pymupdf
    from PIL import Image

    from harvester import pdf_compress

    noise = Image.effect_noise((2400, 2400), 90).convert("RGB")
    stream = io.BytesIO()
    noise.save(stream, "JPEG", quality=95)
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_image(pymupdf.Rect(60, 60, 260, 260), stream=stream.getvalue())
        page.insert_text((60, 400), "Mass 11am")
        doc.save(tmp_path / "heavy.pdf")
    heavy, light = tmp_path / "heavy.pdf", tmp_path / "light.pdf"
    assert pdf_compress.lighten(heavy, light) and light.stat().st_size < heavy.stat().st_size / 2
    with pymupdf.open(light) as doc:
        assert "Mass 11am" in doc[0].get_text()
    assert not pdf_compress._looks_the_same(heavy, _pdf(tmp_path / "other.pdf", "Mass 11am"))
    for name, colour in (("blue", (0, 0, 0.7)), ("black", (0, 0, 0))):  # Balally's blue headings had turned black
        with pymupdf.open() as doc:
            page = doc.new_page()
            page.draw_rect(pymupdf.Rect(60, 60, 460, 140), color=colour, fill=colour)
            page.insert_text((60, 400), "Mass 11am")
            doc.save(tmp_path / f"{name}.pdf")
    assert pdf_compress._looks_the_same(tmp_path / "blue.pdf", tmp_path / "blue.pdf")
    assert not pdf_compress._looks_the_same(tmp_path / "blue.pdf", tmp_path / "black.pdf")


# --- wrong papers

CANDLE = "Tomorrow is the 4th Sunday of Advent where we light the Candle of Love"
SHEET = "Parish Newsletter Sunday 20th December. Masses Saturday vigil 7pm, Monday 10am. Anniversaries, collection, confessions. "


def _picture(path: Path) -> Path:
    import io

    import pymupdf
    from PIL import Image

    stream = io.BytesIO()
    Image.new("RGB", (400, 500), (40, 40, 180)).save(stream, "PNG")
    with pymupdf.open() as doc:
        doc.new_page().insert_image(pymupdf.Rect(60, 60, 460, 560), stream=stream.getvalue())
        doc.save(path)
    return path


def _reader(monkeypatch, *answers):
    from ocr import sparse_page_ocr

    seen = []
    monkeypatch.setattr(keep_this_week.shutil, "which", lambda name: "/usr/bin/tesseract")
    monkeypatch.setattr(sparse_page_ocr, "_tesseract_image", lambda image, psm=3: seen.append(image.size) or answers[min(len(seen), len(answers)) - 1])
    return seen


@pytest.mark.parametrize("answers, looks, is_picture", [
    ((CANDLE,), 4, True), (("",), 4, False), ((SHEET,), 1, False), (("word " * 61,), 1, False),
    (("| i ~ l", SHEET), 2, False),  # a newsletter scanned lying on its side
])
def test_a_picture_with_hardly_a_word_is_no_newsletter(tmp_path, monkeypatch, answers, looks, is_picture):
    """Killina's Advent candle, Dromore's jubilee poster, Greystones' blurred thumbnail (December 2026)."""
    seen = _reader(monkeypatch, *answers)
    assert keep_this_week.picture_without_a_newsletter(_picture(tmp_path / "p.pdf")) is is_picture and len(seen) == looks


def test_only_a_picture_is_looked_at_and_only_with_the_reader_there(tmp_path, monkeypatch):
    seen = _reader(monkeypatch, "")
    typed = _pdf(tmp_path / "t.pdf", "\n".join(["Mass times this week in the parish church"] * 9))
    assert not keep_this_week.picture_without_a_newsletter(typed) and not seen
    monkeypatch.setattr(keep_this_week.shutil, "which", lambda name: None)
    assert not keep_this_week.picture_without_a_newsletter(_picture(tmp_path / "p.pdf"))


def test_a_picture_is_turned_away_by_every_check(tmp_path, monkeypatch):
    _reader(monkeypatch, CANDLE)
    paper, url = _picture(tmp_path / "p.pdf"), "https://rahanparish.ie/20-december-2026.jpeg"
    assert proven_current(paper, url, T) == (False, "a picture, not a newsletter")
    result = FetchResult(key="killinatest", display_name="K", status="ok", url=url, file_path=paper)
    payload = freshness.apply_freshness_safety_net([result], T, retry_queue_path=tmp_path / "q.json")
    assert result.is_stale and [r["reason"] for r in payload["rejected_from_mega"]] == ["a_picture_not_a_newsletter"]
    sent = FetchResult(key="killinatest", display_name="K", status="ok", url=url, file_path=paper, diagnosis={"source": "parish_upload"})
    assert not freshness.apply_freshness_safety_net([sent], T, retry_queue_path=tmp_path / "q.json")["rejected_from_mega"]

@pytest.mark.parametrize("url", [
    "https://stcronanscluster.ie/wp-content/uploads/2026/12/Missalette-20-December.pdf",
    "https://edgeworthstownparish.ie/wp-content/uploads/2026/12/thought-for-the-week-20-12-2026.pdf",
    "https://edgeworthstownparish.ie/wp-content/uploads/2026/12/kids-bulletin-20-12-2026.pdf",
    "https://stgerardsparish.org/sunday-message-20th-december-2026/",
    "https://gkpastoralarea.ie/wp-content/uploads/bfi_thumb/20122026-Notices-4-rxzv02nr.jpg",
    "https://wexfordparish.com/wp-content/uploads/2026/12/Sunday-December-20-page-1.jpg",
    "https://www.dromorecatholicparish.com/wp-content/uploads/2026/06/710059443_n-728x1024.jpg",
    "https://dungarvanparish.ie/wp-content/uploads/2026/12/Faith-at-Home-20-December.pdf",
])
def test_never_again(url):
    assert replay._is_non_bulletin_url(url)


@pytest.mark.parametrize("url", [
    "https://ballinteer.ie/wp-content/uploads/2026/12/Sunday_Message_20_December_2026.pdf",
    "https://clonmellonparish.ie/Missalette-20-December-2026.pdf",
    "https://edgeworthstownparish.ie/wp-content/uploads/2026/12/sunday-newsletter-20-12-2026-edgeworthstown_compressed-1.pdf",
    "https://wexfordparish.com/wp-content/uploads/2026/12/page01-2-scaled.jpg",
    "https://www.dromorecatholicparish.com/wp-content/gallery/bulletin-2026/14th-June.jpg",
    "https://stcronanscluster.ie/wp-content/uploads/2026/12/12.20.2026.pdf",
])
def test_real_newsletters_are_not_refused(url):
    assert not replay._ALWAYS_NON_BULLETIN_RE.search(url)
