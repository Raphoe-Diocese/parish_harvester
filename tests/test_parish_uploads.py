"""Parish uploads (GAMEPLAN G1): naming, week window, harvest hand-over,
pickup state and the uploader's public parish list."""

from __future__ import annotations

import json
from datetime import date, datetime, timezone
from pathlib import Path

from PIL import Image

from harvester.fetcher import ParishEntry
from harvester.parish_uploads import (
    UPLOAD_SOURCE_URL,
    parse_upload_name,
    scan_uploads,
    take_uploaded_entries,
    upload_for_week,
)
from scripts import build_upload_parish_list, parish_upload_pickup

REPO = Path(__file__).resolve().parent.parent
SUNDAY = date(2026, 11, 29)


def _entry(key: str) -> ParishEntry:
    return ParishEntry(key=key, display_name=key.title(), pattern="F", content_type="pdf", example_url="")


def _pdf(path: Path) -> Path:
    Image.new("RGB", (60, 80), "white").save(path, "PDF")
    return path


def test_parse_upload_name():
    key, when = parse_upload_name("2026-12-03 14-23-05 raphoeparish.pdf")
    assert key == "raphoeparish"
    assert when == datetime(2026, 12, 3, 14, 23, 5, tzinfo=timezone.utc)
    assert parse_upload_name("2026-12-03 14-23-05 Raphoe.pdf") is None
    assert parse_upload_name("2026-12-03 14-23-05 raphoe.exe") is None
    assert parse_upload_name("2026-13-03 14-23-05 raphoe.pdf") is None
    assert parse_upload_name("notes.txt") is None


def test_newest_upload_inside_the_week_wins(tmp_path):
    for name in (
        "2026-11-22 09-00-00 ardara.pdf",   # Sunday before: too early
        "2026-11-26 10-00-00 ardara.pdf",   # Thursday before
        "2026-11-27 18-30-00 ardara.pdf",   # Friday before: newest
        "2026-12-06 08-00-00 ardara.pdf",   # next Sunday: next week's
    ):
        _pdf(tmp_path / name)
    uploads = scan_uploads(tmp_path)
    best = upload_for_week(uploads, "ardara", SUNDAY)
    assert best.path.name == "2026-11-27 18-30-00 ardara.pdf"
    assert upload_for_week(uploads, "glenties", SUNDAY) is None
    # A Monday upload after the Sunday still counts (late upload).
    assert upload_for_week(uploads, "ardara", date(2026, 12, 6)).path.name == "2026-12-06 08-00-00 ardara.pdf"


def test_uploads_replace_the_recipe_and_bad_files_fall_back(tmp_path):
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    raw = tmp_path / "raw"
    _pdf(inbox / "2026-11-27 10-00-00 ardara.pdf")
    Image.new("RGB", (60, 80), "white").save(inbox / "2026-11-27 11-00-00 glenties.png")
    (inbox / "2026-11-27 12-00-00 killybegs.pdf").write_bytes(b"<html>not a pdf</html>")

    entries = [_entry("ardara"), _entry("glenties"), _entry("killybegs"), _entry("dungloe")]
    remaining, results = take_uploaded_entries(entries, SUNDAY, raw, folder=inbox)

    assert [e.key for e in remaining] == ["killybegs", "dungloe"]
    by_key = {r.key: r for r in results}
    assert set(by_key) == {"ardara", "glenties"}
    for r in results:
        assert r.status == "ok"
        assert r.url == UPLOAD_SOURCE_URL
        assert r.file_path == raw / f"{r.key}.pdf"
        assert r.file_path.read_bytes().startswith(b"%PDF")
        assert r.diagnosis["source"] == "parish_upload"
    assert by_key["glenties"].file_type == "image_to_pdf"


def test_no_upload_folder_means_nothing_changes(tmp_path):
    entries = [_entry("ardara")]
    remaining, results = take_uploaded_entries(entries, SUNDAY, tmp_path / "raw", folder=tmp_path / "missing")
    assert remaining == entries and results == []


