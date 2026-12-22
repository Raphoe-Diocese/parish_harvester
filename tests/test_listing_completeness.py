"""Regression cases transcribed from the dated original bulletins, not site rows."""
from datetime import date
import html
import json
import subprocess

from scripts import listing_completeness as audit


ISSUE = date(2026, 12, 13)
NOW = date(2026, 12, 17)
# Source: /parishes/dublin/baldoyle.pdf#page=1
BALDOYLE = """                                   CHRISTMAS VIGIL MASSES
                        Christmas Eve Thursday 24th December
                            St Laurence O’Toole        7:00pm
                            SS’ Peter & Paul           9:00pm
                                      ********
                                  CHRISTMAS DAY MASSES
                            SS’ Peter & Paul           10:00am
                            St Laurence O’Toole         11:30am
                         Saturday 26th December
                            St Laurence O’Toole        7:00pm"""
# Source: /parishes/derry/melmountparish.pdf#page=3
MELMOUNT = """CHRISTMAS MASSES 2026

 Thursday       5pm            Melmount         Vigil
 24th                                           (Children’s)
 December                                       Mass
                7pm            Sion Mills       Vigil
                9pm            Melmount         Night Mass
 Friday 25th    8am            Melmount         Dawn Mass
 December
                9.30am         Sion Mills       Day Mass
                11.30am        Melmount         Day Mass"""


def test_baldoyle_reads_both_churches_and_excludes_st_stephens_day():
    actual = {(n.day, n.clock, n.clue) for n in audit.mass_rows(BALDOYLE, 1)}
    assert actual == {
        ("eve", "19:00", ("laurence", "toole")),
        ("eve", "21:00", ("paul", "peter")),
        ("day", "10:00", ("paul", "peter")),
        ("day", "11:30", ("laurence", "toole")),
    }
    reader = ('<article class="px"><h3><a href="/parishes/dublin/baldoyle.html">Baldoyle</a></h3>'
              '<h4 class="day">Christmas Eve <span>Thursday</span></h4><ul class="rows"><li><span class="t"><a href="#1">7pm</a></span> '
              '<span class="w">St Laurence O’Toole</span></li></ul>'
              '<h4 class="day">Christmas Day <span>Friday</span></h4><ul class="rows"><li><span class="t"><a href="#2">10am</a></span> '
              '<span class="w">SS Peter &amp; Paul</span></li></ul></article>')
    draft = ('<div class="bp"><h2>Baldoyle</h2><p><strong>Christmas Eve:</strong> St Laurence O’Toole: 7pm</p>'
             '<p><strong>Christmas Day:</strong> SS Peter &amp; Paul: 10am</p></div>')
    text = "Baldoyle\nChristmas Eve: St Laurence O’Toole 7pm\nChristmas Day: SS Peter & Paul 10am"
    outputs = [audit.formatted_rows(reader, "dublin", "mass", "reader"),
               audit.formatted_rows(draft, "dublin", "mass", "broadcast"),
               audit.copy_rows(f'<textarea class="plain">{html.escape(text)}</textarea>', "dublin", "mass")]
    for rows in outputs:
        results = {n.clock: audit.compare(n, rows, "baldoyle", "Baldoyle") for n in audit.mass_rows(BALDOYLE, 1)}
        assert results == {"19:00": "matched_candidate", "21:00": "possible_missing_or_unproven",
                           "10:00": "matched_candidate", "11:30": "possible_missing_or_unproven"}


def test_melmount_continues_across_split_date_and_all_six_masses_are_checked():
    results = list(audit.mass_rows(MELMOUNT, 3))
    assert [(n.day, n.clock, n.clue) for n in results] == [
        ("eve", "17:00", ("melmount",)), ("eve", "19:00", ("mills", "sion")),
        ("eve", "21:00", ("melmount",)), ("day", "08:00", ("melmount",)),
        ("day", "09:30", ("mills", "sion")), ("day", "11:30", ("melmount",)),
    ]
    assert all(audit.compare(n, [], "melmountparish", "Melmount") == "possible_missing_or_unproven" for n in results)


