from datetime import date
import hashlib
import json
from pathlib import Path

from scripts import enrich_site as es, listing_completeness as audit
from tests.mass_page import on_other_day  # noqa: E402

NOW = date(2026, 12, 18)


def _archive(tmp_path, record, body=None):
    """Put the archived bulletin a reviewed entry is pinned to where the build looks for it."""
    path = tmp_path / es.archive_path(record["folder"], record["key"], record["bulletin_date"], 2026).lstrip("/")
    path.parent.mkdir(parents=True, exist_ok=True)
    if body is None:
        path.write_bytes((Path(__file__).parents[1] / "docs" / path.relative_to(tmp_path)).read_bytes())
    else:
        path.write_bytes(body)
    return path

STATUS = {x["key"]: {
    "display_name": x.get("label", x["key"]),
    "diocese": "Dublin Archdiocese" if x["folder"] == "dublin" else "Raphoe Diocese",
    "url": x["schedule_url"],
    "last_pdf_sha256": x.get("register_pdf_sha256"),
    "last_pdf_week": x.get("bulletin_date"),
    "outcome": "failed",
} for x in es.publisher_schedules(NOW, 2026)}


def test_reviewed_late_unharvested_sources_render_in_all_listings(tmp_path, monkeypatch):
    schedules = list(es.publisher_schedules(NOW, 2026))
    for x in schedules:
        p = tmp_path / "parishes" / x["folder"] / (x["key"] + ".html")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.touch()
        if x.get("mirror_pdf_sha256"):
            # Supply archived bytes for the same path the real build checks.
            # The live issue's register digest stays independent of this fixture.
            body = b"%PDF-checked mirror fixture: " + x["key"].encode()
            _archive(tmp_path, x, body)
            x["mirror_pdf_sha256"] = hashlib.sha256(body).hexdigest()
    monkeypatch.setattr(es, "publisher_schedules", lambda *_: iter(schedules))
    monkeypatch.setattr(audit, "publisher_schedules", lambda *_: iter(schedules))
    es.build_christmas(tmp_path, {"parishes": STATUS}, NOW)
    for folder in ("dublin", "raphoe"):
        r = audit.check_diocese(tmp_path, folder, NOW, "not-needed")
        assert r["publisher_differences"] == [], r["publisher_differences"]
    raphoe, dublin = [(tmp_path / "christmas" / f / "broadcast/index.html").read_text() for f in ("raphoe", "dublin")]
    assert "Star of The Sea Church, Glenvar: Mass, 6pm" in raphoe
    assert "Fri 18 Dec: Exposition &amp; Reconciliation, St Peter’s Church, Milford, 7pm to 8pm." in raphoe
    reader = (tmp_path / "christmas/raphoe/index.html").read_text()
    assert on_other_day(reader, "Fri 18 Dec: Exposition & Reconciliation, St Peter’s Church, Milford, 7pm to 8pm.")
    assert "Church of Mary Immaculate: Mass, 10pm" in raphoe
    sandy = dublin.split("<h2>Sandyford</h2>")[1].partition("</div>")[0]
    assert "St Patrick’s" in sandy and "Christmas Day:</strong>" in sandy
    assert "Christmas Day:</strong> <span class=\"none\">not shown here" in sandy


