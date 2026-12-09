import asyncio
from datetime import date
import json
from pathlib import Path

import fitz
import pytest

from harvester import replay
from harvester.rolling_html_issue import write_rolling_html_issue

PATH = Path(__file__).resolve().parents[1] / "parishes/recipes/galway/ballyvaughan.json"
TARGET = date(2026, 12, 6)
SECTION = """
<section id="newsletter">
<h2>Parish Newsletter</h2>
<p class="section-description">6th December 2026 &ndash; Second Sunday of Advent</p>
<h3>Mass intentions</h3><ul><li>Saturday in Fanore</li><li>Sunday in Ballyvaughan</li></ul>
<p>Fáilte. Next Sunday: 13 December 2026.</p>
</section>
"""
PAGE = "<h2>Outside the newsletter</h2>" + SECTION + "<p>Unrelated page footer</p>"


def test_recipe_prints_only_the_dated_section(monkeypatch, tmp_path):
    recipe = json.loads(PATH.read_text())
    source = recipe["start_url"]

    def fetch(url, timeout):
        assert url == source
        return PAGE.encode(), {"content-type": "text/html"}

    monkeypatch.setattr(replay, "_fetch_short_ua_hit", fetch)
    dest = tmp_path / "ballyvaughan.pdf"
    result = asyncio.run(replay.replay_recipe(PATH, dest, object(), target_date=TARGET))
    assert result == (dest, "print_to_pdf", source)
    with fitz.open(dest) as doc:
        text = "\n".join(page.get_text() for page in doc)
    assert "6th December 2026" in text and "Fáilte" in text
    assert "Fanore" in text and "Ballyvaughan" in text
    assert "Unrelated page footer" not in text and "Outside the newsletter" not in text


@pytest.mark.parametrize("html,target", [
    (PAGE, date(2026, 12, 13)),
    (SECTION * 2, TARGET),
    (SECTION.replace("</section>", ""), TARGET),
    (SECTION.replace("Fanore", "A different parish"), TARGET),
    (SECTION.replace("Parish Newsletter", "Website News"), TARGET),
])
def test_does_not_publish_an_unverified_section(tmp_path, html, target):
    scope = json.loads(PATH.read_text())["rolling_html_issue"]
    dest = tmp_path / "result.pdf"
    assert not write_rolling_html_issue(html, target, dest, scope)
    assert not dest.exists()
