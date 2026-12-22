"""13 December visually checked original Dublin pages; no inferred meridiem or venue."""
from copy import deepcopy
from datetime import date
import hashlib
import html
import json
import re

from scripts import enrich_site as es, listing_completeness as audit
from scripts import christmas_publisher_schedules as schedules
from scripts.christmas_publisher_schedules import archive_path, publisher_schedules
from tests.mass_page import on_other_day  # noqa: E402

TODAY = date(2026, 12, 18)
ISSUE = "2026-12-13"
EVENT = "The Longest Night Prayer Service, 7pm (venue not stated in the notice)."
KEYS = ("donoreavenue", "dundrum")


def _text(raw):
    return html.unescape(re.sub(r"<[^>]*>", "", raw))


def _build_fixture(tmp_path, monkeypatch):
    folder = tmp_path / "parishes" / "dublin"
    folder.mkdir(parents=True)
    records = {r["key"]: r for r in publisher_schedules(TODAY, TODAY.year) if r["key"] in KEYS}
    status = {}
    for key in KEYS:
        source = records[key]
        body = b"%PDF-checked-fixture " + key.encode()
        assert source["register_mirror"] and source["mirror_pdf_sha256"] != source["register_pdf_sha256"]
        (folder / f"{key}.pdf").write_bytes(body)
        archived = tmp_path / archive_path("dublin", key, source["bulletin_date"], TODAY.year).lstrip("/")
        archived.parent.mkdir(parents=True, exist_ok=True)
        archived.write_bytes(body)
        (folder / f"{key}.html").write_text("<p>Parish main page</p>")
        source["mirror_pdf_sha256"] = hashlib.sha256(body).hexdigest()
        status[key] = {"diocese": "Dublin Diocese", "outcome": "ok",
                       "display_name": source["label"], "bulletin_date": ISSUE,
                       "last_pdf_week": ISSUE, "last_pdf_sha256": source["register_pdf_sha256"]}
    monkeypatch.setattr(es, "publisher_schedules", lambda *_: records.values())
    monkeypatch.setattr(audit, "publisher_schedules", lambda *_: records.values())
    return {"parishes": status}, records


def test_visual_schedules_and_confessions_preserve_exact_issue_page(tmp_path, monkeypatch):
    status, records = _build_fixture(tmp_path, monkeypatch)
    assert es.build_christmas(tmp_path, status, TODAY) == 2
    reader = (tmp_path / "christmas/dublin/index.html").read_text()
    draft = (tmp_path / "christmas/dublin/broadcast/index.html").read_text()
    outputs = {"reader": audit.formatted_rows(reader, "dublin", "mass", "reader"),
               "broadcast": audit.formatted_rows(draft, "dublin", "mass", "broadcast"),
               "copy": audit.copy_rows(draft, "dublin", "mass")}
    assert not audit.check_publisher_schedules("dublin", TODAY, outputs)
    expected = {"donoreavenue": {"eve": {"18:00", "21:00"}, "day": {"08:00"}},
                "dundrum": {"eve": {"16:30", "18:00", "19:30", "21:00"}, "day": {"09:00", "10:30", "12:00"}}}
    for rows in outputs.values():
        for key in KEYS:
            source = records[key]["schedule_url"] + "#page=1"
            for day in ("eve", "day"):
                matched = [r for r in rows if source in r.urls and r.day == day]
                assert len(matched) == len(expected[key][day])
                assert {clock for row in matched for _, clock in audit.clocks(row.text)} == expected[key][day]
    confession = "Sat 19 Dec: Holy Cross Parish: Confessions at noon and 5pm."
    assert on_other_day(reader, confession) and _text(reader).count("Confessions at noon and 5pm") == 1
    assert _text(draft).count(confession) == 2  # Visible draft and clipboard.
    assert "Holy Cross Parish: Confessions" not in _text(draft).replace(confession, "")


