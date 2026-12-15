"""The sign-up box names the parish itself, not the page heading (Frank, 15/12/2026)."""
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location("inject_signup_box", Path(__file__).resolve().parents[1] / "scripts" / "inject_signup_box.py")
mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mod)


def test_parish_newsletter_suffix_removed():
    assert mod.parish_display_name("Annagry Parish Newsletter") == "Annagry"


def test_bulletin_suffix_removed():
    assert mod.parish_display_name("Ardara Parish Bulletin") == "Ardara"
    assert mod.parish_display_name("Milltown Bulletin") == "Milltown"


def test_date_after_dash_removed():
    assert mod.parish_display_name("Glenties Parish Newsletter – 13/12/2026") == "Glenties"
    assert mod.parish_display_name("<span>St Eunan's Cathedral</span> - 13/12/2026") == "St Eunan's Cathedral"


def test_plain_name_kept():
    assert mod.parish_display_name("Kilcar &amp; Glencolmcille") == "Kilcar & Glencolmcille"
    assert mod.parish_display_name("Newsletter Road Parish") == "Newsletter Road Parish"


def test_spaced_dash_inside_a_name_is_kept():
    assert mod.parish_display_name("Kilcar - Glencolmcille Parish Newsletter") == "Kilcar - Glencolmcille"


def test_heading_that_is_only_a_label_is_left_whole():
    assert mod.parish_display_name("Parish Newsletter") == "Parish Newsletter"
