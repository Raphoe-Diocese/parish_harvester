from datetime import date
import html

from scripts import enrich_site as es

TODAY = date(2026, 12, 18)

def ocr(*lines):
    return "".join(f'<p id="pp-source-{i}">{html.escape(text)}</p>' for i, text in enumerate(lines, 1))


def test_mullingar_retains_every_church_and_stops_before_following_days():
    # 13 December 2026 Mullingar newsletter p. 2, checked against live OCR.
    raw = ocr("Cathedral of Christ the King, St Paul’s,", "Walshestown, Brotenstown & Gainstown.", "Confessions: Saturday 19th December: 2:00–4:00pm",
              "Christmas Eve (Thursday) –11:00am–4:00pm",
              "Christmas Eve Vigil Masses:", "Cathedral: 6:00pm & 10:00pm",
              "St Paul’s: 6:00pm & 9:00pm", "Christmas Day",
              "Cathedral: 8:30am, 11:00am & 12:30pm", "St Paul’s: 10:30am & 12:00pm",
              "Walshestown: 9:00am", "Brotenstown: 10:00am", "Gainstown: 11:00am",
              "Following Days of Christmas Octave", "Live Crib: 11am", "Saturday 26th December – 10am Mass only")
    actual, held, _ = es.vet_times(raw, es.christmas_mass_times(raw), 2026)
    assert not held
    assert actual["eve"] == ["Cathedral: 6:00pm & 10:00pm", "St Paul’s: 6:00pm & 9:00pm"]
    assert actual["day"] == [
        "Cathedral: 8:30am, 11:00am & 12:30pm", "St Paul’s: 10:30am & 12:00pm",
        "Walshestown: 9:00am", "Brotenstown: 10:00am", "Gainstown: 11:00am",
    ]


def test_blood_donation_session_is_an_event_not_a_financial_appeal():
    raw = ocr("Blood Donation Session",
              "1st Presbyterian Church Hall, Diamond Road, Dromore",
              "Thursday 24th December from 10am to 3pm.")
    rows = es.complete_event_items(es.event_items(raw, TODAY), raw)
    assert len(rows) == 1
    day, text, anchor = rows[0]
    assert day == date(2026, 12, 24)
    assert all(x in text for x in ("Blood Donation", "Presbyterian Church Hall", "10am", "3pm"))
    assert not es._event_problem(text, es._raw_plain(raw), TODAY)
    assert not es._event_ok("Blood donation clinic cancelled on Thursday 24th December.")
    assert not es._event_ok("Christmas appeal: donations to the market on Thursday 24th December.")


def test_exact_publisher_pdf_replaces_same_issue_but_never_newer_or_wrong_digest(tmp_path):
    from scripts.christmas_publisher_schedules import publisher_schedules

    listings = {s["key"]: s for s in publisher_schedules(TODAY, 2026)}
    for key, n in {"tullow": 4, "portlaoise": 11}.items():
        review = listings[key]
        path = tmp_path / "parishes" / review["folder"] / (key + ".html")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
        entry = {
            "key": key, "date_uk": "13/12/2026",
            "times": {"eve": [], "day": ["Mass, 10am"]},
            "items": [("cservice", "Carol Service on 20 December at 7pm.")],
            "item_urls": ["/verified-carol"], "extra": [],
        }
        row = dict(display_name=key, diocese="Kildare & Leighlin", url=review["schedule_url"],
                   last_pdf_week=review["bulletin_date"], last_pdf_sha256=review["register_pdf_sha256"])
        name = es._diocese_short(row["diocese"])
        entries = {name: [entry]}
        es._add_publisher_schedules(tmp_path, {key: {**row, "last_pdf_sha256": "wrong"}},
                                    entries, {}, {}, set(), TODAY, 2026)
        # Was: assert entries[name] == [entry]. A different file for this issue that prints its own Christmas Day
        # times still wins for that day; the reviewed Christmas Eve lines (which it lacks) stay, labelled 13/12/2026.
        assert entries[name][0] == entry
        (extra,) = entries[name][1:]
        assert extra["times"]["day"] == [] and extra["times"]["eve"] and extra["date_uk"] == "13/12/2026"
        newer = {**entry, "date_uk": "20/12/2026"}
        entries[name] = [newer]
        es._add_publisher_schedules(tmp_path, {key: row}, entries, {}, {}, set(), TODAY, 2026)
        # Same per-day rule for a newer issue: its day times win, the reviewed eve lines stay.
        assert entries[name][0] == newer and entries[name][1]["times"]["day"] == []
        entries[name] = [entry]
        es._add_publisher_schedules(tmp_path, {key: row}, entries, {}, {}, set(), TODAY, 2026)
        fixed, = entries[name]
        assert sum(len(lines) for lines in fixed["times"].values()) == n
        assert fixed["item_urls"] == ["/verified-carol"]
        assert all(u.startswith(review["schedule_url"] + "#page=") for d in fixed["time_urls"].values() for u in d)
        if key == "portlaoise":
            assert fixed["times"]["eve"][-1].endswith("Mass in Polish, midnight")


