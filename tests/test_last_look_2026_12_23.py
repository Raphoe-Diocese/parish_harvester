"""A second way in for a parish that came back empty (harvester/last_look.py). On 23/12/2026 the harvest, asked again for the newsletters
of 20/12 that we have, found 429 of 495: the parishes' own instructions break one by one, and nothing took over."""
import json
from datetime import date
from pathlib import Path

import pytest
from reportlab.pdfgen import canvas

from harvester import keep_this_week, last_look
from harvester.fetcher import FetchResult, ParishEntry

W, T = date(2026, 12, 20), date(2026, 12, 27)
NEWS = ["Parish office hours and the names of our priests", "The crib stays up until Candlemas and the choir sings again",
        "Lotto numbers drawn were four eleven nineteen twenty nobody won", "Collections last weekend came to a good sum and many thanks to all",
        "Please pray for the sick of the parish and for everybody who minds them at home", "The hall committee meets after Mass and all are welcome to come",
        "Readers and ministers are asked to look at the new list in the sacristy",
        "Weekday Masses as usual, Confessions after the Vigil, Rosary and Adoration on the first Friday of the month"]


def _pdf(path, *lines):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(path))
    for n, line in enumerate([*lines, *NEWS]):
        c.drawString(50, 780 - 18 * n, line)
    c.save()
    return path


@pytest.fixture
def web(tmp_path):
    """A website in a dictionary: address -> bytes, a page, or a status."""
    site, asked = {}, []

    def get(url, cap=0):
        asked.append(url)
        got = site.get(url, 404)
        if isinstance(got, int):
            return got, "", b"", url
        return 200, "application/pdf" if isinstance(got, bytes) else "application/json" if got.startswith("[") else "text/html", got if isinstance(got, bytes) else got.encode(), url
    return site, asked, get


this = lambda tmp_path, *lines: _pdf(tmp_path / "made/this.pdf", "27th December 2026", "Feast of the Holy Family", *lines).read_bytes()  # noqa: E731
old = lambda tmp_path: _pdf(tmp_path / "made/old.pdf", "20th December 2026", "Fourth Sunday of Advent").read_bytes()  # noqa: E731


@pytest.mark.parametrize("was, will", [
    ("https://a.ie/wp-content/uploads/2026/12/20th-December-2026.pdf", "https://a.ie/wp-content/uploads/2026/12/27th-December-2026.pdf"),
    ("https://a.ie/wp-content/uploads/2026/12/December-20th-2026-1.pdf", "https://a.ie/wp-content/uploads/2026/12/December-27th-2026.pdf"),
    ("https://a.ie/pdf/201226.pdf", "https://a.ie/pdf/271226.pdf"), ("https://a.ie/20.12.2026.pdf", "https://a.ie/27.12.2026.pdf"),
    ("https://a.ie/2026-12-20.pdf", "https://a.ie/2026-12-27.pdf"), ("https://a.ie/x/20261220.pdf", "https://a.ie/x/20261227.pdf"),
    ("https://a.ie/Bulletin_20th_December_2026%5B2026-12-20%5D.pdf", "https://a.ie/Bulletin_27th_December_2026%5B2026-12-27%5D.pdf"),
    ("https://a.ie/NEWSLETTER%2020TH%20DEC%202026.pdf", "https://a.ie/NEWSLETTER%2027TH%20DEC%202026.pdf"),
    ("https://a.ie/notes_wk51_-_17.12.26.pdf", "https://a.ie/notes_wk52_-_24.12.26.pdf"),
])
def test_the_next_address(was, will):
    assert will in last_look.next_addresses(was, W, T)


def test_the_next_address_over_new_year_and_what_cannot_be_guessed():
    assert "https://a.ie/uploads/2026/12/3rd-January-2027.pdf" in last_look.next_addresses("https://a.ie/uploads/2026/12/27th-December-2026.pdf", T, date(2027, 1, 3))
    assert "https://a.ie/uploads/2027/01/3rd-January-2027.pdf" in last_look.next_addresses("https://a.ie/uploads/2026/12/27th-December-2026.pdf", T, date(2027, 1, 3))
    assert last_look.next_addresses("https://a.ie/current-newsletter/", W, T) == []
    assert last_look.next_addresses("https://a.ie/uploads/2026/12/Fourth-Sunday-of-Advent.pdf", W, T) == []
    assert last_look.next_addresses("https://a.ie/1st-November-2026.pdf", W, T) == []      # not the paper of that week


def test_the_paper_stands_where_the_last_one_stood(tmp_path, web):
    site, asked, get = web
    site["https://a.ie/pdf/271226.pdf"] = this(tmp_path)
    look = last_look.find(T, {"2026-12-20": "https://a.ie/pdf/201226.pdf"}, ["https://a.ie/"], tmp_path / "a.pdf", get=get)
    assert look.file and look.url == "https://a.ie/pdf/271226.pdf" and look.why == "this Sunday's date is printed on it" and len(asked) == 1


@pytest.mark.parametrize("page", [
    '<a href="/files/x9.pdf">Newsletter 27th December</a>', '<a href="/files/x9.pdf">Holy Family 27/12/2026</a>',
    '<a href="/files/x9.pdf">This week\'s newsletter</a>', '<iframe src="/viewer/?file=%2Ffiles%2Fx9.pdf"></iframe><h2>Newsletter</h2>',
    '<script>{"pdf":"https:\\/\\/a.ie\\/files\\/x9.pdf"}</script>'])
def test_its_own_pages_are_read(tmp_path, web, page):
    site, asked, get = web
    site.update({"https://a.ie/": '<a href="/newsletters/">Newsletters</a><a href="/policy.pdf">Safeguarding policy</a>', "https://a.ie/newsletters/": f"<html>{page}</html>",
                 "https://a.ie/files/x9.pdf": this(tmp_path), "https://a.ie/policy.pdf": this(tmp_path)})
    look = last_look.find(T, {}, ["https://a.ie/"], tmp_path / "a.pdf", get=get)
    assert look.url == "https://a.ie/files/x9.pdf" and "https://a.ie/policy.pdf" not in asked