def test_same_clock_wrong_church_or_parish_is_not_a_match():
    n = next(n for n in audit.mass_rows(BALDOYLE, 1) if n.clock == "21:00")
    rows = [audit.Row("mass", "eve", "St Laurence O’Toole 9pm", frozenset({"baldoyle"}), frozenset()),
            audit.Row("mass", "eve", "SS Peter & Paul 9pm", frozenset({"other"}), frozenset())]
    assert audit.compare(n, rows, "baldoyle", "Baldoyle") == "possible_missing_or_unproven"


def test_raphoe_carols_distinct_and_killymard_clock_not_borrowed():
    # Sources: /parishes/raphoe/tawnawillyparish.pdf#page=2,
    # /parishes/raphoe/steunanscathedral.pdf#page=1 and
    # /parishes/raphoe/drive-1rjeey-ayy.pdf#page=1.
    sources = {
        "tawnawillyparish": (
            "Donegal Town Community Carol Service\n"
            "Church of Ireland, 7.30pm 20th December\n\n"
            "A Service of Reconciliation\n"
            "at St Mary’s Killymard on Sunday 20th Dec.\n"
            "at 7:00pm"),
        "steunanscathedral": "St Eunan’s Cathedral Carol Service at 7.30 pm\non Sunday 20th December",
        "drive-1rjeey-ayy": "Dunkineely National School Carol Singing\nMonday December 21st at 6:30pm, St Joseph and St Conal",
    }
    found = {key: list(audit.candidate_rows(text, 1, ISSUE, NOW, True)) for key, text in sources.items()}
    assert {(n.day, n.clock) for n in found["tawnawillyparish"]} == {("2026-12-20", "19:30"), ("2026-12-20", "19:00")}
    assert [n.clock for n in found["steunanscathedral"]] == ["19:30"]
    assert [n.clock for n in found["drive-1rjeey-ayy"]] == ["18:30"]
    rows = [
        audit.Row("event", "2026-12-20", "Donegal Town Community Carol Service 7.30pm", frozenset({"tawnawillyparish"}), frozenset()),
        audit.Row("event", "2026-12-20", "Reconciliation at St Mary’s Killymard", frozenset({"tawnawillyparish"}), frozenset()),
        audit.Row("event", "2026-12-20", "Reconciliation at St Patrick’s Donegal Town 6pm", frozenset({"tawnawillyparish"}), frozenset()),
    ]
    assert [audit.compare(n, rows, "tawnawillyparish", "Tawnawilly") for n in found["tawnawillyparish"]] == [
        "matched_candidate", "possible_wrong_or_missing_time"]
    assert audit.compare(found["steunanscathedral"][0], rows, "steunanscathedral", "Cathedral") == "possible_missing_or_unproven"


def test_copy_event_day_and_source_are_required_and_duplicates_are_flagged():
    parts = ("Sunday 20/12/2026\n- Cathedral Carol Service 7:30pm (Cathedral)\n"
             "  From Cathedral: https://www.parishpress.ie/parishes/raphoe/steunanscathedral.html?find=carol#pp-source-20")
    rows = audit.copy_rows(f'<textarea class="plain">{parts}</textarea>', "raphoe", "event")
    assert len(rows) == 1
    n = audit.Notice("event", "2026-12-20", "19:30", ("cathedral", "carol"), 1, "Cathedral carol service")
    assert audit.compare(n, rows, "steunanscathedral", "Cathedral") == "matched_candidate"
    assert audit.compare(n, rows * 2, "steunanscathedral", "Cathedral") == "possible_duplicate"


