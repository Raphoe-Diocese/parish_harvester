"""Sunday's second run asks only the parishes that are still missing, and leaves the others alone (Frank, 25/12/2026)."""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

import pytest

import main
from harvester import second_run
from harvester.fetcher import FetchResult, ParishEntry
from harvester.parish_uploads import UPLOAD_SOURCE_URL

SUNDAY = date(2026, 12, 27)
ROOT = Path(__file__).resolve().parent.parent


def _row(key, **more):
    return {"parish": key, "display_name": key.title(), "url": f"https://{key}.ie/27.pdf", **more}


def _report(folder, week=SUNDAY, **sections):
    folder.mkdir(parents=True, exist_ok=True)
    names = ("downloaded", "html_links", "skipped", "failed", "stale_rejected")
    (folder / "report.json").write_text(json.dumps({"target_date": week.isoformat(), **{name: sections.get(name, []) for name in names}}))
    (folder / "current").mkdir(exist_ok=True)
    for row in sections.get("downloaded", []):
        (folder / "current" / row["file"]).write_bytes(f"%PDF {folder.parent.name} {row['parish']}".encode())


@pytest.fixture
def day(tmp_path):
    """Ardara came in the first run. Inver and Glenties did not, Rosses has no website, Dungloe's website gave last week's paper."""
    first, now = tmp_path / "_first", tmp_path / "now"
    _report(first / "Bulletins", downloaded=[_row("ardara", file="ardara.pdf", last_pdf_sha256="a1")], skipped=[_row("rosses")],
            failed=[_row("inver", error="timed out"), _row("glenties", error="404")], stale_rejected=[_row("dungloe", reason="20/12/2026")])
    (first / "parishes").mkdir()
    (first / "parishes" / "consecutive_failures.json").write_text(json.dumps({"ardara": 0, "inver": 3, "glenties": 1, "dungloe": 1}))
    counts = tmp_path / "consecutive_failures.json"
    counts.write_text(json.dumps({"inver": 0, "glenties": 2, "dungloe": 2}))
    return first, now, counts


def test_who_is_still_missing(day, tmp_path):
    first, _, _ = day
    assert second_run.still_missing(first, SUNDAY) == {"inver", "glenties", "dungloe"}
    assert second_run.still_missing(first, date(2027, 1, 3)) is None, "last Sunday's run is no first run"
    assert second_run.still_missing(tmp_path / "nothing", SUNDAY) is None


def test_what_came_first_stays_and_the_new_ones_join_it(day):
    first, now, counts = day
    _report(now, downloaded=[_row("inver", file="inver.pdf"), _row("ardara", file="ardara.pdf", last_pdf_sha256="zz")],
            failed=[_row("glenties", error="404 again"), _row("dungloe", error="nothing")])
    assert second_run.join(first, SUNDAY, now, counts) == ["inver"]
    report = json.loads((now / "report.json").read_text())
    assert [(row["parish"], row.get("last_pdf_sha256")) for row in report["downloaded"]] == [("ardara", "a1"), ("inver", None)]
    assert {row["parish"] for row in report["failed"]} == {"glenties"} and {row["parish"] for row in report["stale_rejected"]} == {"dungloe"}
    assert report["summary"]["downloaded"] == 2
    assert (now / "current" / "ardara.pdf").read_bytes() == b"%PDF _first ardara"
    assert (now / "current" / "inver.pdf").read_bytes().endswith(b"inver")
    assert json.loads(counts.read_text()) == {"ardara": 0, "inver": 0, "glenties": 1, "dungloe": 1}, "one Sunday counts once"


def test_a_second_run_that_broke_off_loses_nothing(day):
    first, now, counts = day
    assert second_run.join(first, SUNDAY, now, counts) == []
    _report(now, week=date(2026, 12, 20), downloaded=[_row("inver", file="inver.pdf")])  # the report of last week that stood in the repo
    assert second_run.join(first, SUNDAY, now, counts) == []
    assert [row["parish"] for row in json.loads((now / "report.json").read_text())["downloaded"]] == ["ardara"]
    with pytest.raises(ValueError):
        second_run.join(first, date(2027, 1, 3), now, counts)


def test_a_paper_that_the_parish_sent_in_itself_wins(day):
    first, now, counts = day
    _report(now, downloaded=[{**_row("ardara", file="ardara.pdf"), "url": UPLOAD_SOURCE_URL}])
    assert second_run.join(first, SUNDAY, now, counts) == ["ardara"]
    assert (now / "current" / "ardara.pdf").read_bytes() == b"%PDF " + now.parent.name.encode() + b" ardara"


def test_the_harvest_asks_only_those(day, monkeypatch, tmp_path):
    first, _, _ = day
    asked = []

    async def fetch_all(entries, raw_dir, target):
        asked.extend(entry.key for entry in entries)
        return [FetchResult(key=entry.key, display_name=entry.display_name, status="error", error="404") for entry in entries]

    entries = [ParishEntry(key=key, display_name=key.title(), pattern="F", content_type="pdf", example_url="", bulletin_page="", all_urls=[])
               for key in ("ardara", "inver", "glenties", "rosses", "dungloe")]
    monkeypatch.setattr(main, "parse_evidence_file", lambda *_: entries)
    monkeypatch.setattr(main, "fetch_all", fetch_all)
    monkeypatch.setattr(main, "apply_dns_inactive_flags", lambda **_: {})
    monkeypatch.setattr(main, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(main, "log_result", lambda *_: None)
    monkeypatch.setenv("HARVEST_LAST_LOOK", "0")
    monkeypatch.setattr(sys, "argv", ["main.py", "--diocese", "raphoe_diocese", "--target-date", "2026-12-27", "--dry-run"])
    assert main.main() == 0 and sorted(asked) == ["ardara", "dungloe", "glenties", "inver", "rosses"], "a first run asks everyone"
    asked.clear()
    monkeypatch.setenv("HARVEST_FIRST_PART", str(first))
    assert main.main() == 0 and sorted(asked) == ["dungloe", "glenties", "inver"]


def test_the_two_times_of_a_sunday():
    harvest = (ROOT / ".github/workflows/harvest.yml").read_text(encoding="utf-8")
    assert harvest.count("- cron:") == 2 and "- cron: '0 13 * * 0'" in harvest and "- cron: '0 16 * * 0'" in harvest
    assert "github.event.schedule == '0 16 * * 0'" in harvest and "actions: read" in harvest
    assert "cancel-in-progress" in harvest and "harvest-full-matrix" in harvest  # the second waits for the first