def test_wordpress_tells_what_was_put_up(tmp_path, web):
    site, asked, get = web
    site["https://a.ie/"] = "<html>Welcome</html>"
    site["https://a.ie/wp-json/wp/v2/media?per_page=40&orderby=date&order=desc&_fields=source_url,title,date"] = json.dumps([
        {"source_url": "https://a.ie/u/Bunch-of-flowers.jpg", "title": {"rendered": "flowers"}, "date": "2026-12-26T10:00:00"},
        {"source_url": "https://a.ie/u/notes-b.pdf", "title": {"rendered": "notes b"}, "date": "2026-12-26T10:00:00"}])
    site["https://a.ie/u/notes-b.pdf"] = this(tmp_path)
    look = last_look.find(T, {"2026-12-20": "https://a.ie/u/notes-7.pdf"}, ["https://a.ie/"], tmp_path / "a.pdf", get=get)
    assert look.url == "https://a.ie/u/notes-b.pdf" and "https://a.ie/u/Bunch-of-flowers.jpg" not in asked


def test_a_paper_without_proof_is_not_taken(tmp_path, web):
    site, _, get = web
    site.update({"https://a.ie/": '<a href="/n.pdf">Newsletter</a><a href="/m.pdf">Latest newsletter</a>', "https://a.ie/n.pdf": _pdf(tmp_path / "n.pdf", "Mass times", "Sunday 10am").read_bytes(),
                 "https://a.ie/m.pdf": old(tmp_path)})
    look = last_look.find(T, {}, ["https://a.ie/"], tmp_path / "a.pdf", get=get)
    assert look.file is None and not look.url


def test_a_website_that_refuses_us_is_left_alone(tmp_path, web):
    site, asked, get = web
    site["https://a.ie/"] = 403
    look = last_look.find(T, {"2026-12-20": "https://a.ie/pdf/201226.pdf"}, ["https://a.ie/", "https://a.ie/news/"], tmp_path / "a.pdf", get=get)
    assert look.file is None and asked[-1] == "https://a.ie/"
    site["https://a.ie/"] = "<html><title>Just a moment...</title>captcha</html>"
    asked.clear()
    last_look.find(T, {}, ["https://a.ie/", "https://a.ie/news/"], tmp_path / "a.pdf", get=get)
    assert asked == ["https://a.ie/"]


def test_on_a_website_of_many_parishes_it_must_read_like_this_ones(tmp_path, web):
    site, _, get = web
    ours, another = _pdf(tmp_path / "ours.pdf", "20th December 2026"), tmp_path / "x.pdf"
    c = canvas.Canvas(str(another))
    for n in range(30):
        c.drawString(50, 800 - 20 * n, ["27th December 2026", "Holy Family"][n] if n < 2 else f"word{n}a word{n}b word{n}c word{n}d other text here")
    c.save()
    site["https://diocese.ie/up/2026/12/December-27th-2026.pdf"] = another.read_bytes()
    trail = {"2026-12-20": "https://diocese.ie/up/2026/12/December-20th-2026.pdf"}
    assert last_look.find(T, trail, [], tmp_path / "a.pdf", own=False, last=ours, get=get).file is None
    site["https://diocese.ie/up/2026/12/December-27th-2026.pdf"] = this(tmp_path)
    assert last_look.find(T, trail, [], tmp_path / "a.pdf", own=False, last=ours, get=get).file


def test_only_an_empty_place_is_filled_and_ours_is_known(tmp_path, web, monkeypatch):
    site, _, get = web
    ours = _pdf(tmp_path / "docs/x/b.pdf", "20th December 2026", "Fourth Sunday of Advent")
    status = tmp_path / "status.json"
    status.write_text(json.dumps({"parishes": {"b": {"outcome": "ok", "last_pdf_sha256": __import__("hashlib").sha256(ours.read_bytes()).hexdigest()}}}))
    monkeypatch.setattr(last_look, "trails", lambda *a: {k: {"2026-12-20": f"https://{k}.ie/pdf/201226.pdf"} for k in "abcd"})
    for k in "acd":
        site[f"https://{k}.ie/pdf/271226.pdf"] = this(tmp_path)
    site["https://b.ie/"] = '<a href="/pdf/201226.pdf">Newsletter</a>'
    site["https://b.ie/pdf/201226.pdf"] = ours.read_bytes()
    entries = [ParishEntry(key=k, display_name=k.upper(), pattern="F", content_type="pdf", example_url=f"https://{k}.ie/", bulletin_page=f"https://{k}.ie/", all_urls=[]) for k in "abcd"]
    good = _pdf(tmp_path / "good.pdf", "27th December 2026", "The Holy Family")
    results = [FetchResult(key="a", display_name="A", status="error", url="", error="Total timeout exceeded"), FetchResult(key="b", display_name="B", status="error", url="", error="x"),
               FetchResult(key="c", display_name="C", status="ok", url="https://c.ie/good.pdf", file_path=good),
               FetchResult(key="d", display_name="D", status="ok", url="https://d.ie/newsletter.pdf", file_path=_pdf(tmp_path / "late.pdf", "13th December 2026", "Third Sunday of Advent"))]
    took = last_look.last_look(results, entries, T, tmp_path / "raw", get=get, published_root=tmp_path / "docs", status_path=status)
    assert list(took) == ["a", "d"] and results[0].status == "ok" and results[0].url == "https://a.ie/pdf/271226.pdf" and results[0].file_path.is_file()
    assert results[2].url == "https://c.ie/good.pdf"
    assert results[3].url == "https://d.ie/pdf/271226.pdf"   # what it had would have been refused at the last gate (Kimmage Manor)
    assert results[1].status == "error" and keep_this_week._is_that_paper({}, ours, results[1].refused_path)   # still the newest there: the Christmas rule weighs it


def test_where_it_stood_is_remembered_for_ten_sundays(tmp_path):
    path = tmp_path / "where.json"
    row = lambda url, **more: {"outcome": "ok", "last_pdf_week": "2026-12-27", "url": url, **more}  # noqa: E731
    path.write_text(json.dumps({"parishes": {"a": {f"2026-10-{d:02d}": "x" for d in range(1, 11)}}}))
    status = {"target_date": "2026-12-27", "parishes": {"a": row("https://a.ie/1.pdf"), "b": row("https://b.ie/1.pdf", outcome="failed"), "c": row("https://c.ie/1.pdf", last_pdf_week="2026-12-20"),
                                                        "d": row("https://d.ie/1.pdf", diagnosis={"source": "also_for_this_sunday"})}}
    assert last_look.remember(status, path) == 1
    known = last_look.trails(path)
    assert set(known) == {"a"} and len(known["a"]) == 10 and known["a"]["2026-12-27"] == "https://a.ie/1.pdf" and "2026-10-01" not in known["a"]
    assert last_look.remember(status, path) == 0


