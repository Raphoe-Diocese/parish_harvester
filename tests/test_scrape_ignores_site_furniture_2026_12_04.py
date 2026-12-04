"""A changed undated favicon must never count as this Sunday's bulletin.

Templeogue / Mullagh (04/12/2026): last week's harvest URL was the diocese
page, so favicon.webp / favicon.jpg "changed", were scored as the target
Sunday and wrapped into 3–5 KB PDFs. The weekly post (DearFlip) holds the
real PDF.
"""
from __future__ import annotations

import asyncio
from datetime import date
from pathlib import Path
from unittest.mock import patch

from reportlab.pdfgen import canvas

from harvester.replay import _is_site_furniture, _score_http_scrape_pdf_hrefs, _try_http_scrape_newest_pdf

SUN = date(2026, 11, 29)
PREV = "https://www.dublindiocese.ie/parish/templeogue/"
BASE = "https://stpiusx.ie"
FAV = BASE + "//wp-content/uploads/2024/08/favicon.webp"
POST = BASE + "/parish-newsletter-29th-november-2026-2/"
PDF = BASE + "/wp-content/uploads/2026/11/Church-29-November-2026.pdf"


def test_furniture_names():
    for u in [FAV, "https://m.ie/wp-content/uploads/2025/08/favicon.jpg", "https://x.ie/wp-content/uploads/cropped-logo-1.png", "https://x.ie/img/site-logo.png"]:
        assert _is_site_furniture(u), u
    for u in [PDF, "https://x.ie/wp-content/uploads/2026/11/Newsletter-29th-Nov.pdf", "https://x.ie/uploads/S25C-ab12.pdf"]:
        assert not _is_site_furniture(u), u


def test_changed_favicon_is_not_scored():
    assert _score_http_scrape_pdf_hrefs([FAV], SUN, previous_url=PREV) == []


def test_changed_undated_pdf_still_scored():
    hashed = BASE + "/wp-content/uploads/S25C-ab12cd.pdf"
    assert _score_http_scrape_pdf_hrefs([hashed], SUN, previous_url=PREV) == [(SUN, hashed)]


def test_harvest_with_previous_url_follows_post_not_favicon(tmp_path):
    src = tmp_path / "s.pdf"
    c = canvas.Canvas(str(src))
    c.drawString(72, 720, "First Sunday of Advent 29th November 2026")
    c.save()
    payload = src.read_bytes()

    def fake(url, **kw):
        u = url.rstrip("/")
        if u == (BASE + "/newsletters"):
            return f'<link rel="icon" href="{FAV}"><a href="{POST}">29</a>'.encode(), {"content-type": "text/html"}
        if u == POST.rstrip("/"):
            return f'<link rel="icon" href="{FAV}"><div class="_df_book" source="{PDF}"></div>'.encode(), {"content-type": "text/html"}
        if url == PDF:
            return payload, {"content-type": "application/pdf"}
        if "favicon" in url:
            return b"RIFF\x00\x00\x00\x00WEBPVP8 ", {"content-type": "image/webp"}
        return None

    dest = tmp_path / "templeogue.pdf"
    with patch("harvester.replay._fetch_bytes_with_retries", side_effect=fake), \
         patch("harvester.replay.previous_harvest_url", return_value=PREV):
        found = asyncio.run(_try_http_scrape_newest_pdf(
            BASE + "/newsletters/", dest, href_patterns=["/wp-content/uploads/"],
            target_date=SUN, post_slug_patterns=["parish-newsletter-"]))
    assert found is not None and found[0] == PDF
