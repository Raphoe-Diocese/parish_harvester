import html
import importlib.util
import json
import re
from datetime import date
from pathlib import Path

from tests.mass_page import seen

spec = importlib.util.spec_from_file_location(
    "enrich_site", Path(__file__).resolve().parents[1] / "scripts" / "enrich_site.py"
)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

OCR = """<html><head><title>Ballyroan Text Bulletin</title></head><body>
<div id="ocr-text"><p class="page-label">Page 1</p>
<p>Parish Carol Service: Wednesday December 16th at 7.30pm in the church.</p>
<p>Keash Christmas Bazaar. The Annual Christmas Bazaar takes place on Sunday 13th December at 6 p.m.</p>
<p>Baptisms are on Saturdays at 4 p.m. Caroline Fox RIP.</p>
<p>Christmas Day Masses will be announced later.</p>
</div></body></html>"""


def test_items_need_christmas_word_and_time_and_are_not_repeated():
    items = mod.christmas_items(OCR)
    texts = [t for _, t in items]
    assert any("Carol Service" in t for t in texts)
    assert sum("Bazaar" in t for t in texts) == 1
    assert not any("Caroline" in t for t in texts)          # names are not carols
    assert not any("announced later" in t for t in texts)   # no time, no item
    assert dict((t, k) for k, t in items)[texts[0]] == "service"


def test_run_on_text_is_cut_to_a_window():
    long = "word " * 120 + "Christmas Fair on Sunday at 3pm " + "more " * 120
    items = mod.christmas_items(f"<p>{long}</p>")
    assert items and len(items[0][1]) < 420 and items[0][1].startswith("…")


def test_season():
    assert mod.season_is_on(date(2026, 12, 1)) and mod.season_is_on(date(2027, 1, 10))
    assert not mod.season_is_on(date(2027, 1, 11)) and not mod.season_is_on(date(2026, 8, 1))
    assert mod._baptism_of_the_lord(2027) == date(2027, 1, 10)
    assert mod._baptism_of_the_lord(2028) == date(2028, 1, 9)


def test_season_script_on_every_page_once(tmp_path):
    site, _ = _site(tmp_path)
    first = mod.add_season_script(site)
    assert first >= 2 and mod.add_season_script(site) == 0
    assert "/assets/season.js" in (site / "index.html").read_text()


def _site(tmp_path):
    folder = tmp_path / "parishes" / "achonry"
    folder.mkdir(parents=True)
    (folder / "ballyroan-ocr.html").write_text(OCR)
    (folder / "ballyroan.html").write_text("<html><head><title>Ballyroan Bulletin</title></head><body></body></html>")
    (folder / "oldone-ocr.html").write_text(OCR)
    (tmp_path / "index.html").write_text('<html><head></head><body><div class="topbar"><div class="x">P</div></div></body></html>')
    status = {"parishes": {
        "ballyroan": {"outcome": "ok", "display_name": "Ballyroan", "diocese": "Achonry Diocese",
                      "bulletin_date_uk": "29/11/2026"},
        "oldone": {"outcome": "stale", "display_name": "Old One", "diocese": "Achonry Diocese"},
    }}
    return tmp_path, status


def test_christmas_pages_use_current_parishes_only(tmp_path):
    site, status = _site(tmp_path)
    assert mod.build_christmas(site, status, date(2026, 12, 1)) == 1
    page = (site / "christmas" / "index.html").read_text()
    assert "Ballyroan" in page and "Old One" not in page
    assert (site / "christmas" / "achonry" / "index.html").exists()
    assert 'id="christmas-banner"' in (site / "index.html").read_text()
    assert mod.build_christmas(site, status, date(2026, 8, 1)) == 0


def test_titles_descriptions_and_share(tmp_path):
    site, status = _site(tmp_path)
    mod.improve_pages(site, status)
    page = (site / "parishes" / "achonry" / "ballyroan.html").read_text()
    assert "<title>Ballyroan Parish Newsletter – 29/11/2026 | Achonry | Parish Press</title>" in page
    assert 'name="description"' in page and 'property="og:title"' in page
    assert "/assets/share.js" in page
    mod.improve_pages(site, status)
    assert (site / "parishes" / "achonry" / "ballyroan.html").read_text().count("/assets/share.js") == 1


