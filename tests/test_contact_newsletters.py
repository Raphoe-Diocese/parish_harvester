"""Contacts read from a newsletter PDF's own boxes (scripts/contact_newsletters.py). All names and numbers invented."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import contact_directory as cd  # noqa: E402
import contact_newsletters as cn  # noqa: E402


def _keys(text):
    return [x[3] for x in cn.contacts_in(text)]


@pytest.mark.parametrize("printed,key", [
    ("087 000 1234", "+353870001234"), ("087.000.1234", "+353870001234"), ("(074) 90 00123", "+353749000123"),
    ("022-00123", "+3532200123"), ("+353 (0)74 900 0123", "+353749000123"), ("00353 87 000 1234", "+353870001234"),
    ("+44 28 9000 0123", "+442890000123"), ("07700 900123", "+447700900123"), ("07700900123", "+447700900123"),
    ("0808 000 0123", "+448080000123"), ("1800000123", "1800000123"), ("9000 0123", "90000123"),
])
def test_shapes_of_numbers(printed, key):
    assert _keys(f"Quill {printed} today") == [key]


def test_emails_and_things_that_are_not_phones():
    assert _keys("quill@example.ie and plume@\nexample.com") == ["quill@example.ie", "plume@example.com"]
    assert _keys("Charity CHY 0000123, IBAN IE29 AIBK 9000 0012 3456 78, 20/12/2026, €1,000") == []
    assert _keys("Fón: 087 000 1234 / 087 000 5678") == ["+353870001234", "+353870005678"]
    assert _keys("Office 094 9000123 / 9000456") == ["+353949000123", "+353949000456"]


def _box(*lines, page=1):
    return {"page": page, "lines": list(lines), "bold": False, "rows": [], "every": []}


def _labels(*boxes):
    return {r["value"]: r["label"] for r in cn.from_notices(list(boxes))[0]}


def test_label_is_the_words_in_the_same_line_or_box():
    got = _labels(_box("Fernhill Parish Office: 087 000 0001", "Email: fernhill@example.ie"),
                  _box("QUILL MEN'S SHED", "Ring Tallow on 087 000 0002."),
                  _box("087 000 0003"))
    assert got["087 000 0001"] == "Fernhill Parish Office"
    assert got["fernhill@example.ie"] == "Fernhill Parish Office"
    assert got["087 000 0002"] == "QUILL MEN'S SHED: Ring Tallow"
    assert got["087 000 0003"] == "Number printed in the newsletter"


def test_line_above_in_the_same_box():
    got = _labels(_box("St Vincent de Paul can be contacted at any time on", "087 000 0004"))
    assert got["087 000 0004"].startswith("St Vincent de Paul")


def test_tickets_adverts_and_jobs_are_left_out_but_the_office_stays():
    rows, out = cn.from_notices([_box("Tickets for the Plume concert from Fennel 087 000 0005."),
                                 _box("Quill Plumbing, free quote 087 000 0006"),
                                 _box("Job vacancy: send your CV to jobs@example.ie"),
                                 _box("Parish Office 087 000 0007 has tickets too.")])
    assert [r["value"] for r in rows] == ["087 000 0007"] and out == 3


def _pdf(path, *lines, picture=False):
    pymupdf = pytest.importorskip("pymupdf")
    doc = pymupdf.open()
    page = doc.new_page()
    if picture:
        page.insert_image(pymupdf.Rect(20, 20, 500, 700), pixmap=pymupdf.Pixmap(pymupdf.csRGB, (0, 0, 8, 8), False))
    for n, line in enumerate(lines):
        page.insert_text((50, 60 + 14 * n), line, fontsize=11)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(path)


def test_pdf_read_picture_and_empty(tmp_path):
    words = ["The parish will have its Mass in the church on Sunday as is usual for all of us."] * 3
    _pdf(tmp_path / "a.pdf", *words, "Parish Office: 087 000 0008")
    _pdf(tmp_path / "b.pdf", *words)
    _pdf(tmp_path / "c.pdf", picture=True)
    a, b, c = (cn.read(tmp_path / f"{x}.pdf") for x in "abc")
    assert a["state"] == "read" and [r["value"] for r in a["rows"]] == ["087 000 0008"] and a["rows"][0]["page"] == 1
    assert b["state"] == "read" and b["rows"] == []
    assert c["state"] == "unreadable"


def test_page_shows_new_rows_under_their_parish_and_keeps_the_data(tmp_path):
    data = {"pages_seen": {}, "dioceses": {"raphoe": {"Quill": {"+353870000009": {
        "kind": "phone", "value": "087 000 0009", "href": "tel:+353870000009", "label": "Parish Office",
        "context": "", "about": "", "first": "2026-12-20", "last": "2026-12-20", "issues": ["2026-12-20"]}}}}}
    before = json.dumps(data)
    news = {"raphoe": {"quill": {"state": "read", "left_out": 0, "bad_pages": [], "url": "/parishes/raphoe/quill.html",
                                 "date": "27/12/2026", "name": "Quill", "rows": [
                                     {"kind": "phone", "key": "+353870000010", "value": "087 000 0010",
                                      "href": "tel:+353870000010", "label": "Parish Office Plume", "page": 2,
                                      "how": "text", "line": "Parish Office Plume: 087 000 0010", "date": "27/12/2026", "seen": 1}]}}}
    model = cd.build_model(data, office={}, newsletters=news)
    page = cd.render_diocese(model["dioceses"]["raphoe"], "2026-12-29")
    assert 'href="/parishes/raphoe/quill.html"' in page and "Last printed" not in page
    assert "<q>Parish Office Plume: 087 000 0010</q>" in page and "quill.pdf#page" not in page
    assert "Parish Office Plume" in page and "087 000 0009" not in page
    assert json.dumps(data) == before


@pytest.mark.parametrize("saved", [None, "{not json", "[]", '{"version": 1, "dioceses": {"raphoe": {"quill": {}}}}',
                                   '{"version": 9, "dioceses": {}}'])
def test_missing_or_broken_saved_list_keeps_the_old_page(tmp_path, saved):
    path = tmp_path / "saved.json"
    if saved is not None:
        path.write_text(saved)
    assert cd.read_newsletters(tmp_path, path) == {}


def test_adverts_say_so_higher_up_the_box():
    rows, out = cn.from_notices([_box("Plume Pilgrimage, September.", "Enquiries to Tallow at 087 000 0011.")])
    assert rows == [] and out == 1


def test_letter_swapped_text_is_unreadable(tmp_path):
    _pdf(tmp_path / "s.pdf", *["Wkh sdulvk zloo kdyh lwv Pdvv lq wkh fkxufk rq Vxqgdb dv lv xvxdo iru doo"] * 8)
    assert cn.read(tmp_path / "s.pdf")["state"] == "unreadable"


def test_unread_newsletter_hides_old_rows_and_shared_ones_are_one_section():
    old = {"kind": "phone", "value": "087 000 0012", "href": "tel:+353870000012", "label": "Parish Office",
           "context": "", "about": "", "first": "2026-12-20", "last": "2026-12-20", "issues": ["2026-12-20"]}
    data = {"pages_seen": {}, "dioceses": {"raphoe": {"Quill": {"+353870000012": old}}}}
    news = {"raphoe": {"quill": {"state": "unreadable", "left_out": 0, "bad_pages": [1], "rows": [],
                                 "url": "/parishes/raphoe/quill.html", "date": "27/12/2026", "name": "Quill"}}}
    page = cd.render_diocese(cd.build_model(data, office={}, newsletters=news)["dioceses"]["raphoe"], "2026-12-29")
    assert "could not be read" in page and "087 000 0012" not in page
    paper = {"contacts": [], "official": [], "svp": [], "svp_local": False, "links": [], "page": None,
             "newsletters": [("/x.html", "")], "paper": "x"}
    joined = cd.join_same([dict(paper, name="Fernhill"), dict(paper, name="Oakhill"),
                           dict(paper, name="Tallow", paper="y")])
    assert [p["name"] for p in joined] == ["Fernhill / Oakhill", "Tallow"]


def test_a_page_of_sponsors_is_left_out_but_not_the_parish():
    ads = [_box(f"Quill Builders {n} 087 000 01{n:02d}") for n in range(9)]
    rows, out = cn.from_notices(ads + [_box("Plume Stores 087 000 0201"), _box("Parish Office 087 000 0202"),
                                       _box("Fennel GAA Club 087 000 0203"), _box("Tallow 087 000 0204", page=2)])
    assert sorted(r["value"] for r in rows) == ["087 000 0202", "087 000 0203", "087 000 0204"] and out == 10


def test_picture_under_a_web_address_is_unreadable_and_every_pdf_gets_a_section(tmp_path, monkeypatch):
    pymupdf = pytest.importorskip("pymupdf")
    path = tmp_path / "parishes" / "raphoe" / "quillham-full.pdf"
    path.parent.mkdir(parents=True)
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_image(page.rect, pixmap=pymupdf.Pixmap(pymupdf.csRGB, (0, 0, 8, 8), False), keep_proportion=False)
    page.insert_text((20, 20), "Quillham http://www.example.ie/wp-content/uploads/2026/12/newsletter-for-the-last-sunday.jpg" * 2,
                     fontsize=5)
    doc.save(path)
    monkeypatch.setattr(cn, "ocr_available", lambda: True)
    monkeypatch.setattr(cn, "_tesseract", lambda *a, **k: [])
    cn.freeze(tmp_path, tmp_path / "saved.json", weeks=1, status_path=tmp_path / "none.json")
    path.with_suffix(".html").write_text("<p>Quillham</p>")
    news = cd.read_newsletters(tmp_path, tmp_path / "saved.json")
    shown = cd.render_diocese(cd.build_model({"pages_seen": {}, "dioceses": {}}, office={}, newsletters=news)
                              ["dioceses"]["raphoe"], "2026-12-29")
    assert "Quillham" in shown and "could not be read" in shown and "quillham-full.html" in shown


def test_event_notices_are_left_to_whats_on_but_office_and_groups_stay():
    rows, _ = cn.from_notices([
        _box("Fernhill book sale on Saturday 9th January. All proceeds to charity. Ring Tallow on 087 000 0301."),
        _box("Dance classes every Monday at 8pm from 4th January. Contact Plume 087 000 0302."),
        _box("Christmas concert Sunday 3rd January, tickets from the Parish Office 087 000 0303."),
        _box("Alcoholics Anonymous meeting Friday 1st January at 8pm. Ring 087 000 0304."),
        _box("Legion of Mary meets every Monday at 8pm. Contact Fennel 087 000 0305.")])
    assert [r["value"] for r in rows] == ["087 000 0303", "087 000 0304", "087 000 0305"]


def test_short_box_of_further_details_goes_with_the_event_above():
    rows, _ = cn.from_notices([_box("Santa fun run on Sunday 27th December at 11am."),
                               _box("For further information contact Tallow 087 000 0306.")])
    assert rows == []


def test_more_shapes_slash_run_together_and_lotto():
    assert _keys("087/0000307") == ["+353870000307"]
    assert _keys("Sacristan: Quill 90000308/Plume") == ["90000308"]
    assert _keys("Lotto numbers 01-02-03-04. 14") == []
    assert [x[3] for x in cn.contacts_in("Quill Society 70001/087 000 0309", True)] == ["70001", "+353870000309"]
    assert cn.join_broken("quill@parishof\nfern.ie") == "quill@parishoffern.ie"


def _ocr(monkeypatch, *readings):
    monkeypatch.setattr(cn, "ocr_available", lambda: True)
    monkeypatch.delenv("CONTACTS_OCR_CACHE", raising=False)
    by_size = dict(zip(cn.OCR_SIZES, readings))
    monkeypatch.setattr(cn, "_tesseract", lambda page, width, folder, key="": by_size[width])


def test_picture_number_is_shown_only_when_two_readings_agree(tmp_path, monkeypatch):
    path = tmp_path / "quill.pdf"
    _pdf(path, picture=True)
    _ocr(monkeypatch, [["Parish Office 087 000 0310", "Plume 087 000 0311", "Tallow 087 000 0312"]],
         [["Parish Office 087 000 0310", "Plume 087 000 0317", "Tallow 087 000 0318"]])
    text = tmp_path / "quill-ocr.html"
    text.write_text("<p>Tallow 087 000 0312</p><p>Fennel 087 000 0999</p>")
    got = cn.read(path, text)
    assert [r["value"] for r in got["rows"]] == ["087 000 0310", "087 000 0312"]
    assert got["state"] == "partly" and got["pictures"]
    text.write_text("<p>Parish Office 087 000 0319</p>")     # one digit off what Tesseract read twice: in doubt
    assert [r["value"] for r in cn.read(path, text)["rows"]] == []


def test_email_with_its_dot_lost_in_one_reading_still_agrees(tmp_path, monkeypatch):
    path = tmp_path / "quill.pdf"
    _pdf(path, picture=True)
    _ocr(monkeypatch, [["Parish email quill@example.ie"]], [["Parish email quill@example ie"]])
    assert [r["value"] for r in cn.read(path)["rows"]] == ["quill@example.ie"]


def test_no_tesseract_keeps_could_not_be_read(tmp_path, monkeypatch):
    path = tmp_path / "quill.pdf"
    _pdf(path, picture=True)
    monkeypatch.setattr(cn.shutil, "which", lambda name: None)
    got = cn.read(path)
    assert got["state"] == "unreadable" and got["rows"] == []


def test_lotto_numbers_with_spaced_hyphens_are_not_phones():
    assert _keys("Lotto: No's 02 - 06 - 09 - 20. No winner") == []
    assert _keys("Ring 087 - 000 - 0401") == ["+353870000401"]


def test_a_new_name_after_the_last_number_is_not_given_its_label():
    got = _labels(_box("Fr Quill A.P, 087 000 0402; Fr Plume Tallow, C.C.,", "087 000 0403"),
                  _box("Fr Fennel 087 000 0404 (mobile)", "Email: fennel@example.ie"))
    assert got["087 000 0403"].startswith("Fr Plume Tallow")
    assert got["fennel@example.ie"] == "Fr Fennel"


def test_magazine_keeps_only_what_shows_it_is_local_life():
    boxes = [_box("Quill Stores 087 000 0405"), _box("Cllr Plume, your local councillor, parish born 087 000 0406"),
             _box("Parish Office 087 000 0407"), _box("Tallow Whist every Tuesday, new members 087 000 0408")]
    assert [r["value"] for r in cn.from_notices(boxes, magazine=True)[0]] == ["087 000 0407", "087 000 0408"]
    assert len(cn.from_notices(boxes)[0]) == 4


@pytest.mark.parametrize("label", ["Fr Quill 1987", "Ring o1 now", "iy ai y euitantl", "MIMI: Group! iy",
                                   "Plume|Tallow", "Wkhq sdulvk"])
def test_picture_label_must_be_plain_words(label):
    box = dict(_box(f"{label}: 087 000 0409"), ocr=True)
    rows, _ = cn.from_notices([box], {"+353870000409"}, vocab={"ring", "now", "group", "quill", "plume", "tallow", "fr"})
    assert [(r["label"], r["how"], r["line"]) for r in rows] == [("Number printed in the newsletter", "picture", "")]


def test_plain_picture_label_is_kept():
    box = dict(_box("Fr Quill: 087 000 0409"), ocr=True)
    assert cn.from_notices([box], {"+353870000409"}, vocab={"fr", "quill"})[0][0]["label"] == "Fr Quill"


@pytest.mark.parametrize("printed,kept", [
    ("Sat 16 Jan@11.30am.We", []), ("quill@example.comand", ["quill@example.com"]),
    ("QUILL@EXAMPLE.COMTEL 087", ["quill@example.com"]), ("quill-\nfern@example.ie", []),
    ("fern@parishes.galway\ndiocese.ie", []), ("Email...quill@example.ie", ["quill@example.ie"]),
    ("Email-\nquill@example.ie", ["quill@example.ie"]), ("quill@example.or", [])])
def test_false_addresses(printed, kept):
    assert [x[3] for x in cn.contacts_in(printed)] == kept


def test_labels_that_say_nothing_or_are_not_about_the_number():
    got = _labels(_box("Parish Office & Shop, Fern Road. R93 AK12", "Phone No: 087 000 0410"),
                  _box("Volunteers wanted.", "1 hour per week – call 087 000 0411"),
                  _box("Sunday 13 December 2026 No Collection", "Fr Quill", "Tel. 087 000 0412"),
                  _box("Fernhill Fernhill Fernhill Sacristy 087 000 0413"))
    assert got["087 000 0410"].startswith("Parish Office")
    assert got["087 000 0411"] == "Number printed in the newsletter"
    assert got["087 000 0412"] == "Fr Quill"
    assert got["087 000 0413"] == "Fernhill Sacristy"


def test_side_label_is_not_the_tail_of_a_sentence():
    row = {"t": "087 000 0414", "size": 10, "x0": 100, "x1": 160, "y0": 50, "y1": 60}
    above = {"t": "something that will not end", "size": 10, "x0": 100, "x1": 160, "y0": 39, "y1": 49}
    assert cn._side_label([row], [above, row]) == ""


def _row(value, label="Number printed in the newsletter"):
    return {"kind": "phone", "key": "+353" + value.replace(" ", "")[1:], "value": value, "label": label,
            "href": "tel:x", "page": 1, "how": "text", "line": ""}


def test_history_newest_wins_and_old_ones_replaced_or_seen_once_go():
    from datetime import date
    old1, old2, new = date(2026, 11, 1), date(2026, 11, 8), date(2026, 12, 27)
    past = [_row("087 000 0501", "Parish Office"), _row("087 000 0502", "Fr Quill"), _row("087 000 0503", "Men's Shed"),
            _row("087 000 0504", "Plume helpers"), _row("087 000 0506", "Tallow line")]
    rows, counts = cn.merge([(old1, past[:4], False), (old2, past, False), (new, [
        _row("087 000 0511", "Parish Office"), _row("087 000 0512", "Fr Quill, curate"), _row("087 000 0503")], True)])
    got = {r["value"]: r for r in rows}
    assert sorted(got) == ["087 000 0503", "087 000 0504", "087 000 0511", "087 000 0512"]
    assert got["087 000 0503"]["label"] == "Men's Shed" and got["087 000 0503"]["date"] == "27/12/2026"
    assert got["087 000 0504"]["date"] == "08/11/2026" and got["087 000 0504"]["seen"] == 2
    assert counts["superseded"] == 2 and counts["from_history"] == 1 and counts["seen_once"] == 1


def test_freeze_reads_earlier_weeks_from_git(tmp_path, monkeypatch):
    import subprocess
    from datetime import date, timedelta
    words = ["The parish will have its Mass in the church on Sunday as is usual for all of us."] * 3
    pdf = tmp_path / "docs" / "parishes" / "raphoe" / "quill.pdf"

    def git(*args, when=None):
        env = dict(__import__("os").environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.ie",
                   GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.ie")
        if when:
            env.update(GIT_AUTHOR_DATE=f"{when}T12:00:00", GIT_COMMITTER_DATE=f"{when}T12:00:00")
        subprocess.run(["git", "-C", str(tmp_path), *args], check=True, env=env, capture_output=True)

    git("init", "-q")
    keep = ["Parish Office: 087 000 0601", "Fennel Shed: 087 000 0602"]
    for weeks_ago, extra in ((3, keep), (2, keep), (0, keep[:1])):
        _pdf(pdf, *words, *extra, f"Week {weeks_ago}")
        git("add", "docs")
        git("commit", "-qm", "x", when=date.today() - timedelta(weeks=weeks_ago))
    monkeypatch.setattr(cn, "ocr_available", lambda: True)
    got = cn.freeze(tmp_path / "docs", tmp_path / "saved.json", root=tmp_path, status_path=tmp_path / "none.json")
    rows = json.loads((tmp_path / "saved.json").read_text())["dioceses"]["raphoe"]["quill"]["rows"]
    assert [(r["value"], r["seen"]) for r in rows] == [("087 000 0601", 3), ("087 000 0602", 2)]
    assert got["from_history"] == 1


def test_the_newsletter_up_now_wins_even_with_an_earlier_date():
    from datetime import date
    rows, _ = cn.merge([(date(2026, 12, 13), [_row("087 000 0521")], True),
                        (date(2026, 12, 20), [_row("087 000 0522", "Men's Shed")], False)])
    assert [r["value"] for r in rows] == ["087 000 0521"]


def test_tour_firms_go_even_beside_the_diocese():
    rows, out = cn.from_notices([_box("Diocese of Fern: Contact Quill Tours 087 000 0531")])
    assert rows == [] and out == 1


def test_old_notice_for_one_week_only_is_not_brought_back():
    from datetime import date
    old = _row("087 000 0532", "Send a photo by this Thursday")
    rows, counts = cn.merge([(date(2026, 11, 1), [old], False), (date(2026, 11, 8), [old], False),
                             (date(2026, 12, 27), [], True)])
    assert rows == [] and counts["passing"] == 1


def test_word_repeated_across_heading_and_line_is_said_once():
    assert cn._tidy("Fernhill: Fernhill Fr Quill") == "Fernhill Fr Quill"


def _saved(value, label="Quill Fern", line="", kind="phone", how="text", key="+353870000000"):
    return {"kind": kind, "key": key, "value": value, "label": label, "line": line or f"{label} {value}", "how": how}


def _scrubbed(*rows):
    data = {"d": {"p": {"rows": list(rows)}}}
    counts = cn.scrub(data)
    return data["d"]["p"]["rows"], counts


@pytest.mark.parametrize("row,why", [
    (_saved("2031-2032"), "year"),
    (_saved("2031 2032"), "year"),
    (_saved("20000001", line="RCN 20000001"), "charity_number"),
    (_saved("20000002", how="picture"), "charity_number"),
    (_saved("fern@example.ie", kind="email", line="voca\ufffdfern@example.ie"), "broken_email"),
    (_saved("ern@example.ie", kind="email", line="st…ern@example.ie"), "broken_email"),
    (_saved("087 0000", line="Quill 087 0000 123"), "truncated_phone"),
    (_saved("087 000 0000", line="Accommodation wanted: ring 087 000 0000"), "housing_advert"),
    (_saved("087 000 0000", line="Revolut: Quill 087 000 0000"), "payment_number"),
    (_saved("087 000 0000", line="Tickets from Quill 087 000 0000"), "payment_number"),
])
def test_unfit_rows_are_dropped(row, why):
    assert _scrubbed(row) == ([], {why: 1})


@pytest.mark.parametrize("row", [
    _saved("087 000 0000", "Fr Quill", "Fr Quill raffle tickets 087 000 0000"),
    _saved("074 900 0000", line="Tickets at the Parish Centre 074 900 0000", key="+353749000000"),
    _saved("085 0000000", line="085 0000000 6000000"),
    _saved("087 000 0000", line="087 000 0000 12noon"),
    _saved("fern@example.ie", kind="email", line="Email:fern@example.ie"),
    _saved("087 000 0000", "To book an Anniversary Mass contact Quill"),
    _saved("office@fernns.ie", "Fern National School", kind="email"),
    _saved("q.lyons@example.org", "Fr Quill Lyons", kind="email"),
    _saved("vocations@ferns.ie", "Fr Quill", kind="email"),
])
def test_fit_rows_are_kept(row):
    assert _scrubbed(row) == ([row], {})


def test_labels_are_put_right():
    line = "Fr. Quill Fern • Tel: 087 000 0001, Fr Moss Reed 087 000 0002"
    rows, counts = _scrubbed(
        _saved("087 000 0001", "Fr Moss Reed", line), _saved("087 000 0002", "Fr Moss Reed", line),
        _saved("office@fernns.ie", "Quill Choir Practice: Contact the school", kind="email"),
        _saved("087 000 0003", "Quill Fern: Rest in Peace"))
    assert [r["label"] for r in rows] == ["Fr. Quill Fern", "Fr Moss Reed", cn.UNNAMED["email"], cn.UNNAMED["phone"]]
    assert counts == {"two_names": 1, "school_heading": 1, "death_label": 1}