def test_newer_digest_blocks_replacing_prior_schedule(tmp_path):
    k = "milfordrathmullanparishes"
    p = tmp_path / "parishes/raphoe" / (k + ".html")
    p.parent.mkdir(parents=True)
    p.touch()
    old = {"key": k, "date_uk": "06/12/2026", "times": {"day": ["old"], "eve": []}}
    entries = {"Raphoe": [old]}
    # Was: a different file this week left the older carry-over untouched (the reviewed lines were dropped).
    # Now the reviewed 13/12 lines are not tied to the live file, so they replace an OLDER issue's carry-over ...
    es._add_publisher_schedules(tmp_path, {k: {**STATUS[k], "last_pdf_sha256": "wrong"}}, entries, {}, {}, set(), NOW, 2026)
    assert old not in entries["Raphoe"] and len(entries["Raphoe"]) == 1
    # ... but a different file for the same issue that prints its own Mass times still wins.
    same_issue = {"key": k, "date_uk": "13/12/2026", "times": {"day": ["Mass, 10am"], "eve": ["Vigil Mass, 7pm"]}}
    entries = {"Raphoe": [same_issue]}
    es._add_publisher_schedules(tmp_path, {k: {**STATUS[k], "last_pdf_sha256": "wrong"}}, entries, {}, {}, set(), NOW, 2026)
    assert entries["Raphoe"] == [same_issue]
    entries = {"Raphoe": [old]}
    es._add_publisher_schedules(tmp_path, {k: STATUS[k]}, entries, {}, {}, set(), NOW, 2026)
    assert old not in entries["Raphoe"] and len(entries["Raphoe"]) == 1
    assert any("Glenvar" in t for t in entries["Raphoe"][0]["times"]["eve"])


def shared_items():
    participants = ["bellaghyparish", "greenlough"]
    sources = [{"eve": [f"/parishes/derry/{k}.html#pp-source-1"], "day": [f"/parishes/derry/{k}.html#pp-source-2"]} for k in participants]
    times = [
        {"eve": ["Bellaghy at 4pm, Greenlough at 6pm, Ballyscullion at 8pm"],
         "day": ["Greenlough at 8am, Ballyscullion at 9.30am, Bellaghy at 11am"]},
        {"eve": ["Bellaghy: 4.00pm; Greenlough: 6.00pm; Ballyscullion: 8.00pm"],
         "day": ["Greenlough: 8.00am; Ballyscullion: 9.30am; Bellaghy: 11.00am"]},
    ]
    return [{"key": k, "folder": "derry", "date_uk": "13/12/2026", "name": label,
             "items": [], "times": t, "time_urls": src}
            for k, label, t, src in zip(participants, ["Bellaghy","Greenlough"],times,sources)]


def test_shared_schedules_are_compared_per_church_and_keep_two_sources():
    a,b=shared_items()
    es._consolidate_shared_christmas({"Derry": [a,b]})
    assert len(a["shared_mass_proof"])==2 and all("greenlough" in u for _,u in a["shared_mass_proof"])
    a,b=shared_items()
    b["items"]=[("cconf","Different notice")]
    es._consolidate_shared_christmas({"Derry": [a,b]})
    assert b["items"] and not any(b["times"].values())
    a,b=shared_items()
    b["times"]["eve"][0]=b["times"]["eve"][0].replace("Ballyscullion", "Other church")
    es._consolidate_shared_christmas({"Derry": [a,b]})
    assert "shared_mass_proof" not in a and any(b["times"].values())


def test_stranorlar_dates_remain_separate_and_each_has_its_own_original_source():
    r=es._load_reviewed_events(es.REVIEWED_EVENTS_PATH)["stranorlarparish"]
    rows,held=es._reviewed_event_rows(r,NOW,None,"")
    assert not held
    assert [(day.day,"McElhinney’s" in text,"SuperValu" in text) for day,text,*_ in rows]==[(19,True,False),(20,False,True)]
    assert all(url.endswith("#page=1") for _,_,url,_,_ in rows)

def test_older_mass_override_retains_an_independent_notice_but_not_superseded_confession():
    old = {
        "items": [("cconf", "Confessions, Fri 18 Dec: St Peter's Church, Milford: 7:30pm."),
                  ("cservice", "Christmas concert: Fri 18 Dec at 7pm.")],
        "item_urls": ["/superseded", "/concert"],
        "extra": [("Confessions", "Confessions, Fri 18 Dec: St Peter's Church, Milford: 7:30pm.", "/superseded")],
        "date_uk": "06/12/2026",
        "times": {"day": ["old"], "eve": []},
    }
    reviewed = [{"date":"2026-12-18", "venue":"St Peter’s Church, Milford"}]
    kept = es._keep_older_independent_notices(old, reviewed, NOW)
    assert kept["date_uk"] == old["date_uk"] and kept["item_urls"] == ["/concert"]
    assert kept["extra"] == [] and not any(kept["times"].values())