def test_old_dromore_redirect_keeps_its_local_title(tmp_path):
    folder = tmp_path / "parishes" / "dromore"
    folder.mkdir(parents=True)
    old = folder / "dromore.html"
    redirect = (
        '<html><head><title>Dromore parish, County Down | Parish Press</title>'
        '<meta http-equiv="refresh" content="0; url=/parishes/dromore/dromoreparish.html">'
        '<link rel="canonical" href="/parishes/dromore/dromoreparish.html">'
        '</head><body>County Down</body></html>'
    )
    old.write_text(redirect)
    mod.improve_pages(tmp_path, {"parishes": {"dromore": {"display_name": "Dromore", "diocese": "Clogher"}}})
    assert old.read_text() == redirect


def test_harvest_week_used_when_no_printed_date():
    assert mod._date_uk({"last_pdf_week": "2026-11-29"}) == "29/11/2026"
    assert mod._date_uk({}) == ""


# Real timetables as printed in 29/11/2026 newsletters (Enniskeane, Lisnaskea,
# Inver, Killeigh) and things that are not Mass times.
TIMETABLE = """<div id="ocr-text">
<p>Thursday 24th Christmas Eve 6pm Enniskeane 8pm Ahiohill</p>
<p>Friday 25th Christmas Day 9:30am Castletown 11:30am Enniskeane</p>
<p>Bohola Parish Choir Practice: In preparation for Christmas Eve Mass, a Choir Practice will be held on the Mondays of 30th November at 7pm.</p>
<p>The annual CHRISTMAS DAY DINNER for people on their own on Christmas Day will be held at 1 pm in the Parish Hall.</p>
<p>Thursday 24 April at 10am for the repose of his soul.</p>
<p>Thurs Dec 24th 11am – 12noon &amp; 2pm – 3pm</p>
<p>Christmas Day: £ 5.00 Priest's Due: £ 50.00</p>
</div>"""

HEADING_THEN_TIMES = """<div id="ocr-text">
<p>CHRISTMAS EVE</p>
<p>Ardaghey 6:00pm Drimarone 7:30pm Mountcharles 6:00pm Frosses 8:00pm</p>
<p>Christmas morning: 9.00am Christmas Morning Mass in St. Mary's 11.00am Christmas Morning Mass in Holy Cross. Please support the appeal.</p>
</div>"""


def test_mass_times_keep_churches_and_skip_non_timetables():
    times = mod.christmas_mass_times(TIMETABLE)
    assert times["eve"] == ["6pm Enniskeane 8pm Ahiohill"]
    assert times["day"] == ["9:30am Castletown 11:30am Enniskeane"]


def test_mass_times_under_a_heading_and_repeated_day_words():
    times = mod.christmas_mass_times(HEADING_THEN_TIMES)
    assert times["eve"] == ["Ardaghey 6:00pm Drimarone 7:30pm Mountcharles 6:00pm Frosses 8:00pm"]
    assert times["day"] == ["9.00am Christmas Morning Mass in St. Mary's 11.00am Christmas Morning Mass in Holy Cross"]


def test_mass_times_table_on_diocese_page(tmp_path):
    site, status = _site(tmp_path)
    (site / "parishes" / "achonry" / "ballyroan-ocr.html").write_text("<p>Christmas Masses</p>" + TIMETABLE)
    mod.build_christmas(site, status, date(2026, 12, 6))
    page = (site / "christmas" / "achonry" / "index.html").read_text()
    assert any("Enniskeane" in line and "6pm" in line for line in seen(page))
    assert '<h4 class="day">Christmas Eve <span>Thursday</span></h4>' in page
    assert '<h4 class="day">Christmas Day <span>Friday</span></h4>' in page


