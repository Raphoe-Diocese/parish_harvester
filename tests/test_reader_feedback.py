import html
import json
import re
import subprocess
from pathlib import Path

from scripts.reader_feedback import attach


def test_private_inbox():
    subprocess.run(["node", str(Path(__file__).resolve().parents[1] / "reader_feedback/selftest.cjs")],
                   check=True)


def test_scoped_context(tmp_path):
    assets = tmp_path / "assets"
    assets.mkdir()
    (assets / "feedback-endpoint.txt").write_text("https://script.google.com/macros/s/test/exec")
    parish = tmp_path / "parishes/raphoe"
    parish.mkdir(parents=True)
    reader = parish / "example.html"
    reader.write_text('<main class="holding"></main></body>')
    mega = tmp_path / "mega_pdf"
    mega.mkdir()
    (mega / "raphoe_mega_bulletin.pdf").write_bytes(b"sample")
    (mega / "raphoe_mega_bulletin.pages.json").write_text(json.dumps({
        "date": "2026-12-06", "pdf": "raphoe_mega_bulletin.pdf",
        "parishes": {"other": {"start_page": 2, "end_page": 9}}
    }))
    pages = tmp_path / "bulletins"
    pages.mkdir()
    collection = pages / "raphoe-2026-12-13.html"
    collection.write_text("</body>")
    status = {"target_date": "2026-12-13", "parishes": {
        "example": {"folder": "meath", "display_name": "Another parish"}}}
    for _ in range(2):
        attach(tmp_path, status, lambda row: row["folder"])

    def context(page):
        text = page.read_text()
        assert text.count('id="pp-feedback"') == 1
        return json.loads(html.unescape(re.search('data-context="([^"]+)"', text)[1]))

    assert context(reader)["missing"]
    assert context(reader)["names"] == {"example": "Example"}
    assert context(collection)["ranges"] == {}


ENDPOINT = "https://script.google.com/macros/s/TESTONLY/exec"


def _site(tmp_path, endpoint=None):
    (tmp_path / "assets").mkdir()
    if endpoint is not None:
        (tmp_path / "assets/feedback-endpoint.txt").write_text(endpoint)
    (tmp_path / "parishes/raphoe").mkdir(parents=True)
    (tmp_path / "parishes/raphoe/ardara.html").write_text("<main></main></body>")
    (tmp_path / "mega_pdf").mkdir()
    (tmp_path / "mega_pdf/raphoe_mega_bulletin.pdf").write_bytes(b"x")
    (tmp_path / "mega_pdf/raphoe_mega_bulletin.pages.json").write_text(json.dumps({
        "date": "2026-12-13", "pdf": "raphoe_mega_bulletin.pdf",
        "parishes": {"ardara": {"display_name": "Ardara", "start_page": 1, "end_page": 2},
                     "bruckless": {"display_name": "Bruckless", "start_page": 3, "end_page": 3}}}))
    (tmp_path / "bulletins").mkdir()
    (tmp_path / "bulletins/raphoe-2026-12-13.html").write_text("</body>")
    (tmp_path / "dioceses/raphoe").mkdir(parents=True)
    (tmp_path / "dioceses/raphoe/index.html").write_text(
        '<a href="/mega_pdf/raphoe_mega_bulletin.pdf"></a><div id="panel-pdf"></div></body>')
    (tmp_path / "dioceses/old").mkdir()
    (tmp_path / "dioceses/old/index.html").write_text('<meta http-equiv="refresh" content="0;url=/x/"></head><body></body>')
    return {"target_date": "2026-12-13", "parishes": {
        "ardara": {"folder": "raphoe", "display_name": "Ardara"}}}


