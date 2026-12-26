"""The second way in learns what a day of looking by hand taught (25/12/2026): pictures without a date, frames in frames, slow websites, and
newsletters typed one under the other on a single page. The texts are made up; how the pages are built is as it stood on the parishes' websites."""
import io
import json
import shutil
import threading
import time
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pymupdf
import pytest

from harvester import last_look, not_there, paper_marks
from harvester.weekly_html_archive import write_weekly_html_issue

W, T = date(2026, 12, 20), date(2026, 12, 27)
RECIPES = Path(__file__).resolve().parent.parent / "parishes" / "recipes"
reads = pytest.mark.skipif(shutil.which("tesseract") is None, reason="needs the local reader")
NOTICES = ["Parish office hours and the names of our priests", "Weekday Masses as usual and Confessions after the Vigil Mass", "The choir sings again and the crib stays up until Candlemas",
           "Collections last weekend came to a good sum and many thanks to all", "Please pray for the sick of the parish and for those who mind them", "Lotto numbers drawn were four eleven nineteen and nobody won",
           "Readers and ministers are asked to look at the new list", "Rosary and Adoration on the first Friday of the month", "Baptism and marriage by appointment with the parish office"]
THIS = ["PARISH NEWSLETTER", "Sunday 27th December 2026", "Feast of the Holy Family", "Saturday 26th December 7pm", "Sunday 27th December 11am", "Monday 28th December 10am", "Friday 1st January 11am"]
LAST = ["PARISH NEWSLETTER", "20th December 2026, Fourth Sunday of Advent", "Masses 19/20 Dec. and 26/27 Dec. 2026", "Thursday 24th December 9pm", "Friday 25th December 11am", "Saturday 26th December 7pm", "Sunday 27th December 11am"]


