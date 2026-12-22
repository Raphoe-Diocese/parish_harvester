"""Regression: reviewed sources survive reader, media draft and copied text."""
from datetime import date
import html
import json
from pathlib import Path
import re
import shutil

from scripts import enrich_site as es, listing_completeness as audit
from tests.mass_page import seen, written

NOW = date(2026, 12, 18)
KEYS = {"limerick": ("stjohnscathedral", "ourladyoftherosary"), "tuam": ("westportaughaval", "glenamaddywilliamstown"), "elphin": ("roscommon",)}
# The reviewed lines are pinned to the 13/12/2026 issue, so the test uses the register rows of that week
# (frozen), not the live register, which the Sunday harvest rewrites every week.
REGISTER = json.loads((Path(__file__).parent / "fixtures/register_2026_12_13.json").read_text())["parishes"]


def test_verified_sources_render_in_reader_draft_and_copy(tmp_path, monkeypatch):
    # The checked times of 13/12, as they stood that week: the live file has moved on to the next newsletter.
    curated = tmp_path / "checked"
    curated.mkdir()
    shutil.copy(Path(__file__).parent / "fixtures/roscommon_christmas_2026_12_13.json", curated / "elphin.json")
    monkeypatch.setattr(es, "CURATED_DIR", curated)
    status = {}
    for folder, keys in KEYS.items():
        p = tmp_path / "parishes" / folder
        p.mkdir(parents=True)
        for key in keys:
            (p / f"{key}.html").write_text("<p>Fixture</p>")
            status[key] = dict(REGISTER[key])
    p = tmp_path / "parishes/elphin"
    (p / "roscommon.pdf").write_bytes(b"%PDF-fixture")
    (p / "roscommon-ocr.html").write_text("<p>CHRISTMAS EVE - Vigil Mass 7.00 p.m.</p>")
    es.build_christmas(tmp_path, {"parishes": status}, NOW)
    expected = {
        "limerick": ["St John’s Cathedral: Morning Mass, 10am", "St John’s Cathedral: Mass, 4:30pm", "St John’s Cathedral: Mass, 7pm",
                     "St John’s Cathedral: Mass, 8am", "St John’s Cathedral: Mass, 10:30am",
                     "St John’s Cathedral: Mass, noon", "Our Lady of the Rosary Church: Mass, 4pm",
                     "Our Lady of the Rosary Church: Mass, 6pm", "Our Lady of the Rosary Church: Mass, 10am",
                     "Our Lady of the Rosary Church: Mass, 11:30am"],
        "tuam": ["St Mary’s Church, Westport: Mass, 6:30pm", "St Mary’s Church, Westport: Mass, 9pm",
                 "St Mary’s Church, Westport: Mass, 11am",
                 "Glenamaddy: Mass, 6pm", "Williamstown: Mass, 8pm",
                 "Glenamaddy: Mass, 9:45am", "Williamstown: Mass, 11am"],
        "elphin": ["Vigil Mass, 7pm", "Mass, 8:30am",
                   "Mass, 10:30am", "Mass, noon"]
    }
    for folder, times in expected.items():
        base = tmp_path / "christmas" / folder
        reader, draft = [(base / path).read_text() for path in ("index.html", "broadcast/index.html")]
        shared = re.search(r'<textarea[^>]*id="pp-plain"[^>]*>(.*?)</textarea>', draft, re.S)[1]
        for time in times:
            time = written(time)
            assert seen(reader).count(time) == [written(t) for t in times].count(time)  # "10.00am" and "10am" are never two Masses
            assert html.unescape(re.sub(r"<[^>]+>", "", draft.split("<textarea", 1)[0])).count(time) == 1
            assert html.unescape(shared).count(time) == 1
        assert audit.check_diocese(tmp_path, folder, NOW, "not-needed")["publisher_differences"] == []
    assert "Diocesan Christmas timetable PDF" in (tmp_path / "christmas/limerick/index.html").read_text()
    assert "Roscommon" in (tmp_path / "christmas/elphin/index.html").read_text()
    assert "/parishes/elphin/roscommon.pdf#page=1" in (tmp_path / "christmas/elphin/index.html").read_text()


def test_diocesan_source_requires_exact_parish_and_current_issue(tmp_path):
    k = "stjohnscathedral"
    p = tmp_path / f"parishes/limerick/{k}.html"
    p.parent.mkdir(parents=True)
    p.touch()
    rows = {}
    es._add_publisher_schedules(tmp_path, {k: {**REGISTER[k], "url": "https://not-the-cathedral.example/file"}},
                                rows, {}, {}, set(), NOW, 2026)
    assert not rows.get("Limerick")
    # Was: a later week or a changed register hash also rejected it. The diocesan timetable is a fixed
    # official document, not the cathedral's weekly file, so a later harvest keeps it (issue-labelled).
    for change in ({"last_pdf_week": "2026-12-20"}, {"last_pdf_sha256": "0"*64}):
        rows = {}
        es._add_publisher_schedules(tmp_path, {k: {**REGISTER[k], **change}}, rows, {}, {}, set(), NOW, 2026)
        assert [e["key"] for e in rows["Limerick"]] == [k]
