import json
from datetime import date

import pytest

from scripts import enrich_site as es

TODAY = date(2026, 12, 7)


@pytest.fixture(autouse=True)
def usual_method(monkeypatch):
    """These tests are about the usual method: every other diocese, and Raphoe if its cards cannot be made.
    Raphoe's own cards are tested in test_whats_on_cards_2026_12_28.py."""
    monkeypatch.setattr(es, "CARD_DIOCESES", ())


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


def test_no_title_or_time_inherited_from_preceding_dated_notice():
    got = _items(
        "Sun 13th Dec. 3rd Sun. Advent, Carol Service, 5.00 – 6.00 pm. JOY.",
        "Sun 20th Dec. 4th Sun. Advent, 5.00 – 6.00 pm. LOVE.",
    )
    assert got and {d for d, _ in got} == {date(2026, 12, 13)}
    merged = ("Tuesday 6.30 pm: St Mary’s, Cloughcor Carols by Candlelight will take place "
              "on Wednesday 9th December at 7.00 pm")
    assert "different clocks" in es._event_problem(merged, merged, TODAY)
    joined = "Christmas concert on Thursday 10 December; drama on Tuesday 29 December at 6pm"
    assert "more than one upcoming date" in es._event_problem(joined, joined, TODAY)


def test_reviewed_event_pins_issue_pdf_and_preserves_ocr_citation_in_broadcast(tmp_path, monkeypatch):
    issue = "2026-12-06"
    pdf_hash = "7" * 64
    reviewed = tmp_path / "reviewed.json"
    site = tmp_path / "site"
    folder = site / "parishes" / "raphoe"
    folder.mkdir(parents=True)
    excerpt = "Member Appreciation Evening December 13th @6pm in the Bosco Centre"
    ocr = _page("AGM on 12 December at 7.30pm in the Abbey Hotel and " + excerpt)
    main = '<div id="panel-pdf"></div><div id="ocr-panel">' + ocr + '</div><div class="note-box"></div>'
    (folder / "sample.html").write_text(main)
    (folder / "sample-ocr.html").write_text(ocr)
    reviewed.write_text(json.dumps({"schema_version": 1, "parishes": {"sample": {
        "folder": "raphoe", "issue": issue, "pdf_sha256": pdf_hash,
        "suppress": ["Member Appreciation Evening"],
        "events": [
            {"day": "2026-12-13", "text": "Member Appreciation Evening, 6pm at the Bosco Centre.", "ocr_excerpt": excerpt},
            {"day": "2026-12-12", "text": "Christmas Procession", "pdf": "https://example.org/bulletin.pdf#page=2"},
            {"day": "2026-12-13", "text": "Do not publish", "ocr_excerpt": "Not a real OCR snippet"},
        ],
    }}}))
    monkeypatch.setattr(es, "REVIEWED_EVENTS_PATH", reviewed)
    row = {"outcome": "ok", "display_name": "Sample", "diocese": "Raphoe Diocese",
           "last_pdf_week": issue, "last_pdf_sha256": pdf_hash}
    status = {"parishes": {"sample": row}}

    preview = es.event_entries(site, status, TODAY, link=False)
    assert len(preview["by_slug"]["raphoe"]["events"]) == 2
    assert len(preview["review"]) == 1
    assert (folder / "sample.html").read_text() == main  # the audit is read-only

    assert es.build_events(site, status, TODAY) == 2
    for dest in (site / "events" / "raphoe", site / "events" / "raphoe" / "broadcast"):
        page = (dest / "index.html").read_text()
        assert "6pm at the Bosco Centre." in page and "Abbey Hotel" not in page
        assert "/parishes/raphoe/sample.html?find=" in page and "#pp-source-1" in page
        assert "https://example.org/bulletin.pdf#page=2" in page and "Original bulletin PDF" in page
        assert "Do not publish" not in page
    broadcast = (site / "events" / "raphoe" / "broadcast" / "index.html").read_text()
    assert "https://www.parishpress.ie/parishes/raphoe/sample.html?find=" in broadcast

    for change in ({"last_pdf_sha256": "a" * 64}, {"last_pdf_week": "2026-12-13"}):
        wrong_issue = {"parishes": {"sample": dict(row, **change)}}
        entries = es.event_entries(site, wrong_issue, TODAY, link=False)["by_slug"]["raphoe"]["events"]
        assert not any(p.get("reviewed") for ev in entries for p in ev["parishes"])