def test_a_newsletter_that_is_a_web_page_is_printed(tmp_path, web, monkeypatch):
    """Stamullen, Moycarkey, Terryglass: the newsletter is a page of the website, not a file."""
    site, _, get = web
    site["https://a.ie/"] = '<a href="/newsletter-27th-december-2026/">Newsletter 27th December 2026</a><a href="/newsletter-20th-december-2026/">Newsletter 20th December</a>'
    site["https://a.ie/newsletter-27th-december-2026/"] = "<html>Newsletter 27th December</html>"
    monkeypatch.setattr(last_look, "trails", lambda *a: {"a": {"2026-12-20": "https://a.ie/newsletter-20th-december-2026/"}})
    entries = [ParishEntry(key="a", display_name="A", pattern="F", content_type="pdf", example_url="https://a.ie/", bulletin_page="https://a.ie/", all_urls=[])]
    asked = []

    def print_pages(jobs, words=("27th December 2026", "Holy Family")):
        asked.extend(url for _, url, _ in jobs)
        for _, _, file in jobs:
            _pdf(file, *words)
        return {entry.key for entry, _, _ in jobs}
    for printer, taken in ((print_pages, ["a"]), (lambda jobs: print_pages(jobs, ("Sunday 20th December 2026",)), []), (lambda jobs: set(), []), (None, [])):
        results = [FetchResult(key="a", display_name="A", status="error", url="", error="x")]
        assert list(last_look.last_look(results, entries, T, tmp_path / "raw", print_pages=printer, get=get, published_root=tmp_path, status_path=tmp_path / "none.json")) == taken
        assert (results[0].status == "ok") == bool(taken)
    assert asked == ["https://a.ie/newsletter-27th-december-2026/"] * 2


def test_a_newsletter_in_pictures_comes_with_all_its_pages(tmp_path, web, monkeypatch):
    """Ballymote's stood on the site as its second page alone."""
    import io

    from PIL import Image

    def picture(shade):
        out = io.BytesIO()
        Image.new("L", (900, 1200), shade).save(out, "JPEG")
        return out.getvalue()
    monkeypatch.setattr(keep_this_week, "_read_picture", lambda pdf: "Parish newsletter Sunday 27th December Mass 10am " + " ".join(NEWS))
    monkeypatch.setattr(keep_this_week, "picture_without_a_newsletter", lambda pdf: False)
    site, _, get = web
    names = ["27th-December-2026_page-0002.jpg", "27th-December-2026_page-0001.jpg", "27th-December-2026_page-0001-300x212.jpg"]
    site["https://a.ie/"] = "".join(f'<a href="/u/{name}">Newsletter</a>' for name in names)
    site.update({f"https://a.ie/u/{name}": picture(150 + n) for n, name in enumerate(names)})
    look = last_look.find(T, {}, ["https://a.ie/"], tmp_path / "a.pdf", get=get)
    assert look.url == "https://a.ie/u/27th-December-2026_page-0001.jpg" and last_look._pages(look.file) == 2
    assert last_look.page_series("https://a.ie/december 27th 2026 newsletter p2.jpg", {"https://a.ie/december 27th 2026 newsletter p1.jpg"})[0].endswith("p1.jpg")
    assert last_look.page_series("https://a.ie/Newsletter-27-12-26.pdf", {"https://a.ie/Newsletter-27-12-26.pdf"}) == ["https://a.ie/Newsletter-27-12-26.pdf"]


@pytest.mark.parametrize("lines, address, taken", [
    (("Weekday Masses", "Saturday 5th December 7pm", "Sunday 6th December 11am", "Tuesday 8th December"), "Islandeady-27-12-2026.pdf", False),    # an old paper under a new name
    (("25th October 2026", "Thirtieth Sunday in Ordinary Time"), "Weekly-27-12-2026.pdf", False),
    (("Our Masses", "Saturday 26th 7pm", "Sunday 27th 10am", "Friday 1st January 11am"), "Newsletter-27-12-2026.pdf", True),
    (("Our Masses", "Saturday 26th 7pm", "Sunday 27th 10am", "Friday 1st January 11am"), "x7.pdf", False),                                        # is it a newsletter at all?
    (("Our Newsletter", "Saturday 26th 7pm", "Sunday 27th 10am", "Friday 1st January 11am"), "x7.pdf", True),                                     # its days say enough
    (("Our Masses", "Sunday 20th 10am", "Friday 25th", "Saturday 26th 7pm", "Sunday 27th 10am", "Friday 1st January"), "x7.pdf", False),          # last Sunday's, that looks ahead
    (("Forbidden", "You don't have permission to access this resource"), "december-27th-2026.pdf", False)])
def test_what_counts_as_proof(tmp_path, lines, address, taken):
    paper = _pdf(tmp_path / "p.pdf", *lines)
    assert bool(last_look.proof(paper, f"https://a.ie/{address}", T, None, "", True)) == taken


def test_a_date_that_we_made_up_ourselves_proves_nothing(tmp_path, monkeypatch):
    """Charleville and Three Patrons hand over an old paper whatever name is asked for."""
    from PIL import Image
    from reportlab.lib.utils import ImageReader

    scan = tmp_path / "s.pdf"
    c = canvas.Canvas(str(scan))
    c.drawImage(ImageReader(Image.new("L", (900, 1200), 200)), 0, 0, 595, 842)
    c.save()
    monkeypatch.setattr(keep_this_week, "_read_picture", lambda pdf: "Parish newsletter Masses Sunday 27th December 10am " + " ".join(NEWS))
    asked = lambda url, **k: bool(last_look.proof(scan, url, T, None, "", True, **k))  # noqa: E731
    assert not asked("https://a.ie/download/27th-december-2026/?id=6247", named=False)
    assert asked("https://a.ie/uploads/2026/12/27th-December-2026.jpg")


@pytest.mark.parametrize("address, was", [
    ("https://www.mayo.ie/getmedia/2a5a340e/Ballycroy-20-12-2026.pdf", "https://www.mayo.ie/getmedia/2a5a340e/Ballycroy-27-12-2026.pdf"),
    ("https://charlevilleparish.ie/download/20th-december-2026/?id=6247", "https://charlevilleparish.ie/download/27th-december-2026/?id=6247")])