def test_bad_pdf_or_image_only_page_never_reports_verified_coverage(tmp_path, monkeypatch):
    folder = tmp_path / "mega_pdf"
    folder.mkdir()
    pdf = folder / "derry_mega_bulletin.pdf"
    pdf.write_bytes(b"%PDF-")
    index = pdf.with_suffix(".pages.json")
    index.write_text(json.dumps({"date": ISSUE.isoformat(), "pdf": pdf.name,
                                 "parishes": {"melmountparish": {"start_page": 1, "end_page": 1}}}))
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: subprocess.CompletedProcess(a, 0, stdout=b"\f"))
    result = audit.check_diocese(tmp_path, "derry", NOW, "pdftotext")
    assert result["source_gaps"][0]["reason"] == "scan_or_short_text_needs_visual_review"
    assert result["mapped_bulletins"] == 1 and not result["review"]
    index.write_text("{}")
    assert audit.check_diocese(tmp_path, "derry", NOW, "pdftotext")["source_state"] == "unreadable:KeyError"
    assert audit.check_diocese(tmp_path, "raphoe", NOW, "pdftotext")["source_state"] == "input_missing"


def test_two_same_clock_carol_services_from_one_bulletin_are_both_checked():
    text = ("Community Carol Service at Church of Ireland on Sunday 20 Dec at 7.30pm\n\n"
            "Cathedral Carol Service in Letterkenny on Sunday 20 Dec at 7.30pm")
    rows = list(audit.candidate_rows(text, 1, ISSUE, NOW, True))
    assert len(rows) == 2 and {n.clock for n in rows} == {"19:30"}
    assert rows[0].clue != rows[1].clue


def test_explicit_schedule_with_venue_after_clock():
    snippet = """Schedule of Masses for Christmas.
Christmas Eve, Thursday 24th 6.30pm Keash.
Christmas Eve, Thursday 24th 8.30pm Culfadda.
Christmas Day, Friday 25th 10.00am Culfadda.
Christmas Day, Friday 25th 11.30am Keash."""
    assert [(n.day, n.clock, n.clue, n.page) for n in audit.mass_rows(snippet, 2)] == [
        ('eve', '18:30', ('keash',), 2), ('eve', '20:30', ('culfadda',), 2),
        ('day', '10:00', ('culfadda',), 2), ('day', '11:30', ('keash',), 2),
    ]


def test_church_column_and_two_different_days_on_same_pdf_line():
    snippet = """    Christmas Masses:          Dunboyne Church -      Christmas Eve - 5.00pm, 7.00pm & 9.00pm .
                                                      Christmas Day - 9.00am & 11.30am
                                                      St. Stephen’s Day - 11.00 am (No Vigil Mass)
                               Kilbride Church.       Christmas Eve 7.00pm - Christmas Day - 10.00 am.
                                                      St. Stephen’s Day - No Vigil Mass"""
    assert [(n.day, n.clock, n.clue) for n in audit.mass_rows(snippet, 1)] == [
        ('eve', '17:00', ('dunboyne',)), ('eve', '19:00', ('dunboyne',)),
        ('eve', '21:00', ('dunboyne',)), ('day', '09:00', ('dunboyne',)),
        ('day', '11:30', ('dunboyne',)), ('eve', '19:00', ('kilbride',)),
        ('day', '10:00', ('kilbride',)),
    ]


def test_christmas_morning_does_not_claim_undated_vigil_next_sentence():
    snippet = """MASS TIMES FOR CHRISTMAS: Christmas Eve, Vigil Mass at 5.00pm and 9.00pm.
Christmas Morning Mass at 9.30am and 11.30am. Syro Malabar Vigil at 11.30pm.
Confessions for Christmas.
Christmas Eve at 6pm."""
    assert [(n.day, n.clock) for n in audit.mass_rows(snippet, 1)] == [
        ('eve', '17:00'), ('eve', '21:00'), ('day', '09:30'), ('day', '11:30'),
    ]