def _snapshot(root):
    return {str(p): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_feature_off_changes_nothing(tmp_path, capsys):
    status = _site(tmp_path)
    before = _snapshot(tmp_path)
    assert attach(tmp_path, status, lambda row: row["folder"]) is False
    assert _snapshot(tmp_path) == before


def test_bad_endpoint_warns_without_raising(tmp_path, capsys):
    for bad in ("", "http://script.google.com/macros/s/x/exec", "https://evil.example/macros/s/x/exec",
                "https://script.google.com/macros/s/x/exec\nmore"):
        root = tmp_path / str(abs(hash(bad)))
        root.mkdir()
        status = _site(root, bad)
        before = _snapshot(root)
        assert attach(root, status, lambda row: row["folder"]) is False
        assert _snapshot(root) == before
        assert "::warning::" in capsys.readouterr().out


def test_missing_target_date_warns(tmp_path, capsys):
    _site(tmp_path, ENDPOINT)
    before = _snapshot(tmp_path)
    assert attach(tmp_path, {"parishes": {}}, lambda row: row["folder"]) is False
    assert _snapshot(tmp_path) == before
    assert "::warning::" in capsys.readouterr().out


def test_diocese_page_gets_one_form_with_its_parishes(tmp_path):
    status = _site(tmp_path, ENDPOINT)
    for _ in range(2):
        assert attach(tmp_path, status, lambda row: row["folder"]) is True
    page = tmp_path / "dioceses/raphoe/index.html"
    text = page.read_text()
    assert text.count('id="pp-feedback"') == 1
    ctx = json.loads(html.unescape(re.search('data-context="([^"]+)"', text)[1]))
    assert ctx["mega"] and ctx["names"] == {"ardara": "Ardara", "bruckless": "Bruckless"}
    assert ctx["ranges"] == {"ardara": [1, 2], "bruckless": [3, 3]}
    assert 'id="pp-feedback"' not in (tmp_path / "dioceses/old/index.html").read_text()


def test_honeypot_is_not_visible():
    script = Path(__file__).resolve().parents[1] / "tests/js/reader_feedback_honeypot.mjs"
    subprocess.run(["node", str(script)], check=True)


def test_diocese_page_without_mega_link_uses_folder_name(tmp_path, capsys):
    status = _site(tmp_path, ENDPOINT)
    (tmp_path / "dioceses/raphoe/index.html").write_text('<div id="panel-pdf"></div></body>')
    (tmp_path / "dioceses/nomatch").mkdir()
    (tmp_path / "dioceses/nomatch/index.html").write_text("<div></div></body>")
    attach(tmp_path, status, lambda row: row["folder"])
    assert (tmp_path / "dioceses/raphoe/index.html").read_text().count('id="pp-feedback"') == 1
    other = (tmp_path / "dioceses/nomatch/index.html").read_text()
    assert 'id="pp-feedback"' not in other
    out = capsys.readouterr().out
    assert "::warning::" in out and "dioceses/nomatch/index.html" in out
    assert "dioceses/old" not in out


ROOT = Path(__file__).resolve().parents[1]


def test_wording_and_dialog_title():
    js = (ROOT / "docs/assets/reader-feedback.js").read_text(encoding="utf-8")
    assert '"Report a problem"' in js
    assert "Report a problem with this newsletter" in js
    assert "Help us find this newsletter" in js
    assert "Is this newsletter right" not in js
    assert "Help us check this newsletter" not in js


def test_top_button_is_placed_outside_the_viewer_host():
    js = (ROOT / "docs/assets/reader-feedback.js").read_text(encoding="utf-8")
    assert "ppFeedbackTop" in js and ".pdf-frame-wrap" in js and "!ctx.mega" in js
    # The trigger never carries the id, so there is only ever one id="pp-feedback".
    assert not re.search(r"\bel\.id\s*=", js)


def test_exactly_one_id_on_parish_diocese_and_holding_pages(tmp_path):
    status = _site(tmp_path, ENDPOINT)
    (tmp_path / "parishes/raphoe/ardara.html").write_text(
        '<div id="panel-pdf"><div class="pdf-frame-wrap"></div></div></body>')
    (tmp_path / "parishes/raphoe/holdy.html").write_text('<main class="holding"></main></body>')
    for _ in range(2):
        attach(tmp_path, status, lambda row: row["folder"])
    for rel in ("parishes/raphoe/ardara.html", "parishes/raphoe/holdy.html",
                "dioceses/raphoe/index.html"):
        text = (tmp_path / rel).read_text()
        assert text.count('id="pp-feedback"') == 1, rel
        assert "Is this newsletter right" not in text
