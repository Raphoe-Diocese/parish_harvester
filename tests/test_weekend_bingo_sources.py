"""Both weekend Bingo notices remain complete and tied to the exact issue."""
from datetime import date
import html
import json
import re
from pathlib import Path

from scripts import enrich_site as es


def test_weekend_bingo_roundtrip(tmp_path):
    today = date(2026, 12, 18)
    fixtures = {
        "dromore": ("dromoreparish", "Dromore Diocese", 20, "3pm", "Annaclone Hall", 1),
        "elphin": ("ahamlish", "Elphin Diocese", 19, "9pm", "Cliffoney Hall", 2),
    }
    reviewed = json.loads(es.REVIEWED_EVENTS_PATH.read_text())["parishes"]
    register = {}
    for folder, (key, diocese, *_rest) in fixtures.items():
        p = tmp_path / "parishes" / folder
        p.mkdir(parents=True)
        (p / f"{key}.html").touch()
        record = reviewed[key]
        register[key] = {"diocese": diocese, "outcome": "ok", "last_pdf_week": record["issue"],
                         "last_pdf_sha256": record["pdf_sha256"]}
    assert es.build_events(tmp_path, {"parishes": register}, today) == 2
    for folder, (key, _, day, clock, venue, page) in fixtures.items():
        base = tmp_path / "events" / folder
        reader, draft = [(base / path).read_text() for path in ("index.html", "broadcast/index.html")]
        copy = re.search(r'<textarea[^>]*id="pp-plain"[^>]*>(.*?)</textarea>', draft, re.S)[1]
        text = f"Christmas Bingo, {clock} in {venue}."
        for output in (reader, draft.split("<textarea", 1)[0], copy):
            assert html.unescape(output).count(text) == 1
            assert f"{day}/12/2026" in output
            assert f"https://www.parishpress.ie/parishes/{folder}/{key}.pdf#page={page}" in output
    register["ahamlish"]["last_pdf_sha256"] = "0" * 64
    stale = es.event_entries(tmp_path, {"parishes": register}, today, link=False)
    assert "elphin" not in stale["by_slug"]
