"""20/12/2026: genuine joint bulletins were held back as wrong copies.

Declared from real recipes: OurParish family (Carrigaline/Monkstown), Holy Rosary
and St Bernadette (Belfast), Greystones and Kilquade (one pastoral area site).
Pairs with no solid evidence stay undeclared so the guard still holds them back.
"""
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest

from harvester import shared_bulletins as sb
import harvester.bulletin_freshness as bf

PAIRS = [
    ("carrigaline", "monkstown-cork", "https://ourparish.ie/images/20.12.2026.pdf", "https://ourparish.ie/images/20.12.2026.pdf"),
    ("stbernadettesparish", "holyrosaryparishbelfast", "https://www.stbernadettesparish.org/bulletin/uploaded/Parish Bulletin 20th December 2026.pdf", "https://x.usrfiles.com/ugd/a.pdf"),
    ("greystones", "kilquade", "https://gkpastoralarea.ie/wp-content/uploads/bfi_thumb/20122026-Notices-4-x.jpg", "https://gkpastoralarea.ie/wp-content/uploads/bfi_thumb/20122026-Notices-4-x.jpg"),
]
UNSURE = [
    ("carraignabhfear", "watergrasshillglenville"),
    ("ballinskelligs", "allihies"),
]


def _run(tmp_path, monkeypatch, a, b, ua, ub):
    monkeypatch.setattr(bf, "pdf_sha256", lambda p: "same")
    monkeypatch.setattr(bf, "pdf_text_sha256", lambda p: None)
    monkeypatch.setattr(sb, "_pdf_text", lambda p: "")
    res = []
    for k, u in ((a, ua), (b, ub)):
        f = Path(tmp_path) / f"{k}.pdf"
        f.write_bytes(b"%PDF")
        res.append(SimpleNamespace(key=k, display_name=k, status="ok", file_path=f, url=u))
    return sb.reject_wrong_copies(res, date(2026, 12, 20))


@pytest.mark.parametrize("a,b,ua,ub", PAIRS)
def test_declared_pairs_kept(tmp_path, monkeypatch, a, b, ua, ub):
    assert sb.is_declared_shared(a, b)
    assert _run(tmp_path, monkeypatch, a, b, ua, ub) == {}


@pytest.mark.parametrize("a,b", UNSURE)
def test_unproven_pairs_still_held_back(tmp_path, monkeypatch, a, b):
    assert not sb.is_declared_shared(a, b)
    bad = _run(tmp_path, monkeypatch, a, b, "https://e/" + a, "https://e/" + b)
    assert set(bad) == {a, b}


def test_ourparish_family_declared():
    for other in ("monkstown-cork", "crosshaven", "passagewest", "tractonabbey"):
        assert sb.is_declared_shared("carrigaline", other)
