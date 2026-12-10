import json
from datetime import date
from pathlib import Path

from scripts import enrich_site as es


def test_castleblayney_dance_is_not_the_faith_mission_carol_service(tmp_path: Path):
    key = "castleblayney"
    folder = tmp_path / "parishes" / "clogher"
    folder.mkdir(parents=True)
    ocr = (
        "<p>Space Saturday Yoga – Saturdays 9am/MMSC Dance - Sat-</p>"
        "<p>urday 12th Dec 8pm/Faith Mission Carol Service - Sunday</p>"
        "<p>20th Dec 3.30pm/Ardtreo Gymnastics Christmas Camp</p>"
    )
    (folder / f"{key}-ocr.html").write_text(ocr, encoding="utf-8")
    (folder / f"{key}.html").write_text(
        '<div id="panel-pdf"></div><div id="ocr-panel">' + ocr +
        '</div><div class="note-box"></div>', encoding="utf-8",
    )
    known = json.loads(es.REVIEWED_EVENTS_PATH.read_text())["parishes"][key]
    status = {"parishes": {key: {
        "outcome": "ok", "display_name": "Castleblayney", "diocese": "Clogher Diocese",
        "last_pdf_week": known["issue"], "last_pdf_sha256": known["pdf_sha256"],
    }}}
    rows = es.event_entries(tmp_path, status, date(2026, 12, 10))["by_slug"]["clogher"]["events"]
    assert {(r["date"], r["text"]) for r in rows} == {
        (date(2026, 12, 12), "MMSC Dance, 8pm."),
        (date(2026, 12, 20), "Faith Mission Carol Service, 3:30pm."),
    }
    by_text = {r["text"]: r["parishes"][0]["url"] for r in rows}
    assert by_text["MMSC Dance, 8pm."].endswith("#pp-source-2")
    assert by_text["Faith Mission Carol Service, 3:30pm."].endswith("#pp-source-3")