def test_a_website_that_takes_any_name_is_not_believed(tmp_path, monkeypatch, address, was):
    """mayo.ie (nine parishes), charlevilleparish.ie, threepatrons.org and Newtowncashel's pictures: the old paper, whatever name is asked for."""
    scan = _pdf(tmp_path / "made/undated.pdf", "Mass Sunday 10am", "Sunday 27th December").read_bytes()
    host, asked = address.split("/")[2], []

    def get(url, cap=0):
        asked.append(url)
        return (200, "application/pdf", scan, url) if host in url and url.count("/") > 3 else (404, "", b"", url)
    look = last_look.find(T, {"2026-12-20": address}, [f"https://{host}/"], tmp_path / "a.pdf", get=get)
    assert look.file is None and was in asked and len([url for url in asked if "27" in url]) <= 3     # and it is not asked fourteen times
    dated = _pdf(tmp_path / "made/dated.pdf", "27th December 2026").read_bytes()                        # the paper says it itself
    look = last_look.find(T, {"2026-12-20": address}, [], tmp_path / "b.pdf", get=lambda url, cap=0: (200, "application/pdf", dated, url))
    assert look.why == "this Sunday's date is printed on it"


@pytest.mark.parametrize("sunday, taken", [("Third Sunday in Advent", False), ("Fourth Sunday of Advent. Next week: the Holy Family", False),
                                           ("The Holy Family of Jesus, Mary and Joseph", True), ("Our Masses", True)])
def test_the_church_sunday_on_it(tmp_path, sunday, taken):
    """Ballycroy's and Newtowncashel's papers of 13 December came back as 20 December's."""
    paper = _pdf(tmp_path / "p.pdf", sunday, "Mass Sunday 27th December 10am")
    assert bool(last_look.proof(paper, "https://a.ie/Newsletter-27-12-2026.pdf", T, None, "", True)) == taken


def test_a_diocese_website_needs_a_paper_to_compare_with(tmp_path):
    """Eight Kerry parishes were given one paper, "20.12.2026.pdf"."""
    assert not last_look.proof(_pdf(tmp_path / "p.pdf", "27th December 2026"), "https://www.dioceseofkerry.ie/up/2026/12/27.12.2026.pdf", T, None, "", False)
    named = _pdf(tmp_path / "q.pdf", "MOYVANE PARISH NEWSLETTER", "27th December 2026")
    assert last_look.proof(named, "https://www.dioceseofkerry.ie/up/27.12.26.pdf", T, None, "", False, parish="Moyvane")
    assert not last_look.proof(named, "https://www.dioceseofkerry.ie/up/27.12.26.pdf", T, None, "", False, parish="Sneem")
    plain = _pdf(tmp_path / "r.pdf", "27th December 2026")                                                  # Edenderry-20th-Dec-2026-A3.pdf
    assert last_look.proof(plain, "https://www.dioceseofkerry.ie/up/Sneem-27.12.26.pdf", T, None, "", False, parish="Sneem")
    assert not last_look.proof(plain, "https://www.dioceseofkerry.ie/up/Sneem-27.12.26.pdf", T, None, "", False, parish="Moyvane")


@pytest.mark.parametrize("words", [["Please wait while your", "request is being verified..."], ["The requested page could not be found.", "Privacy Policy"], ["Newsletters", "Not Found"],
                                   ["Home Main Menu Parish Bulletin Churches Parish Schools Parish Groups Community Groups", "The above stained glass window is over the main doorway"]])
def test_a_web_page_without_a_newsletter_on_it(tmp_path, words):
    """Printed in the practice of 23/12/2026 under the newsletter's own address: Monaleen, Kildress, Caherdavin, Termonfechin, Kilskyre."""
    c = canvas.Canvas(str(tmp_path / "p.pdf"))
    for n, line in enumerate(words):
        c.drawString(50, 780 - 18 * n, line)
    c.save()
    assert not last_look.proof(tmp_path / "p.pdf", "https://a.ie/newsletter-27th-december-2026/", T, None, "", True, "Newsletter 27th December 2026")


def test_the_log_tells_what_was_asked(tmp_path, web, monkeypatch, capsys):
    site, asked, get = web
    entry = ParishEntry(key="a", display_name="A", pattern="F", content_type="pdf", bulletin_page="https://a.ie/", example_url="https://a.ie/")
    monkeypatch.setattr(last_look, "trails", lambda: {"a": {"2026-12-20": "https://a.ie/20.12.2026.pdf"}})
    site["https://a.ie/27.12.2026.pdf"] = _pdf(tmp_path / "made/x.pdf", "20th December 2026", "Fourth Sunday of Advent").read_bytes()
    results = [FetchResult(key="a", display_name="A", status="error", url="", error="x")]
    assert last_look.last_look(results, [entry], T, tmp_path / "raw", get=get, published_root=tmp_path, status_path=tmp_path / "none.json") == {}
    told = capsys.readouterr().out
    assert "a: nothing for this Sunday" in told and "x 404" in told and "not proved: https://a.ie/27.12.2026.pdf" in told


def test_a_sheet_on_the_never_list_does_not_hide_the_parishs_own_page(tmp_path):
    """Assumption, Ballyfermot: the scanner kept offering the diocese's "look" sheet, and the parish's own newsletter page was never asked."""
    from harvester.discovery_fallback import eligible_discovery_url

    row = {"parish": "a", "verdict": "candidate_verified_masthead", "issue_date": "2026-12-27", "file_kind": "pdf"}
    look, news = ("https://assumptionballyfermot.ie/assets/uploads/files/look-27-dec-2026.pdf", "https://assumptionballyfermot.ie/uploads/newsletter-27-dec-2026.pdf")
    ledger = tmp_path / "l.json"
    ask = lambda *urls: (ledger.write_text(json.dumps({"target_date": "2026-12-27", "rows": [{**row, "document_url": url} for url in urls]})),  # noqa: E731
                         eligible_discovery_url("a", T, ["https://assumptionballyfermot.ie/"], ledger_path=ledger))[1]
    assert ask(look) is None and ask(news) == news and ask(news, look) == news