def test_explicit_new_heading_and_date_only_continuation_are_kept():
    got = _items(
        "Concludes at 5pm with a cuppa! (Sponsored by the Cursillo Community) "
        "LETTERKENNY CATHEDRAL QUARTER CHRISTMAS EVENT, Church Lane,",
        "Sat 12th Dec, 12 – 5pm.",
        "Advent Exposition & Reconciliation will take place in St Peter’s Church from 7:30pm until 8:30pm, on",
        "Friday 11th December &",
        "Friday 18th December.",
    )
    town = next(t for d, t in got if d == date(2026, 12, 12))
    assert town.startswith("LETTERKENNY CATHEDRAL QUARTER") and "cuppa" not in town
    assert all(any(d == date(2026, 12, day) and "Advent Exposition" in text for d, text in got) for day in (11, 18))


def test_variant_notices_merge_with_each_sources_own_excerpt(tmp_path):
    site = tmp_path / "site"
    folder = site / "parishes" / "raphoe"
    folder.mkdir(parents=True)
    notices = {
        "first": "There will be an Ultreya in Donegal Town on Wednesday the 9th Dec - 7:30pm in the Church of Ireland hall (opposite castle).",
        "second": "Cursillo: An Ultreya in Donegal Town on Wed 9th December at 7.30pm in the Church of Ireland Hall.",
    }
    for key, notice in notices.items():
        (folder / f"{key}-ocr.html").write_text(_page(notice))
    status = {"parishes": {key: {"outcome": "ok", "display_name": key.title(),
                                 "diocese": "Raphoe Diocese", "last_pdf_week": "2026-12-06"}
                            for key in notices}}
    result = es.event_entries(site, status, TODAY)
    events = result["by_slug"]["raphoe"]["events"]
    assert len(events) == 1
    assert {p["key"] for p in events[0]["parishes"]} == set(notices)
    assert all(p["notice"] in p["source"] and "#pp-source-" in p["url"] for p in events[0]["parishes"])
    es.build_events(site, status, TODAY)
    for sub in ("index.html", "broadcast/index.html"):
        generated = (site / "events" / "raphoe" / sub).read_text()
        assert "First" in generated and "Second" in generated
        assert generated.count("Ultreya in Donegal Town") == (2 if sub.startswith("broadcast") else 1)


def test_distinct_sessions_and_venues_are_not_merged():
    def event(text, day=13, key="test"):
        return {"date": date(2026, 12, day), "text": text,
                "parishes": [{"key": key, "href": key}]}

    assert not es._same_published_notice(
        event("Christmas Carol Service on 13 December at 7pm in St Mary's Church, Rathdrum."),
        event("Christmas Carol Service on 13 December at 7pm in St Mary's Church, Saggart."),
    )
    assert not es._same_published_notice(
        event("Youth 2000 Christmas Retreat in Newbridge on 13 December at 7pm."),
        event("Youth 2000 Christmas Retreat in Newbridge on 13 December at 9pm."),
    )
    assert not es._same_published_notice(
        event("Youth 2000 Christmas Retreat in Newbridge at 7pm."),
        event("Youth 2000 Christmas Retreat in Newbridge at 7pm.", day=14),
    )
    assert not es._same_published_notice(
        event("Youth 2000 Christmas Retreat at 7pm in Newbridge."),
        event("Youth 2000 Christmas Retreat at 7pm in Galway."),
    )
    assert not es._same_published_notice(
        event("Youth 2000 Christmas Retreat in Newbridge 13th–14th December."),
        event("Youth 2000 Christmas Retreat in Newbridge 13th–15th December."),
    )


def test_reviewed_letterkenny_pop_up_groups_both_bulletins_and_cites_its_own_clock(tmp_path):
    reviewed = json.loads(es.REVIEWED_EVENTS_PATH.read_text())["parishes"]
    keys = ("drive-1m6sogz3de", "steunanscathedral")
    parents = tmp_path / "parishes" / "raphoe"
    parents.mkdir(parents=True)
    raw = [
        _page(
            "Concludes at 5pm with a cuppa! (Sponsored by the Cursillo Community who warmly welcome everyone) "
            "LETTERKENNY CATHEDRAL QUARTER CHRISTMAS EVENT, Church Lane,",
            "Sat 12th Dec, 12 – 5pm. Music, craft stalls, raffle, Christmas gift wrapping service.",
        ),
        _page(
            "Saturday 12th December LETTERKENNY CATHEDRAL QUARTER, Church Lane are having a "
            "POP UP CHRISTMAS EVENT from 12 noon - 5pm."
        ),
    ]
    for key, body in zip(keys, raw):
        (parents / f"{key}-ocr.html").write_text(body, encoding="utf-8")
        (parents / f"{key}.html").write_text(
            '<div id="panel-pdf"></div><div id="ocr-panel">' + body + '</div><div class="note-box"></div>',
            encoding="utf-8",
        )
    status = {"parishes": {key: {
        "outcome": "ok", "diocese": "Raphoe Diocese", "display_name": key,
        "last_pdf_week": reviewed[key]["issue"], "last_pdf_sha256": reviewed[key]["pdf_sha256"],
    } for key in keys}}
    # The Irish Martyrs issue now also supplies a separately verified,
    # PDF-backed Lurgybrack carol service.
    assert es.build_events(tmp_path, status, date(2026, 12, 8)) == 2
    caption = "Letterkenny Cathedral Quarter pop-up Christmas event, Church Lane, noon to 5pm."
    normal = (tmp_path / "events" / "raphoe" / "index.html").read_text()
    printable = (tmp_path / "events" / "raphoe" / "broadcast" / "index.html").read_text()
    assert normal.count(caption) == 1
    assert printable.count(caption) == 2  # rendered row plus copy-to-clipboard
    for page in (normal, printable):
        assert "drive-1m6sogz3de.html?find=Sat%2012th%20Dec" in page
        assert "#pp-source-2" in page
        assert "steunanscathedral.html?find=Saturday%2012th%20December" in page
        assert "?find=5pm#" not in page and "cuppa" not in page