def test_wrong_parish_proof_blocks_shared_deduplication():
    a,b=shared_items()
    b["time_urls"]["eve"] = ["/parishes/derry/other.html#pp-source-1"]
    entries = [a,b]
    es._consolidate_shared_christmas({"Derry": entries})
    assert len(entries)==2 and "shared_mass_proof" not in a

def test_confession_date_and_exact_issue_must_match_reviewed_evidence(tmp_path):
    record = next(x for x in es.publisher_schedules(NOW, 2026) if x["key"]=="milfordrathmullanparishes")
    path = tmp_path / "source.json"
    record["confessions"][0]["date"] = "2026-12-19"
    path.write_text(json.dumps([record]))
    assert list(es.publisher_schedules(NOW, 2026, config=path))==[]
    record["confessions"][0]["date"] = "2026-12-18"
    record["services"][0]["url"] = "https://milfordrathmullanparishes.ie/other.pdf#page=1"
    path.write_text(json.dumps([record]))
    assert list(es.publisher_schedules(NOW, 2026, config=path))==[]


def _dromore_mirrors():
    return [r for r in es.publisher_schedules(NOW, 2026) if r["folder"] == "dromore"]


def test_dromore_mirrors_restore_distinct_church_times_and_exact_pdf_in_all_outputs(tmp_path):
    reviewed = _dromore_mirrors()
    assert {r["key"]: len(r["services"]) for r in reviewed} == {
        "dromoreparish": 4, "drumgath": 4, "moyraverty": 6, "lurganstpauls": 3, "lurganstpeters": 3,
        "seapatrick": 5, "clonduff": 4}
    status = {}
    for item in reviewed:
        key = item["key"]
        source = tmp_path / "parishes" / "dromore" / f"{key}.html"
        source.parent.mkdir(parents=True, exist_ok=True)
        source.touch()
        _archive(tmp_path, item)
        status[key] = {"diocese": "Dromore Diocese", "outcome": "ok",
                       "url": "https://publisher.example/weekly",
                       "last_pdf_week": item["bulletin_date"],
                       "last_pdf_sha256": item["register_pdf_sha256"]}
    es.build_christmas(tmp_path, {"parishes": status}, NOW)
    report = audit.check_diocese(tmp_path, "dromore", NOW, "not-needed")
    assert report["publisher_differences"] == [], report["publisher_differences"]


