from datetime import date
import asyncio
from pathlib import Path

import pytest

from harvester import replay
from harvester import publisher_scoped_bulletin as scoped


SUNDAY = date(2026, 12, 13)
GL = "https://parishestogether.ie/images/newsletters/Glounthaune-13-12-26.pdf"
YO = "https://www.youghalcatholicparish.com/_files/ugd/2e9a08_3e2a9686e8b84fac8365aee5df4e8736.pdf"
CR = "https://files.leadconnectorhq.com/file/6b253e929e14be218eb927b7/mergedpdf13thdec.pdf"


def test_scope_and_explicit_target():
    assert scoped.candidate_url("glounthaune", [(GL, "13 December 2026")], SUNDAY) == GL
    assert not scoped.candidate_url("glounthaune", [], SUNDAY)
    assert not scoped.candidate_url("glounthaune", [(GL, "6 December 2026")], SUNDAY)
    assert not scoped.candidate_url("glounthaune", [(GL.replace("Glounthaune", "Carraig"), "13 December 2026")], SUNDAY)
    assert scoped.candidate_url("youghal", [(YO, "Download December 2026 Parish Newsletter")], SUNDAY) == YO
    assert not scoped.candidate_url("youghal", [(YO, "Third Sunday of Advent, Year B")], SUNDAY)
    assert not scoped.candidate_url("youghal", [(YO, "Download November 2026 Parish Newsletter")], SUNDAY)
    assert scoped.candidate_url("stmarysparishcreggan", [(CR, "Sunday 13th December")], SUNDAY) == CR
    assert not scoped.candidate_url("stmarysparishcreggan", [(CR, "Sunday 13th December 2025")], SUNDAY)
    assert not scoped.candidate_url("stmarysparishcreggan", [(CR, "Sunday 20th December")], SUNDAY)
    assert not scoped.candidate_url("stmarysparishcreggan", [(CR.replace("leadconnectorhq.com", "elsewhere.example"), "Sunday 13th December")], SUNDAY)
    assert not scoped.candidate_url("stmarysparishcreggan", [(CR, "Sunday 13th December"), (CR.replace("mergedpdf", "duplicate"), "Sunday 13th December")], SUNDAY)


@pytest.mark.parametrize("profile,url,label,file,returns", [
    ("glounthaune", GL, "13 December 2026", "cork_and_ross/glounthaune", True),
    ("youghal", YO, "Download December 2026 Parish Newsletter", "cloyne/youghal", True),
    ("stmarysparishcreggan", CR, "Sunday 13th December", "derry/stmarysparishcreggan", True),
])
def test_replay_is_bounded_and_only_a_proved_issue_is_saved(tmp_path, monkeypatch, profile, url, label, file, returns):
    dest = tmp_path / "test.pdf"
    calls = []

    def fetch(key, uri, *, listing):
        assert key == profile
        calls.append(uri)
        if listing:
            assert uri == scoped.PROFILES[profile]
            return f'<a href="{url}">{label}</a>'.encode()
        assert uri == url
        return b"%PDF-checked"

    monkeypatch.setattr(scoped, "fetch_document", fetch)
    monkeypatch.setattr(scoped, "proved_bulletin", lambda *a: a[0] == profile and a[2] == SUNDAY)
    path = Path(__file__).parents[1] / "parishes/recipes" / (file + ".json")
    if returns:
        # Youghal's paper prints no date of its own, so the proven Sunday goes with it.
        given = f"{url}?bulletin_date={SUNDAY.isoformat()}" if profile == "youghal" else url
        assert asyncio.run(replay.replay_recipe(path, dest, None, target_date=SUNDAY)) == (dest, "pdf", given)
        assert dest.read_bytes() == b"%PDF-checked"
    else:
        with pytest.raises(replay.UnverifiedParishMediaError, match="no Sunday issue date"):
            asyncio.run(replay.replay_recipe(path, dest, None, target_date=SUNDAY))
        assert not dest.exists()
    assert calls == [scoped.PROFILES[profile], url]


def test_wrong_masthead_or_week_does_not_prove_a_glounthaune_issue(monkeypatch):
    monkeypatch.setattr(scoped, "PdfReader", lambda b: object())
    original = "Glounthaune Parish\nMass Times and Intentions\nSacred Heart Church, Glounthaune\nSunday, 13th December, 11.00am"
    for text, expected in [(original, True), (original.replace("Glounthaune Parish", "Carraig na bhFear Parish"), False),
                           (original.replace("13th December", "6th December"), False)]:
        monkeypatch.setattr(scoped, "_pdf_page_texts", lambda *a: [text])
        assert scoped.proved_bulletin("glounthaune", b"%PDF-genuine", SUNDAY) == expected


