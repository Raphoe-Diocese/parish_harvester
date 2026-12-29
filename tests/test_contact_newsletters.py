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
    news = {"raphoe": {"quill": {"state": "read", "left_out": 0, "bad_pages": [], "url": "/parishes/raphoe/quill.pdf",
                                 "date": "27/12/2026", "name": "Quill", "rows": [
                                     {"kind": "phone", "key": "+353870000010", "value": "087 000 0010",
                                      "href": "tel:+353870000010", "label": "Plume helpers", "page": 2}]}}}
    model = cd.build_model(data, office={}, newsletters=news)
    page = cd.render_diocese(model["dioceses"]["raphoe"], "2026-12-29")
    assert 'href="/parishes/raphoe/quill.pdf#page=2"' in page and "newsletter of 27/12/2026" in page
    assert "Plume helpers" in page and "087 000 0009" not in page
    assert json.dumps(data) == before


def test_no_pdf_reader_keeps_the_old_page(tmp_path, monkeypatch):
    from scripts import contact_newsletters
    monkeypatch.setattr(contact_newsletters.notices_, "pymupdf", None)
    assert cd.read_newsletters(tmp_path) == {}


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
                                 "url": "/parishes/raphoe/quill.pdf", "date": "27/12/2026", "name": "Quill"}}}
    page = cd.render_diocese(cd.build_model(data, office={}, newsletters=news)["dioceses"]["raphoe"], "2026-12-29")
    assert "could not be read" in page and "087 000 0012" not in page
    paper = {"contacts": [], "official": [], "svp": [], "svp_local": False, "links": [], "page": None,
             "newsletters": [("/x.pdf", "")], "words": [str(n) for n in range(200)]}
    joined = cd.join_same([dict(paper, name="Fernhill"), dict(paper, name="Oakhill"),
                           dict(paper, name="Tallow", words=["a"] * 200)])
    assert [p["name"] for p in joined] == ["Fernhill / Oakhill", "Tallow"]


def test_a_page_of_sponsors_is_left_out_but_not_the_parish():
    ads = [_box(f"Quill Builders {n} 087 000 01{n:02d}") for n in range(9)]
    rows, out = cn.from_notices(ads + [_box("Plume Stores 087 000 0201"), _box("Parish Office 087 000 0202"),
                                       _box("Fennel GAA Club 087 000 0203"), _box("Tallow 087 000 0204", page=2)])
    assert sorted(r["value"] for r in rows) == ["087 000 0202", "087 000 0203", "087 000 0204"] and out == 10


def test_picture_under_a_web_address_is_unreadable_and_every_pdf_gets_a_section(tmp_path):
    pymupdf = pytest.importorskip("pymupdf")
    path = tmp_path / "parishes" / "raphoe" / "quillham-full.pdf"
    path.parent.mkdir(parents=True)
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_image(page.rect, pixmap=pymupdf.Pixmap(pymupdf.csRGB, (0, 0, 8, 8), False), keep_proportion=False)
    page.insert_text((20, 20), "Quillham http://www.example.ie/wp-content/uploads/2026/12/newsletter-for-the-last-sunday.jpg" * 2,
                     fontsize=5)
    doc.save(path)
    news = cd.read_newsletters(tmp_path, tmp_path / "none.json")
    shown = cd.render_diocese(cd.build_model({"pages_seen": {}, "dioceses": {}}, office={}, newsletters=news)
                              ["dioceses"]["raphoe"], "2026-12-29")
    assert "Quillham" in shown and "could not be read" in shown and "quillham-full.pdf" in shown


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