def test_mirror_replaces_only_the_pinned_current_issue_and_preserves_a_separate_notice(tmp_path):
    mirror = next(r for r in _dromore_mirrors() if r["key"] == "lurganstpauls")
    source = tmp_path / "parishes/dromore/lurganstpauls.html"
    source.parent.mkdir(parents=True)
    source.touch()
    _archive(tmp_path, mirror)
    status = {"diocese": "Dromore Diocese", "url": "https://lurganparish.com/current-newsletter/?parish=stpauls",
              "last_pdf_week": "2026-12-13", "last_pdf_sha256": mirror["register_pdf_sha256"]}
    entry = {"key": "lurganstpauls", "date_uk": "13/12/2026",
             "times": {"eve": [], "day": ["St Paul’s: Mass, 8am"]},
             "items": [("cservice", "Separate Christmas concert")],
             "item_urls": ["/parishes/dromore/lurganstpauls.html#pp-source-5"]}
    def apply(row, old=entry):
        entries = {"Dromore": [old]}
        es._add_publisher_schedules(tmp_path, {"lurganstpauls": row}, entries, {}, {}, set(), NOW, 2026)
        return entries["Dromore"]
    # A different file for this issue that prints Christmas Day times wins for that day; the reviewed
    # Christmas Eve lines (which it lacks) stay beside it.
    same, eve_only = apply(dict(status, last_pdf_sha256="changed"))
    assert same == entry and not eve_only["times"]["day"] and eve_only["times"]["eve"]
    # Was: assert apply(dict(status, last_pdf_week="2026-12-20")) == [entry]. A later-week file still printed
    # with this issue's date is the same issue: its Christmas Day times win, the reviewed eve lines stay.
    later, eve_only = apply(dict(status, last_pdf_week="2026-12-20"))
    assert later == entry and eve_only["date_uk"] == "13/12/2026" and eve_only["times"]["eve"]
    newer = dict(entry, date_uk="20/12/2026")
    newer_entry, eve_only = apply(status, newer)
    assert newer_entry == newer and not eve_only["times"]["day"] and eve_only["date_uk"] == "13/12/2026"
    rewritten, = apply(status)
    assert ("cservice", "Separate Christmas concert") in rewritten["items"]
    assert rewritten["item_urls"] == entry["item_urls"]
    assert "St Paul’s: Mass, 9am" in rewritten["times"]["day"]
    assert all("8am" not in line for line in rewritten["times"]["day"])
    assert "St Paul’s: Mass, 8am" not in rewritten["times"]["day"]


def test_registered_mirror_cannot_reference_other_parish_pdf_or_omit_digest(tmp_path):
    mirror = dict(_dromore_mirrors()[0])
    path = tmp_path / "schedules.json"
    for url in ("https://www.parishpress.ie/archive/christmas-2026/dromore/drumgath-2026-12-13.pdf",
                "https://www.parishpress.ie/parishes/dromore/drumgath.pdf"):  # other parish; the live (replaced weekly) mirror
        path.write_text(json.dumps([{**mirror, "schedule_url": url}]))
        assert list(es.publisher_schedules(NOW, 2026, config=path)) == []
    path.write_text(json.dumps([{**mirror, "mirror_pdf_sha256": ""}]))
    assert list(es.publisher_schedules(NOW, 2026, config=path)) == []
    path.write_text(json.dumps([{**mirror, "register_pdf_sha256": ""}]))
    assert list(es.publisher_schedules(NOW, 2026, config=path)) == []


def test_mirror_rejects_partial_schedule_and_only_removes_exact_reviewed_fragment(tmp_path):
    record = next(r for r in _dromore_mirrors() if r["key"] == "moyraverty")
    fragment = "Christmas Midnight Mass: St John’s Lylo at"
    entry = {
        "key": "moyraverty", "date_uk": "13/12/2026",
        "times": {"eve": ["St Anthony’s 7:30pm"], "day": []},
        "items": [("cservice", fragment), ("cservice", fragment + " church hall for carols")],
        "item_urls": ["/superseded", "/independent"],
    }
    source = tmp_path / "parishes/dromore/moyraverty.html"
    source.parent.mkdir(parents=True)
    source.touch()
    _archive(tmp_path, record)
    row = {"diocese": "Dromore Diocese", "last_pdf_week": "2026-12-13",
           "last_pdf_sha256": record["register_pdf_sha256"]}
    entries = {"Dromore": [entry]}
    es._add_publisher_schedules(tmp_path, {"moyraverty": row}, entries, {}, {}, set(), NOW, 2026)
    corrected, = entries["Dromore"]
    assert corrected["items"] == [("cservice", fragment + " church hall for carols")]
    assert corrected["item_urls"] == ["/independent"]
    assert "St John the Evangelist, Lylo: Mass, 11pm" in corrected["times"]["eve"]
    path = tmp_path / "schedules.json"
    path.write_text(json.dumps([{**record, "partial": True, "services": [
        s for s in record["services"] if s["day"] == "eve"
    ]}]))
    assert list(es.publisher_schedules(NOW, 2026, config=path)) == []
