"""Email-in Apps Script helpers (uploader/apps_script/EmailIn.gs) — run the node self-test."""
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_emailin_selftest_passes():
    out = subprocess.run(
        ["node", str(REPO / "uploader" / "apps_script" / "emailin_selftest.js")],
        capture_output=True, text=True, timeout=60,
    )
    assert out.returncode == 0, out.stderr
    assert "all passed" in out.stdout


def test_emailin_saves_names_the_harvest_reads():
    import re
    from harvester.parish_uploads import UPLOAD_NAME_RE

    gs = (REPO / "uploader" / "apps_script" / "EmailIn.gs").read_text(encoding="utf-8")
    assert "stamp + ' ' + key + '.' + found.ext" in gs
    assert "'yyyy-MM-dd HH-mm-ss'" in gs
    for ext in ("pdf", "docx", "jpg", "png"):
        assert UPLOAD_NAME_RE.match(f"2026-12-06 09-15-00 ardara.{ext}"), ext
    assert re.search(r"newer_than:\d+d", gs) and '-label:"\' + LABEL_DONE' not in gs


def test_upload_parish_list_carries_public_websites(tmp_path):
    """Outreach.gs finds addresses on each parish's own website, so the list must carry it."""
    import json
    import scripts.build_upload_parish_list as b

    sites = b.websites(REPO / "parishes")
    assert sites.get("ardara", "").startswith("http")
    assert not any("facebook.com" in u for u in sites.values())
    payload = b.build(tmp_path, REPO / "parishes" / "parish_status.json", REPO / "parishes" / "dioceses.json")
    assert all("website" in row for row in payload["parishes"])
    assert sum(bool(r["website"]) for r in payload["parishes"]) > 900
    json.dumps(payload)


def test_outreach_never_sends_on_a_timer_and_keeps_emails_out_of_the_repo():
    gs = (REPO / "uploader" / "apps_script" / "Outreach.gs").read_text(encoding="utf-8")
    emailin = (REPO / "uploader" / "apps_script" / "EmailIn.gs").read_text(encoding="utf-8")
    # Sending only happens in the two functions Frank runs by hand, and only to rows marked yes.
    for timer_code in (gs, emailin):
        for fn in ("sendRequests", "sendFollowUps"):
            assert f"newTrigger('{fn}')" not in timer_code
    assert "isYes_(r.send)" in gs
    assert "trackOutreach_(book)" in emailin and "markSendingNewsletters_(book, keys" in emailin
    # No tracking pictures.
    assert "<img" not in gs.split("// ── Pure helpers")[0]
