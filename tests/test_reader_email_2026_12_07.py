"""Weekly reader email (Readers.gs) and the Raphoe sign-up box (07/12/2026)."""
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
GS = (REPO / "uploader" / "apps_script" / "Readers.gs").read_text(encoding="utf-8")


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_readers_selftest_passes():
    out = subprocess.run(["node", str(REPO / "uploader" / "apps_script" / "readers_selftest.js")],
                         capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    assert "all passed" in out.stdout


def test_nothing_reaches_readers_unless_frank_switches_it_on():
    assert "if (!sendingOn_()) return;" in GS                      # Sunday job
    assert "if (!sendingOn_()) throw" in GS                        # relaunch
    assert "newTrigger('sendRelaunch')" not in GS
    setup = GS.split("function setupReaders()")[1].split("\n}\n")[0]
    assert "sendOne_" not in setup and "sendToDiocese_" not in setup


def test_every_reader_email_has_one_tap_unsubscribe():
    assert "List-Unsubscribe-Post: List-Unsubscribe=One-Click" in GS
    assert "'<mailto:' + UNSUB_MAILTO" in GS


def test_no_reader_addresses_in_the_repo():
    files = [REPO / "uploader" / "apps_script" / "Readers.gs", REPO / "uploader" / "apps_script" / "readers_selftest.js",
             REPO / "docs" / "email" / "index.html", REPO / "scripts" / "inject_signup_box.py"]
    assert not list(REPO.rglob("*subscribers*.csv"))
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert "@gmail.com" not in text and "@hotmail" not in text, path


def test_signup_box_matches_the_sending_list(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("box", REPO / "scripts" / "inject_signup_box.py")
    box = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(box)
    for key in box.SIGNUP_DIOCESES:
        import re
        assert re.search(rf'\n  "?{re.escape(key)}"?: {{\s*\n?\s*"?name"?:', GS), key
    page = tmp_path / "dioceses" / "raphoe" / "index.html"
    page.parent.mkdir(parents=True)
    page.write_text("<html><body><header class=\"header\">x</header><main></main></body></html>")
    assert box.run(tmp_path) == 1 and box.run(tmp_path) == 0
    assert '"signup"' in page.read_text() and 'diocese: "raphoe"' in page.read_text()


def test_christmas_line_on_diocese_pages_links_to_its_own_page(tmp_path):
    import scripts.enrich_site as e
    page = tmp_path / "dioceses" / "raphoe" / "index.html"
    page.parent.mkdir(parents=True)
    page.write_text("<html><body class='x'><main></main></body></html>")
    assert e._add_diocese_banners(tmp_path, 2026, {"raphoe": ("Raphoe", 16), "derry": ("Derry", 3)}) == 1
    assert e._add_diocese_banners(tmp_path, 2026, {"raphoe": ("Raphoe", 16)}) == 0
    text = page.read_text()
    assert 'href="/christmas/raphoe/"' in text and "from 16 parishes" in text


def test_christmas_times_join_spaced_ocr_digits_and_drop_repeats():
    import scripts.enrich_site as e
    page = ("<p>Christmas Eve Thursday 9 .3 0 am St. Lúarán’s 1 0 .0 0 a m Holy Trinity Church 5 .0 0 pm Sacred Heart Church, Rock</p>"
            "<p>Christmas Eve Thursday 9 .3 0 am St. Lú ar án’s 1 0 .0 0 a m Holy Trinity Church 5 .0 0 pm Sacred Heart Church, Rock</p>"
            "<p>Christmas Day 1 0 .3 0 am</p>")
    times = e.christmas_mass_times(page)
    assert times["eve"] == ["Thursday 9.30am St. Lúarán’s 10.00am Holy Trinity Church 5.00pm Sacred Heart Church, Rock"]
    assert times["day"] == ["10.30am"]
    assert e._fix_spaced_times("phone 074 9739008, Mass 10.30am") == "phone 074 9739008, Mass 10.30am"


def test_every_diocese_page_gets_the_signup_box_and_no_yellow_button(tmp_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("box2", REPO / "scripts" / "inject_signup_box.py")
    box = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(box)
    pages = [d.name for d in (REPO / "docs" / "dioceses").iterdir() if (d / "index.html").is_file()]
    missing = [p for p in pages if p not in box.SIGNUP_DIOCESES and p != "kilfenora-and-kilmacduagh"]
    assert missing == []
    for key in ("achonry", "cashel-and-emly"):
        page = tmp_path / "dioceses" / key / "index.html"
        page.parent.mkdir(parents=True)
        page.write_text('<html><body><header class="header has-hero">x</header></body></html>')
    box.run(tmp_path)
    text = (tmp_path / "dioceses" / "achonry" / "index.html").read_text()
    assert 'diocese: "achonry"' in text and "Get the Achonry newsletters by email" in text
    assert 'class="hero-signup"' not in text
