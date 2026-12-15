"""Reader report form v2: one form per page, posted fields, holding variant, backwards compatibility.

The browser tests run the real docs/assets/reader-feedback.js and .css in headless Chromium and capture
the POST to the (fake) Apps Script URL. They are skipped, with the reason shown, if no Chromium is found.
"""
import html
import json
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import parse_qs

import pytest

from scripts.reader_feedback import attach

ROOT = Path(__file__).resolve().parents[1]
JS = ROOT / "docs/assets/reader-feedback.js"
CSS = ROOT / "docs/assets/reader-feedback.css"
GS = ROOT / "reader_feedback/Feedback.gs"
ENDPOINT = "https://script.google.com/macros/s/TESTONLY/exec"
# Field names the deployed Apps Script already reads (reader_feedback/Feedback.gs, 14/12/2026).
OLD_FIELDS = {"folder", "week", "edition", "view", "page", "token", "parish", "kind",
              "source", "frequency", "link", "note", "website"}
NEW_OPTIONAL = {"pageurl", "email"}
KINDS = ["correct", "parish", "week", "broken", "pages", "text", "event", "source", "other"]
HEX20 = "0123456789abcdef0123"
PAGE_URL = "https://www.parishpress.ie/parishes/raphoe/ardara.html"


def test_kinds_match_the_script_and_the_form():
    script = GS.read_text(encoding="utf-8")
    assert re.search(r"const kinds = \[([^\]]+)\]", script)[1].replace("'", "").split(",") == KINDS
    js = JS.read_text(encoding="utf-8")
    block = re.search(r"const KINDS = \[(.*?)\n  \];", js, re.S)[1]
    values = re.findall(r'\["(\w+)", "', block) + re.findall(r'radio\(\["(\w+)"', js)
    assert sorted(values) == sorted(KINDS)
    # Old and new use the same field names; the form never posts anything the script does not know about.
    names = set(re.findall(r'name="(\w+)"', js)) | set(
        re.findall(r'of \["(folder[^\]]+)\]', js)[0].replace('"', "").replace(" ", "").split(","))
    assert names - {"kind"} <= OLD_FIELDS | NEW_OPTIONAL and "kind" in names
    assert OLD_FIELDS <= names


def test_no_old_wording_and_menu_teal():
    text = JS.read_text(encoding="utf-8") + CSS.read_text(encoding="utf-8")
    assert "Is this newsletter right" not in text and "Send feedback" not in text
    assert "#166678" in CSS.read_text(encoding="utf-8")  # the site menu-header teal
    assert not re.search(r"#(0f3d3d|193434)", text, re.I)  # not the dark teal
    assert "min-height:44px" in CSS.read_text(encoding="utf-8").replace(" ", "")


def _site(tmp_path, holding=False, reply=False):
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets/feedback-endpoint.txt").write_text(ENDPOINT)
    if reply:
        (tmp_path / "assets/feedback-reply-enabled.txt").write_text("on")
    page = tmp_path / "parishes/raphoe/ardara.html"
    page.parent.mkdir(parents=True)
    page.write_text('<main class="holding"><h1>Ardara</h1></main></body>' if holding
                    else '<main><h1>Ardara</h1><div id="panel-pdf"><div class="pdf-frame-wrap"></div></div></main></body>')
    status = {"target_date": "2026-12-13", "parishes": {"ardara": {"folder": "raphoe", "display_name": "Ardara"}}}
    return page, status


def test_one_form_and_one_stylesheet_per_page(tmp_path):
    page, status = _site(tmp_path)
    for _ in range(3):
        attach(tmp_path, status, lambda row: row["folder"])
    text = page.read_text()
    assert text.count('id="pp-feedback"') == 1
    assert text.count("/assets/reader-feedback.css") == 1
    # The script is never given a second id by the page itself.
    assert len(re.findall(r'id="pp-feedback"', JS.read_text(encoding="utf-8"))) == 0


def test_reply_switch_defaults_off(tmp_path):
    for reply in (False, True):
        root = tmp_path / str(reply)
        root.mkdir()
        page, status = _site(root, reply=reply)
        attach(root, status, lambda row: row["folder"])
        ctx = json.loads(html.unescape(re.search('data-context="([^"]+)"', page.read_text())[1]))
        assert ctx["reply"] is reply


# ---- real browser ----------------------------------------------------------------------------

def _chromium():
    path = shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")
    if not path:
        pytest.skip("no Chromium on this machine")
    return path


def _script_accepts(fields):
    """Run the real Apps Script validate() on a posted form."""
    code = ("const vm=require('node:vm'),fs=require('node:fs');const c={};vm.runInNewContext(fs.readFileSync("
            f"{json.dumps(str(GS))},'utf8'),c);process.stdout.write(String(c.validate(JSON.parse(process.argv[1]))))")
    return subprocess.run(["node", "-e", code, json.dumps(fields)], capture_output=True, text=True,
                          check=True).stdout == "true"


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as pw:
        try:
            chrome = pw.chromium.launch(executable_path=_chromium(), args=["--no-sandbox"])
        except Exception as error:  # a browser that cannot start is an environment problem, not a pass
            pytest.skip(f"Chromium would not start: {error}")
        yield chrome
        chrome.close()


