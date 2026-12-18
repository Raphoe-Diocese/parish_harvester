"""Regressions for source-checked Elphin community notices."""
import json
import re
from datetime import date
from html import unescape
from pathlib import Path

from scripts import enrich_site as es


def test_maugherow_concert_is_separate_from_bereavement_notice(tmp_path, monkeypatch):
    # This regression replays the 6 December issue as it was served. The
    # production review moves to the newest issue; keep the exact historical
    # entry and its digest as a fixture rather than weakening its assertions.
    fixture = Path(__file__).with_name("fixtures") / "ahamlish_2026_12_06_reviewed.json"
    monkeypatch.setattr(es, "REVIEWED_EVENTS_PATH", fixture)
    parish = tmp_path / "parishes" / "elphin"
    parish.mkdir(parents=True)
    ocr = (
        '<p id="pp-source-74">Died 19th November 2026. Our sympathy to her family. '
        'Candlelight Evening of Gospel Music with Patrick Feeney St Patrick’s Church, Maugherow on</p>'
        '<p id="pp-source-75">Friday 11th December 7-30pm to 10.30pm (Bring a cushion).</p>'
    )
    (parish / "ahamlish-ocr.html").write_text(ocr, encoding="utf-8")
    (parish / "ahamlish.html").write_text(
        '<div id="panel-pdf"></div><div id="ocr-panel">' + ocr +
        '</div><div class="note-box"></div>',
        encoding="utf-8",
    )
    review = json.loads(es.REVIEWED_EVENTS_PATH.read_text())["parishes"]["ahamlish"]
    row = {
        "outcome": "ok", "diocese": "Elphin Diocese", "display_name": "Ahamlish",
        "last_pdf_week": review["issue"], "last_pdf_sha256": review["pdf_sha256"],
    }
    status = {"parishes": {"ahamlish": row}}
    today = date(2026, 12, 10)
    es.build_events(tmp_path, status, today)
    root = tmp_path / "events" / "elphin"
    reader = unescape((root / "index.html").read_text())
    print_page = (root / "broadcast" / "index.html").read_text()
    plain = unescape(re.search(r'<textarea[^>]*id="pp-plain"[^>]*>(.*?)</textarea>', print_page, re.S)[1])
    for output in (reader, plain):
        assert output.count("Patrick Feeney, 7:30pm at St Patrick’s Church, Maugherow.") == 1
        assert "Friday 11/12/2026" in output and "find=Friday%2011th%20December%207-30pm" in output and "#pp-source-2" in output
        assert "Our sympathy" not in output
    row["last_pdf_sha256"] = "a" * 64
    entries = es.event_entries(tmp_path, status, today)["by_slug"]["elphin"]["events"]
    assert not any(source.get("reviewed") for event in entries for source in event["parishes"])