def test_reviewed_ongoing_notice_is_listed_now_not_on_its_end_date():
    raw = "Christmas Crib: open every day until 20 January from 10.30am–5.30pm."
    record = {"events": [{
        "day": "2026-12-06", "until": "2027-01-20",
        "text": "Christmas Crib, open daily until 20 January, 10:30am–5:30pm.",
        "ocr_excerpt": raw,
    }]}
    link = "/parishes/armagh/example.html?find=Christmas+Crib#pp-source-4"
    for requested_day in (date(2026, 12, 9), date(2027, 1, 19)):
        rows, held = es._reviewed_event_rows(record, requested_day, lambda _: link, raw)
        assert len(rows) == 1 and not held and rows[0][0] == requested_day and rows[0][2] == link
    assert es._reviewed_event_rows(record, date(2027, 1, 20), lambda _: link, raw) == ([], [])
    rows, held = es._reviewed_event_rows(record, date(2026, 12, 9), lambda _: link, "unrelated")
    assert not rows and len(held) == 1
    invalid = {"events": [dict(record["events"][0], until="not a date")]}
    rows, held = es._reviewed_event_rows(invalid, date(2026, 12, 9), lambda _: link, raw)
    assert not rows and "later end date" in held[0]["reason"]


def test_reviewed_distinct_concerts_share_precise_source_without_merging(tmp_path):
    today = date(2026, 12, 15)
    key = "dundalkstjosephs"
    reviewed = json.loads(es.REVIEWED_EVENTS_PATH.read_text())["parishes"][key]
    site = tmp_path / "site"
    folder = site / "parishes" / "armagh"
    folder.mkdir(parents=True)
    pages = (
        "<p>On the 20th of December the Cross-Border Orchestra will present two</p>"
        "<p>concerts in St. Joseph’s - the first at 5pm and the second at 7.30pm.</p>"
    )
    (folder / f"{key}-ocr.html").write_text(pages, encoding="utf-8")
    (folder / f"{key}.html").write_text(
        '<div id="panel-pdf"></div><div id="ocr-panel">' + pages + '</div><div class="note-box"></div>',
        encoding="utf-8",
    )
    status = {"parishes": {key: {
        "outcome": "ok", "diocese": "Armagh Diocese", "display_name": "St Joseph’s Dundalk",
        "last_pdf_week": reviewed["issue"], "last_pdf_sha256": reviewed["pdf_sha256"],
    }}}
    assert es.build_events(site, status, today) == 2
    for name, mult in (("index.html", 1), ("broadcast/index.html", 2)):
        rendered = (site / "events" / "armagh" / name).read_text()
        for clock in ("5pm", "7:30pm"):
            assert rendered.count(f"Cross-Border Orchestra concert, {clock} at St Joseph’s Church, Dundalk.") == mult
        assert f"/parishes/armagh/{key}.html?find=" in rendered and "#pp-source-2" in rendered


def test_reviewed_event_does_not_suppress_a_second_performance():
    first = "Orchestra concert at 5pm in St Joseph’s Church, Dundalk."
    second = "Orchestra concert at 7.30pm in St Joseph’s Church, Dundalk."
    assert not es._same_event(first, second)
    assert es._same_event(second, second.replace("7.30pm", "7:30pm"))