def test_centered_glenties_heading_does_not_skip_left_aligned_mass_or_add_confession():
    snippet = """                         Christmas Day
                      Edeninfagh 9:30am

                Glenties 11:00am (Family Mass)
                             Weekly Confessions
                      Friday before 7:30pm Mass"""
    assert [(n.day, n.clock, n.clue) for n in audit.mass_rows(snippet, 1)] == [
        ('day', '09:30', ('edeninfagh',)), ('day', '11:00', ('glenties',)),
    ]


def test_inventory_counts_absent_and_weak_sources_as_unverified(tmp_path, monkeypatch):
    folder = tmp_path / "mega_pdf"
    folder.mkdir()
    pdf = folder / "derry_mega_bulletin.pdf"
    pdf.write_bytes(b"%PDF-")
    pdf.with_suffix(".pages.json").write_text(json.dumps({
        "date": ISSUE.isoformat(), "pdf": pdf.name,
        "parishes": {key: {"start_page": i, "end_page": i} for i, key in enumerate(("good", "weak", "stale"), 1)},
    }))
    strong = b"Fresh bulletin contains prayer marriages collection festive choir baptism music fellowship council pastoral reflection visiting organists."
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: subprocess.CompletedProcess(a, 0,
                        stdout=strong + b"\f" + b"\f" + strong + b"\f"))
    inventory = {key: {"last_pdf_week": ISSUE.isoformat(), "outcome": "ok"} for key in ("good", "weak", "stale", "absent")}
    inventory["stale"]["last_pdf_week"] = "2026-12-06"
    r = audit.check_diocese(tmp_path, "derry", NOW, "pdftotext", inventory=inventory)
    assert r["coverage"] == {"expected": 4, "text_screened": 1, "source_unverified": 3,
                             "by_parish": {"good": "text_screened", "weak": "weak_text",
                                           "stale": "issue_or_status_mismatch", "absent": "no_mapped_source"}}
    assert r["media_readiness"] == "blocked"  # expected output files are absent
    summary = audit.summarize([r], ["unassigned"])
    assert summary["expected_parishes"] == 5
    assert sum(summary["parishes_by_state"].values()) == 5
    assert summary["parishes_by_state"] == {"issue_or_status_mismatch": 1, "no_mapped_source": 1,
                                            "text_screened": 1, "unmapped_inventory": 1, "weak_text": 1}
    assert summary["parishes_person_verified"] == 0


def test_unreadable_stale_missing_and_not_ok_are_each_their_own_non_pass_state(tmp_path, monkeypatch):
    inventory = {"a": {"last_pdf_week": ISSUE.isoformat(), "outcome": "ok"},
                 "b": {"last_pdf_week": ISSUE.isoformat(), "outcome": "failed"}}

    def states(folder):
        r = audit.check_diocese(tmp_path, folder, NOW, "pdftotext", inventory=inventory)
        return r["coverage"]["by_parish"], r

    assert states("derry")[0] == {"a": "input_missing", "b": "no_mapped_source_not_ok"}
    mega = tmp_path / "mega_pdf"
    mega.mkdir()
    pdf = mega / "derry_mega_bulletin.pdf"
    pdf.write_bytes(b"%PDF-")
    index = mega / "derry_mega_bulletin.pages.json"
    index.write_text(json.dumps({"date": "2026-01-01", "pdf": pdf.name, "parishes": {}}))
    assert states("derry")[0]["a"] == "stale_or_future_issue"
    index.write_text(json.dumps({"date": ISSUE.isoformat(), "pdf": pdf.name, "parishes": {}}))
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: (_ for _ in ()).throw(OSError("bad pdf")))
    by_parish, r = states("derry")
    assert by_parish["a"] == "unreadable" and r["coverage"]["text_screened"] == 0
    index.write_text(json.dumps({"date": ISSUE.isoformat(), "pdf": pdf.name,
                                 "parishes": {"a": {"start_page": 0, "end_page": 0}}}))
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: subprocess.CompletedProcess(a, 0, stdout=b"x\f"))
    assert states("derry")[0]["a"] == "invalid_page_map"
    # image-only pages give weak_text (see the test above); every state differs and none is a pass


