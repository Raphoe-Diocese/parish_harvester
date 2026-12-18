import asyncio
import io
from datetime import date
from pathlib import Path

import pytest
from reportlab.pdfgen import canvas
from pypdf import PdfReader

from harvester import publisher_scoped_bulletin as transport
from harvester import replay

ROOT = Path(__file__).parents[1]
ED = "https://www.edenderryparish.ie"
KI = "https://www.kilmoreandkillyleagh.com"
P = { "edenderry": ROOT/"parishes/recipes/kildare_and_leighlin/edenderry.json",
      "kilmoreandkillyleagh": ROOT/"parishes/recipes/down_and_connor/kilmoreandkillyleagh.json" }
K = "/uploads/8/7/4/5/8745725/"
D = lambda n: date(2026, 12, n)


def pdf(form=False, pages=1):
    out = io.BytesIO()
    doc = canvas.Canvas(out)
    for i in range(pages):
        for j, text in enumerate(["Parishes of Kilmore and Killyleagh", "6th December 2026",
                    "Media Permission Form" if form else "Second Sunday of Advent",
                    "Weekday Mass times and confessions",
                    "Parish office notices and the offertory collection", "parish community " * 30]):
            doc.drawString(40, 800-20*j, text)
        doc.showPage()
    doc.save()
    return out.getvalue()


def test_kilmore_replay_rejects_form_and_old_week(tmp_path, monkeypatch):
    listing = b'<a href="' + K.encode() + b'media_permission_form.pdf">6th December 2026</a>'
    listing += b'<a href="' + K.encode() + b'11_-6th_december_2026.pdf">6th December 2026</a>'
    listing += b'<a href="' + K.encode() + b'12_-6th_december_2026.pdf">6th December 2926</a>'
    attempts = []
    def fetch(profile, url, *, listing=False, deadline):
        attempts.append(url)
        if listing:
            return bytes(globals_listing)
        return pdf(form="11_-" in url, pages=7)
    globals_listing = listing
    monkeypatch.setattr(transport, "fetch_document", fetch)
    path = tmp_path / "out.pdf"
    out = asyncio.run(replay.replay_recipe(P["kilmoreandkillyleagh"], path, None, target_date=D(6)))
    assert out[1:] == ("pdf", KI+K+"12_-6th_december_2026.pdf")
    assert len(attempts) == 3 and not any("permission_form" in x for x in attempts)
    assert len(PdfReader(path).pages) == 7
    assert not replay._verified_kilmore_pdf(pdf(pages=11), D(6))
    with pytest.raises(replay.UnverifiedParishMediaError):
        asyncio.run(replay.replay_recipe(P["kilmoreandkillyleagh"], tmp_path/"stale.pdf", None, target_date=D(20)))
    assert not (tmp_path/"stale.pdf").exists()


def test_edenderry_replay_keeps_date_and_listing_scope(tmp_path, monkeypatch):
    listing = b'''<a href="/wp-content/uploads/2026/12/Footer-Logo.jpg">13th Decemeber Newsletter</a>
        <a href="/wp-content/uploads/2026/12/wrong-page.jpg">13th Decemeber Newsletter</a>
        <a href="/wp-content/uploads/2026/12/page-01.jpg">13th Decemeber Newsletter</a>
        <a href="https://else.invalid/wp-content/uploads/2026/12/page-02.jpg">13th Decemeber Newsletter</a>'''
    hits=[]
    def fetch(profile,url,*,listing=False,deadline):
        hits.append(url)
        return html_body if listing else url.encode()
    html_body=listing
    monkeypatch.setattr(transport,"fetch_document",fetch)
    monkeypatch.setattr(replay,"_issue_image_has_bulletin_evidence",lambda b,t,p,deadline: b.endswith(b"/page-01.jpg"))
    async def write(path, items):
        path.write_bytes(b"%PDF-checked-fixture")
    monkeypatch.setattr(replay,"_images_bytes_to_pdf",write)
    out = asyncio.run(replay.replay_recipe(P["edenderry"],tmp_path/"out.pdf",None,target_date=D(13)))
    assert out[1]=="image_to_pdf" and "bulletin_date=2026-12-13" in out[2]
    assert len(hits)==3 and all(url.startswith(ED) for url in hits)
    with pytest.raises(replay.UnverifiedParishMediaError):
        asyncio.run(replay.replay_recipe(P["edenderry"],tmp_path/"stale.pdf",None,target_date=D(20)))
    assert not (tmp_path/"stale.pdf").exists()


def test_transport_rejects_wrong_effective_url_and_mime(monkeypatch):
    url = ED + "/wp-content/uploads/2026/12/page-01.jpg"
    class Output(io.BytesIO):
        def read1(self, n):
            return self.read(n)
    class Proc:
        def __init__(self,cmd,**kw):
            assert "--no-location" in cmd and "--max-filesize" in cmd
            self.stdout = Output(b"data")
            self.stderr = io.BytesIO(response)
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def wait(self, **kw): return 0
        def poll(self): return 0
    monkeypatch.setattr(transport.subprocess,"Popen",Proc)
    for response in (b"200\timage/jpeg\thttps://else.invalid/wrong",f"302\timage/jpeg\t{url}".encode(),f"200\ttext/html\t{url}".encode()):
        assert transport.fetch_document("edenderry",url,listing=False) is None