def test_wrong_mirror_or_issue_never_adds_schedule(tmp_path, monkeypatch):
    status, _ = _build_fixture(tmp_path, monkeypatch)
    # Was: a changed live mirror and a later week dropped both. The lines now read from the archived
    # bulletin: a wrong archived file still rejects its entry, but a later live week does not.
    (tmp_path / "parishes/dublin/dundrum.pdf").write_bytes(b"%PDF-different live mirror")
    (tmp_path / archive_path("dublin", "dundrum", ISSUE, TODAY.year).lstrip("/")).write_bytes(b"%PDF-different archive")
    status["parishes"]["donoreavenue"]["last_pdf_week"] = "2026-12-20"
    entries = es.christmas_entries(tmp_path, status, date(2026, 12, 21))["by_diocese"]
    assert [e["key"] for e in entries["Dublin"]] == ["donoreavenue"]
    assert entries["Dublin"][0]["date_uk"] == "13/12/2026"


def test_reviewed_prayer_service_follows_media_window_and_requires_register_hash(tmp_path, monkeypatch):
    status, _ = _build_fixture(tmp_path, monkeypatch)
    origin = "https://www.parishpress.ie/parishes/dublin/donoreavenue.pdf#page=1"

    def check(today, reader_count, draft_count):
        es.build_events(tmp_path, status, today)
        reader = (tmp_path / "events/dublin/index.html").read_text()
        draft = (tmp_path / "events/dublin/broadcast/index.html").read_text()
        assert _text(reader).count(EVENT) == reader_count and reader.count(origin) == reader_count
        assert _text(draft).count(EVENT) == draft_count and draft.count(origin) == draft_count
        # The 21 December notice has no venue; no expansion from another notice.
        assert "at St Teresa" not in _text(reader).split("The Longest Night Prayer Service", 1)[-1][:50]

    check(TODAY, 1, 2)
    check(date(2026, 12, 14), 1, 0)  # Reader's longer window only.
    changed = deepcopy(status)
    changed["parishes"]["donoreavenue"]["last_pdf_sha256"] = "0" * 64
    events = es.event_entries(tmp_path, changed, TODAY)["by_slug"].get("dublin", {}).get("events", [])
    assert not any(e["text"] == EVENT for e in events)


ROLES = {"16:30": "Cantor", "18:00": "Cantor", "19:30": "Folk Group", "21:00": "Choir",
         "09:00": "Cantor", "10:30": "Cantor", "12:00": "Folk Group"}


def test_printed_roles_stay_with_each_dundrum_mass_in_every_output(tmp_path, monkeypatch):
    status, records = _build_fixture(tmp_path, monkeypatch)
    es.build_christmas(tmp_path, status, TODAY)
    reader = (tmp_path / "christmas/dublin/index.html").read_text()
    draft = (tmp_path / "christmas/dublin/broadcast/index.html").read_text()
    outputs = {"reader": audit.formatted_rows(reader, "dublin", "mass", "reader"),
               "broadcast": audit.formatted_rows(draft, "dublin", "mass", "broadcast"),
               "copy": audit.copy_rows(draft, "dublin", "mass")}
    source = records["dundrum"]["schedule_url"] + "#page=1"
    for name, rows in outputs.items():
        matched = [r for r in rows if source in r.urls]
        assert len(matched) == 7, name
        for row in matched:
            clocks = {clock for _, clock in audit.clocks(row.text)}
            assert len(clocks) == 1, (name, row.text)
            assert f"Holy Cross Parish: Mass, " in row.text and f"({ROLES[clocks.pop()]})" in row.text, (name, row.text)


def test_a_role_that_the_quoted_evidence_does_not_print_drops_the_record(tmp_path):
    records = json.loads(schedules.CONFIG.read_text(encoding="utf-8"))
    assert any(r["key"] == "dundrum" for r in publisher_schedules(TODAY, TODAY.year))
    dundrum = next(r for r in records if r["key"] == "dundrum")
    dundrum["services"][0]["note"] = "Soloist"  # not in "... 6pm (Cantor)"
    changed = tmp_path / "schedules.json"
    changed.write_text(json.dumps(records), encoding="utf-8")
    assert not any(r["key"] == "dundrum" for r in publisher_schedules(TODAY, TODAY.year, changed))
