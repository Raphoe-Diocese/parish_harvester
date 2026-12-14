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
