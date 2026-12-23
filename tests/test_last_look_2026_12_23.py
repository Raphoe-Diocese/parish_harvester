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
NEWS = ["Parish of Somewhere", "Parish office hours and the names of our priests", "The crib stays up until Candlemas and the choir sings again",
        "Lotto numbers drawn were four eleven nineteen twenty nobody won", "Collections last weekend came to a good sum and many thanks to all",
        "Please pray for the sick of the parish and for everybody who minds them at home", "The hall committee meets after Mass and all are welcome to come",
        "Readers and ministers are asked to look at the new list in the sacristy"]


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
    monkeypatch.setattr(last_look, "trails", lambda *a: {k: {"2026-12-20": f"https://{k}.ie/pdf/201226.pdf"} for k in "abc"})
    for k in "ac":
        site[f"https://{k}.ie/pdf/271226.pdf"] = this(tmp_path)
    site["https://b.ie/"] = '<a href="/pdf/201226.pdf">Newsletter</a>'
    site["https://b.ie/pdf/201226.pdf"] = ours.read_bytes()
    entries = [ParishEntry(key=k, display_name=k.upper(), pattern="F", content_type="pdf", example_url=f"https://{k}.ie/", bulletin_page=f"https://{k}.ie/", all_urls=[]) for k in "abc"]
    results = [FetchResult(key="a", display_name="A", status="error", url="", error="Total timeout exceeded"), FetchResult(key="b", display_name="B", status="error", url="", error="x"),
               FetchResult(key="c", display_name="C", status="ok", url="https://c.ie/good.pdf", file_path=ours)]
    took = last_look.last_look(results, entries, T, tmp_path / "raw", get=get, published_root=tmp_path / "docs", status_path=status)
    assert list(took) == ["a"] and results[0].status == "ok" and results[0].url == "https://a.ie/pdf/271226.pdf" and results[0].file_path.is_file()
    assert results[2].url == "https://c.ie/good.pdf"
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