# Schedule structure from the 6 December Milford/Rathmullan and Tawnawilly
# OCR pages. The two formats put the church label on opposite sides of the
# day heading.
MILFORD = """<p>Christmas 2026 Masses Times
St Joseph’s Church, Rathmullan: Christmas Eve: 4:00pm &amp; 8:00pm. Christmas Day: 9:00am.
St Peter’s Church, Milford: Christmas Eve: 4:00pm &amp; 8:00pm. Christmas Day: 11:00am.
St Catherine's Church, Oughterlin: Christmas Day: 11:00am.
Our Lady of Lourdes Church, Kerrykeel: Christmas Eve: 6:00pm. Christmas Day: 9:30am.
Star of The Sea Church, Glenvar: Christmas Eve: 6:00pm. Please note: there is a collection at 2pm.</p>"""

TAWNAWILLY = """<p>Christmas Mass Times Christmas Eve: Clar: 6:30pm - Children’s Mass.</p>
<p>Donegal Town: 9:00pm - Vigil Mass Christmas Day: Clar: 10:00am Donegal Town: 11:30am
SVPSt. Agatha's Conference will hold its appeal.</p><p>Christmas collection at 1pm.</p>"""

MILFORD_TIMES = {
    "eve": [
        "St Joseph’s Church, Rathmullan: 4:00pm & 8:00pm",
        "St Peter’s Church, Milford: 4:00pm & 8:00pm",
        "Our Lady of Lourdes Church, Kerrykeel: 6:00pm",
        "Star of The Sea Church, Glenvar: 6:00pm",
    ],
    "day": [
        "St Joseph’s Church, Rathmullan: 9:00am",
        "St Peter’s Church, Milford: 11:00am",
        "St Catherine's Church, Oughterlin: 11:00am",
        "Our Lady of Lourdes Church, Kerrykeel: 9:30am",
    ],
}
TAWNAWILLY_TIMES = {
    "eve": ["Clar: 6:30pm", "Donegal Town: 9:00pm"],
    "day": ["Clar: 10:00am", "Donegal Town: 11:30am"],
}


def test_church_first_keeps_identical_times_at_different_venues():
    assert mod.christmas_mass_times(MILFORD) == MILFORD_TIMES


def test_day_first_keeps_venues_across_ocr_paragraphs_and_discards_notice():
    assert mod.christmas_mass_times(TAWNAWILLY) == TAWNAWILLY_TIMES


def test_both_published_tables_use_the_correct_church_and_day(tmp_path, monkeypatch):
    monkeypatch.setattr(mod, "CURATED_DIR", tmp_path / "no_curated")  # exercise the regex fallback
    site, status = _site(tmp_path)
    folder = site / "parishes" / "raphoe"
    folder.mkdir()
    for key, name, ocr in (
        ("milfordrathmullanparishes", "Milford & Rathmullan", MILFORD),
        ("tawnawillyparish", "Tawnawilly", TAWNAWILLY),
    ):
        (folder / f"{key}-ocr.html").write_text(ocr, encoding="utf-8")
        status["parishes"][key] = {"outcome": "ok", "display_name": name, "diocese": "Raphoe Diocese",
                                   "bulletin_date_uk": "06/12/2026"}
    mod.build_christmas(site, status, date(2026, 12, 7))
    for path in ("christmas/index.html", "christmas/raphoe/index.html"):
        page = (site / path).read_text(encoding="utf-8")
        card = {name: page.split(f">{name}</a></h3>", 1)[1].split("</article>", 1)[0] for name in ("Milford &amp; Rathmullan", "Tawnawilly")}
        assert _day(card["Milford &amp; Rathmullan"], "Christmas Eve") == {
            ("4pm", "St Joseph’s Church, Rathmullan"), ("8pm", "St Joseph’s Church, Rathmullan"), ("4pm", "St Peter’s Church, Milford"),
            ("8pm", "St Peter’s Church, Milford"), ("6pm", "Our Lady of Lourdes Church, Kerrykeel"), ("6pm", "Star of The Sea Church, Glenvar")}
        assert _day(card["Milford &amp; Rathmullan"], "Christmas Day") == {
            ("9am", "St Joseph’s Church, Rathmullan"), ("11am", "St Peter’s Church, Milford"), ("11am", "St Catherine's Church, Oughterlin"),
            ("9:30am", "Our Lady of Lourdes Church, Kerrykeel")}
        assert _day(card["Tawnawilly"], "Christmas Eve") == {("6:30pm", "Clar"), ("9pm", "Donegal Town")}
        assert _day(card["Tawnawilly"], "Christmas Day") == {("10am", "Clar"), ("11:30am", "Donegal Town")}
        assert "SVP" not in card["Tawnawilly"]


