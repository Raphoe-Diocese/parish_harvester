"""Reviewed Dromore PDF rows reach the reader, draft and copied text."""
from datetime import date
import html
import re
from pathlib import Path

from scripts import enrich_site as es
from tests.mass_page import seen, written  # noqa: E402

TODAY = date(2026, 12, 18)
KEYS = {"seapatrick", "clonduff"}


def test_dromore_schedule_reader_draft_copy_and_source(tmp_path):
    reviewed = {r["key"]: r for r in es.publisher_schedules(TODAY, 2026) if r["key"] in KEYS}
    assert set(reviewed) == KEYS
    p = tmp_path / "parishes/dromore"
    p.mkdir(parents=True)
    records = {}
    for key, row in reviewed.items():
        (p / f"{key}.html").touch()
        archived = tmp_path / es.archive_path("dromore", key, row["bulletin_date"], 2026).lstrip("/")
        archived.parent.mkdir(parents=True, exist_ok=True)
        archived.write_bytes((Path(__file__).parents[1] / "docs" / archived.relative_to(tmp_path)).read_bytes())
        records[key] = {"diocese": "Dromore Diocese", "display_name": row["label"],
                        "outcome": "ok", "last_pdf_week": row["bulletin_date"],
                        "last_pdf_sha256": row["register_pdf_sha256"]}
    es.build_christmas(tmp_path, {"parishes": records}, TODAY)
    base = tmp_path / "christmas/dromore"
    reader = (base / "index.html").read_text()
    draft = (base / "broadcast/index.html").read_text()
    display, copy = draft.split('<textarea', 1)
    for service in [s for row in reviewed.values() for s in row["services"]]:
        label = f"{service['venue']}: Mass, {service['time']}"
        assert seen(reader).count(written(label)) == 1
        for page in (display, copy):
            assert html.unescape(re.sub(r"<[^>]+>", "", page)).count(written(label)) == 1
        for page in (reader, display, copy):
            assert service["url"] in html.unescape(page)
    assert len(reviewed["seapatrick"]["services"]) == 5
    assert len(reviewed["clonduff"]["services"]) == 4
    assert not reviewed["clonduff"].get("confessions")
    for key in KEYS:
        # Was "assert not entries": a changed current PDF dropped the lines. They now stay, read from
        # the archived issue and labelled with its date (see tests/test_keep_christmas_lines_archive.py).
        for changed in ({"last_pdf_week": "2026-12-20"}, {"last_pdf_sha256": "0"*64}):
            entries = {}
            es._add_publisher_schedules(tmp_path, {key: {**records[key], **changed}}, entries, {}, {}, set(), TODAY, 2026)
            (kept,) = entries["Dromore"]
            assert kept["key"] == key and kept["date_uk"] == "13/12/2026"

