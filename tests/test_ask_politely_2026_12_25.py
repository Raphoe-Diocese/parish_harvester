"""The practice for 27/12/2026 lost newsletters for no good reason: the harvest asked each website for files that only other websites have, and the
doorkeepers took it for a burglar; a feast at the head of a newsletter made it "another parish's"; a timetable without a date beat the newsletter itself."""
import json
from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from harvester import last_look, paper_marks, parish_identity, replay
from harvester.config import target_sunday
from harvester.site_discovery import discover_this_week_file

T = date(2026, 12, 27)


@pytest.fixture
def known(tmp_path, monkeypatch):
    file = tmp_path / "where_found.json"
    file.write_text(json.dumps({"parishes": {
        "cloyne": {"2026-12-13": "https://cloyneparish.com/wp-content/uploads/2026/12/Newsletter-13th-December-2026-3rd-Sunday-of-Advent.pdf",
                   "2026-12-20": "https://cloyneparish.com/wp-content/uploads/2026/12/Newsletter-20th-December-2026-4th-Sunday-of-Advent.pdf"},
        "inistioge": {"2026-12-20": "https://inistiogeparish.ie/wp-content/uploads/2026/12/03.-Fourth-Sunday-of-Advent-20.12.26.pdf"},
        "ballycroy": {"2026-12-20": "https://www.mayo.ie/getmedia/1a/Ballycroy-News.pdf"},
        "burrishoole": {"2026-12-20": "https://www.mayo.ie/getmedia/2b/Burrishoole-20-12-2026.pdf"},
        "cooley": {"2026-12-20": "https://www.cooleyparish.ie/_files/ugd/d68c2c_b37d1c96b2c84feeac05d37358a7f4ba.pdf"}}}))
    monkeypatch.setattr(last_look, "WHERE_FOUND", file)


def test_a_website_is_asked_for_its_own_names_only(known):
    names = last_look.own_names("cloyne", "cloyneparish.com", T)
    assert names[0] == "https://cloyneparish.com/wp-content/uploads/2026/12/Newsletter-27th-December-2026-The-Holy-Family.pdf"      # the Sunday's own name goes on too
    assert last_look.own_names("cloyne", "www.cloyneparish.com", T) == names
    assert last_look.own_names("cooley", "cooleyparish.ie", T) == last_look.own_names("nobody", "nobody.ie", T) == last_look.own_names("cooley", "cloyneparish.com", T) == []
    assert last_look.own_names("inistioge", "inistiogeparish.ie", T) == []                                                                       # "03.-Fourth-Sunday-of-Advent": nobody can tell what comes next


def test_a_neighbours_paper_on_the_same_website_is_not_asked_for(known, tmp_path, monkeypatch):
    """mayo.ie has the papers of thirteen parishes: Ballycroy would have been given Burrishoole's (found by the reviewer, 25/12/2026)."""
    import asyncio
    monkeypatch.setattr(replay, "_fetch_sunday_pdf_bytes", lambda url: b"%PDF-1.4 the paper of " + url.encode())
    site = "https://www.mayo.ie/parish/ballycroy/"
    assert last_look.own_names("ballycroy", "www.mayo.ie", T) == [] and last_look.own_names("burrishoole", "www.mayo.ie", T)[0].endswith("/Burrishoole-27-12-2026.pdf")
    assert asyncio.run(replay._try_sunday_upload_pdf(site, tmp_path / "ballycroy.pdf", T)) is None and not (tmp_path / "ballycroy.pdf").exists()
    assert not any("Burrishoole" in c.url for c in replay._brain_candidates("", site, T, "ballycroy"))
    assert asyncio.run(replay._try_sunday_upload_pdf(site, tmp_path / "burrishoole.pdf", T))[0].endswith("/Burrishoole-27-12-2026.pdf")


def test_no_names_of_other_websites_are_tried(known, tmp_path, monkeypatch):
    import asyncio
    asked = []
    monkeypatch.setattr(replay, "_fetch_sunday_pdf_bytes", lambda url: asked.append(url))
    for key, site in (("inistioge", "https://inistiogeparish.ie/newsletter/"), ("cooley", "https://www.cooleyparish.ie/"), ("cloyne", "https://cloyneparish.com/")):
        assert asyncio.run(replay._try_sunday_upload_pdf(site, tmp_path / f"{key}.pdf", T)) is None
    assert asked and all(url.startswith("https://cloyneparish.com/") for url in asked)
    page = '<a href="/files/Newsletter-27-December-2026.pdf">Newsletter</a>'
    offered = [c.url for c in replay._brain_candidates(page, "https://inistiogeparish.ie/newsletter/", T, "inistioge")]
    assert "https://inistiogeparish.ie/files/Newsletter-27-December-2026.pdf" in offered and not any("/wp-content/uploads/" in url or "/pdf/" in url for url in offered)
    assert any("Holy-Family" in c.url for c in replay._brain_candidates("", "https://cloyneparish.com/", T, "cloyne"))


