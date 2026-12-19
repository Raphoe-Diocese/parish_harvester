"""Sign-up box on parish pages, one form per page, funnel names, slide-in rules (16/12/2026)."""
import importlib.util
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("box", REPO / "scripts" / "inject_signup_box.py")
box = importlib.util.module_from_spec(spec)
spec.loader.exec_module(box)
JS = (REPO / "docs" / "assets" / "signup.js").read_text(encoding="utf-8")


def _site(tmp_path, folder="raphoe", stem="annagryparish", h1="Annagry Parish Bulletin"):
    page = tmp_path / "parishes" / folder / f"{stem}.html"
    page.parent.mkdir(parents=True)
    page.write_text(f'<html><body><header class="header has-hero"><h1>{h1}</h1></header><h2>Original PDF</h2></body></html>', encoding="utf-8")
    return page


def test_parish_page_gets_one_box_with_diocese_and_parish_filled_in(tmp_path):
    page = _site(tmp_path)
    assert box.run(tmp_path) == 1 and box.run(tmp_path) == 0          # safe to run again
    text = page.read_text(encoding="utf-8")
    assert "Get Annagry's newsletter by email every Sunday" in text and "first" not in text.split("<h2>")[1].split("</h2>")[0]
    assert 'diocese: "raphoe"' in text and 'parish: "raphoe/annagryparish"' in text and 'parish_name: "Annagry"' in text
    assert text.count("<form") == 1 and text.count('id="pp-signup"') == 1 and text.count('id="pp-signup-form"') == 1
    assert text.index('id="pp-signup"') > text.index("</header>") and text.index('id="pp-signup"') < text.index("Original PDF")
    assert '/assets/signup.js?v=' in text
    email_fields = re.findall(r'<input id="pp-signup-email"', text)
    assert len(email_fields) == 1


def test_box_uses_menu_header_teal_and_44px_tap_targets():
    css = box.BOX.split("</style>")[0]
    assert "#166678" in css
    assert "#1a6b6b" not in box.BOX and "#14524f" not in box.BOX            # the darker teals
    heights = [int(h) for h in re.findall(r"min-height:(\d+)px", css)]
    assert heights and min(heights) >= 44
    assert 'type="submit"' in box.BOX and "Sign up" in box.BOX


def test_box_panels_and_wording():
    for needed in ("Nearly done:", "we've sent a confirm link to", "Please check your inbox and your junk or spam folder.",
                   "Wrong address?", "Send it again", "Did you mean", "Includes New Year and Epiphany Mass times"):
        assert needed in box.BOX, needed
    assert "Date.UTC(2027, 0, 7)" in JS                                   # the seasonal line switches itself off after 07/01/2027


def test_text_and_pdf_views_and_pages_without_a_header_are_left_alone(tmp_path):
    ocr = tmp_path / "parishes" / "raphoe" / "annagryparish-ocr.html"
    ocr.parent.mkdir(parents=True)
    ocr.write_text("<html><body><header>x</header></body></html>")
    pdf = ocr.with_name("annagryparish-pdf.html")
    pdf.write_text("<html><body><header>x</header></body></html>")
    stub = ocr.with_name("togher.html")
    stub.write_text("<html><meta http-equiv='refresh' content='0;url=x'></html>")
    assert box.run(tmp_path) == 0
    assert "pp-signup" not in ocr.read_text() + pdf.read_text() + stub.read_text()


def test_short_folder_names_map_to_their_diocese(tmp_path):
    a = _site(tmp_path, "ardagh", "adare", "Adare Parish Bulletin")
    g = tmp_path / "parishes" / "galway" / "oranmore.html"
    g.parent.mkdir(parents=True)
    g.write_text(a.read_text().replace("Adare", "Oranmore"))
    c = tmp_path / "parishes" / "cashel_and_emly" / "emly.html"
    c.parent.mkdir(parents=True)
    c.write_text(a.read_text().replace("Adare", "Emly &amp; Co"))
    assert box.run(tmp_path) == 3
    assert 'diocese: "ardagh-and-clonmacnoise"' in a.read_text()
    assert 'diocese: "galway-kilmacduagh-and-kilfenora"' in g.read_text()
    assert 'diocese: "cashel-and-emly"' in c.read_text()
    assert "Get Emly &amp; Co's newsletter by email every Sunday" in c.read_text()


def test_names_cannot_break_out_of_the_page_script(tmp_path):
    page = _site(tmp_path, h1="Bad&lt;/script&gt;&lt;b&gt; Parish Bulletin")
    box.run(tmp_path)
    text = page.read_text(encoding="utf-8")
    assert "</script><b>" not in text
    config = text.split("window.PP_SIGNUP")[1].split("</script>")[0]
    assert "\\u003c/script>" in config and "<" not in config


def test_every_real_parish_page_gets_exactly_one_form():
    site_src = REPO / "docs" / "parishes"
    pages = [p for p in site_src.glob("*/*.html") if not p.name.endswith(("-ocr.html", "-pdf.html"))]
    bad = []
    for p in pages:
        text = p.read_text(encoding="utf-8")
        h1 = re.search(r"<h1>(.*?)</h1>", text, re.S)
        if "</header>" not in text or not h1:
            continue
        key = box._diocese_key(p.parent.name)
        new = box.add_box(text, key, box.SIGNUP_DIOCESES.get(key, ""), (f"{p.parent.name}/{p.stem}", "X"))
        if not key or new.count('id="pp-signup-form"') != 1 or text.count('id="pp-signup"') != 0:
            bad.append(str(p))
    assert len(pages) > 600 and bad == []