def test_reviewed_event_checks_all_outputs_and_never_uses_wrong_parish_source(tmp_path):
    day = date(2026, 12, 20)
    text = "Community carols at Holy Trinity Church, 7:30pm."
    from urllib.parse import quote
    p = tmp_path / "parishes/raphoe/stranorlarparish-ocr.html"
    p.parent.mkdir(parents=True)
    p.write_text(f'<p id="pp-source-1">Different notice</p><p id="pp-source-2">{text}</p>')
    url = "https://www.parishpress.ie/parishes/raphoe/stranorlarparish-ocr.html?find=" + quote(text.rstrip('.'), safe="") + "#pp-source-2"
    row = audit.Row("event", day.isoformat(), text, frozenset(), frozenset(), frozenset({url}))
    date_hash = {"last_pdf_week": ISSUE.isoformat(), "last_pdf_sha256": "a" * 64, "outcome": "ok"}
    inventory = {"stranorlarparish": date_hash}
    reviewed = {"stranorlarparish": {"folder": "raphoe", "issue": ISSUE.isoformat(), "pdf_sha256": "a" * 64,
                                    "events": [{"day": day.isoformat(), "text": text, "ocr_excerpt": text}]}}
    modes = {"reader": [row], "broadcast": [row, row], "copy": []}
    checked, problems = audit.check_reviewed_events("raphoe", NOW, (NOW, day), modes, inventory, reviewed, site=tmp_path)
    assert checked == 1
    assert problems[0]["checks"] == {"reader": "matched_reviewed_source", "broadcast": "duplicate_notice",
                                    "copy": "missing_or_changed"}
    wrong = audit.Row("event", day.isoformat(), text, frozenset(), frozenset(),
                      frozenset({url.replace("stranorlarparish", "other")}))
    modes["reader"] = [wrong]
    assert audit.check_reviewed_events("raphoe", NOW, (NOW, NOW), modes, inventory, reviewed, site=tmp_path)[1][0]["checks"] == {
        "reader": "wrong_or_missing_source"}
    for bad_anchor in ("pp-source-1", "pp-source-99"):
        wrong = audit.Row("event", day.isoformat(), text, frozenset(), frozenset(),
                          frozenset({url.replace("pp-source-2", bad_anchor)}))
        modes["reader"] = [wrong]
        assert audit.check_reviewed_events("raphoe", NOW, (NOW, NOW), modes, inventory, reviewed,
                                          site=tmp_path)[1][0]["checks"] == {"reader": "wrong_or_missing_source"}
    p.unlink()
    modes["reader"] = [row]
    assert audit.check_reviewed_events("raphoe", NOW, (NOW, NOW), modes, inventory, reviewed,
                                      site=tmp_path)[1][0]["checks"] == {"reader": "expected_source_unresolved"}
    inventory["stranorlarparish"]["last_pdf_sha256"] = "b" * 64
    assert audit.check_reviewed_events("raphoe", NOW, (NOW, day), modes, inventory, reviewed, site=tmp_path) == (0, [])