def test_one_website_with_the_papers_of_several_parishes(tmp_path, web, monkeypatch):
    """westcorkparishes.ie has five, clonfertgalway.ie twelve: a neighbour's newsletter is as wrong as an old one."""
    at = lambda name, day: f"https://westcorkparishes.ie/n/{name}-{day}.pdf"  # noqa: E731
    known = {name.lower(): {"2026-12-20": at(name, "20-12-2026")} for name in ("Rath", "Skib", "Augh")} | {"one": {"2026-12-20": "https://one.ie/20-12-2026.pdf"}}
    assert last_look.neighbours(known) == {"westcorkparishes.ie": {"rath": "rath#", "skib": "skib#", "augh": "augh#"}}
    assert last_look.neighbours({"a": {"2026-12-20": "https://c.ie/x.pdf"}, "b": {"2026-12-20": "https://c.ie/x.pdf"}}) == {}   # one paper for both
    monkeypatch.setattr(last_look, "trails", lambda: known)
    site, asked, get = web
    site["https://westcorkparishes.ie/"] = "".join(f'<a href="/n/{name}-27-12-2026.pdf">Newsletter 27th December</a>' for name in ("Skib", "Augh", "Rath"))
    site[at("Skib", "27-12-2026")] = site[at("Augh", "27-12-2026")] = this(tmp_path)
    entry = ParishEntry(key="rath", display_name="Rath & The Islands", pattern="F", content_type="pdf", bulletin_page="https://westcorkparishes.ie/", example_url="https://westcorkparishes.ie/")

    def look(folder):
        results = [FetchResult(key="rath", display_name="Rath & The Islands", status="error", url="", error="x")]
        last_look.last_look(results, [entry], T, tmp_path / folder, get=get, published_root=tmp_path, status_path=tmp_path / "none.json")
        return results[0].url
    assert look("a") == ""                                   # only the neighbours' papers are up
    site[at("Rath", "27-12-2026")] = this(tmp_path)
    assert look("b") == at("Rath", "27-12-2026")
    assert not last_look.says_whose("newsletter#sunday#") and last_look.says_whose("wgh#")


def test_a_diocese_website_is_not_searched(tmp_path, web):
    """Terryglass, 23/12/2026: its own website was down, and the diocese's leaflets of 2018 were looked through instead."""
    site, asked, get = web
    there = "https://www.killaloediocese.ie"
    site.update({f"{there}/parish/terryglass/": '<a href="/newsletters/">Newsletters</a><a href="/up/27-december-2026.pdf">Newsletter 27th December</a>',
                 f"{there}/newsletters/": '<a href="/x.pdf">Newsletter</a>', f"{there}/up/27-december-2026.pdf": this(tmp_path), f"{there}/x.pdf": this(tmp_path)})
    look = last_look.find(T, {"2026-12-20": "https://www.terryglass.com/20th-december-2026/"}, ["https://www.terryglass.com/", f"{there}/parish/terryglass/"],
                          tmp_path / "a.pdf", parish="Terryglass", get=get)
    assert look.file is None and not [url for url in asked if "wp-json" in url and "killaloe" in url or url.endswith(("/newsletters/", "/x.pdf"))]
    site[f"{there}/up/27-december-2026.pdf"] = _pdf(tmp_path / "made/t.pdf", "TERRYGLASS PARISH NEWSLETTER", "27th December 2026").read_bytes()
    assert last_look.find(T, {}, [f"{there}/parish/terryglass/"], tmp_path / "b.pdf", own=False, parish="Terryglass", get=get).file
    page = lambda url: bool(last_look._PARISH_PAGE.search(url))  # noqa: E731
    assert page("https://waterfordlismore.ie/parishes/?parishID=32") and page("https://www.mayo.ie/en-ie/parish-newsletters/kilvine") and not page("https://www.dioceseofmeath.ie/map-of-parishes")


def test_a_page_cannot_hold_up_the_harvest():
    """The referee of 23/12/2026: six background pictures in a stylesheet kept the reader of links busy for minutes."""
    import time

    nasty = "".join(f"url(https://p.ie/wp-content/uploads/2026/11/bg{n}.jpg){{x:y}}" for n in range(400)) + "https:\\/\\/a.ie\\/b" * 5000 + '<a href="x">' * 5000
    began = time.monotonic()
    last_look.links_on(nasty, "https://p.ie/")
    assert time.monotonic() - began < 5


@pytest.mark.parametrize("lines", [
    ["Carol Concert", "Tuesday 22nd December 2026 at 8pm", "Tickets at the door and all proceeds go to the roof of the parish hall"],
    ["A Christmas message from the Bishop", "24th December 2026", "Dear friends in Christ, at Christmas we remember all those who are far from home"],
    ["Parish Newsletter", "3rd January 2027", "Mass Saturday 2nd January 7pm", "Mass Sunday 3rd January 11am", "Monday 4th January 10am"]])
def test_a_poster_a_message_or_next_sundays_paper(tmp_path, lines):
    filler = ["The choir has practised since the middle of October under the direction of our organist and visiting musicians from the college",
              "Mulled wine and mince pies are served in the community centre afterwards thanks to local shops who gave so generously again",
              "Parking is behind the school and stewards will show you where there is room for wheelchairs and prams near the side door"]
    paper = _pdf(tmp_path / "p.pdf", *lines) if "2027" in lines[1] else None
    if paper is None:
        c = canvas.Canvas(str(paper := tmp_path / "p.pdf"))
        for n, line in enumerate([*lines, *filler]):
            c.drawString(20, 780 - 18 * n, line)
        c.save()
    assert not last_look.proof(paper, "https://a.ie/uploads/x7.pdf", T, None, "", True, "Newsletter")


def test_a_neighbour_that_missed_a_week_is_still_a_neighbour():
    """mayo.ie carries ten parishes, and hardly one of them every week: Bonniconlon's paper was taken for Attymass."""
    at = "https://straide.ie/n/{}.pdf".format
    known = {"attymass": {"2026-12-13": at("Attymass-13-12-2026")}, "bonniconlon": {"2026-12-20": at("Bonniconlon-20-12-2026")}}
    assert last_look.neighbours(known) == {"straide.ie": {"attymass": "attymass#", "bonniconlon": "bonniconlon#"}}


@pytest.mark.parametrize("words, url, day", [
    ("19 December 2026 to 11 January 2027", "https://www.killanninparish.ie/node/134", T), ("12 to 20 December 2026", "https://www.killanninparish.ie/node/133", W),
    ("", "https://cityquayparish.com/newsletter/newsletter-the-holy-family", T), ("", "https://cityquayparish.com/newsletter/newsletter-fourth-sunday-in-advent", W),
    ("Sunday 27th December", "https://a.ie/x", T), ("27 Dec Fourth Sunday of Advent - 20th December 2026", "https://sjparish.ie/n", W), ("Read more", "https://a.ie/x", None)])
def test_the_sunday_that_a_link_names(words, url, day):
    """Links as they stood on the parishes' own pages on 23/12/2026."""
    assert (last_look.day_named(words, T, url) or last_look.day_named(url.rsplit("/", 1)[-1], T, url)) == day