def test_same_issue_override_requires_full_registered_bulletin(tmp_path):
    import json
    from scripts.christmas_publisher_schedules import publisher_schedules

    record = next(e for e in publisher_schedules(TODAY, 2026) if e["key"] == "tullow")
    path = tmp_path / "publication.json"
    for altered in [
        {**record, "register_pdf_sha256": ""},
        {**record, "partial": True},
        {**record, "services": [s for s in record["services"] if s["day"] == "eve"]},
        {**record, "services": [{**s, "source_type": "pdf_corroboration"} for s in record["services"]]},
    ]:
        path.write_text(json.dumps([altered]))
        assert not list(publisher_schedules(TODAY, 2026, config=path))


def test_changed_clinics_are_not_published():
    from scripts import listing_completeness as audit

    for notice in (
        "No blood donation session on Thursday 24th December at 10am in Dromore Hall.",
        "Blood donation clinic will not take place on Thursday 24th December at 10am in Dromore Hall.",
        "Blood donation clinic postponed from Thursday 24th December at 10am in Dromore Hall.",
        "Blood donation clinic on Thursday 24th December at 10am in Dromore Hall is cancelled.",
        "Blood donation clinic has been rescheduled from Thursday 24th December at 10am in Dromore Hall.",
    ):
        raw = ocr(notice)
        rows = es.complete_event_items(es.event_items(raw, TODAY), raw)
        assert not [text for _, text, _ in rows if not es._event_problem(text, es._raw_plain(raw), TODAY)]
        assert not list(audit.candidate_rows(notice, 1, date(2026, 12, 13), TODAY, True))


def test_clinic_cannot_inherit_neighbouring_vehicles_time():
    raw = ocr("Blood donation session", "Dromore Church Hall.",
              "Sunday 27th December at 4pm. Vehicle Run.")
    assert not [text for _, text, _ in es.complete_event_items(es.event_items(raw, TODAY), raw)
                if "blood donation" in text.lower()]


def test_clinic_respects_page_breaks_clock_order_and_following_correction():
    head = ("Blood donation session", "Dromore Church Hall.")
    slot = "Thursday 24th December from 10am to 3pm."
    for lines in (
        (*head, "Page 2", slot),
        (*head, "Thursday 24th December from 3pm to 10am."),
        (*head, slot, "The session has been moved to Friday."),
        (*head, slot, "Please see poster.", "Cancelled."),
    ):
        raw = ocr(*lines)
        assert not [text for _, text, _ in es.complete_event_items(es.event_items(raw, TODAY), raw)
                    if "blood donation" in text.lower()]


def test_mixed_notice_cannot_be_a_mass_or_truncate_headed_schedule():
    for unrelated in ("St Paul’s Bingo: 11am", "Cathedral Tour: 11am",
                      "Church Doors Open: 11am", "Live Crib: 11am"):
        lines = [
            "Cathedral of Christ the King, St Paul’s,", "Walshestown, Brotenstown & Gainstown.",
            "Christmas Eve Vigil Masses:", "Cathedral: 6pm", "St Paul’s: 6pm",
            "Christmas Day", "Cathedral: 9am", "St Paul’s: 10am", unrelated, "Walshestown: 11am",
            "Following Days of Christmas Octave",
        ]
        assert es._headed_christmas_venue_rows(lines) is None
