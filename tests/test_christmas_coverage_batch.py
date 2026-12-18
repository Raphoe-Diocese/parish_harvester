from datetime import date
import json

from scripts import enrich_site as es, listing_completeness as audit

NOW = date(2026, 12, 18)
STATUS = {x["key"]: {
    "display_name": x.get("label", x["key"]),
    "diocese": "Dublin Archdiocese" if x["folder"] == "dublin" else "Raphoe Diocese",
    "url": x["schedule_url"],
    "last_pdf_sha256": x.get("register_pdf_sha256"),
    "last_pdf_week": x["bulletin_date"],
    "outcome": "failed",
} for x in es.publisher_schedules(NOW, 2026)}


def test_reviewed_late_unharvested_sources_render_in_all_listings(tmp_path):
    for x in es.publisher_schedules(NOW, 2026):
        p = tmp_path / "parishes" / x["folder"] / (x["key"] + ".html")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.touch()
    es.build_christmas(tmp_path, {"parishes": STATUS}, NOW)
    for folder in ("dublin", "raphoe"):
        r = audit.check_diocese(tmp_path, folder, NOW, "not-needed")
        assert r["publisher_differences"] == [], r["publisher_differences"]
    raphoe, dublin = [(tmp_path / "christmas" / f / "broadcast/index.html").read_text() for f in ("raphoe", "dublin")]
    assert "Star of The Sea Church, Glenvar: Mass, 6pm" in raphoe
    assert "Fri 18 Dec: Exposition &amp; Reconciliation, St Peter’s Church, Milford, 7pm to 8pm." in raphoe
    reader = (tmp_path / "christmas/raphoe/index.html").read_text()
    assert "Fri 18 Dec: Exposition &amp; Reconciliation, St Peter’s Church, Milford," in reader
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
    es._add_publisher_schedules(tmp_path, {k: {**STATUS[k], "last_pdf_sha256": "wrong"}}, entries, {}, {}, set(), NOW, 2026)
    assert entries["Raphoe"] == [old]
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