def test_mullingar_vigil_heading_keeps_churches_at_same_clock_distinct():
    # 13 December 2026 Mullingar newsletter, p.2: preserve the structural
    # white space around the holiday block and the ordinary intentions column.
    page = """ Confessions: Saturday 19th December 2:00–4:00 pm             Ordinary Mass intentions
    Christmas Eve (Thursday) –11:00 am–4:00 pm                 Walshestown 9am: Intention
                Christmas Eve Vigil Masses:                   Gainstown 11am: Intention
               Cathedral: 6:00 pm & 10:00 pm                  Monday: 7.45am: Intention
                St Paul’s: 6:00 pm & 9:00 pm                  Monday: 10am: Intention
                     Christmas Day                            Tuesday: 9.15am: Intention
         Cathedral: 8:30 am, 11:00 am & 12:30 pm               Tuesday: 10am: Intention
             St Paul’s: 10:30 am & 12:00 pm
                     Walshestown: 9:00 am
                     Brotenstown: 10:00 am
                      Gainstown: 11:00 am
Following Days of Christmas Octave
Saturday 26th December – 10am Mass only"""
    actual = {(n.day, n.clock, n.clue) for n in audit.mass_rows(page, 2)}
    assert actual == {
        ("eve", "18:00", ("cathedral",)), ("eve", "22:00", ("cathedral",)),
        ("eve", "18:00", ("paul",)), ("eve", "21:00", ("paul",)),
        ("day", "08:30", ("cathedral",)), ("day", "11:00", ("cathedral",)),
        ("day", "12:30", ("cathedral",)), ("day", "10:30", ("paul",)),
        ("day", "12:00", ("paul",)), ("day", "09:00", ("walshestown",)),
        ("day", "10:00", ("brotenstown",)), ("day", "11:00", ("gainstown",)),
    }


# Real OCR lines of Dundrum's page 73 (a picture with no text layer), garbled as the site has them.
# Source: docs/parishes/dublin/dundrum-ocr.html, "Page 73", 18/12/2026.
DUNDRUM_OCR = [
    "CHRISTMAS EVE MASSES bee a",
    "Thursday 24th 4.30pm & 6pm (Cantor) Or give an 6-week UCD Lecture Course gee",
    "7.30pm Folk Group Starting downstairs in the New Year - €195 each Sear he sabe ha inann,",
    "Spm Choir",
    "CHRISTMAS DAT MASSESs En: A ery 1935-1989",
    "Friday 25th December gam & 10.30am (Cantor) 2 Third Week of",
    "SACRAMENT OF RECONCILIATION Ascreen-free, mindful path to a lifelong love of music, OR AÍ i",
    "jurday 18th December 12 noon & Sem for you, your children or grandchildren. ette",
]


def _scanned_site(tmp_path, monkeypatch, ocr_lines, outputs=False):
    mega = tmp_path / "mega_pdf"
    mega.mkdir()
    pdf = mega / "derry_mega_bulletin.pdf"
    pdf.write_bytes(b"%PDF-")
    pdf.with_suffix(".pages.json").write_text(json.dumps({
        "date": ISSUE.isoformat(), "pdf": pdf.name, "parishes": {"scanned": {"start_page": 2, "end_page": 2}}}))
    page = "".join(f"<p>{html.escape(line)}</p>\n" for line in ocr_lines)
    folder = tmp_path / "parishes" / "derry"
    folder.mkdir(parents=True)
    (folder / "scanned-ocr.html").write_text(
        '<p class="page-label">Page 1</p><p>Some other parish page</p>\n'
        f'<p class="page-label">Page 2</p>\n{page}', encoding="utf-8")
    if outputs:  # all four listing pages and both copy boxes exist, so only a flag can block readiness
        for directory in ("christmas", "events"):
            for suffix in ("", "broadcast"):
                out = tmp_path / directory / "derry" / suffix / "index.html"
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text('<textarea class="plain"></textarea>', encoding="utf-8")
    strong = b"Fresh bulletin contains prayer marriages collection festive choir baptism music fellowship council pastoral reflection."
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: subprocess.CompletedProcess(a, 0, stdout=strong + b"\f\f"))
    return {"scanned": {"last_pdf_week": ISSUE.isoformat(), "outcome": "ok"}}