def test_funnel_events_use_the_share_naming_scheme_and_no_personal_data():
    for name in ("box-seen", "submit", "resend", "typo-fixed"):
        assert f'"{name}"' in JS, name
    assert 'window.ppCount("signup/" + name, title)' in JS                  # the queue site-stats.js provides (as share.js does)
    assert 'goatcounter.count({ path: "signup/" + name' in JS               # share.js's own fallback
    calls = [ln for ln in JS.splitlines() if re.search(r"\bcount\(", ln) and "function count" not in ln and "goatcounter.count" not in ln]
    assert calls and not any("mail" in ln.lower() for ln in calls)          # never the address


def test_slide_in_rules_are_in_the_script():
    assert "localStorage" in JS and JS.count("try {") >= 3                  # storage only inside try/catch
    assert '"pp-signup-bar"' in JS and '"pp-signup-done"' in JS
    assert r"/^\/email(\/|$)/.test(location.pathname)" in JS
    assert "position:fixed" in JS and "bottom:64px" in JS and "max-width:520px" in JS   # a small bar, not a full-screen popup
    assert "<form" not in JS and 'createElement("form")' not in JS          # the bar has no form: one sign-up form per page
    assert "min-height:44px" in JS


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_signup_js_logic_passes_in_node():
    out = subprocess.run(["node", str(REPO / "tests" / "js" / "signup_box.mjs")], capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr


def test_no_javascript_markup_is_safe(tmp_path):
    """Without JS the form is hidden, cannot GET the email into the URL, and a noscript line points to /email/."""
    page = _site(tmp_path)
    box.run(tmp_path)
    text = page.read_text(encoding="utf-8")
    form = re.search(r"<form[^>]*>", text).group(0)
    assert 'method="post"' in form and 'action="/email/"' in form
    assert "<noscript>" in text and 'href="/email/"' in text.split("<noscript>")[1].split("</noscript>")[0]
    assert "#pp-signup form#pp-signup-form{display:none}" in text            # hidden by default
    assert "#pp-signup.pp-su-js form#pp-signup-form{display:flex}" in text   # revealed only by the script's class
    assert "pp-su-js" in JS and text.count("<form") == 1


def test_fallback_line_is_visible_until_the_script_runs(tmp_path):
    page = _site(tmp_path)
    box.run(tmp_path)
    text = page.read_text(encoding="utf-8")
    assert re.search(r'<p class="pp-su-fallback[^"]*">[^<]*<a href="/email/">', text)
    assert "#pp-signup.pp-su-js .pp-su-fallback{display:none}" in text


EMAIL_PAGE = (REPO / "docs" / "email" / "index.html").read_text(encoding="utf-8")


def test_email_page_has_one_signup_form_with_26_dioceses_and_its_own_fallback():
    assert EMAIL_PAGE.count("<form") == 1 and EMAIL_PAGE.count('id="pp-signup-form"') == 1
    form = re.search(r"<form[^>]*>", EMAIL_PAGE).group(0)
    assert 'method="post"' in form and 'action="/email/"' in form
    select = EMAIL_PAGE.split('id="pp-signup-diocese"')[1].split("</select>")[0]
    values = re.findall(r'<option value="([^"]+)"', select)
    assert len(values) == 26 and set(values) == set(box.SIGNUP_DIOCESES) and len(box.diocese_choices()) == 26
    assert "Down and Connor" in select and "&amp;" not in select and "Down &" not in select
    assert "chooser: true" in EMAIL_PAGE and "#pp-signup.pp-su-js .pp-su-fallback{display:none}" in EMAIL_PAGE
    assert "If the form doesn't appear, please try again later or use the sign-up box on your diocese page." in EMAIL_PAGE
    assert box.email_page_box() in EMAIL_PAGE


def test_email_page_confirm_and_unsubscribe_code_is_unchanged():
    for needle in ['var action = hash.get("unsub") ? "unsub" : hash.get("confirm") ? "confirm" : "";',
                   'fetch(endpoint + "?action=" + action + "&t=" + encodeURIComponent(token))',
                   'history.replaceState(null, "", location.pathname);',
                   'show("You have been unsubscribed"', 'show("This link has expired"', "your email is confirmed"]:
        assert needle in EMAIL_PAGE
    assert 'cfg.chooser ? $("pp-signup-diocese").value : cfg.diocese' in JS


def test_parish_box_wording_is_parish_only_and_diocese_box_is_unchanged(tmp_path):
    page = _site(tmp_path)
    d = tmp_path / "dioceses" / "raphoe" / "index.html"
    d.parent.mkdir(parents=True)
    d.write_text('<html><body><header class="header has-hero"><h1>Raphoe</h1></header></body></html>', encoding="utf-8")
    box.run(tmp_path)
    p = page.read_text(encoding="utf-8")
    assert "<h2>Get Annagry's newsletter by email every Sunday</h2>" in p
    assert "Annagry's newsletter. Nothing else." in p and 'data-parish-name="Annagry"' in p
    assert "all this week's parish newsletters" not in p and "parish newsletters by email" not in p
    dt = d.read_text(encoding="utf-8")
    assert "<h2>Get the Raphoe newsletters by email</h2>" in dt and "the parish newsletters we have found this week" in dt and "data-parish-name" not in dt
    assert "Get the parish newsletters by email" in box.email_page_box() and "data-parish-name" not in box.email_page_box()
    assert "data-parish-name" in JS and "'s newsletter by email every Sunday" in JS