@pytest.mark.parametrize("page, wordpress", [('<link href="https://p.ie/wp-content/themes/a.css"><a href="/x">x</a>', True), ('<script src="https://static.parastorage.com/a.js"></script>', False)])
def test_only_wordpress_is_asked_for_the_list_of_wordpress(tmp_path, page, wordpress):
    """Wix answered it with "Checking your request", and Cooley, Cavan, Downpatrick's neighbours and others were left alone for the rest of the run."""
    asked = []

    def fetch(url, cap):
        asked.append(url)
        return (200, "text/html", page.encode(), url) if url == "https://p.ie/" else (404, "", b"", url)
    assert discover_this_week_file("https://p.ie/", T, tmp_path / "a.pdf", fetch=fetch) is None
    assert any("wp-json" in url for url in asked) is wordpress


def test_a_start_page_that_is_too_slow_does_not_hide_the_list(known, tmp_path):
    asked = []

    def fetch(url, cap):
        asked.append(url)
        raise TimeoutError(url)
    for site, wordpress in (("https://cloyneparish.com/", True), ("https://www.cooleyparish.ie/", False)):
        asked.clear()
        assert discover_this_week_file(site, T, tmp_path / "a.pdf", fetch=fetch) is None
        assert any("wp-json" in url for url in asked) is wordpress


def test_a_feast_at_the_head_is_no_other_parish(monkeypatch):
    """Downpatrick's Christmas newsletter was refused: "The Nativity of the Lord" stands at its head, and a parish of the diocese is called Nativity."""
    others = parish_identity.other_parish_names("stpatricksdownpatrick", "Down & Connor Diocese", {"downpatrick", "st patricks downpatrick"})
    assert "nativity" not in others and "corpus christi" not in others and len(others) > 40


def test_a_newsletter_with_its_own_marks_is_not_refused_for_a_name_at_its_head(tmp_path, monkeypatch):
    file = tmp_path / "a.pdf"
    file.write_bytes(b"%PDF")
    monkeypatch.setattr("harvester.bulletin_freshness.read_pdf_page_texts", lambda *a, **k: ["PARISH OF BALLYCASTLE Christmas Masses in our churches and the visiting priests of the area. " * 3])
    monkeypatch.setattr(parish_identity, "verdict_for_guard", lambda *a: ("refuse", {"other_in_masthead": {"term": "ballycastle", "parishes": ["ballycastleparish"]}}))
    paper = SimpleNamespace(key="stpatricksdownpatrick", display_name="Downpatrick", status="ok", file_path=file, url="https://stpatricksdownpatrick.com/a.pdf")
    for whose, refused in ((paper_marks.OURS, False), (paper_marks.UNKNOWN, True), (paper_marks.ANOTHERS, True)):
        monkeypatch.setattr(paper_marks, "whose", lambda *a, whose=whose, **k: whose)
        assert bool(parish_identity.guard_results([paper])[0]) is refused


def test_a_paper_that_names_this_weekend_goes_before_one_without_a_date():
    """Sutton: the Christmas timetable stood in for the 27th and beat the newsletter of Saturday the 26th."""
    site, last = "https://www.stfintansparish.ie/s/", "https://www.stfintansparish.ie/s/Newsletter-49-19th-December.pdf"
    timetable, new, old = site + "Christmas-Timetable-2026_V1.pdf", site + "Newsletter-50-26th-December.pdf", last

    def ranked(*urls):
        return [url for _, url in replay._score_http_scrape_pdf_hrefs(list(urls), T, previous_url=last)]
    assert ranked(timetable, new) == [new]
    assert timetable in ranked(timetable, old)  # nothing of this weekend yet: as before
    # The Mass times of this weekend are not the newsletter; the file without a date may be.
    assert max(replay._score_http_scrape_pdf_hrefs([site + "christmas-newsletter.pdf", site + "Christmas-Mass-Times-26th-December.pdf"], T, previous_url=last))[1] == site + "christmas-newsletter.pdf"
    for name, before, called in (("27Dec26.pdf", "20Dec26.pdf", True), ("St-Mary-27-12-26.pdf", "St-Mary-20-12-26.pdf", True), ("Carol-Service-26th-December.pdf", "St-Mary-20-12-26.pdf", False),
                                 ("Christmas-Mass-Times-26th-December.pdf", None, False), ("Parish_Bulletin_27th.pdf", None, True)):
        assert replay._called_as_the_newsletter(site + name, "", before and site + before) is called, name
    assert replay._called_as_the_newsletter(site + "Holy-Family-26th.pdf", "Newsletter 26th December", last)


