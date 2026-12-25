"""The practice for 27/12/2026 lost newsletters for no good reason: the harvest asked each website for files that only other websites have, and the
doorkeepers took it for a burglar; a feast at the head of a newsletter made it "another parish's"; a timetable without a date beat the newsletter itself."""
import json
import os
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


def _one_parish(tmp_path, monkeypatch, note: dict, page: str, brought: bytes, key="fossa", trail="https://f.ie/files/Fourth-Sunday-of-Advent-20-Dec.pdf", other_rows=None):
    """A harvest of one parish whose own instructions brought *brought*, the paper that we have; its page is *page*. What stands there after the second look."""
    from harvester import keep_this_week
    from harvester.bulletin_freshness import pdf_sha256
    from harvester.fetcher import FetchResult, ParishEntry

    monkeypatch.setattr(paper_marks, "whose", lambda *a, **k: paper_marks.OURS)
    where = tmp_path / "where_found.json"
    where.write_text(json.dumps({"parishes": {key: {"2026-12-20": trail}} | {k: {"2026-12-20": trail} for k in other_rows or ()}}))
    monkeypatch.setattr(last_look, "WHERE_FOUND", where)
    monkeypatch.setattr(last_look, "trails", lambda path=where: json.loads(where.read_text())["parishes"])
    file = tmp_path / "raw" / f"{key}.pdf"
    file.parent.mkdir()
    file.write_bytes(brought)
    status = tmp_path / "parish_status.json"
    status.write_text(json.dumps({"parishes": {key: {"outcome": "ok", "display_name": "Fossa", "url": trail, "last_pdf_week": "2026-12-20", "last_pdf_sha256": pdf_sha256(file)}} | (other_rows or {})}))
    keep_this_week.later_sundays_json(status).write_text(json.dumps({"2026-12-27": {key: {"sha256": pdf_sha256(file), "printed": "2026-12-20", "why": "Masses of Sunday 27/12/2026"} | note}}))
    monkeypatch.setattr(last_look, "_is_empty", lambda result, target: result.status != "ok")  # the last gate knows the paper of two Sundays by the real list
    asked = []

    def get(url, cap=0):
        asked.append(url)
        found = {"https://f.ie/": page.encode(), trail: brought}.get(url) or (NEW(tmp_path) if url.endswith("-26.27-Dec.-2026.pdf") else None)
        return (404, "", b"", url) if found is None else (200, "application/pdf" if found[:4] == b"%PDF" else "text/html", found, url)
    entry = ParishEntry(key=key, display_name="Fossa", pattern="F", content_type="pdf", bulletin_page="https://f.ie/", example_url="https://f.ie/")
    results = [FetchResult(key=key, display_name="Fossa", status="ok", url=trail, file_path=file, file_type="pdf")]
    took = last_look.last_look(results, [entry], T, tmp_path / "raw", get=get, published_root=tmp_path / "none", status_path=status)
    return took, results[0], asked


def _newsletter(path, *lines):
    from reportlab.pdfgen import canvas
    c = canvas.Canvas(str(path))
    for n, line in enumerate([*lines, "Parish office hours and the names of our priests", "The crib stays up until Candlemas and the choir sings again", "Lotto numbers drawn were four eleven nineteen twenty",
                              "Collections last weekend came to a good sum and many thanks", "Please pray for the sick of the parish and for everybody who minds them at home", "Readers and ministers are asked to look at the list",
                              "Weekday Masses as usual, Confessions after the Vigil, Rosary and Adoration on the first Friday of the month", "The hall committee meets after Mass and all are welcome to come along"]):
        c.drawString(50, 780 - 18 * n, line)
    c.save()
    return path.read_bytes()


def NEW(tmp_path):  # noqa: N802
    return _newsletter(tmp_path / "new.pdf", "27th December 2026", "The Holy Family of Jesus, Mary and Joseph")