def test_image_page_with_christmas_wording_is_flagged_and_blocks_media_readiness(tmp_path, monkeypatch):
    inventory = _scanned_site(tmp_path, monkeypatch, DUNDRUM_OCR, outputs=True)
    r = audit.check_diocese(tmp_path, "derry", NOW, "pdftotext", inventory=inventory)
    assert r["visual_check_flags"] == [{
        "parish": "scanned", "label": "scanned", "page": 2, "ocr_words": ["christmas", "masses", "reconciliation"],
        "staged_pdf_page": "mega_pdf/derry_mega_bulletin.pdf#page=2", "parish_reader": "/parishes/derry/scanned.html"}]
    assert r["coverage"]["by_parish"] == {"scanned": "visual_check_needed"} and r["coverage"]["text_screened"] == 0
    assert r["media_readiness"] == "blocked" and r["missing_outputs"] == []
    # The garbled OCR is only a flag: no notice, count or published row comes from it.
    assert not r["review"] and r["counts"] == {}
    assert audit.summarize([r], [])["visual_check_flags"] == 1


def test_image_page_without_christmas_wording_is_a_gap_but_not_flagged(tmp_path, monkeypatch):
    inventory = _scanned_site(tmp_path, monkeypatch, ["Weekly notices, parish office hours and a bake sale"], outputs=True)
    r = audit.check_diocese(tmp_path, "derry", NOW, "pdftotext", inventory=inventory)
    assert r["source_gaps"] == [{"parish": "scanned", "page": 2, "reason": "scan_or_short_text_needs_visual_review"}]
    assert r["visual_check_flags"] == [] and r["coverage"]["by_parish"] == {"scanned": "weak_text"}
    assert r["media_readiness"] == "unverified"
    # Christmas wording on a different page of the same parish does not flag this page (see the
    # labelling test below).
    page_one_only = tmp_path / "parishes/derry/scanned-ocr.html"
    # (This parish is mapped to page 2 only and labelled with the mega-PDF page number.)
    page_one_only.write_text('<p class="page-label">Page 2</p><p>Bake sale</p>', encoding="utf-8")
    assert audit.check_diocese(tmp_path, "derry", NOW, "pdftotext", inventory=inventory)["visual_check_flags"] == []


def _ocr_words(tmp_path, labels_and_text, start, end, absolute):
    folder = tmp_path / "parishes" / "derry"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "p-ocr.html").write_text(
        "".join(f'<p class="page-label">Page {n}</p><p>{t}</p>\n' for n, t in labels_and_text), encoding="utf-8")
    return audit.ocr_page_words(tmp_path, "derry", "p", start, end, absolute)


def test_ocr_page_labels_are_matched_to_the_right_page_in_every_labelling_style(tmp_path):
    # Labelled from the parish's own page 1 (most parishes): absolute page 5 is the second page.
    own = [(1, "Bake sale"), (2, "Christmas Eve Mass 6pm"), (3, "Notices")]
    assert _ocr_words(tmp_path, own, 4, 6, 5) == ["christmas", "mass"]
    assert _ocr_words(tmp_path, own, 4, 6, 4) == [] and _ocr_words(tmp_path, own, 4, 6, 6) == []
    # Labelled with the mega-PDF page numbers (Dundrum).
    absolute = [(73, "Christmas Eve Masses")]
    assert _ocr_words(tmp_path, absolute, 73, 73, 73) == ["christmas", "masses"]
    # Labels that do not line up with the mapped pages (one label for four pages): search it all.
    assert _ocr_words(tmp_path, [(1, "Reconciliation Saturday")], 12, 15, 14) == ["reconciliation"]
    # No labels at all: search the whole text. No OCR file: nothing to say.
    assert _ocr_words(tmp_path, [], 3, 3, 3) == []
    assert audit.ocr_page_words(tmp_path, "derry", "missing", 3, 3, 3) == []


def _pdf_with_picture(path, size):
    """One A4 page with a coloured picture of `size` (width, height) points in the middle."""
    import pymupdf
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 40, 40), False)
    pix.clear_with(200)
    page.insert_image(pymupdf.Rect(100, 100, 100 + size[0], 100 + size[1]), pixmap=pix)
    doc.save(path)


