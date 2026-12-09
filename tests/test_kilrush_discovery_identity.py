from datetime import date
import json

from harvester import discovery_fallback, site_discovery
from harvester.discovery_identity import disproved_parish_origin
from scripts import batch_bulletin_probe as scanner


CLARE = "https://www.kilrushparish.com/wp-content/uploads/2026/12/6th-December-2026-1.pdf"
WEXFORD = "http://www.kilrush-askamore.net/"
SUNDAY = date(2026, 12, 6)


def _row(key):
    return {"parish": key, "name": "Kilrush", "seed": CLARE,
            "document_url": CLARE, "file_kind": "pdf",
            "issue_date": SUNDAY.isoformat(), "masthead_verified": True,
            "verdict": "candidate_verified_masthead"}


def test_scanner_rejects_proved_wrong_origin_but_not_the_real_clare_parish(monkeypatch):
    def no_network(*args):
        raise AssertionError("a disproved seed must never be fetched")

    monkeypatch.setattr(scanner, "fetch", no_network)
    assert scanner.probe_one({"matched_parish": "kilrush", "url": CLARE}, SUNDAY)["reason"] == "different_parish_origin"
    assert scanner.audit_existing_candidate(_row("kilrush"))["verdict"] == "candidate_requires_manual_review"
    assert scanner.audit_existing_candidate(_row("kilrushparish"))["verdict"] == "candidate_verified_masthead"
    assert not disproved_parish_origin("kilrush", WEXFORD)
    assert not disproved_parish_origin("some-shared-parish", CLARE)


def test_receipt_memory_and_old_ledger_cannot_revive_wrong_origin(tmp_path, monkeypatch):
    ledger = tmp_path / "finds.json"
    ledger.write_text(json.dumps({"target_date": SUNDAY.isoformat(),
                                  "rows": [_row("kilrush"), _row("kilrushparish")]}))
    # Even if a stale recipe/seed incorrectly passes the Clare host as an origin.
    monkeypatch.setattr(site_discovery, "found_website_for", lambda key: WEXFORD)
    find = discovery_fallback.eligible_discovery_url
    assert find("kilrush", SUNDAY, [CLARE], ledger_path=ledger) is None
    assert find("kilrushparish", SUNDAY, [CLARE], ledger_path=ledger) == CLARE

    memory = tmp_path / "memory.json"
    memory.write_text(json.dumps({"parishes": {"kilrush": {"site_discovery": {"page": CLARE}}}}))
    assert site_discovery.remembered_page_for("kilrush", memory) == ""
    assert scanner.remember_wins([_row("kilrush"), _row("kilrushparish")], SUNDAY, memory) == 1
    written = json.loads(memory.read_text())["parishes"]
    assert written["kilrush"]["site_discovery"] == {"page": CLARE}
    assert written["kilrushparish"]["start_url_host"] == "kilrushparish.com"
    assert not site_discovery.remember_discovery_win("kilrush", WEXFORD, {"url": CLARE}, memory)