def test_youghal_must_show_this_sunday_itself(monkeypatch):
    # Weekly since December 2026; "This week's Parish Newsletter" can be left up after its week.
    body = ("\nParish Newsletter\nTel: 024 92270\nMass 10am\nAnniversaries\nConfessions\nCollection\n" + "Notices for the parish. " * 25)
    monkeypatch.setattr(scoped, "PdfReader", lambda b: object())
    for text, expected in [
        (f"PARISH OF YOUGHAL\nThird Sunday of Advent 2026\nSunday {SUNDAY.day}th December 2026" + body, True),
        ("PARISH OF YOUGHAL\nSecond Sunday of Advent\nSunday 6th December 2026" + body, False),
        ("PARISH OF YOUGHAL\nSaturday evening\nHoly Family 7.00pm", False),
        (f"PARISH OF CARRAIG\nSunday {SUNDAY.day}th December 2026" + body, False),
    ]:
        monkeypatch.setattr(scoped, "_pdf_page_texts", lambda *a: [text])
        assert scoped.proved_bulletin("youghal", b"%PDF-checked", SUNDAY) == expected


def test_creggan_requires_exact_issuer_and_printed_date(monkeypatch):
    monkeypatch.setattr(scoped, "PdfReader", lambda b: object())
    for text, printed, expected in [
        ("Parish of St Mary’s\nCreggan", SUNDAY, True),
        ("Parish of St Mary’s\nCreggan", date(2026, 12, 6), False),
        ("Parish of St Mary’s\nCreggan", None, False),
        ("Parish of St Mary’s\nElsewhere", SUNDAY, False),
    ]:
        monkeypatch.setattr(scoped, "_pdf_page_texts", lambda *a: [text])
        monkeypatch.setattr(scoped, "heading_date_in_pdf_bytes", lambda *a, **k: printed)
        assert scoped.proved_bulletin("stmarysparishcreggan", b"%PDF-checked", SUNDAY) == expected


class _FakeCurl:
    def __init__(self, content, status="200", content_type="application/pdf", link=GL, returncode=0):
        from io import BytesIO

        self.stdout = BytesIO(content)
        self.stderr = BytesIO(f"{status}\t{content_type}\t{link}".encode())
        self.returncode = returncode

    def wait(self, *, timeout):
        return self.returncode

    def poll(self):
        return self.returncode

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        pass


def test_scoped_http_verifies_authority_before_any_fetch(monkeypatch):
    def not_called(*a, **k):
        pytest.fail("unexpected fetch")
    monkeypatch.setattr(scoped.subprocess, "Popen", not_called)
    assert scoped.fetch_document("glounthaune", GL.replace("https:", "http:"), listing=False) is None
    assert scoped.fetch_document("glounthaune", GL.replace("parishestogether.ie", "example.com"), listing=False) is None


def test_scoped_http_keeps_verification_and_stops_before_unbounded_read(monkeypatch):
    calls = []
    response = _FakeCurl(b"123456789")

    def fake_open(cmd, **kwargs):
        calls.append(cmd)
        assert cmd[:2] == ["curl", "-q"]
        assert "--no-location" in cmd and "--location" not in cmd and "-L" not in cmd
        assert "--insecure" not in cmd and "-k" not in cmd
        assert cmd[cmd.index("--proto") + 1] == "=https"
        assert cmd[cmd.index("--max-filesize") + 1] == "4"
        assert cmd[cmd.index("--max-time") + 1] == "16"
        return response

    monkeypatch.setattr(scoped.subprocess, "Popen", fake_open)
    monkeypatch.setattr(scoped, "_PDF_LIMIT", 4)
    assert scoped.fetch_document("glounthaune", GL, listing=False) is None
    assert response.stdout.tell() == 5
    assert len(calls) == 1


@pytest.mark.parametrize("response", [
    _FakeCurl(b"not followed", status="302"),
    _FakeCurl(b"different URL", link="https://example.com/"),
    _FakeCurl(b"bad certificate", returncode=60),
])
def test_scoped_http_rejects_unverified_response_without_retry(monkeypatch, response):
    calls = []

    def fake_open(*args, **kwargs):
        calls.append(args)
        return response

    monkeypatch.setattr(scoped.subprocess, "Popen", fake_open)
    assert scoped.fetch_document("glounthaune", GL, listing=False) is None
    assert len(calls) == 1