def test_noon_range_in_confessions_is_not_a_christmas_eve_mass():
    schedule = """<p>Confessions for Christmas. Kiskeam Church on 21 December at 8.00pm.</p>
    <p>Boherbue Church - Christmas Eve - 12:00 noon - 1.00pm.</p>
    <p>for Christmas Eve Kiskeam at 7.00pm. Boherbue at 8.30pm.</p>
    <p>for Christmas Day Kiskeam at 10.00am. Boherbue at 11.30am.</p>"""
    assert mod.christmas_mass_times(schedule) == {
        "eve": ["Kiskeam at 7.00pm. Boherbue at 8.30pm"],
        "day": ["Kiskeam at 10.00am. Boherbue at 11.30am"],
    }


def _day(card, day):
    """{(time, church)} a reader sees under one day of a parish's card."""
    rows = card.split(f'<h4 class="day">{day}', 1)[1].split("</ul>", 1)[0]
    return {(html.unescape(re.sub("<[^>]+>", "", t)), html.unescape(w))
            for t, w in re.findall(r'<span class="t[^"]*">(.*?)</span> <span class="w">([^<]*)', rows)}


def test_each_displayed_time_links_straight_to_its_ocr_paragraph(tmp_path):
    site, status = _site(tmp_path)
    ocr = site / "parishes" / "achonry" / "ballyroan-ocr.html"
    ocr.write_text("""<p>Some unrelated text before the timetable.</p>
    <p>Christmas Eve: Parish Church at 9pm.</p>
    <p>Christmas Day: Chapel at 10:30am.</p>
    <p>Advent reconciliation service at 5pm.</p>""")
    mod.build_christmas(site, status, date(2026, 12, 7))
    source = ocr.read_text()
    assert '<p id="pp-source-2">Christmas Eve: Parish Church at 9pm.' in source
    assert '<p id="pp-source-3">Christmas Day: Chapel at 10:30am.' in source
    assert '<p id="pp-source-4">Advent reconciliation service at 5pm.' in source
    for target in ("christmas/index.html", "christmas/achonry/index.html"):
        table = (site / target).read_text()
        assert re.search(r'ballyroan-ocr\.html\?find=[^"]+#pp-source-2">9pm</a>', table)
        assert re.search(r'ballyroan-ocr\.html\?find=[^"]+#pp-source-3">10:30am</a>', table)
        assert "Advent reconciliation service" not in table  # it says no date, so it helps nobody
    mod.build_christmas(site, status, date(2026, 12, 7))
    assert ocr.read_text() == source


def test_inline_trailing_day_does_not_reverse_times_or_guess_am(tmp_path):
    site, status = _site(tmp_path)
    ocr = site / "parishes" / "achonry" / "ballyroan-ocr.html"
    ocr.write_text("<p>Christmas Masses this year will be at 6pm &amp; 9pm on Christmas Eve "
                   "and at 10.30 on Christmas Day.</p>")
    assert mod.christmas_mass_times(ocr.read_text()) == {
        "eve": ["6pm & 9pm"], "day": ["10.30"],
    }
    mod.build_christmas(site, status, date(2026, 12, 7))
    page = (site / "christmas" / "achonry" / "index.html").read_text()
    assert seen(page) == ["Mass, 6pm", "Mass, 9pm"]
    assert "10.30" not in page and "10:30" not in page


def test_december_26_label_cannot_trail_christmas_day_mass():
    schedule = "<p>Christmas Day Glin at 11am Dec 26th St. Stephens Day – Foynes 6pm.</p>"
    assert mod.christmas_mass_times(schedule)["day"] == ["Glin at 11am"]


