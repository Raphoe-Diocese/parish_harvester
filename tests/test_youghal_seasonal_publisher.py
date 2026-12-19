from datetime import date
import html
import json
from pathlib import Path
import re

from scripts import enrich_site as es, listing_completeness as audit
from scripts.christmas_publisher_schedules import publisher_schedules
from scripts.audit_christmas_events import audit_christmas, audit_events

TODAY = date(2026, 12, 18)
STATUS = {"parishes": {"youghal": {
    "diocese": "Cloyne Diocese", "display_name": "Youghal", "outcome": "failed",
    "url": "https://www.youghalcatholicparish.com/",
}}}

def test_seven_mass_rows_and_one_carol_in_all_outputs_without_weekly_issue(tmp_path):
    p = tmp_path / "parishes/cloyne/youghal.html"
    p.parent.mkdir(parents=True)
    p.write_text('<main data-no-bulletin="1">No weekly issue</main>')
    es.build_christmas(tmp_path, STATUS, TODAY)
    es.build_events(tmp_path, STATUS, TODAY)
    mass = {}
    ev = {}
    for kind, views in (("christmas",mass),("events",ev)):
        d=tmp_path/kind/"cloyne"
        views["reader"]=(d/"index.html").read_text()
        views["draft"]=(d/"broadcast/index.html").read_text()
        views["copy"]=html.unescape(re.search(r'<textarea[^>]*id="pp-plain"[^>]*>(.*?)</textarea>',views["draft"],re.S)[1])
    rec = next(x for x in publisher_schedules(TODAY,2026) if x["key"]=="youghal")
    assert "bulletin_date" not in rec
    assert "newsletter dated" not in mass["copy"]
    assert "official Christmas timetable" in mass["copy"]
    assert mass["copy"].count(rec["bulletin_url"]+"#page=1")==7
    rows={"reader":audit.formatted_rows(mass["reader"],"cloyne","mass","reader"),
          "broadcast":audit.formatted_rows(mass["draft"],"cloyne","mass","broadcast"),
          "copy":audit.copy_rows(mass["draft"],"cloyne","mass")}
    assert all(len(r)==7 for r in rows.values())
    assert not audit.check_publisher_schedules("cloyne",TODAY,rows)
    card="https://www.youghalcatholicparish.com/event-details/parish-church-choir-carol-service"
    assert ev["reader"].count(card)==1 and ev["draft"].count(card)==2 and ev["copy"].count(card)==1
    assert "4pm–5pm at St Mary’s Parish Church" in ev["copy"]
    assert "official parish event notice" in ev["copy"]
    assert "newsletter dated" not in ev["copy"]
    xr = audit_christmas(es.christmas_entries(tmp_path, STATUS, TODAY), TODAY)[0]["cloyne"]
    er = audit_events(es.event_entries(tmp_path, STATUS, TODAY), TODAY)["cloyne"]
    assert len(xr) == 7 and len(er) == 1
    assert all(not row["flags"] and not row["date_uk"] for row in xr + er)


def test_month_record_cannot_invent_date_or_change_publisher(tmp_path):
    record=next(x for x in publisher_schedules(TODAY,2026) if x["key"]=="youghal")
    p=tmp_path/"config.json"
    for change in ({"publication_month":"2026-11"}, {"bulletin_date":"2026-12-13"},
                   {"bulletin_url":"https://not-youghal.example/a.pdf"}, {"key":"elsewhere"},
                   {"replace_same_issue_bulletin":True}):
        p.write_text(json.dumps([{**record,**change}]))
        assert not list(publisher_schedules(TODAY,2026,config=p))
    p.write_text(json.dumps([record]))
    assert not list(publisher_schedules(date(2026,12,17),2026,config=p))

def test_new_record_does_not_replace_published_dated_timetable(tmp_path):
    p=tmp_path/"parishes/cloyne/youghal.html"
    p.parent.mkdir(parents=True);p.touch()
    prior={"key":"youghal","date_uk":"20/12/2026","times":{"eve":["Vigil Mass: separate dated evidence"],"day":[]}}
    grouped={"Cloyne":[prior]}
    es._add_publisher_schedules(tmp_path,STATUS["parishes"],grouped,{}, {},set(),TODAY,2026)
    # Per day: the newer dated eve evidence is untouched and the seasonal timetable only supplies the day lines.
    assert grouped["Cloyne"][0]==prior
    (rest,)=grouped["Cloyne"][1:]
    assert rest["times"]["eve"]==[] and rest["times"]["day"]