@pytest.mark.parametrize("note, there, newer", [({}, True, True), ({}, False, False), ({"no_other": "Newsletter 20th & 27th December 2026"}, True, False)])
def test_last_sundays_paper_once_more_is_not_always_the_newest(tmp_path, monkeypatch, note, there, newer):
    """Fossa's own instructions look for "Sunday-of-" and brought the paper of the 20th once more, which gives the Masses of the 27th too: "it is still the newest one
    there". Beside it stood "The-Holy-Family-of-Jesus-Mary-and-Joseph-26.27-Dec.-2026.pdf"."""
    old = _newsletter(tmp_path / "old.pdf", "20th December 2026", "Fourth Sunday of Advent")
    page = '<a href="/files/Fourth-Sunday-of-Advent-20-Dec.pdf">Fourth Sunday</a>' + ('<a href="/files/The-Holy-Family-of-Jesus-Mary-and-Joseph-26.27-Dec.-2026.pdf">Holy Family</a>' if there else "")
    took, result, asked = _one_parish(tmp_path, monkeypatch, note, page, old)
    assert bool(took) is newer and result.status == "ok" and bool(asked) is not bool(note)
    assert result.url.endswith("The-Holy-Family-of-Jesus-Mary-and-Joseph-26.27-Dec.-2026.pdf" if newer else "Fourth-Sunday-of-Advent-20-Dec.pdf")
    assert result.file_path.read_bytes() == (tmp_path / ("new.pdf" if newer else "old.pdf")).read_bytes() and getattr(result, "refused_path", None) is None


def test_the_paper_of_the_other_church_on_the_website(tmp_path, monkeypatch):
    """St Peter's in Lurgan was given "27th-December-2026_St.Paul_.pdf", the newest on the list of both churches; ten parishes of Kerry had Ardfert's on 1 November."""
    file = tmp_path / "where_found.json"
    file.write_text(json.dumps({"parishes": {key: {"2026-12-20": f"https://lurganparish.com/n/{name}_Bulletin-20th-December-2026.pdf"} for key, name in (("peters", "St.Peter"), ("pauls", "St.Paul"))}}))
    monkeypatch.setattr(last_look, "WHERE_FOUND", file)
    rows = {"peters": {"display_name": "St Peter's Lurgan (Shankill)"}, "pauls": {"display_name": "St Paul\u2019s Lurgan (Shankill)"}, "far": {"display_name": "St Colman's"}}
    site, last = "https://www.lurganparish.com/n/", "https://lurganparish.com/n/St.Peter_Bulletin-20th-December-2026.pdf"
    for name, whose in (("27th-December-2026_St.Paul_.pdf", "St Paul\u2019s Lurgan (Shankill)"), ("27th-December-2026_St.Peter_.pdf", ""), ("BULLETIN-27-December-2026-one.pdf", ""),
                        ("Lurgan-27-December-2026.pdf", ""), ("St.Peter-and-St.Paul-27-December.pdf", ""), ("St.Colman-27-December.pdf", ""), ("27.pdf?bulletin_date=2026-12-27", "")):
        assert last_look.a_neighbours("peters", site + name, last, rows) == whose, name
    paul = site + "27th-December-2026_St.Paul_.pdf"
    assert last_look.a_neighbours("peters", paul, site + "2026.11.29-Bulletin-St.-Pauls.pdf", rows) == ""      # they had one paper together last time
    assert last_look.a_neighbours("peters", paul, "https://elsewhere.ie/a.pdf", rows) == last_look.a_neighbours("peters", paul, "", rows) == ""
    # Two parishes that had one newsletter last Sunday may have one again, called after either of them.
    both = {"beaumont": {"display_name": "Beaumont"}, "larkhill": {"display_name": "Larkhill"}}
    trail = {key: {"2026-12-20": "https://b.ie/n/20th-December.pdf"} for key in both}
    file.write_text(json.dumps({"parishes": trail}))
    os.utime(file, (1, 1))
    assert last_look.a_neighbours("larkhill", "https://b.ie/n/Beaumont-27th-December.pdf", "https://b.ie/n/20th-December.pdf", both) == ""
    file.write_text(json.dumps({"parishes": trail | {"beaumont": {"2026-12-20": "https://b.ie/n/Our-20th-December.pdf"}}}))
    os.utime(file, (2, 2))
    assert last_look.a_neighbours("larkhill", "https://b.ie/n/Beaumont-27th-December.pdf", "https://b.ie/n/20th-December.pdf", both) == "Beaumont"
    file.write_text(json.dumps({"parishes": {key: {"2026-12-20": f"https://lurganparish.com/n/{name}_Bulletin-20th-December-2026.pdf"} for key, name in (("peters", "St.Peter"), ("pauls", "St.Paul"))}}))
    os.utime(file, (3, 3))

    from harvester import keep_this_week
    from harvester.fetcher import FetchResult
    status = tmp_path / "parish_status.json"
    status.write_text(json.dumps({"parishes": rows | {"peters": rows["peters"] | {"url": last}}}))
    monkeypatch.setattr(paper_marks, "whose", lambda *a, **k: paper_marks.OURS)
    (tmp_path / "p.pdf").write_bytes(NEW(tmp_path))
    result = FetchResult(key="peters", display_name="St Peter's Lurgan (Shankill)", status="ok", url=paul, file_path=tmp_path / "p.pdf", file_type="pdf")
    refused = keep_this_week.refuse_other_documents([result], T, tmp_path / "none", status)
    assert result.is_stale and refused == {"peters": "it is called after St Paul\u2019s Lurgan (Shankill), a parish on the same website"}