def test_a_download_button_and_a_page_before_loose_files(tmp_path, web):
    """St Matthew's, Ballyfermot keeps its paper behind a button of WordPress Download Manager; Assumption's own page of this Sunday stood
    beside a "Christmas Day Message" and a "Sunday Message"."""
    site, asked, get = web
    site.update({"https://a.ie/": '<a href="/download/parish-notes-27th-december-26/">Icon</a>',
                 "https://a.ie/download/parish-notes-27th-december-26/": '<a class="wpdm" href="#" data-downloadurl="https://a.ie/download/parish-notes-27th-december-26/?wpdmdl=31&amp;refresh=6b">Download</a>',
                 "https://a.ie/download/parish-notes-27th-december-26/?wpdmdl=31&refresh=6b": this(tmp_path)})
    look = last_look.find(T, {}, ["https://a.ie/"], tmp_path / "a.pdf", get=get)
    assert look.file and "wpdmdl=31" in look.url
    site.update({"https://b.ie/newsletters/": '<a href="/files/christmas-day-message.pdf">Christmas Day Message</a><a href="/newsletter/feast-of-the-holy-family-27th-december-2026/">Open this week\'s newsletter</a>',
                 "https://b.ie/newsletter/feast-of-the-holy-family-27th-december-2026/": "<p>Parish newsletter. Masses Sunday 27th December 10am, Monday 28th 9am. Confessions, rosary, anniversaries, the collection.</p>", "https://b.ie/files/christmas-day-message.pdf": this(tmp_path)})
    look = last_look.find(T, {}, ["https://b.ie/newsletters/"], tmp_path / "b.pdf", get=get)
    assert look.page.endswith("holy-family-27th-december-2026/") and "https://b.ie/files/christmas-day-message.pdf" not in asked


def test_the_list_at_the_address_that_never_changes(tmp_path, web):
    """Creggan's list of bulletins was opened as "last week's address", found to be no paper, and never gone through."""
    site, asked, get = web
    listing = "https://a.ie/bulletins"
    site.update({listing: '<a href="https://files.leadconnectorhq.com/1/merged27thdec.pdf">Sunday 27th December</a>', "https://files.leadconnectorhq.com/1/merged27thdec.pdf": this(tmp_path)})
    look = last_look.find(T, {"2026-12-20": listing, "2026-12-13": listing}, [listing, "https://a.ie/"], tmp_path / "a.pdf", get=get)
    assert look.file and look.url.endswith("merged27thdec.pdf") and asked.count(listing) == 1


def test_a_file_that_the_parish_keeps_somewhere_else(tmp_path, web):
    """Its own page links to Google Drive or Squarespace: the paper is its own. A link to another parish's or a diocese's website is not."""
    site, asked, get = web
    for n, (kept, elsewhere, taken) in enumerate([("https://files.leadconnectorhq.com/x.pdf", frozenset(), True), ("https://drive.google.com/uc?export=download&id=1UzdvLEfNnuLoGkUyVqfBmL031L8PI", frozenset(), True),
                                                  ("https://falcarraghparish.blogspot.com/x.pdf", frozenset(), True), ("https://falcarraghparish.blogspot.com/y.pdf", frozenset({"falcarraghparish.blogspot.com"}), False),
                                                  ("https://sacredheart.blogspot.com/x.pdf", frozenset(), False), ("https://d3x8.cloudfront.net/live/Uploads/403/NewsLetter/6228cfa2-dead-beef.pdf", frozenset(), True),
                                                  # the referee's: neighbours that we may never have heard of
                                                  ("https://bunbeg-parish.ie/Bunbeg-Newsletter-27-12-2026.pdf", frozenset(), False), ("https://www.mayo.ie/Bonniconlon-27-12-2026.pdf", frozenset(), False),
                                                  ("https://clonfertgalway.ie/mervue-27-12-2026.pdf", frozenset(), False), ("https://www.dublindiocese.ie/x.pdf", frozenset(), False),
                                                  ("https://www.killaladiocese.org/Falcarragh-Diocese-Newsletter-27-12-2026.pdf", frozenset(), False)]):
        site.update({"https://a.ie/": f'<a href="{kept}">Newsletter Sunday 27th December</a>', kept: this(tmp_path)})
        assert bool(last_look.find(T, {}, ["https://a.ie/"], tmp_path / f"{n}.pdf", elsewhere=elsewhere, parish="Falcarragh", get=get).file) == taken, kept


@pytest.mark.parametrize("parish, words", [("Holy Family", "Holy Family Parish Newsletter"), ("Holy Family", "Newsletter - Holy Family"), ("Clonmel", "Church of the Holy Family Newsletter"),
                                           ("Christ the King", "Christ the King Parish newsletter")])
def test_a_parish_that_is_named_for_a_feast(tmp_path, parish, words):
    """27/12/2026 is the feast of the Holy Family: thirteen parishes carry such a name every week, and many a church."""
    assert last_look.day_named(words, T, parish=parish) is None
    paper = _pdf(tmp_path / "p.pdf", words, "Third Sunday of Advent", "Masses Sunday 11am", "Friday 25th December Christmas Day Mass 10am")
    assert not last_look.proof(paper, "https://a.ie/x7.pdf", T, None, "", True, words, parish=parish)
    paper = _pdf(tmp_path / "q.pdf", words, "Masses Sunday 27th December 11am", "Monday 28th December 10am", "Friday 1st January 11am")
    assert last_look.proof(paper, "https://a.ie/x7.pdf", T, None, "", True, words, parish=parish)
    assert last_look.day_named("Newsletter for the feast of the Holy Family", T, parish="Falcarragh") == T


@pytest.mark.parametrize("name, lines", [
    ("dues.pdf", ["Christmas Dues and Envelope Returns 2026", "22nd December", "Mass offering collection envelopes baptism anniversary"]),
    ("x7.pdf", ["Carol Service", "Tuesday 22nd December 2026", "after the 7pm Mass, with the Christmas lotto draw and a collection"]),
    ("newsletter.pdf", ["A message from the Bishop", "24th December 2026", "At Mass this Sunday and at every vigil we pray for you"])])
def test_a_date_of_the_week_alone_does_not_make_a_newsletter(tmp_path, name, lines):
    assert not last_look.proof(_pdf(tmp_path / "p.pdf", *lines), f"https://a.ie/{name}", T, None, "", True, "Newsletter")


