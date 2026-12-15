"""Item 6: a raw "2026-11-29 23:01:22 UTC" in page text shows as DD/MM/YYYY."""
import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("site_polish", REPO / "scripts" / "site_polish.py")
sp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sp)


def test_timestamp_becomes_uk_date():
    src = "<p>Visit cloudflare.com for more information. 2026-11-29 23:01:22 UTC You</p>"
    assert sp.raw_timestamps_as_dates(src) == "<p>Visit cloudflare.com for more information. 29/11/2026 You</p>"


def test_plain_dates_scripts_and_attributes_untouched():
    src = ('<p>Mass 2026-12-06</p><script>var t="2026-11-29 23:01:22"</script>'
           '<div data-x="2026-11-29 23:01:22">12:30:45</div>')
    assert sp.raw_timestamps_as_dates(src) == src


def test_clontarf_error_page_sample_is_fixed_by_deploy_script():
    page = (REPO / "tests" / "fixtures" / "clontarf_cloudflare_525.html").read_text(encoding="utf-8")
    assert "23:01:22" in page
    out = sp.apply(page, "parishes/dublin/clontarfstanthonys.html")
    assert "23:01:22" not in out and "29/11/2026" in out


def test_other_newsletter_timestamps_are_left_alone():
    src = '<div id="ocr-panel"><p>Draw closes 2026-12-20 18:00:00 sharp</p></div>'
    assert sp.apply(src, "parishes/a/b-ocr.html") == src
