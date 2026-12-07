import json
from datetime import date

from scripts import enrich_site as es

TODAY = date(2026, 12, 7)


def _page(*paras):
    return "".join(f"<p>{p}</p>" for p in paras)


def _items(*paras, today=TODAY, year=2026):
    return es.event_items(_page(*paras), today, year)


def test_keeps_events_with_dates():
    got = _items(
        "Christmas Craft Fair: Saturday 12th December, 2pm-5pm in the school hall.",
        "Table Quiz in the Shamrock Bar on Sat 12 Dec at 9pm.",
        "Santa visits the parish centre on Sunday 13/12 from 2pm.",
        "Bingo every week. Friday 11th December at 8pm in the hall.",
    )
    assert [d for d, _ in got] == [date(2026, 12, 12), date(2026, 12, 12), date(2026, 12, 13), date(2026, 12, 11)]
    assert "Christmas Craft Fair" in got[0][1]


def test_drops_mass_times_deaths_and_money():
    got = _items(
        "Saturday 12th December 6.30pm Vigil Mass for the people of the parish.",
        "Friday 11th December Mass at 7pm. Mass times will be as normal.",
        "Funeral of Mary Murphy takes place on Tuesday 8th December, a concert of prayer.",
        "John Smith Anniversary Mass on Sunday 13th December at 11am, draw for Mass cards.",
        "Church gate collection for the SVP on Saturday 12th December.",
        "Safeguarding: bingo club notice, call Margaret on Friday 11th December.",
    )
    assert got == []


def test_drops_past_and_undated_and_too_far():
    got = _items(
        "Christmas Fair was held on Saturday 5th December.",
        "Christmas Fair in the hall. All welcome, details to follow.",
        "Bingo on Friday 22nd January 2027 at 8pm.",
        "Concert on Sunday 13th December 2025.",
    )
    assert got == []


def test_date_formats_and_yearless_rollover():
    dec = date(2026, 12, 28)
    got = es.event_items(_page("Bingo night on Tuesday 5th January in the hall."), dec, 2026)
    assert got and got[0][0] == date(2027, 1, 5)  # weekday matches 2027, not 2026
    got = es.event_items(_page("New Year dance on 8 Jan at 9pm."), dec, 2026)
    assert got and got[0][0] == date(2027, 1, 8)
    got = es.event_items(_page("Quiz night December 11th at 8pm."), TODAY, 2026)
    assert got and got[0][0] == date(2026, 12, 11)
    got = es.event_items(_page("Quiz night on 11/12/2026 at 8pm."), TODAY, 2026)
    assert got and got[0][0] == date(2026, 12, 11)
    assert es.event_items(_page("Bingo on Saturday 11th December."), TODAY, 2026) == []  # wrong weekday (OCR slip)


def test_date_line_takes_event_name_from_previous_sentence():
    got = _items("Christmas Fair. Sat 12th Dec, 12 - 5pm in the hall.")
    assert got and got[0][0] == date(2026, 12, 12) and "Christmas Fair" in got[0][1]


def test_strips_phone_numbers_and_emails():
    got = _items("Coffee Morning in the hall on Saturday 12th December at 11am. For tickets call Mary on 087 1234567 "
                 "or email mary@example.ie or 074-9123456.")
    text = got[0][1]
    assert "087" not in text and "074" not in text and "@" not in text
    assert "Coffee Morning" in text and len(text) <= es.EVENT_MAX_CHARS + 2


def test_short_text():
    long = "Bingo " + "and a very long list of things to do " * 12 + "on Friday 11th December at 8pm " + "more words " * 20
    got = _items(long)
    assert got and len(got[0][1]) <= es.EVENT_MAX_CHARS + 2


def test_build_events_pages_banner_and_dedupe(tmp_path):
    site = tmp_path
    for key, name in (("ardara", "Ardara"), ("glenties", "Glenties"), ("derrykey", "Derrykey")):
        folder = "raphoe" if key != "derrykey" else "derry"
        (site / "parishes" / folder).mkdir(parents=True, exist_ok=True)
        notice = _page("Christmas Craft Fair on Saturday 12th December, 2pm-5pm in the hall. All welcome.")
        (site / "parishes" / folder / f"{key}-ocr.html").write_text(notice)
        if key == "ardara":
            (site / "parishes" / folder / f"{key}.html").write_text(
                '<div id="panel-pdf"></div><div id="ocr-panel">' +
                notice + '</div><div class="note-box"></div>'
            )
    (site / "dioceses" / "raphoe").mkdir(parents=True)
    (site / "dioceses" / "raphoe" / "index.html").write_text(
        '<html><head><title>x</title></head><body>'
        '<header class="header has-hero"><a class="back-link" href="/">back</a>'
        '<div id="christmas-banner" class="hero-line"><a href="/christmas/raphoe/">c</a></div></header><main>m</main></body></html>'
    )
    status = {"parishes": {k: {"outcome": "ok", "display_name": k.title(), "diocese": d, "last_pdf_week": "2026-12-06"}
                           for k, d in (("ardara", "Raphoe Diocese"), ("glenties", "Raphoe Diocese"),
                                        ("derrykey", "Derry Diocese"))}}
    assert es.EVENT_DIOCESES is None
    assert es.build_events(site, status, TODAY) == 2
    page = (site / "events" / "raphoe" / "index.html").read_text()
    assert "Saturday 12/12/2026" in page
    for key, suffix in (("ardara", ""), ("glenties", "-ocr")):
        assert f"/parishes/raphoe/{key}{suffix}.html?find=" in page and "#pp-source-1" in page
        assert 'id="pp-source-1"' in (site / "parishes" / "raphoe" / f"{key}{suffix}.html").read_text()
    assert page.count("Christmas Craft Fair") == 1  # near-identical items merged
    assert 'rel="canonical" href="https://www.parishpress.ie/events/raphoe/"' in page and "share.js" in page
    assert (site / "events" / "derry").exists()  # every diocese now
    assert "/events/raphoe/" in (site / "events" / "index.html").read_text()
    home = (site / "dioceses" / "raphoe" / "index.html").read_text()
    assert home.index("christmas-banner") < home.index("events-banner") < home.index("</header>") < home.index("<main>")
    assert "#1a6b6b" in home