def test_a_page_that_only_promises_the_newsletter(tmp_path, web):
    site, asked, get = web
    site.update({"https://a.ie/newsletters/": '<a href="/newsletter-27th-december-2026/">Newsletter 27th December 2026</a><a href="/files/newsletter.pdf">Download</a>',
                 "https://a.ie/newsletter-27th-december-2026/": "<p>The newsletter will be here shortly.</p>", "https://a.ie/files/newsletter.pdf": this(tmp_path)})
    look = last_look.find(T, {}, ["https://a.ie/newsletters/"], tmp_path / "a.pdf", get=get)
    assert look.file and look.url.endswith("/files/newsletter.pdf")


def test_links_are_meant_from_the_base_address():
    """Malahide's list stands at /newsletters/, its links are meant from the front page: fourteen addresses that do not exist were asked for."""
    body = '<head><base href="https://www.malahideparish.ie/"></head><a href="_webedit/Newsletter%2027th%20December%202026.pdf">December 27th 2026</a>'
    assert last_look.links_on(body, "https://www.malahideparish.ie/newsletters/")[0][0] == "https://www.malahideparish.ie/_webedit/Newsletter%2027th%20December%202026.pdf"


def test_waiting_for_the_reader_does_not_cost_a_parish_its_time(tmp_path, web, monkeypatch):
    import time

    site, asked, get = web
    site.update({"https://a.ie/": '<a href="/1.pdf">Newsletter</a><a href="/2.pdf">Newsletter 27th December</a>', "https://a.ie/1.pdf": this(tmp_path), "https://a.ie/2.pdf": this(tmp_path)})
    slow = iter([0.6, 0.0])
    monkeypatch.setattr(last_look, "proof", lambda *a, **k: time.sleep(wait) or ("proved" if not wait else "") if (wait := next(slow)) is not None else "")
    assert last_look.find(T, {}, ["https://a.ie/"], tmp_path / "a.pdf", get=get, seconds=0.5).why == "proved"


def test_a_name_that_says_something_else(tmp_path):
    """Clonmellon's newsletter is called Missalette every week, and there is an "icon" in Bonniconlon."""
    paper = _pdf(tmp_path / "p.pdf", "27th December 2026")
    ask = lambda name, before="": bool(last_look.proof(paper, f"https://a.ie/{name}", T, None, before, True, "Newsletter"))  # noqa: E731
    assert not ask("Missalette-27122026.pdf") and ask("Missalette-27122026.pdf", "https://a.ie/Missalette-20122026.pdf")
    assert ask("Bonniconlon-27-12-2026.pdf") and not ask("Christmas-Envelopes-27-12-2026.pdf")


def test_the_leaflet_with_the_readings_is_not_the_newsletter(tmp_path):
    paper = _pdf(tmp_path / "p.pdf", "27th December 2026", "The Holy Family", "Concordat cum originali: Archbishop of Armagh")
    assert not last_look.proof(paper, "https://a.ie/holy-family-27-december-2026-1-doc.pdf", T, None, "", True, "Newsletter")


def test_a_proven_paper_is_not_lost_for_its_address(tmp_path, web, monkeypatch):
    """Slane: "fourth-sunday-of-advent-christmas-19th-december-2026-to-1st-january-2027" was read as a paper of 1 January."""
    site, _, get = web
    monkeypatch.setattr(last_look, "trails", lambda: {"sl": {"2026-12-20": "https://sl.ie/advent.pdf"}})
    page = "https://sl.ie/holy-family-26th-december-2026-to-8th-january-2027.pdf"
    site.update({"https://sl.ie/": f'<a href="{page}">Newsletter</a>', page: _pdf(tmp_path / "made/s.pdf", "Parish Newsletter", "Masses this week", "Sunday 27th 11am", "Monday 28th 10am", "Friday 1st 11am").read_bytes()})
    entry = ParishEntry(key="sl", display_name="Sl", pattern="F", content_type="pdf", bulletin_page="https://sl.ie/", example_url="https://sl.ie/")
    results = [FetchResult(key="sl", display_name="Sl", status="error", url="", error="x")]
    assert last_look.last_look(results, [entry], T, tmp_path / "raw", get=get, published_root=tmp_path, status_path=tmp_path / "none.json")
    assert results[0].status == "ok" and results[0].url == page + "?bulletin_date=2026-12-27"


def test_a_newsletters_own_page_is_printed_as_it_stands(tmp_path, monkeypatch):
    """Kilskyre's and Kilcummin's pages were left again by a click on "the current bulletin", and Stamullen's was thrown away for its length."""
    import asyncio

    from harvester import fetcher, html_capture

    asked = {}

    class Page:
        url = "https://a.ie/n"

        async def goto(self, *a, **k): ...
        async def wait_for_load_state(self, *a, **k): ...
        async def new_page(self):
            return self

        async def close(self): ...

    async def window(browser):
        return Page()

    async def capture(page, dest, target, *, print_pdf, verify_pdf, wait_ms, skip_listing_nav):
        asked["nothing clicked"] = skip_listing_nav
        c = canvas.Canvas(str(dest))
        for n in range(6):
            c.drawString(50, 700, "word " * 60 + str(n))
            c.showPage()
        c.save()
        verify_pdf(dest)
        return True, "content"
    monkeypatch.setattr(fetcher, "new_harvester_context", window)
    monkeypatch.setattr(html_capture, "capture_html_page_as_pdf", capture)
    monkeypatch.setattr(fetcher, "capture_html_page_as_pdf", capture, raising=False)
    monkeypatch.setattr(fetcher, "HTML_RENDER_MIN_BYTES", 500)
    entry = ParishEntry(key="a", display_name="A", pattern="F", content_type="pdf", bulletin_page="", example_url="")
    take = lambda own: asyncio.run(fetcher._try_force_html_to_pdf(entry, "https://a.ie/n", tmp_path / "a.pdf", None, T, {}, its_own_page=own))  # noqa: E731
    assert take(True) and asked == {"nothing clicked": True}
    assert take(False) is None and asked == {"nothing clicked": False}          # six pages of a list are still too many


def test_where_the_parishs_page_at_the_diocese_leads_to(tmp_path, web):
    """Sacred Heart, Galway has a blog, and only its page on the diocese's website leads there."""
    site, asked, get = web
    there, blog = "https://clonfertgalway.ie/parish/sacred-heart/", "https://sacredheart.blogspot.com/27-december.pdf"
    site.update({there: f'<a href="{blog}">Newsletter Sunday 27th December</a><a href="/up/notice.pdf">Newsletter Sunday 27th December</a>', blog: 404, "https://clonfertgalway.ie/up/notice.pdf": this(tmp_path)})
    assert last_look.find(T, {}, [there], tmp_path / "a.pdf", own=False, parish="Sacred Heart", get=get).file is None      # the diocese's own paper
    site[blog] = this(tmp_path)
    assert last_look.find(T, {}, [there], tmp_path / "b.pdf", own=False, parish="Sacred Heart", get=get).url == blog


