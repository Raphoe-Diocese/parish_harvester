"""One event, two source citations, and a doors time that is not its start."""
from datetime import date
import html
import re

from scripts import enrich_site as es


def test_westport_concert_source_and_copy(tmp_path):
    day = date(2026, 12, 18)
    a_text = ("CHRISTMAS TOGETHER IN SONG: The Aughaval Union of Parishes warmly invites "
              "you to a special Christmas concert at Holy Trinity Church, Westport, on "
              "Friday, 18th Dec at 7.30pm featuring the Ukrainian-Irish musical ensemble MIST, "
              "James Kilbane & John Flatley.")
    b_text = ("The Aughaval Union of Parishes invites you to a Christmas concert at Holy Trinity "
              "Church, Westport, on Fri, 18th Dec at 7.30 pm (doors open at 7 pm).")

    def notice(text, parish, name, anchor):
        href = f"/parishes/tuam/{parish}.html"
        return {"date": day, "text": text,
                "parishes": [{"key": parish, "name": name, "href": href,
                              "url": href + anchor, "date_uk": "13/12/2026"}]}

    a = notice(a_text, "ballamayoabbey", "Balla-Mayo Abbey", "#pp-source-66")
    b = notice(b_text, "newportburrishoole", "Newport (Burrishoole)", "#pp-source-149")
    rows = es._merge_published_notices([a, b])
    assert len(rows) == 1
    assert len(rows[0]["parishes"]) == 2
    doors_only = b_text.replace(" at 7.30 pm (doors open at 7 pm)", "; doors open at 7.30 pm")
    assert es._westport_concert_start(doors_only) == ()
    for changed in (
        doors_only,
        b_text.replace("7.30 pm", "8.30 pm"),
        b_text.replace("Holy Trinity Church", "St Mary’s Church"),
        b_text.replace("doors open at 7 pm", "doors open at 7 pm; second concert at 9pm"),
    ):
        assert len(es._merge_published_notices([a, dict(b, text=changed)])) == 2

    reader = es._events_body("Tuam", "tuam", {day: rows})
    es._write_events_broadcast(tmp_path, "Tuam", "tuam", {day: rows}, day)
    draft = (tmp_path / "events/tuam/broadcast/index.html").read_text()
    rendered = draft.split("<textarea", 1)[0]
    copy = html.unescape(re.search(r'<textarea[^>]*id="pp-plain"[^>]*>(.*?)</textarea>', draft, re.S)[1])
    for output in (reader, rendered, copy):
        assert a["parishes"][0]["url"] in output
        assert b["parishes"][0]["url"] in output
    assert len(re.findall(r"^\s*- .*Christmas concert at Holy Trinity Church,", copy, re.I | re.M)) == 1