def test_reviewed_raphoe_carol_date_and_tree_citation_match_original(tmp_path):
    from html import unescape
    import re

    today = date(2026, 12, 9)
    site = tmp_path / "site"
    folder = site / "parishes" / "raphoe"
    folder.mkdir(parents=True)
    reviewed = json.loads(es.REVIEWED_EVENTS_PATH.read_text())["parishes"]
    fixtures = {
        "drive-1m6sogz3de": _page("LURGYBRACK CAROL SERVICE 12th Dec"),
        "glenfin-parish": _page(
            "this Sunday 6th December at 6pm in the GAA Clubhouse Hall",
            "tree will be lit on Sunday 13th December at",
            "6pm.",
        ),
    }
    status = {"parishes": {}}
    for key, raw in fixtures.items():
        (folder / f"{key}-ocr.html").write_text(raw, encoding="utf-8")
        (folder / f"{key}.html").write_text(
            '<div id="panel-pdf"></div><div id="ocr-panel">' + raw + '</div><div class="note-box"></div>',
            encoding="utf-8",
        )
        status["parishes"][key] = {
            "outcome": "ok", "diocese": "Raphoe Diocese", "display_name": key,
            "last_pdf_week": reviewed[key]["issue"],
            "last_pdf_sha256": reviewed[key]["pdf_sha256"],
        }
    assert es.build_events(site, status, today) == 2
    normal = (site / "events/raphoe/index.html").read_text()
    broadcast = (site / "events/raphoe/broadcast/index.html").read_text()
    match = re.search(r'<textarea[^>]*id="pp-plain"[^>]*>(.*?)</textarea>', broadcast, re.S)
    plain = unescape(match[1])
    for output in (normal, plain):
        assert "Friday 11/12/2026" in output
        assert "Lurgybrack Carol Service, 10:30am." in output
        assert "Original bulletin PDF" in output and "drive-1m6sogz3de.pdf#page=1" in output
        assert "Saturday 12/12/2026" not in output
        assert "Community Christmas Tree lighting, 6pm." in output
        assert "glenfin-parish.html?find=tree%20will%20be%20lit" in output and "#pp-source-2" in output
        assert "glenfin-parish-ocr.html" not in output and "?find=6pm" not in output


def test_reviewed_event_cross_line_context_cites_exact_clip_and_separates_other_sessions(tmp_path):
    from html import unescape
    from urllib.parse import parse_qs, urlsplit
    import re

    today = date(2026, 12, 10)
    event_day = date(2026, 12, 13)
    key = "glenfin-parish"
    data = json.loads(es.REVIEWED_EVENTS_PATH.read_text())["parishes"][key]
    reviewed = next(e for e in data["events"] if "Advent Reflection" in e["text"])
    source_lines = (
        "Please join us at the Parish Centre, Stranorlar at 3.00pm on Sun-",
        "day the 13th of December for a 30 min Adoration. Facilitated by",
        "Fr Kieran McAteer followed by a talk and music. The Cursillo",
        "Community will host a cuppa! All welcome.",
    )
    assert reviewed["ocr_excerpt"] == " ".join(source_lines)

    site = tmp_path / "site"
    parish = site / "parishes" / "raphoe"
    parish.mkdir(parents=True)
    body = _page(
        *source_lines,
        "Cursillo Advent Reflection at 4pm in the Parish Centre, Stranorlar on Sunday 13th December.",
        "Cursillo Advent Reflection at 3pm in St Mary’s Church on Sunday 13th December.",
    )
    (parish / f"{key}-ocr.html").write_text(body, encoding="utf-8")
    (parish / f"{key}.html").write_text(
        '<div id="panel-pdf"></div><div id="ocr-panel">' + body + '</div><div class="note-box"></div>',
        encoding="utf-8",
    )
    status = {"parishes": {key: {
        "outcome": "ok", "diocese": "Raphoe Diocese", "display_name": "Glenfin",
        "last_pdf_week": data["issue"], "last_pdf_sha256": data["pdf_sha256"],
    }}}
    emitted = es.event_entries(site, status, today)["by_slug"]["raphoe"]["events"]
    item, = [ev for ev in emitted if ev["text"] == reviewed["text"]]
    assert item["date"] == event_day
    assert any("4pm" in ev["text"] for ev in emitted)
    assert any("St Mary’s Church" in ev["text"] for ev in emitted)
    source = urlsplit(item["parishes"][0]["url"])
    args = parse_qs(source.query)
    assert source.path == f"/parishes/raphoe/{key}.html" and source.fragment == "pp-source-1"
    assert args["find"] == ["Please join us at the Parish Centre, Stranorlar at 3.00pm"]
    assert args["pdf_context"] == [reviewed["ocr_excerpt"]]
    assert not any(ev["text"].startswith("day the 13th of December") for ev in emitted)

    es.build_events(site, status, today)
    reader = unescape((site / "events" / "raphoe" / "index.html").read_text())
    broadcast = (site / "events" / "raphoe" / "broadcast" / "index.html").read_text()
    plain = unescape(re.search(r'<textarea[^>]*id="pp-plain"[^>]*>(.*?)</textarea>', broadcast, re.S)[1])
    for output in (reader, plain):
        assert output.count(reviewed["text"]) == 1
        assert "Parish%20Centre%2C%20Stranorlar%20at%203.00pm&pdf_context=" in output