def picture(lines, size=(1240, 1754), bars=0) -> bytes:
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("L", size, 255)
    draw, font = ImageDraw.Draw(image), ImageFont.load_default(size[0] // 38)
    for n, line in enumerate([*lines, *NOTICES]):
        draw.text((size[0] // 12, size[0] // 12 + n * size[0] // 20), line, fill=0, font=font)
    if bars:
        whole = Image.new("L", (size[0], size[1] + 2 * bars), 0)
        whole.paste(image, (0, bars))
        image = whole
    image.save(out := io.BytesIO(), "PNG")
    return out.getvalue()


@pytest.fixture(autouse=True)
def alone(monkeypatch):
    monkeypatch.setattr(paper_marks, "whose", lambda text, key, path=None: paper_marks.OURS)
    monkeypatch.setattr(last_look, "_WAITED_FOR", set())
    not_there.forget()
    yield
    not_there.forget()


@pytest.fixture
def web():
    site, asked = {}, []

    def get(url, cap=0):
        asked.append(url)
        got = site.get(url, 404)
        if isinstance(got, Exception):
            raise got
        if isinstance(got, int):
            return got, "", b"", url
        return 200, "text/html" if isinstance(got, str) else "image/png", got.encode() if isinstance(got, str) else got, url
    return site, asked, get


WIX = "https://static.wixstatic.com/media/"
wix = lambda name, n: f'<img src="{WIX}d80d0a_{n}~mv2.jpg/v1/fill/w_147,h_204,al_c,q_80,blur_2,enc_avif,quality_auto/{name}">'  # noqa: E731


@reads
def test_two_scans_without_a_date(tmp_path, web):
    """St Patrick's, Dundalk: "scann1.jpg" and "scann2.jpg" on /weekly-bulletin, small and blurred on the page. Only the second gives the days."""
    site, asked, get = web
    site.update({"https://d.ie/": '<a href="/weekly-bulletin">Weekly Bulletin</a><img src="/front.jpg">', "https://d.ie/weekly-bulletin": wix("scann1.jpg", 1) + wix("scann2.jpg", 2),
                 f"{WIX}d80d0a_1~mv2.jpg": picture(["Churches of the town", "A happy and holy Christmas to our parishioners"]), f"{WIX}d80d0a_2~mv2.jpg": picture(THIS)})
    look = last_look.find(T, {}, ["https://d.ie/"], tmp_path / "a.pdf", get=get)
    assert look.file and last_look._pages(look.file) == 2 and look.url == f"{WIX}d80d0a_1~mv2.jpg" and "https://d.ie/front.jpg" not in asked


@reads
def test_last_sundays_picture_is_not_this_sundays(tmp_path, web):
    """Kinnegad's of 20/12 prints "26/27 Dec. 2026" and passed for 27/12 until its head was looked at. Beside this Sunday's it is no second page."""
    site, asked, get = web
    site.update({"https://k.ie/newsletter": '<img src="/up/scan2.png"><img src="/up/scan1.png">', "https://k.ie/up/scan2.png": picture(LAST), "https://k.ie/up/scan1.png": picture(LAST)})
    assert last_look.find(T, {}, ["https://k.ie/newsletter"], tmp_path / "a.pdf", get=get).file is None
    site["https://k.ie/up/scan2.png"] = picture(THIS)
    look = last_look.find(T, {}, ["https://k.ie/newsletter"], tmp_path / "b.pdf", get=get)
    assert look.url == "https://k.ie/up/scan2.png" and last_look._pages(look.file) == 1


@reads
def test_a_screenshot_of_a_phone(tmp_path, web):
    """Ardboe: small, between black bars, on its only page; the newsletters before stood in the same folder."""
    site, asked, get = web
    site.update({"https://a.ie/": '<img src="_assets/media/59a6.png">', "https://a.ie/_assets/media/59a6.png": picture(THIS, (620, 877), 240)})
    look = last_look.find(T, {"2026-11-15": "https://a.my.canva.site/website/_assets/media/39d6.png"}, ["https://a.ie/"], tmp_path / "a.pdf", get=get)
    assert look.file
    asked.clear()
    assert last_look.find(T, {}, ["https://a.ie/"], tmp_path / "b.pdf", get=get).file is None and len(asked) == 1  # a picture on any page is not a newsletter


def test_no_time_is_left_for_reading(tmp_path, web):
    site, asked, get = web
    site["https://k.ie/newsletter"] = '<img src="/up/scan1.png">'
    last_look.find(T, {}, ["https://k.ie/newsletter"], tmp_path / "a.pdf", get=get, no_reading_after=time.monotonic() - 1)
    assert asked == ["https://k.ie/newsletter"]


@pytest.mark.parametrize("one, other, together", [
    ("scann1.jpg", "scann2.jpg", True), ("20th-1_orig.jpg", "20th-2_orig.jpg", True), ("image2-6.jpeg", "image1-14.jpeg", True), ("Glengoole_261220_001.jpg", "Glengoole_261220_002.jpg", True),
    ("13th-1_orig.jpg", "20th-1_orig.jpg", False), ("newsletter51.jpg", "newsletter52.jpg", False), ("crib.jpg", "scann2.jpg", False), ("scann1.jpg", "scann3.jpg", False)])
def test_pages_of_one_newsletter(one, other, together):
    assert last_look.next_page(one, other) == together


@pytest.mark.parametrize("shown, whole", [
    (f"{WIX}d80_6c~mv2.jpg/v1/fill/w_147,h_204,al_c/scann2.jpg", f"{WIX}d80_6c~mv2.jpg"), ("https://b.ie/wp-content/uploads/2026/12/image1-14.jpeg?w=1024", "https://b.ie/wp-content/uploads/2026/12/image1-14.jpeg"),
    ("https://i.ie/uploads/5/1/20th-2_orig.jpg", "https://i.ie/uploads/5/1/20th-2_orig.jpg")])
def test_the_picture_as_it_was_put_up(shown, whole):
    assert last_look._whole_picture(shown) == whole


def test_old_pictures_and_logos_are_not_fetched():
    links = [("https://k.ie/wp-content/uploads/2025/04/scan.jpg", ""), ("https://k.ie/logo.png", ""), ("https://k.ie/u/a-150x150.jpg", ""), ("https://k.ie/u/13th-December-2026.jpg", ""), ("https://k.ie/u/x9.jpg", "")]
    assert last_look.loose_pictures(links, T, True, set()) == [("https://k.ie/u/x9.jpg", "x9.jpg")]
    assert last_look.loose_pictures(links, T, False, set()) == []


def test_the_year_first():
    """Glengoole's picture of 27/12/2026 was read as one of 26/12/2027."""
    assert last_look.day_named("Glengoole_261227_001.jpg", T) == T and last_look.day_named("Glengoole_261220_001.jpg", T) == W
    assert last_look.day_named("Bulletin_271226.pdf", T) == T


def test_the_share_button_is_no_page(tmp_path, web):
    """ "?share=twitter" was answered with 403, and Ballymore & Drumraney's whole website was left alone from then on."""
    site, asked, get = web
    page = "https://b.ie/weekly-bulletin/"
    site.update({page: f'<a href="{page}?share=twitter&nb=1">Share</a><a href="https://b.ie/news.html">News</a>', "https://b.ie/news.html": "<p>news</p>"})
    last_look.find(T, {}, [page], tmp_path / "a.pdf", get=get)
    assert not any("share=" in url for url in asked) and "https://b.ie/news.html" in asked


def test_a_paper_in_a_frame_in_a_frame(tmp_path, web, monkeypatch):
    site, asked, get = web
    site.update({"https://s.ie/newsletter/": '<iframe src="https://www.youtube.com/embed/x"></iframe><iframe data-src="/box/one.html"></iframe>', "https://s.ie/box/one.html": '<iframe src="two.html"></iframe>',
                 "https://s.ie/box/two.html": '<iframe src="paper.pdf"></iframe>', "https://s.ie/box/paper.pdf": b"%PDF-"})
    monkeypatch.setattr(last_look, "_as_pdf", lambda blobs, dest: bool(dest.write_bytes(blobs[0])))
    monkeypatch.setattr(last_look, "proof", lambda *a, **k: "proved")
    assert last_look.find(T, {}, ["https://s.ie/newsletter/"], tmp_path / "a.pdf", get=get).url == "https://s.ie/box/paper.pdf"
    assert not any("youtube" in url for url in asked)


def test_a_slow_website_is_waited_for_once(tmp_path, web, monkeypatch):
    site, asked, get = web
    site["https://slow.ie/"] = TimeoutError("timed out")
    last_look.find(T, {}, ["https://slow.ie/", "https://slow.ie/newsletter/"], tmp_path / "a.pdf", get=get)
    assert asked == ["https://slow.ie/"]
    for _ in range(not_there.PATIENCE):  # the harvest's own hasty tries got no answer: one patient visit all the same, and no more in this run
        not_there.no_answer("https://quiet.ie/")
    for name in "ab":
        last_look.find(T, {}, ["https://quiet.ie/"], tmp_path / f"{name}.pdf", get=lambda url, cap=0: asked.append(url) or (_ for _ in ()).throw(ConnectionResetError()), pause=0)
    assert asked.count("https://quiet.ie/") == 2  # it hung up: the same page once more, but not for the next parish


def test_the_door_and_the_answer_have_their_own_patience(monkeypatch):
    class Slow(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            time.sleep(0.8)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"here at last")

        def log_message(self, *args):
            pass
    server = HTTPServer(("127.0.0.1", 0), Slow)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    monkeypatch.setattr(last_look, "TO_THE_DOOR", 0.3)
    try:
        address = f"http://127.0.0.1:{server.server_port}/"
        assert last_look.plain_get(address)[2] == b"here at last"
        monkeypatch.setattr(last_look, "AT_THE_DOOR", 0.2)
        with pytest.raises(TimeoutError):
            last_look.plain_get(address)
    finally:
        server.shutdown()


# ── Newsletters typed one under the other ───────────────────────────────

PAGES = {
    "ardagh/kiltubrid": """<nav><p>Home Contact</p></nav><div class="kn-head"><p class="kn-date">Kiltubrid Parish · 20th December 2026</p><h2>Fourth Sunday of Advent.</h2></div><h3>Mass Intentions</h3>
        <p>Sunday 27th December 2026 (Drumcong) 11.30 am</p><p>The crib is up.</p><section><h1>Sunday, 13th December 2026</h1></section><h1>Third Sunday of Advent</h1><p>Old sale of work</p>
        <h1>Sunday, 6th December 2026</h1><p>Older still</p><footer><p>Powered by</p></footer>""",
    "galway/lisdoonvarna": """<head><title>Newsletter Archive</title></head><nav><p>Home Contact</p></nav><h1>Newsletter</h1><p><strong>PARISH OF LISDOONVARNA, KILSHANNY, TOOVAHERA, DOOLIN.</strong></p><p>
        <strong>December 19/20, 2026</strong></p><p>Masses December 26/27, 2026: as usual</p><p>The crib is up. <strong>PARISH OF LISDOONVARNA, KILSHANNY, TOOVAHERA, DOOLIN.</strong></p><p>December 12/13,&nbsp;2026</p><p>Old sale of work</p>
        <p>PARISH OF LISDOONVARNA, KILSHANNY, TOOVAHERA, DOOLIN. October 31/November 1, 2026.</p><p>Older still</p><footer><p>Powered by</p></footer>"""}


@pytest.mark.parametrize("parish", PAGES)
def test_only_this_sundays_part_of_the_page(tmp_path, parish):
    opens = json.loads((RECIPES / f"{parish}.json").read_text(encoding="utf-8"))["weekly_html_archive"]["issue_start"]

    def words(day):
        if not write_weekly_html_issue(PAGES[parish], day, tmp_path / f"{day}.pdf", opens):
            return ""
        with pymupdf.open(tmp_path / f"{day}.pdf") as paper:
            return " ".join(page.get_text() for page in paper)
    new, old = words(W), words(date(2026, 12, 13))
    assert "The crib is up" in new and "Old sale" not in new and "Powered by" not in new and "Home Contact" not in new
    assert "Old sale" in old and "The crib is up" not in old and "Older still" not in old
    assert not words(T)  # last Sunday's gives the Masses of the 27th: that is not the newsletter of the 27th


@pytest.mark.parametrize("parish, giver", [("dublin/finglaswest", "rivermount"), ("meath/ballymore", "drumraney"), ("armagh/holyredeemer", "dundalkstpatricks"), ("armagh/dundalkholyfamily", "dundalkstpatricks")])
def test_one_newsletter_for_several_parishes(parish, giver):
    from harvester.parish_links import shared_newsletter

    assert shared_newsletter(*parish.split("/")) == giver


def test_a_paper_that_was_put_up_early_is_no_old_paper(tmp_path, web, monkeypatch):
    """Ballyboden's of 27/12/2026 was put up here on the 25th: the harvest of the 27th took it for "the same file as an earlier week"."""
    from harvester import keep_this_week

    site, asked, get = web
    site.update({"https://b.ie/newsletter/": '<a href="/n.pdf">Newsletter 27.12.2026</a>', "https://b.ie/n.pdf": b"%PDF-1.4 the very file"})
    monkeypatch.setattr(last_look, "proof", lambda *a, **k: "")
    monkeypatch.setattr(keep_this_week, "person_read_json", lambda *a: tmp_path / "read.json")
    ask = lambda name: last_look.find(T, {}, ["https://b.ie/newsletter/"], tmp_path / name, key="ballyboden", get=get, is_ours=lambda file: True).file  # noqa: E731
    assert ask("a.pdf") is None
    import hashlib
    (tmp_path / "read.json").write_text(json.dumps({"2026-12-27": {"ballyboden": {"sha256": hashlib.sha256(b"%PDF-1.4 the very file").hexdigest(), "why": "dated the 27th"}}}))
    assert ask("b.pdf")


# St Patrick's, Dundalk, second page: its days without a month, church by church, and one look ahead at the foot. Names made up.
LIST_OF_MASSES = ["ST PATRICK'S", "Sat 19th 6.00pm: Ann Example", "Sun 20th 9.00am: Joe Sample", "Mon 21st 10.00am: Example Family", "Tues 22nd 10.00am:", "Wed 23rd 10.00am:", "Thurs 24th 10.00am: Pat Sample",
                  "Fri 25th 9.00am: Example Family", "Sat 26th 10.00am:", "Anniversaries Weekend Beginning", "27th December, 2026", "11.00am: Mary Example"]


@reads
def test_last_weeks_second_page_does_not_come_along(tmp_path, web):
    """The first page was new, the second still last week's: together they passed for this Sunday's (found by the reviewer)."""
    site, asked, get = web
    site.update({"https://d.ie/weekly-bulletin": '<img src="/scann1.png"><img src="/scann2.png">', "https://d.ie/scann1.png": picture(THIS), "https://d.ie/scann2.png": picture(LIST_OF_MASSES)})
    look = last_look.find(T, {}, ["https://d.ie/weekly-bulletin"], tmp_path / "a.pdf", get=get)
    assert look.url == "https://d.ie/scann1.png" and last_look._pages(look.file) == 1
    site["https://d.ie/scann2.png"] = picture(["ST PATRICK'S", "Fri 25th 9.00am: Christmas Day", "Sat 26th 6.00pm: Ann Example", "Sun 27th 9.00am: Joe Sample", "Mon 28th 10.00am: Example Family"])
    assert last_look._pages(last_look.find(T, {}, ["https://d.ie/weekly-bulletin"], tmp_path / "b.pdf", get=get).file) == 2
    site["https://d.ie/scann2.png"] = picture(["Second sheet", "Ann Example died on Tuesday 22nd December", "Joe Sample died on Monday 21st December", "Sunday 27th December 10.15am"])
    assert last_look._pages(last_look.find(T, {}, ["https://d.ie/weekly-bulletin"], tmp_path / "c.pdf", get=get).file) == 2  # Drumraney's


def test_nobody_opens_a_paper_when_the_time_is_up(tmp_path, monkeypatch):
    """Threads left behind went on opening papers beside the harvest's own reader, and PyMuPDF is not made for threads (found by the reviewer)."""
    from harvester.fetcher import FetchResult, ParishEntry

    keys, asked, opened, over = [f"zz{n}" for n in range(4)], [], [], []
    monkeypatch.setattr(last_look, "trails", lambda *a: {key: {"2026-12-20": f"https://{key}.ie/newsletter/"} for key in keys})
    monkeypatch.setattr(last_look, "_as_pdf", lambda blobs, dest: bool(over and opened.append(1)))

    def get(url, cap=0):
        asked.append(url)
        time.sleep(0.5)
        return 200, "text/html", b'<a href="/a-27-december-2026.pdf">Newsletter</a><a href="/b-27-december-2026.pdf">Newsletter</a>', url
    entries = [ParishEntry(key=key, display_name="Zz", pattern="F", content_type="pdf", bulletin_page=f"https://{key}.ie/newsletter/", example_url="") for key in keys]
    last_look.last_look([FetchResult(key=key, display_name="Zz", status="error", url="", error="x") for key in keys], entries, T, tmp_path, get=get, minutes=0.005,
                        published_root=tmp_path, status_path=tmp_path / "none.json")
    over.append(True)
    before = len(asked)
    time.sleep(1.5)
    assert before and len(asked) == before and not opened


def test_the_second_reading_only_while_there_is_time(tmp_path, web, monkeypatch):
    site, asked, get = web
    site.update({"https://k.ie/newsletter": '<a href="/27th-December-2026.png">Newsletter</a>', "https://k.ie/27th-December-2026.png": picture(THIS, (620, 877))})
    read = []
    monkeypatch.setattr(last_look, "proof", lambda *a, **k: read.append(1) or "")
    for name, clock, times in (("a", None, 2), ("b", time.monotonic() - 1, 1)):
        read.clear()
        last_look.find(T, {}, ["https://k.ie/newsletter"], tmp_path / f"{name}.pdf", get=get, no_reading_after=clock)
        assert len(read) == times