def test_day_first_churches_continue_across_paragraphs():
    schedule = """<p>Christmas Mass Schedule 2026 Christmas Eve The Immaculate Conception Church, Listry 5:30pm.</p>
    <p>Sacred Heart Church Milltown 10:00pm. Christmas Day: The Immaculate Conception Church, Listry 8:00am.</p>
    <p>Sacred Heart Church Milltown 11:15am. Priest on Duty this Weekend.</p>"""
    assert mod.christmas_mass_times(schedule) == {
        "eve": ["The Immaculate Conception Church, Listry: 5:30pm", "Sacred Heart Church Milltown: 10:00pm"],
        "day": ["The Immaculate Conception Church, Listry: 8:00am", "Sacred Heart Church Milltown: 11:15am"],
    }


def test_school_belongs_to_following_carol_notice_not_mass_venue():
    schedule = "<p>Christmas Day – 25th December Dunboe – 9.30am St Johns 11.00am St John’s Primary School – Carol Service.</p>"
    assert mod.christmas_mass_times(schedule)["day"] == ["Dunboe – 9.30am St Johns 11.00am"]

def test_derriaghy_source_highlight_includes_both_printed_vigil_clocks(tmp_path):
    from urllib.parse import parse_qs, urlsplit

    listing = "Vigil Mass St. Anne's 5:00pm, St. Colman's 7:30pm"
    source = "<html><head></head><body><p>Christmas Mass times, " + listing + ", Christmas Day Mass 9:30pm.</p></body></html>"
    path = tmp_path / "derriaghy-ocr.html"
    path.write_text(source)
    records = mod._source_records(path, source)
    url = urlsplit(mod._source_link("/parishes/example/derriaghy-ocr.html", records, listing, "eve"))
    assert url.fragment == "pp-source-1"
    assert parse_qs(url.query)["find"] == [listing]
    assert "parish-source-highlight.js" in path.read_text()
    assert "parish-source-highlight.css" in path.read_text()


def test_noncontiguous_listing_cites_original_venue_and_time_not_reconstructed_text():
    source = "St Joseph's Church, Rathmullan: Christmas Eve: 4:00pm & 8:00pm. St Peter's Church, Milford: Christmas Eve: 4:00pm & 8:00pm."
    listed = "St Peter’s Church, Milford: 4:00pm & 8:00pm"
    assert mod._printed_excerpt(source, listed, "St Peter's Church") == (
        "St Peter's Church, Milford: Christmas Eve: 4:00pm & 8:00pm"
    )


def test_parish_page_cites_only_its_matching_embedded_ocr(tmp_path):
    site, status = _site(tmp_path)
    folder = site / "parishes" / "achonry"
    main = folder / "ballyroan.html"
    ocr = folder / "ballyroan-ocr.html"
    chunks = (
        "<p>Christmas Eve: Parish Church at 9pm.</p>"
        "<p>Christmas Day: Chapel at 10:30am.</p>"
        "<p>Advent reconciliation service at 5pm.</p>"
    )
    ocr.write_text("<html><head></head><body>" + chunks + "</body></html>")
    main.write_text(
        '<html><head></head><body><p>Unrelated parish intro.</p>'
        '<div id="panel-pdf">Original PDF</div><div id="panel-ocr">'
        '<div id="ocr-panel"><div><p>Embedded heading only.</p></div>'
        + chunks.replace('Chapel at 10:30am', 'Chapel at 11:30am')
        + '</div><div class="note-box">Read the PDF</div></div></body></html>'
    )
    day = date(2026, 12, 7)
    mod.build_christmas(site, status, day)
    mod.add_find_script(site)
    before = main.read_text()
    assert '<p>Unrelated parish intro.</p>' in before
    assert '<p id="pp-source-2">Christmas Eve: Parish Church at 9pm.</p>' in before
    assert '<a href="#panel-pdf">Check the original PDF ↑</a>' in before
    assert 'parish-source-highlight.css?v=4' in before
    assert 'parish-pdf-source.js' in before
    assert 'parish-pdf-source.js' not in ocr.read_text()
    for target in ("christmas/index.html", "christmas/achonry/index.html"):
        table = (site / target).read_text()
        assert re.search(r'ballyroan\.html\?find=[^"]+#pp-source-2">9pm</a>', table)
    mod.build_christmas(site, status, day)
    mod.add_find_script(site)
    assert main.read_text() == before


