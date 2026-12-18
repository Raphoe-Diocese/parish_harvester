import asyncio
import io
import json
from datetime import date
from pathlib import Path

import pytest
from PIL import Image
from reportlab.pdfgen import canvas

from harvester import replay
from harvester.fetcher import _is_placeholder_recipe

D = date(2026, 12, 13)
ROOT = Path(__file__).parents[1]
EDEN = ROOT / "parishes/recipes/kildare_and_leighlin/edenderry.json"
KILMORE = ROOT / "parishes/recipes/down_and_connor/kilmoreandkillyleagh.json"


def simulated_pdf(*lines):
    out = io.BytesIO()
    doc = canvas.Canvas(out)
    for i, line in enumerate(lines):
        doc.drawString(40, 800 - 22 * i, line)
    doc.save()
    return out.getvalue()


def simulated_image(size=(794, 1123)):
    out = io.BytesIO()
    Image.new("RGB", size).save(out, format="JPEG")
    return out.getvalue()


def test_logo_and_permission_form_cannot_be_candidates():
    assert replay._is_non_bulletin_url("https://example.com/Edenderry-Parish-Logo-Footer.png")
    assert replay._is_non_bulletin_url("https://example.com/media_permission_form__1.pdf")
    assert not replay._is_non_bulletin_url("https://example.com/page-01.jpg")


def test_image_requires_proof_from_its_own_masthead_and_body(monkeypatch):
    header = "EdendenyP ansh 12/13 December"
    body = "Edenderry Parish Mass Times Anniversary Confessions " + "words " * 60

    def fake_ocr(args, **kw):
        from types import SimpleNamespace
        return SimpleNamespace(stdout=(body if args[-1] == "3" else header).encode())

    monkeypatch.setattr(replay.subprocess, "run", fake_ocr)
    assert replay._issue_image_has_bulletin_evidence(simulated_image(), D, "Edenderry")
    assert not replay._issue_image_has_bulletin_evidence(simulated_image(), date(2026,12,20), "Edenderry")
    assert not replay._issue_image_has_bulletin_evidence(simulated_image(), D, "Waterford")
    assert not replay._issue_image_has_bulletin_evidence(simulated_image((1039,448)), D, "Edenderry")
    body = "Edenderry Parish Mass Times"
    assert not replay._issue_image_has_bulletin_evidence(simulated_image(), D, "Edenderry")


def test_bad_candidate_does_not_stop_replay_and_media_fallback_is_scoped(tmp_path, monkeypatch):
    recipe = json.loads(EDEN.read_text())
    assert not _is_placeholder_recipe(recipe)
    assert recipe["parish_scoped_only"] and recipe["disable_stale_rescrape_fallback"]
    host = "https://www.edenderryparish.ie"
    listing = b"""
    <img src='/wp-content/uploads/2026/12/Edenderry-Parish-Logo-Footer.png'>
    <a href='/wp-content/uploads/2026/12/wrong-page.jpg'>13th December Newsletter</a>
    <a href='/wp-content/uploads/2026/12/page-01.jpg'>13th Decemeber Newsletter</a>
    <a href='https://other.invalid/page.jpg'>13th December Newsletter</a>
    """
    wrong = simulated_image()
    good = simulated_image((795,1123))
    fetched = []

    def fetch(url, **kwargs):
        fetched.append(url)
        if url == recipe["start_url"]:
            return listing, {"content-type": "text/html"}
        if url == host + "/wp-content/uploads/2026/12/wrong-page.jpg":
            return wrong, {"content-type": "image/jpeg"}
        if url == host + "/wp-content/uploads/2026/12/page-01.jpg":
            return good, {"content-type": "image/jpeg"}
        raise AssertionError(url)

    monkeypatch.setattr(replay, "_fetch_bytes_with_retries", fetch)
    monkeypatch.setattr(replay, "_issue_image_has_bulletin_evidence", lambda body, *args: body == good)
    dest = tmp_path / "edenderry.pdf"
    path, kind, url = asyncio.run(replay.replay_recipe(EDEN, dest, None, target_date=D))
    assert path == dest and path.read_bytes().startswith(b"%PDF") and kind == "image_to_pdf"
    assert url.startswith(host + "/wp-content/uploads/2026/12/page-01.jpg")
    assert len(fetched) == 3 and fetched[1].endswith("wrong-page.jpg")


def test_current_label_cannot_overrule_pdf_printed_date_or_form(tmp_path, monkeypatch):
    recipe = json.loads(KILMORE.read_text())
    assert not _is_placeholder_recipe(recipe)
    assert recipe["parish_scoped_only"] and recipe["disable_stale_rescrape_fallback"]
    listing = b"""<a href='media_permission_form.pdf'>13th December 2026</a>
    <a href='mismatched.pdf'>13th December 2026</a>
    <a href='6th_december_2026.pdf'>Download File</a>"""
    fetched = []
    def fetch(url, **kwargs):
        fetched.append(url)
        if url == recipe["start_url"]:
            return listing, {"content-type": "text/html"}
        if url.endswith("/mismatched.pdf"):
            return simulated_pdf("Kilmore and Killyleagh", "6th December 2026"), {"content-type":"application/pdf"}
        raise AssertionError(url)
    monkeypatch.setattr(replay, "_fetch_bytes_with_retries", fetch)
    dest = tmp_path / "kilmoreandkillyleagh.pdf"
    with pytest.raises(replay.UnverifiedParishMediaError):
        asyncio.run(replay.replay_recipe(KILMORE, dest, None, target_date=D))
    assert not dest.exists()
    assert len(fetched) == 2 and fetched[1].endswith("/mismatched.pdf")


def test_dated_right_parish_form_with_opaque_filename_is_rejected_then_next_issue_wins(tmp_path, monkeypatch):
    recipe = json.loads(KILMORE.read_text())
    head = ("Kilmore and Killyleagh", "13th December 2026")
    footer = ("Sunday Mass Times and confessions are posted by the parish office.", "Community announcements and weekday details from the parish. " * 7)
    bad = simulated_pdf(*head, "Media Permission Form", *footer)
    good = simulated_pdf(*head, "Parish Bulletin", *footer)
    date_proof = replay._has_nearby_pdf_issue_proof
    assert date_proof(bad, D, recipe["display_name"]), "the old proof accepted a dated form"
    assert date_proof(good, D, recipe["display_name"])
    fetched = []
    def fetch(url, **kwargs):
        fetched.append(url)
        if url == recipe["start_url"]:
            return b'<a href="download.pdf">13th December</a><a href="next.pdf">13th December</a>', {"content-type": "text/html"}
        return (bad if url.endswith("/download.pdf") else good), {"content-type": "application/pdf"}
    monkeypatch.setattr(replay, "_fetch_bytes_with_retries", fetch)
    dest = tmp_path / "kilmore.pdf"
    out, kind, url = asyncio.run(replay.replay_recipe(KILMORE, dest, None, target_date=D))
    assert kind == "pdf" and url.split("?", 1)[0].endswith("/next.pdf") and out.read_bytes() == good
    assert len(fetched) == 3 and fetched[1].endswith("/download.pdf")