def test_a_website_that_does_not_answer_gets_a_rest(monkeypatch):
    """Edgeworthstown's and Mohill's websites were down, and were asked 281 times all the same: Ardagh took 26 minutes instead of eight."""
    import ssl
    from urllib.error import HTTPError, URLError
    from urllib.request import Request

    from harvester import not_there
    asked, says, clock = [], {"is": URLError(TimeoutError("timed out"))}, {"now": 1000.0}

    class Opener:
        def open(self, request, timeout=None):
            asked.append(request.full_url)
            if isinstance(says["is"], Exception):
                raise says["is"]
            return says["is"]
    monkeypatch.setattr(replay, "build_opener", lambda *a: Opener())
    monkeypatch.setattr(not_there.time, "monotonic", lambda: clock["now"])

    def ask(times, site="https://www.edgeworthstownparish.ie/"):
        for n in range(times):
            try:
                replay._urlopen_ipv4(Request(f"{site}{n}.pdf"), timeout=1)
            except URLError:
                pass
        return len(asked)
    assert ask(40) == not_there.PATIENCE                                    # six times, and then a rest
    assert ask(1, "https://longfordparish.com/") == not_there.PATIENCE + 1  # the others are asked
    clock["now"] += not_there.REST + 1
    says["is"] = "the page"
    before = len(asked)
    assert ask(9) == before + 9                                             # it is back
    for refusal in (HTTPError("u", 404, "Not Found", {}, None), URLError(ssl.SSLError("certificate has expired"))):
        says["is"], before = refusal, len(asked)
        assert ask(9) == before + 9                                         # a refusal is an answer


def test_a_slow_website_is_not_a_silent_one(tmp_path):
    """The rest is for websites that never answer. mayo.ie, slow for one page in five, was given it too, and its next parishes were not asked at all (found by the reviewer)."""
    from harvester import not_there
    asked = []

    def get(url, cap=0):
        asked.append(url)
        if len(asked) % 3 == 0:
            raise TimeoutError(url)
        return 200, "text/html", b"<html><body>" + b"".join(b'<a href="/newsletter-%d-%d">newsletter</a>' % (len(asked), n) for n in range(4)) + b"</body></html>", url
    for n in range(30):
        last_look.find(T, {}, [f"https://www.mayo.ie/parish/{n}/"], tmp_path / f"{n}.pdf", get=get, pause=0)
    assert len(asked) // 3 > not_there.PATIENCE and {f"https://www.mayo.ie/parish/{n}/" for n in range(30)} <= set(asked)
    before = len(asked)
    last_look.find(T, {}, [f"https://dead.ie/{n}" for n in range(9)], tmp_path / "d.pdf", get=lambda url, cap=0: (_ for _ in ()).throw(TimeoutError(url)), pause=0)
    assert not_there.silent("https://dead.ie/") and len(asked) == before


def test_the_words_of_files_that_are_not_wanted_count(tmp_path, monkeypatch):
    """Some thirty parishes had them in their instructions, and nobody read them here: Loughlinstown's policy on social media and Laragh's Lenten programme were published three times each."""
    import asyncio
    page = b'<a href="/f/27th-December-2026_St.Paul_.pdf">St Paul</a><a href="/f/27th-December-2026_St.Peter_.pdf">St Peter</a><a href="/f/Newsletter-20th-December-2026.pdf">last</a>'
    monkeypatch.setattr(replay, "previous_harvest_url", lambda key: None)
    monkeypatch.setattr(replay, "_fetch_bytes_with_retries", lambda url, **k: (b"%PDF-1.4 " + url.encode() + b" " * 60_000, {"content-type": "application/pdf"}) if url.endswith(".pdf") else (page, {"content-type": "text/html"}))
    took = lambda *skip: asyncio.run(replay._try_http_scrape_newest_pdf("https://l.ie/newsletter/", tmp_path / "p.pdf", href_patterns=[".pdf"], target_date=T, href_skip_patterns=list(skip)))[0]  # noqa: E731
    assert took("paul").endswith("St.Peter_.pdf") and took("peter").endswith("St.Paul_.pdf")
    recipe = json.loads((replay.PARISHES_DIR / "recipes/dromore/lurganstpeters.json").read_text())
    assert recipe["site_type"] == "http_scrape_newest_pdf" and took(*recipe["href_skip_patterns"]).endswith("St.Peter_.pdf")
