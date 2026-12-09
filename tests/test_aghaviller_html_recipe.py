import asyncio
from datetime import date
import json
from pathlib import Path

import pymupdf
import pytest

from harvester import replay
from harvester.rolling_html_issue import write_rolling_html_issue

PATH = Path(__file__).resolve().parents[1] / "parishes/recipes/ossory/aghaviller.json"
ARCHIVE = "https://stoneyford.ie/category/parish-newsletter/"
POST = "https://stoneyford.ie/2026/12/04/aghaviller-parish-newsletter-426/"
WEEK = date(2026, 12, 6)
LISTING = (
    f'<a href="{POST}">Aghaviller Parish Newsletter</a>'
    '<a href="https://stoneyford.ie/2026/11/27/aghaviller-parish-newsletter-425/">Previous</a>'
    '<a href="https://stoneyford.ie/2026/12/11/aghaviller-parish-newsletter-427/">Next</a>'
    '<a href="https://other.example/2026/12/06/aghaviller-parish-newsletter-427/">Unrelated</a>'
)
ARTICLE = """
<article><h1>Unrelated outer heading</h1>
<section class="post-content entry-content">
<p>Parish office information</p>
<p class="center"><strong>Aghaviller Parish Newsletter</strong></p>
<p class="center"><strong>5</strong><sup>th</sup><strong>. and 6</strong><sup>th</sup>. December 2026 – Second Sunday of Advent.</p>
<p>Hugginstown and Stoneyford Churches.</p>
<p>Masses next weekend: Sunday 13th December 2026.</p>
<footer><p>Related articles and ads</p></footer>
</section></article>
"""


def test_same_week_numbered_post_uses_origin_and_edition_week():
    pick = replay._same_week_numbered_post
    prefix = "aghaviller-parish-newsletter-"
    assert pick(LISTING, ARCHIVE, prefix, WEEK) == POST
    assert pick(LISTING, ARCHIVE, prefix, date(2026, 12, 20)) is None
    collision = '<a href="/2026/12/04/aghaviller-parish-newsletter-999/">Unclear</a>'
    assert pick(LISTING + collision, ARCHIVE, prefix, WEEK) is None


def test_recipe_prints_only_the_current_parish_article(monkeypatch, tmp_path):
    def listing(url, **kwargs):
        assert url == ARCHIVE
        return LISTING.encode(), {"content-type": "text/html"}

    def issue(url, timeout):
        assert url == POST
        return ARTICLE.encode(), {"content-type": "text/html"}

    monkeypatch.setattr(replay, "_fetch_bytes_with_retries", listing)
    monkeypatch.setattr(replay, "_fetch_short_ua_hit", issue)
    dest = tmp_path / "aghaviller.pdf"
    result = asyncio.run(replay.replay_recipe(PATH, dest, object(), target_date=WEEK))
    assert result == (dest, "print_to_pdf", POST)
    with pymupdf.open(dest) as pdf:
        text = "\n".join(page.get_text() for page in pdf)
    assert "Aghaviller Parish Newsletter" in text and "Hugginstown" in text
    assert "Related articles" not in text and "Unrelated outer heading" not in text


@pytest.mark.parametrize("article", [
    ARTICLE.replace("6</strong><sup>", "13</strong><sup>"),
    ARTICLE.replace("Aghaviller Parish Newsletter", "General News"),
    ARTICLE.replace("Hugginstown", "Other town"),
    ARTICLE + ARTICLE,
])
def test_distinguishes_the_masthead_from_later_notices(tmp_path, article):
    cfg = json.loads(PATH.read_text())["rolling_html_issue"]
    assert not write_rolling_html_issue(article, WEEK, tmp_path / "not-written.pdf", cfg)
