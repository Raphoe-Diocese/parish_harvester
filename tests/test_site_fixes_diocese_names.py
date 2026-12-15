"""Item 4: diocese names use "and" in visible text; newsletter text, URLs and data are untouched."""
import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
spec = importlib.util.spec_from_file_location("site_polish", REPO / "scripts" / "site_polish.py")
sp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sp)

NAMES = {
    "Down &amp; Connor": "Down and Connor",
    "Cork &amp; Ross": "Cork and Ross",
    "Kildare &amp; Leighlin": "Kildare and Leighlin",
    "Galway, Kilmacduagh &amp; Kilfenora": "Galway, Kilmacduagh and Kilfenora",
    "Waterford &amp; Lismore": "Waterford and Lismore",
    "Cashel &amp; Emly": "Cashel and Emly",
    "Ardagh &amp; Clonmacnoise": "Ardagh and Clonmacnoise",
}


def test_visible_text_title_and_chooser_list():
    for old, new in NAMES.items():
        page = f'<title>{old} | Parish Press</title><ul><li><a href="/dioceses/x/">{old}</a></li></ul>'
        out = sp.diocese_names_and(page)
        assert f"<title>{new} | Parish Press</title>" in out
        assert f">{new}</a>" in out
        assert "&amp;" not in out


def test_raw_ampersand_form_too():
    assert sp.diocese_names_and("<p>Down & Connor</p>") == "<p>Down and Connor</p>"


def test_newsletter_text_scripts_urls_and_data_untouched():
    src = (
        '<div id="ocr-panel"><div><p>Down &amp; Connor</p></div><p>Cork &amp; Ross</p></div>'
        '<pre id="ocr-text">Kildare &amp; Leighlin</pre>'
        '<script>var d="Cork &amp; Ross"</script><style>/* Down &amp; Connor */</style>'
        '<a href="/dioceses/down-and-connor/?q=Down+&amp;+Connor" data-title="Down &amp; Connor">k</a>'
    )
    assert sp.diocese_names_and(src) == src


def test_other_ampersands_untouched_and_idempotent():
    s = "<p>Cork &amp; Kerry, Kildare &amp; Wicklow, Ardagh &amp; Clonmacnois, Mary &amp; Joseph</p>"
    assert sp.diocese_names_and(s) == s
    once = sp.diocese_names_and("<p>Down &amp; Connor</p>")
    assert sp.diocese_names_and(once) == once


def test_meta_and_aria_label():
    out = sp.diocese_names_and('<meta name="description" content="Cork &amp; Ross news"><a aria-label="Cashel &amp; Emly">x</a>')
    assert 'content="Cork and Ross news"' in out and 'aria-label="Cashel and Emly"' in out


def test_contacts_directory_organisation_names_keep_their_spelling():
    src = ('<h3>Down &amp; Connor</h3><ul class="c-list"><li><span class="c-label">Down &amp; Connor Bereavement Support</span>'
           '<span>Cork &amp; Ross Trust</span></li></ul><p>Cork &amp; Ross</p>')
    out = sp.diocese_names_and(src)
    assert "<h3>Down and Connor</h3>" in out and "<p>Cork and Ross</p>" in out
    assert "Down &amp; Connor Bereavement Support" in out and "Cork &amp; Ross Trust" in out
