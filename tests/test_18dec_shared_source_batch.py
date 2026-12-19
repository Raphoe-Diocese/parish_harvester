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

    # An ambiguous issue, or another venue, is not the common schedule: nothing is replaced.
    for entry in [old(published=""), old(mass="Other Church: Mass, 6pm"), old(mass="St. Aidan’s Cathedral: Mass, 6pm cancelled")]:
        assert run(entry) == [entry]
    # Was: a newer St Senan's issue dropped St Aidan's lines. Now the newer entry is left untouched
    # and St Aidan's reviewed lines stay beside it (labelled 13/12/2026).
    newer = old(published="20/12/2026")
    left, kept = run(newer)
    assert left == newer and kept["date_uk"] == "13/12/2026"
    # ... but St Aidan's lines that carry St Senan's own church must not sit beside St Senan's newer times
    # for the same day (St Senan's 20/12 says Christmas Eve 6pm; St Aidan's 13/12 said 7pm there).
    senan = lambda lines: [x for x in lines if "Senan" in x]
    assert senan(kept["times"]["eve"]) == [] and senan(kept["times"]["day"]) != []  # eve-only newer entry
    assert [len(kept["times"][day]) for day in ("eve", "day")] == [4, 5]
    both = {**newer, "times": {"eve": ["St Senan's Church: Mass, 6pm"], "day": ["St Senan's Church: Mass, 11am"]}}
    _, kept = run(both)
    assert senan(kept["times"]["eve"]) == [] and senan(kept["times"]["day"]) == []
    assert any("Aidan" in x for x in kept["times"]["eve"] + kept["times"]["day"])  # its own venues stay
    # Was: a changed hash/week/url for the OTHER parish dropped these lines even though St Aidan's own
    # file had not changed (the cause of the enniscorthystaidans drop). It no longer matters.
    status[shared["key"]].update(last_pdf_sha256="0" * 64, last_pdf_week="2026-12-20",
                                 url="https://stsenansenniscorthy.ie/wp-content/uploads/2026/12/n20december2026.pdf")
    alternate, current = run(old())
    assert not any(alternate["times"].values()) and current["key"] == "enniscorthystaidans"


def test_mirrored_html_capture_requires_the_exact_reviewed_pdf(tmp_path, monkeypatch):
    x = next(r for r in publisher_schedules(TODAY, 2026) if r["key"] == "ardfinnan")
    pdf = b"%PDF-reviewed capture"
    monkeypatch.setattr(es, "publisher_schedules", lambda *_: [{**x, "mirror_pdf_sha256": hashlib.sha256(pdf).hexdigest()}])
    archived = tmp_path / es.archive_path(x["folder"], x["key"], x["bulletin_date"], 2026).lstrip("/")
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
    archived.parent.mkdir(parents=True)
    archived.write_bytes(b"other")
    assert not run()
    archived.write_bytes(pdf)
    assert len(run()[0]["times"]["eve"]) == 3
    # Was: a later live week dropped the entry. The pin is the archived file, not the live one.
    status["ardfinnan"]["last_pdf_week"] = "2026-12-20"
    assert len(run()[0]["times"]["eve"]) == 3
    assert run()[0]["date_uk"] == "13/12/2026"
    (d / "ardfinnan.pdf").write_bytes(b"the live mirror changed")
    assert len(run()[0]["times"]["eve"]) == 3
    archived.write_bytes(b"archive altered")
    assert not run()


def test_audit_does_not_confuse_parish_church_with_another_venue():
    r = next(r for r in publisher_schedules(TODAY, 2026) if r["key"] == "portlaoise")
    data = [Row("mass", s["day"], f'{s["venue"]}: Mass, {s["time"]}', frozenset({r["key"]}),
                frozenset(), frozenset({s["url"]})) for s in r["services"]]
    report = check_publisher_schedules("kildare_and_leighlin", TODAY, {k: data for k in ("reader", "broadcast", "copy")})
    assert not any(x["parish"] == "portlaoise" for x in report)


def _shared_setup(tmp_path):
    review = next(r for r in publisher_schedules(TODAY, 2026) if r["key"] == "enniscorthystaidans")
    shared = review["shared_bulletin"]
    status = {}
    folder = tmp_path / "parishes/ferns"
    folder.mkdir(parents=True)
    for k, url, digest in [(review["key"], review["schedule_url"], review["register_pdf_sha256"]),
                           (shared["key"], shared["url"].split("#")[0], shared["register_pdf_sha256"])]:
        (folder / f"{k}.html").write_text("parish main")
        status[k] = {"diocese": "Ferns Diocese", "url": url, "last_pdf_sha256": digest, "last_pdf_week": ISSUE}
    return status


def test_newer_aidans_bulletin_does_not_leave_its_venues_in_senans_older_list(tmp_path):
    status = _shared_setup(tmp_path)
    senan = old(published="06/12/2026", mass="St. Aidan's Cathedral: Mass, 6pm")
    senan["times"] = {"eve": ["St. Aidan's Cathedral: Mass, 6pm", "St. Senan’s Church: Mass, 7pm"],
                      "day": ["St. Aidan's Cathedral: Mass, 10am"]}
    senan["time_urls"] = {"eve": ["/a", "/b"], "day": ["/c"]}
    senan["time_sources"] = {"eve": ["a", "b"], "day": ["c"]}
    aidan = {"key": "enniscorthystaidans", "folder": "ferns", "date_uk": "20/12/2026", "name": "St Aidan's",
             "items": [], "time_urls": {"eve": [], "day": []},
             "times": {"eve": ["St. Aidan's Cathedral: Vigil Mass, 5pm"], "day": ["St. Aidan's Cathedral: Mass, 11am"]}}
    entries = {"Ferns": [senan, aidan]}
    es._add_publisher_schedules(tmp_path, status, entries, {}, {}, set(), date(2026, 12, 21), 2026)
    assert aidan in entries["Ferns"] and not any(e.get("publisher_schedule") for e in entries["Ferns"])
    assert senan["times"] == {"eve": ["St. Senan’s Church: Mass, 7pm"], "day": []}
    assert senan["time_urls"] == {"eve": ["/b"], "day": []}


def test_other_parishes_same_issue_reupload_with_different_lines_does_not_drop_the_reviewed_entry(tmp_path):
    status = _shared_setup(tmp_path)
    reupload = old(published="13/12/2026", mass="Other Church: Mass, 6pm")
    entries = {"Ferns": [reupload]}
    es._add_publisher_schedules(tmp_path, status, entries, {}, {}, set(), TODAY, 2026)
    assert reupload in entries["Ferns"]  # left alone, not hidden
    assert any(e.get("publisher_schedule") for e in entries["Ferns"])
