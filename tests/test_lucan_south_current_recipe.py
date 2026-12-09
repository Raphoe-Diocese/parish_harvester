import json
from datetime import date
from pathlib import Path

import pytest

from harvester import replay
from harvester.bulletin_freshness import check_bulletin_freshness

ROOT = Path(__file__).resolve().parent.parent
WEEK = date(2026, 12, 6)


def _recipe(diocese, parish):
    return json.loads((ROOT / "parishes" / "recipes" / diocese / f"{parish}.json").read_text())


@pytest.mark.asyncio
async def test_lucan_south_follows_weekly_post_to_exact_parish_pdf(monkeypatch, tmp_path):
    recipe = _recipe("dublin", "lucansouth")
    base = "https://www.lucansouthparish.net/"
    current_post = base + "index.php/2026/12/04/parish-notices-sunday-6th-december-2026/"
    old_post = base + "index.php/2026/11/27/parish-notices-sunday-29th-november-2026/"
    pdf_url = base + "wp-content/uploads/2026/12/49-Lucan-South-Notices-December-6th-2026.pdf"
    pdf = b"%PDF-1.7\n test fixture"
    index = (
        f'<a href="{old_post}">Parish Notices – Sunday 29th November 2026</a>'
        f'<a href="{current_post}">Parish Notices – Sunday 6th December 2026</a>'
    )
    post = (
        '<a href="/wp-content/uploads/2026/12/Other-Newsletter-6th-December-2026.pdf">Other</a>'
        f'<a href="{pdf_url}">49 Lucan South Notices December 6th 2026</a>'
    )

    def fake_fetch(url, **kwargs):
        return {
            recipe["start_url"]: (index.encode(), {"content-type": "text/html"}),
            current_post: (post.encode(), {"content-type": "text/html"}),
            pdf_url: (pdf, {"content-type": "application/pdf"}),
        }[url]

    monkeypatch.setattr(replay, "_fetch_bytes_with_retries", fake_fetch)
    monkeypatch.setattr(replay, "previous_harvest_url", lambda _: None)
    dest = tmp_path / "lucansouth.pdf"
    opts = {
        "href_patterns": [p.lower() for p in recipe["href_patterns"]],
        "post_slug_patterns": recipe["post_slug_patterns"],
    }
    assert await replay._try_http_scrape_newest_pdf(
        recipe["start_url"], dest, target_date=WEEK, **opts
    ) == (pdf_url, "pdf")
    assert dest.read_bytes() == pdf
    # The scraper can return the last available issue when next week's is
    # absent; the actual reported URL must carry its date for freshness.
    later = date(2026, 12, 13)
    previous = await replay._try_http_scrape_newest_pdf(
        recipe["start_url"], dest, target_date=later, **opts
    )
    assert previous == (pdf_url, "pdf")
    assert check_bulletin_freshness(previous[0], later).status == "stale"
