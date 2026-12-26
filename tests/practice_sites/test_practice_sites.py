"""The practice websites as tests. Slow (about 15 minutes) and offline, so they run only when asked for:

    PRACTICE_SITES=1 python -m pytest tests/practice_sites        (Linux, root)

KNOWN lists what the harvest gets wrong today. Such a test is an expected failure; when it starts passing, take it off the list.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
KNOWN = {
    ("typed-on-page", "website only"): "the last look does not print the newsletter page itself",
    ("side-menus", "website only"): "the last look does not print the newsletter page itself",
    ("side-menus-plain-boxes", "website only"): "the last look does not print the newsletter page itself",
    ("side-menus-plain-boxes", "recipe"): "menus and side boxes without labels are printed with the newsletter",
    ("wrong-date-in-name", "website only"): "an old date in the file name drops the link without opening it",
    ("script-built-link", "website only"): "the last look does not run a page's scripts",
    ("neighbours-paper-first", "recipe"): "a recipe without a name filter takes the first PDF",
    ("refused-403", "recipe"): "asked again after a 403",
    ("prove-you-are-human", "recipe"): "asked again after a human check",
}
sys.path.insert(0, str(HERE))


def cases():
    from scenarios import build  # needs reportlab, Pillow and python-docx

    return [(site.name, way) for site in build() for way in ("recipe", "website only")]


if os.environ.get("PRACTICE_SITES") != "1":
    pytest.skip("set PRACTICE_SITES=1 to run the practice websites", allow_module_level=True)


@pytest.fixture(scope="module")
def scoreboard(tmp_path_factory):
    out = Path(os.environ.get("PRACTICE_RESULTS") or tmp_path_factory.mktemp("practice") / "results.json")
    if not out.is_file():  # PRACTICE_RESULTS pointing at an earlier run's file checks that run again
        subprocess.run([sys.executable, str(HERE / "run.py")], env={**os.environ, "PRACTICE_RESULTS": str(out)}, timeout=3600, check=False)
    return {(row["scenario"], row["way"]): row for row in json.loads(out.read_text())}


@pytest.mark.parametrize("name,way", cases())
def test_practice_site(scoreboard, request, name, way):
    if (name, way) in KNOWN:
        request.applymarker(pytest.mark.xfail(reason=KNOWN[name, way], strict=False))
    row = scoreboard[name, way]
    assert row["pass"], f"expected {row['expected']}, got {row['got']} ({row['how']})"