def test_large_picture_limit_is_one_named_setting_and_a_small_logo_stays_under_it(tmp_path):
    assert audit.LARGE_IMAGE_PAGE_FRACTION == 0.20
    logo, flyer = tmp_path / "logo.pdf", tmp_path / "flyer.pdf"
    _pdf_with_picture(logo, (60, 60))        # about 0.7% of the page
    _pdf_with_picture(flyer, (400, 500))     # about 40% of the page
    assert audit.large_image_pages(logo, {1}) == set()
    assert audit.large_image_pages(flyer, {1}) == {1}
    # Just either side of the named limit.
    just_over, just_under = tmp_path / "over.pdf", tmp_path / "under.pdf"
    page_area = 595 * 842
    side = lambda fraction: (page_area * fraction) ** 0.5
    _pdf_with_picture(just_over, (side(0.21), side(0.21)))
    _pdf_with_picture(just_under, (side(0.19), side(0.19)))
    assert audit.large_image_pages(just_over, {1}) == {1} and audit.large_image_pages(just_under, {1}) == set()
    # A page not asked about, or an unreadable file, never invents a picture.
    assert audit.large_image_pages(flyer, set()) == set() and audit.large_image_pages(tmp_path / "none.pdf", {1}) == set()


def test_text_page_with_a_large_picture_is_not_counted_as_text_screened(tmp_path, monkeypatch):
    inventory = _scanned_site(tmp_path, monkeypatch, [], outputs=True)
    # Page 2 has plenty of text (the fixture's strong text), so only the picture can change its state.
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: subprocess.CompletedProcess(
        a, 0, stdout=b"\f" + b"Fresh bulletin contains prayer marriages collection festive choir baptism music fellowship council pastoral." + b"\f"))
    monkeypatch.setattr(audit, "large_image_pages", lambda pdf, wanted, fraction=0.2: {2} & set(wanted))
    r = audit.check_diocese(tmp_path, "derry", NOW, "pdftotext", inventory=inventory)
    assert r["coverage"]["by_parish"] == {"scanned": "text_plus_image_needs_visual_check"}
    assert r["coverage"]["text_screened"] == 0 and r["coverage"]["source_unverified"] == 1
    assert r["text_with_large_image"] == [{
        "parish": "scanned", "label": "scanned", "page": 2,
        "staged_pdf_page": "mega_pdf/derry_mega_bulletin.pdf#page=2", "parish_reader": "/parishes/derry/scanned.html"}]
    summary = audit.summarize([r], [])
    assert summary["text_with_large_image_pages"] == 1 and summary["parishes_text_screened"] == 0
    assert summary["parishes_by_state"]["text_plus_image_needs_visual_check"] == 1
    # The same page with no large picture is text-screened, as before.
    monkeypatch.setattr(audit, "large_image_pages", lambda pdf, wanted, fraction=0.2: set())
    r = audit.check_diocese(tmp_path, "derry", NOW, "pdftotext", inventory=inventory)
    assert r["coverage"]["by_parish"] == {"scanned": "text_screened"} and r["text_with_large_image"] == []


def test_a_picture_check_that_cannot_run_is_reported_not_silent(tmp_path, monkeypatch):
    inventory = _scanned_site(tmp_path, monkeypatch, [], outputs=True)  # the fixture PDF is not a real PDF
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: subprocess.CompletedProcess(
        a, 0, stdout=b"\f" + b"Fresh bulletin contains prayer marriages collection festive choir baptism music fellowship council pastoral." + b"\f"))
    r = audit.check_diocese(tmp_path, "derry", NOW, "pdftotext", inventory=inventory)
    assert r["image_check_error"].startswith("derry_mega_bulletin.pdf:")
    assert audit.summarize([r], [])["picture_check_failed"] == [r["image_check_error"]]
