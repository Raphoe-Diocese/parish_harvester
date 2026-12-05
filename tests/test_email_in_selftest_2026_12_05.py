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