def _open(browser, tmp_path, holding=False, reply=False, width=390):
    page_file, status = _site(tmp_path, holding=holding, reply=reply)
    attach(tmp_path, status, lambda row: row["folder"])
    ctx = json.loads(html.unescape(re.search('data-context="([^"]+)"', page_file.read_text())[1]))
    ctx["edition"] = HEX20
    body = '<main><h1>Ardara</h1>' + ('' if holding else '<div id="panel-pdf"><div class="pdf-frame-wrap"></div></div>') + '</main>'
    context = browser.new_context(viewport={"width": width, "height": 800})
    page = context.new_page()
    posts = []

    def catch(route, request):
        posts.append(parse_qs(request.post_data or "", keep_blank_values=True))
        route.fulfill(status=200, content_type="text/html", body="<p>Thank you.</p>")

    context.route(ENDPOINT, catch)  # a context route also covers the new tab the form opens
    document = (f"<!doctype html><html><body>{body}"
                f"<script id='pp-feedback' data-context='{json.dumps(ctx)}'></script></body></html>")
    context.route(PAGE_URL, lambda route, request: route.fulfill(status=200, content_type="text/html", body=document))
    page.goto(PAGE_URL)
    page.add_style_tag(path=str(CSS))
    page.add_script_tag(path=str(JS))
    return page, posts


def _submit(page, posts):
    with page.expect_popup() as popup:
        page.click(".pp-send")
    popup.value.wait_for_load_state()
    assert len(posts) == 1
    return {k: v[0] for k, v in posts[0].items()}


@pytest.mark.parametrize("kind", KINDS)
def test_every_type_posts_the_right_fields(browser, tmp_path, kind):
    page, posts = _open(browser, tmp_path)
    assert page.locator("dialog.pp-fb").count() == 1
    page.locator(".pp-fb-open").first.click()
    page.check(f"input[name=kind][value={kind}]", force=True)
    if kind == "source":
        page.select_option("select[name=source]", "Facebook")
        page.select_option("select[name=frequency]", "Weekly")
    if kind in ("source", "event", "other"):
        page.fill("input[name=link]", "https://example.org/x")
    page.fill("textarea[name=note]", "Detail")
    sent = _submit(page, posts)
    assert sent["kind"] == kind and sent["parish"] == "ardara" and sent["folder"] == "raphoe"
    assert sent["week"] == "2026-12-13" and sent["edition"] == HEX20 and sent["view"] == "pdf"
    assert re.fullmatch(r"[a-f0-9-]{36}", sent["token"]) and sent["note"] == "Detail"
    assert sent["website"] == "" and "email" not in sent  # reply switch is off
    assert sent["pageurl"] == PAGE_URL
    assert set(sent) <= OLD_FIELDS | NEW_OPTIONAL
    if kind == "source":
        assert (sent["source"], sent["frequency"], sent["link"]) == ("Facebook", "Weekly", "https://example.org/x")
    else:
        assert "source" not in sent and "frequency" not in sent
    assert _script_accepts(sent), sent  # the deployed validate() still accepts what the form posts
    page.close()


def test_two_buttons_on_a_parish_page_and_they_are_tall_enough(browser, tmp_path):
    page, _ = _open(browser, tmp_path)
    buttons = page.locator(".pp-fb-open")
    assert buttons.count() == 2 and all("Report a problem" == t for t in buttons.all_inner_texts())
    for i in range(2):
        assert buttons.nth(i).bounding_box()["height"] >= 44
    buttons.first.click()
    for selector in (".pp-opt", ".pp-send", ".pp-cancel", "textarea", "select[name=parish]"):
        for box in [e.bounding_box() for e in page.locator(selector).all() if e.is_visible()]:
            assert box["height"] >= 43.9, selector
    assert page.evaluate("getComputedStyle(document.querySelector('.pp-fb-head')).backgroundColor") == "rgb(22, 102, 120)"
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.close()


def test_holding_page_variant(browser, tmp_path):
    page, posts = _open(browser, tmp_path, holding=True)
    button = page.locator(".pp-fb-open")
    assert button.count() == 1 and button.inner_text() == "Help us find this newsletter"
    button.click()
    assert page.locator("[data-title]").inner_text() == "Help us find this newsletter"
    assert not page.locator("[data-kinds]").is_visible()
    assert page.locator("select[name=source]").is_visible()
    page.select_option("select[name=source]", "Parish website")
    sent = _submit(page, posts)
    assert sent["kind"] == "source" and sent["source"] == "Parish website" and sent["frequency"] == "Unsure"
    assert _script_accepts(sent)
    page.close()


def test_email_only_when_switched_on(browser, tmp_path):
    page, posts = _open(browser, tmp_path, reply=True)
    page.locator(".pp-fb-open").first.click()
    assert page.locator("input[name=email]").is_visible()
    assert "only to reply" in page.locator("[data-reply]").inner_text()
    page.check("input[name=kind][value=week]", force=True)
    page.fill("input[name=email]", "reader@example.ie")
    sent = _submit(page, posts)
    assert sent["email"] == "reader@example.ie"
    assert _script_accepts(sent)
    page.close()


def test_required_choice_blocks_an_empty_send(browser, tmp_path):
    page, posts = _open(browser, tmp_path)
    page.locator(".pp-fb-open").first.click()
    page.click(".pp-send")
    page.wait_for_timeout(200)
    assert posts == [] and page.locator("dialog.pp-fb").evaluate("d => d.open")
    page.close()