def test_a_long_or_small_paper_with_the_parishs_own_marks_is_its_newsletter(tmp_path, monkeypatch):
    """Balbriggan's Christmas number has five pages and "December 26th/27th" at its head: "Too many pages: 5 (max 4)". Frank: up to 16 pages are allowed."""
    from reportlab.pdfgen import canvas

    from harvester import fetcher

    sunday = target_sunday()

    def pdf(name, pages, head="Balbriggan Parish", words="Masses and Confessions this weekend, lotto, envelopes, anniversaries, baptism"):
        c = canvas.Canvas(str(tmp_path / name))
        for n in range(pages):
            for line, text in enumerate((head, f"Balrothery Balscadden Fr McNamara page {n}", words, f"Vigil Mass on Saturday {sunday - timedelta(days=1):%d %B}")):
                c.drawString(50, 800 - 20 * line, text)
            c.showPage()
        c.save()
        return tmp_path / name
    monkeypatch.setattr(paper_marks, "known", lambda *a: {"balbriggan": frozenset("abcdef")})
    monkeypatch.setattr(paper_marks, "whose", lambda text, key, *a: paper_marks.OURS if key == "balbriggan" and "Balrothery" in text else paper_marks.UNKNOWN)
    monkeypatch.setattr(fetcher, "MIN_PDF_BYTES", 10)
    five, book = pdf("balbriggan.pdf", 5), pdf("book.pdf", 17)
    assert fetcher._is_real_pdf(five, "balbriggan") and not fetcher._is_real_pdf(five, "swords") and not fetcher._is_real_pdf(book, "balbriggan")
    assert fetcher._is_real_pdf(five, "balbriggan", min_bytes=50_000_000) and not fetcher._is_real_pdf(five, "swords", min_bytes=50_000_000)       # 18 KB are enough for a page of typed text
    # A parish's other long papers have its marks as well (found by the reviewer): its accounts, a magazine, the newsletter of a month ago.
    assert not paper_marks.is_its_newsletter(pdf("a.pdf", 12, head="Balbriggan Parish Annual Financial Report 2025"), "balbriggan")
    assert not paper_marks.is_its_newsletter(pdf("b.pdf", 12, words="Income and spending of the parish"), "balbriggan")
    assert not paper_marks.is_its_newsletter(five, "balbriggan", sunday + timedelta(days=35)) and paper_marks.is_its_newsletter(five, "balbriggan", sunday)
    replay._verify_bulletin_pdf(five)
    assert five.is_file()
    with pytest.raises(ValueError, match="Too many pages"):
        replay._verify_bulletin_pdf(book)


def test_a_missing_file_is_asked_for_once(tmp_path, monkeypatch):
    """Downpatrick was asked for a hundred files in a minute that nobody ever put up, three times over."""
    import asyncio
    from urllib.error import HTTPError

    from harvester import not_there
    asked = []

    def opened(request, **_):
        asked.append(request.full_url)
        raise HTTPError(request.full_url, 404, "Not Found", {}, __import__("io").BytesIO(b"<html>Not Found</html>"))
    monkeypatch.setattr(replay, "_urlopen_ipv4", opened)
    monkeypatch.setattr(replay, "_PAUSE_BETWEEN_TRIES_S", 0)
    for _ in range(3):
        assert asyncio.run(replay._try_predicted_dated_pdf("https://d.ie/wp-content/uploads/2026/12/20-December-2026.pdf", tmp_path / "d.pdf", T, weeks_back=0)) is None
    assert "https://d.ie/wp-content/uploads/2026/12/27-December-2026.pdf" in asked and len(asked) == len(set(asked)) < 8
    assert not any(url.endswith((".jpg", ".jpeg", ".png")) for url in asked)
    not_there.forget()
    asyncio.run(replay._try_predicted_dated_pdf("https://d.ie/scan/20-December-2026.jpg", tmp_path / "d.pdf", T, weeks_back=0))
    assert "https://d.ie/scan/27-December-2026.jpg" in asked


def test_a_file_without_a_date_is_no_stand_in_where_the_newsletters_are_dated(tmp_path, monkeypatch):
    """Enniskillen's sheet of Mass times, St Colmcille's "Holy-Week.pdf" in November and a St Patrick's Day newsletter in December were published because they were new on the page."""
    file = tmp_path / "where_found.json"
    trail = {day: f"https://m.com/pdf/{day[8:]}{day[5:7]}{day[2:4]}.pdf" for day in ("2026-11-08", "2026-11-15", "2026-11-22", "2026-11-29", "2026-12-13", "2026-12-20")}
    file.write_text(json.dumps({"parishes": {"enniskillen": trail | {"2026-12-06": "https://m.com/pdf/ParishMassTimes.pdf"}, "scans": {day: f"https://s.ie/{n}.pdf" for n, day in enumerate(trail)},
                                             "new": dict(list(trail.items())[:3])}}))
    monkeypatch.setattr(last_look, "WHERE_FOUND", file)
    monkeypatch.setattr(last_look, "trails", lambda path=file: json.loads(file.read_text())["parishes"])
    assert [last_look.always_dated(key) for key in ("enniskillen", "scans", "new", "nobody")] == [True, False, False, False]
    sheet, last = "https://m.com/pdf/ParishMassTimes.pdf", "https://m.com/pdf/201226.pdf"
    assert replay._score_http_scrape_pdf_hrefs([sheet, last], T, previous_url=last, always_dated=True) == [(date(2026, 12, 20), last)]
    assert (T, sheet) in replay._score_http_scrape_pdf_hrefs([sheet, last], T, previous_url=last)                                   # a parish that calls its scans anything: as before