def test_a_parish_with_a_page_at_the_diocese_and_a_blog_of_its_own(tmp_path, web, monkeypatch):
    """Sacred Heart, Galway: the diocese's website has the papers of seventeen other parishes, its own blog has not."""
    site, asked, get = web
    others = {"clonfertgalway.ie": {"ballinasloe#", "eyrecourt#"}}
    site.update({"https://sacredheart.blogspot.com/": '<a href="/27-december.pdf">Mass intentions Sunday 27th December</a>', "https://sacredheart.blogspot.com/27-december.pdf": this(tmp_path)})
    look = last_look.find(T, {}, ["https://sacredheart.blogspot.com/", "https://clonfertgalway.ie/parish/sacred-heart/"], tmp_path / "a.pdf", others=others, parish="Sacred Heart", get=get)
    assert look.file and look.url.endswith("27-december.pdf")


def test_an_older_post_at_the_foot_of_the_page(tmp_path):
    """Stamullen's page ends in "Older: Third Sunday of Advent"."""
    paper = tmp_path / "p.pdf"
    c = canvas.Canvas(str(paper))
    lines = ["Christmas Liturgies", "Sunday 27th 11am", "Monday 28th 10am", *NEWS, *NEWS, "Older: Fourth Sunday of Advent"]
    for n, line in enumerate(lines):
        c.drawString(50, 800 - 18 * n, line)
    c.save()
    words = "Holy Family - 27th December 2026 newsletter"
    assert last_look.proof(paper, "https://sjparish.ie/newsletter/holy-family/", T, None, "", True, words, named=False)
    assert not last_look.proof(_pdf(tmp_path / "q.pdf", "Fourth Sunday of Advent", *lines[:-1]), "https://sjparish.ie/newsletter/holy-family/", T, None, "", True, words, named=False)


@pytest.mark.parametrize("address", ["https://bunbegparish.weebly.com/27-12-2026.pdf", "https://bunbegparish.wordpress.com/wp-content/uploads/27-12-2026.pdf",
                                     "https://static.wixstatic.com/ugd/a46a59_174ccb44f1644170a97b.pdf", "https://drive.google.com/uc?export=download&id=1UzdvLEfNnuLoGkUyVqfBmL031L8PI",
                                     "https://a.ie/files/Bunbeg-Parish-Newsletter-27-12-2026.pdf"])
def test_a_neighbours_newsletter_wherever_it_is_kept(tmp_path, web, address):
    """The referee's third round: Falcarragh's page has "Our neighbours: Bunbeg Parish Newsletter", kept at Wix, Weebly or on Falcarragh's own website."""
    site, asked, get = web
    lines = ["Masses for the week and all our intentions", "Sunday 27th December 2026 11am", "Monday 28th December 10am", "Friday 1st January 2027 11am", "Newsletter notices: baptism, wedding, lotto, collection, "
             "envelopes, choir, confession, rosary, adoration, novena, eucharistic ministers and readers, parish office and priest on duty, anniversaries, recently deceased, bingo, cemetery, "
             "offertory, pilgrimage to Lourdes and Knock, school enrolment, family carers, credit union draw, accord marriage care, Trocaire boxes, volunteers for the hall committee meeting"]
    for n, (head, words, last, taken) in enumerate([("Bunbeg Parish Newsletter", "Our neighbours: Bunbeg Parish Newsletter 27th December", None, False),
                                                    ("Falcarragh Parish Newsletter", "Bunbeg and Falcarragh Parish Newsletter 27th December", None, True),
                                                    ("Newsletter", "Bunbeg Parish Newsletter 27th December", "Falcarragh Parish Newsletter", True)]):     # reads like last week's of this parish
        site.clear()
        site.update({"https://a.ie/": f'<a href="{address}">{words}</a>', address: _pdf(tmp_path / f"paper{n}.pdf", head, *lines).read_bytes()})
        before = _pdf(tmp_path / f"last{n}.pdf", last, *[line.replace("27th", "20th").replace("28th", "21st") for line in lines]) if last else None
        assert bool(last_look.find(T, {}, ["https://a.ie/"], tmp_path / f"{n}.pdf", last=before, parish="Falcarragh", get=get).file) == taken, (address, words)


@pytest.mark.parametrize("words, parish, another", [
    ("Bunbeg Parish Newsletter", "Falcarragh", True), ("bunbegparish", "Falcarragh", True), ("Falcarragh Newsletter 27th December", "Falcarragh", False),
    ("Download this week's Newsletter (PDF)", "Falcarragh", False), ("/ugd/a46a59_174ccb44f1644170a97b.pdf", "Falcarragh", False), ("stmarysnavan /wp-content/uploads/27-12.docx", "Navan", False),
    ("Raheen", "Mungret - Crecora - Raheen", False), ("Welcome newsletter, Pentecost", "Falcarragh", False), ("/document/d/1AbC-dEfGh_ijKlMnOpQrStU/export", "Falcarragh", False), ("An Cheathrú Rua", "An Cheathrú Rua", False), ("Feast of the Holy Family - 27th December 2026", "Straide", False)])
def test_whose_name_it_is(words, parish, another):
    assert last_look.says_another(words, parish) == another


def test_the_head_of_a_parish_newsletter_may_name_its_diocese():
    assert last_look.names_parish("Falcarragh Newsletter, Diocese of Raphoe 27th December 2026", "Falcarragh")
    assert not last_look.names_parish("Killala-Diocese-Newsletter-27-12-2026.pdf", "Killala") and not last_look.names_parish("Newsletter of the Diocese of Killala", "Killala")


def test_an_address_that_asks_for_proof_of_a_human_is_not_remembered(tmp_path):
    """Blakestown, Coolock, Drumcondra, Huntstown, Oughterard and Rathfarnham stood in the list with such an address."""
    row = {"outcome": "ok", "last_pdf_week": "2026-12-27"}
    status = {"target_date": "2026-12-27", "parishes": {"a": {**row, "url": "https://a.ie/.well-known/sgcaptcha/?r=%2F&y=ipr:4"}, "b": {**row, "url": "https://b.ie/27.pdf"}}}
    assert last_look.remember(status, tmp_path / "w.json") == 1 and list(last_look.trails(tmp_path / "w.json")) == ["b"]
    assert not any("captcha" in url for trail in last_look.trails().values() for url in trail.values())