def test_pickup_finds_new_uploads_once(tmp_path):
    now = datetime(2026, 12, 3, 15, 0, tzinfo=timezone.utc)
    key_to_diocese = {"ardara": "raphoe_diocese", "portstewartparish": "down_and_connor"}
    names = [
        "2026-12-03 14-23-05 ardara.pdf",
        "2026-12-03 14-25-00 portrushparish.pdf",   # alias → Portstewart's diocese
        "2026-11-20 10-00-00 ardara.pdf",           # too old to re-harvest for
        "2026-12-03 14-00-00 nobody.pdf",           # unknown key
        "readme.txt",
    ]
    seen = {"2026-12-03 14-23-05 ardara.pdf": "2026-12-03T14:30:00Z"}
    from harvester.parish_aliases import ALIAS_TO_CANONICAL

    alias = next((a for a, c in ALIAS_TO_CANONICAL.items() if c == "portstewartparish"), None)
    if alias:
        names[1] = f"2026-12-03 14-25-00 {alias}.pdf"
    new_names, dioceses = parish_upload_pickup.find_new(names, seen, key_to_diocese, now=now)
    assert "2026-12-03 14-23-05 ardara.pdf" not in new_names
    assert "2026-11-20 10-00-00 ardara.pdf" in new_names
    assert "readme.txt" not in new_names
    assert "raphoe_diocese" not in dioceses
    if alias:
        assert dioceses == ["down_and_connor"]


def test_pickup_state_drops_old_names(tmp_path):
    path = tmp_path / "seen.json"
    now = datetime(2026, 12, 3, tzinfo=timezone.utc)
    parish_upload_pickup.save_seen(
        {"2026-12-01 10-00-00 ardara.pdf": "x", "2026-10-01 10-00-00 ardara.pdf": "y"}, path, now=now
    )
    assert parish_upload_pickup.load_seen(path) == {"2026-12-01 10-00-00 ardara.pdf": "x"}


def test_pickup_maps_every_harvest_diocese():
    mapping = parish_upload_pickup.diocese_by_key(
        REPO / "parishes" / "parish_status.json", REPO / "parishes" / "dioceses.json"
    )
    harvest = (REPO / ".github" / "workflows" / "harvest.yml").read_text(encoding="utf-8")
    assert mapping
    for diocese in set(mapping.values()):
        assert f"- {diocese}\n" in harvest


def test_upload_parish_list_leaves_out_aliases(tmp_path):
    from harvester.parish_aliases import ALIAS_TO_CANONICAL

    alias = next(iter(ALIAS_TO_CANONICAL))
    status = {"parishes": {
        "ardara": {"display_name": "Ardara", "diocese": "Raphoe Diocese"},
        alias: {"display_name": "Alias", "diocese": "Raphoe Diocese"},
        "lost": {"display_name": "Lost", "diocese": ""},
    }}
    (tmp_path / "status.json").write_text(json.dumps(status), encoding="utf-8")
    (tmp_path / "parishes" / "raphoe").mkdir(parents=True)
    (tmp_path / "parishes" / "raphoe" / "ardara.html").write_text("x", encoding="utf-8")
    payload = build_upload_parish_list.build(
        tmp_path, tmp_path / "status.json", REPO / "parishes" / "dioceses.json"
    )
    assert payload["parishes"] == [{
        "key": "ardara", "name": "Ardara", "diocese": "raphoe",
        "diocese_name": "Raphoe Diocese", "page": "/parishes/raphoe/ardara.html",
        "website": build_upload_parish_list.websites(REPO / "parishes").get("ardara", ""),
        "found": False,
    }]


def test_upload_page_is_private_and_not_in_search():
    page = (REPO / "docs" / "upload" / "index.html").read_text(encoding="utf-8")
    assert 'name="robots" content="noindex' in page
    assert 'name="referrer" content="no-referrer"' in page
    from scripts.build_search_files import DISALLOW, INCLUDE

    assert "/upload/" in DISALLOW
    assert not any(rx.match("upload/index.html") for rx in INCLUDE)


def test_upload_printed_last_sunday_falls_back_to_recipe(tmp_path):
    """07/12/2026 Inver: an old issue uploaded on Saturday must not replace the recipe."""
    import fitz

    inbox = tmp_path / "inbox"
    inbox.mkdir()
    for name, text in (("2026-12-05 23-30-57 inverparish.pdf", "Inver Parish Newsletter Sunday 29th November 2026"),
                       ("2026-12-05 10-00-00 ardara.pdf", "Ardara Parish Newsletter Sunday 6th December 2026")):
        doc = fitz.open()
        doc.new_page().insert_text((72, 72), text, fontsize=14)
        doc.save(inbox / name)
    remaining, results = take_uploaded_entries(
        [_entry("inverparish"), _entry("ardara")], date(2026, 12, 6), tmp_path / "raw", folder=inbox)
    assert [e.key for e in remaining] == ["inverparish"]
    assert [r.key for r in results] == ["ardara"]