def test_repeated_quote_in_parish_page_does_not_guess_at_source(tmp_path):
    ocr = tmp_path / "example-ocr.html"
    main = tmp_path / "example.html"
    quote = "<p>Vigil Mass at 7:30pm.</p>"
    ocr.write_text(quote)
    main.write_text('<div id="panel-pdf"></div><div id="ocr-panel">' +
                    quote * 2 + '</div><div class="note-box"></div>')
    entry, cite = mod._citation_source(ocr, quote)
    assert entry.endswith("example.html#panel-ocr")
    assert "-ocr.html?find=" in cite("Vigil Mass at 7:30pm")


def test_parish_head_does_not_advertise_a_withheld_issue(tmp_path):
    site, status = _site(tmp_path)
    page = site / "parishes" / "achonry" / "ballyroan.html"
    shell = (
        '<html><head><title>Current 29/11/2026</title>'
        '<meta name="description" content="This week 29/11/2026">'
        '<meta property="og:title" content="Current 29/11/2026">'
        '<meta property="og:description" content="This week 29/11/2026">'
        '</head><body><iframe data-pdf-url="{url}"></iframe>'
        '<p data-no-bulletin="1">No searchable text</p></body></html>'
    )
    page.write_text(shell.format(url=""))
    mod.improve_pages(site, status)
    result = page.read_text()
    assert "29/11/2026" not in result.split("</head>")[0]
    assert result.count("No newsletter is available on this page.") == 2
    mod.improve_pages(site, status)
    assert page.read_text() == result
    page.write_text(shell.format(url="https://example.org/bulletin.pdf"))
    mod.improve_pages(site, status)
    assert "<title>Ballyroan Parish Newsletter – 29/11/2026" in page.read_text()
    assert "No newsletter is available on this page." not in page.read_text()


def test_split_schedule_stops_before_unrelated_notice():
    cells = ["Christmas Mass Schedule", "Christmas Eve", "North", "6:00pm",
             "South", "8:00pm", "Christmas Day", "South", "10:00am",
             "Please contact the office.", "North", "11:00am"]
    markup = "".join(f"<p>{line}</p>" for line in cells)
    assert mod.christmas_mass_times(markup) == {
        "eve": ["North: 6:00pm", "South: 8:00pm"], "day": ["South: 10:00am"]}
    assert mod._split_mass_table(cells[1:]) is None


def test_split_dates_do_not_give_a_carol_heading_the_next_mass_date():
    source = ("<p>Christmas Hooley on 9th</p><p>December at 8pm.</p>"
              "<p>School Carol Service</p><p>12th Dec</p><p>Saturday</p><p>Vigil Mass</p>")
    assert mod.event_items(source, date(2026, 12, 7)) == [
        (date(2026, 12, 9), "Christmas Hooley on 9th December at 8pm.")]


def test_pdf_viewer_title_differs_from_parish_page_title(tmp_path):
    """Site fix 7: a parish page and its -pdf viewer never share one title."""
    site, status = _site(tmp_path)
    folder = site / "parishes" / "achonry"
    (folder / "ballyroan-pdf.html").write_text("<html><head><title>Ballyroan PDF</title></head><body></body></html>")
    mod.improve_pages(site, status)
    main = (folder / "ballyroan.html").read_text()
    pdf = (folder / "ballyroan-pdf.html").read_text()
    assert "<title>Ballyroan Parish Newsletter – 29/11/2026 | Achonry | Parish Press</title>" in main
    assert "<title>Ballyroan Parish Newsletter (PDF) – 29/11/2026 | Achonry | Parish Press</title>" in pdf
