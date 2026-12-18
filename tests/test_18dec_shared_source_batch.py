from datetime import date
import hashlib

from scripts import enrich_site as es
from scripts.christmas_publisher_schedules import publisher_schedules
from scripts.listing_completeness import Row, check_publisher_schedules

TODAY = date(2026, 12, 18)
ISSUE = "2026-12-13"


def old(key="enniscorthystsenans", published="06/12/2026", mass="St. Aidan's Cathedral: Mass, 6pm"):
    return {"key": key, "folder": "ferns", "date_uk": published,
            "times": {"eve": [mass], "day": []}, "items": [("event", "Separate concert")],
            "time_urls": {"eve": ["/old"], "day": []}, "item_urls": ["/concert"],
            "name": "St Senan's", "href": "/parishes/ferns/enniscorthystsenans.html"}


def test_shared_timetable_checks_both_issues_and_keeps_separate_notices(tmp_path):
    review = next(r for r in publisher_schedules(TODAY, 2026) if r["key"] == "enniscorthystaidans")
    shared = review["shared_bulletin"]
    status = {}
    folder = tmp_path / "parishes/ferns"
    folder.mkdir(parents=True)
    for k, url, digest in [(review["key"], review["schedule_url"], review["register_pdf_sha256"]),
                           (shared["key"], shared["url"].split("#")[0], shared["register_pdf_sha256"])]:
        (folder / f"{k}.html").write_text("parish main")
        status[k] = {"diocese": "Ferns Diocese", "url": url, "last_pdf_sha256": digest, "last_pdf_week": ISSUE}

    def run(entry):
        dioceses = {"Ferns": [entry]}
        es._add_publisher_schedules(tmp_path, status, dioceses, {}, {}, set(), TODAY, 2026)
        return dioceses["Ferns"]

    alternate, current = run(old())
    assert alternate["items"] == [("event", "Separate concert")] and alternate["item_urls"] == ["/concert"]
    assert not any(alternate["times"].values())
    assert [len(current["times"][day]) for day in ("eve", "day")] == [5, 5]
    assert len({line for line in current["times"]["eve"] if "6pm" in line}) == 2
    es._write_christmas_broadcast(tmp_path, "Ferns", "ferns", 2026, [current])
    draft = (tmp_path / "christmas/ferns/broadcast/index.html").read_text()
    assert shared["url"] in es._from_line(current)
    assert draft.count(shared["url"]) == 2  # Visible draft and copied text.

    # An ambiguous/newer issue, another venue, or changed archive is not the common schedule.
    for entry in [old(published="20/12/2026"), old(published=""), old(mass="Other Church: Mass, 6pm"), old(mass="St. Aidan’s Cathedral: Mass, 6pm cancelled")]:
        assert run(entry) == [entry]
    status[shared["key"]]["last_pdf_sha256"] = "0" * 64
    assert run(old()) == [old()]


def test_mirrored_html_capture_requires_the_exact_reviewed_pdf(tmp_path, monkeypatch):
    x = next(r for r in publisher_schedules(TODAY, 2026) if r["key"] == "ardfinnan")
    pdf = b"%PDF-reviewed capture"
    monkeypatch.setattr(es, "publisher_schedules", lambda *_: [{**x, "mirror_pdf_sha256": hashlib.sha256(pdf).hexdigest()}])
    d = tmp_path / "parishes/waterford_and_lismore"
    d.mkdir(parents=True)
    (d / "ardfinnan.html").write_text("parish main")
    status = {"ardfinnan": {"diocese": "Waterford and Lismore Diocese", "url": "https://parish.invalid/",
              "last_pdf_sha256": x["register_pdf_sha256"], "last_pdf_week": ISSUE}}

    def run():
        found = {}
        es._add_publisher_schedules(tmp_path, status, found, {}, {}, set(), TODAY, 2026)
        return [r for es_ in found.values() for r in es_]

    assert not run()
    (d / "ardfinnan.pdf").write_bytes(b"other")
    assert not run()
    (d / "ardfinnan.pdf").write_bytes(pdf)
    assert len(run()[0]["times"]["eve"]) == 3
    status["ardfinnan"]["last_pdf_week"] = "2026-12-20"
    assert not run()


def test_audit_does_not_confuse_parish_church_with_another_venue():
    r = next(r for r in publisher_schedules(TODAY, 2026) if r["key"] == "portlaoise")
    data = [Row("mass", s["day"], f'{s["venue"]}: Mass, {s["time"]}', frozenset({r["key"]}),
                frozenset(), frozenset({s["url"]})) for s in r["services"]]
    report = check_publisher_schedules("kildare_and_leighlin", TODAY, {k: data for k in ("reader", "broadcast", "copy")})
    assert not any(x["parish"] == "portlaoise" for x in report)
