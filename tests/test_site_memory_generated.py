"""extension/site_memory.js's CATALOG is generated from
parishes/site_patterns.json "trainer_catalog" (GAMEPLAN E10). Hand edits to
the JS copy, or a JSON edit without a rebuild, fail here."""

import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def test_site_memory_js_matches_site_patterns() -> None:
    result = subprocess.run(
        [sys.executable, str(REPO / "scripts" / "build_site_memory_js.py"), "--check"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
