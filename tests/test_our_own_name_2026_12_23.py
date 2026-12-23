"""The harvest says who it is. Until 23/12/2026 it called itself Chrome, then "Mozilla/5.0", then curl.

Asked once each way that evening for the 551 newsletters of 20/12/2026: 64 parish websites turned "Chrome" away (403, a cut connection, a 502) and
gave the paper to our own name (Cloyne, Foxrock, Cong Cross & The Neale, Muckno, Howth, Kinsale and others); not one did the opposite.
A website that refuses our own name is left alone: it is not asked again under another."""
import asyncio
import io
from datetime import date
import re
import ssl
from email.message import EmailMessage
from pathlib import Path
from urllib.error import HTTPError, URLError

import pytest

from harvester import human_check, replay
from harvester.config import OUR_NAME

URL = "https://cloyneparish.com/wp-content/uploads/2026/12/Newsletter.pdf"
PDF = b"%PDF-1.7 a newsletter"


class _Answer(io.BytesIO):
    def __init__(self, body, status=200, kind="application/pdf"):
        super().__init__(body)
        self.status, self.headers = status, {"Content-Type": kind}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _ask(monkeypatch, website, **more):
    names, waits = [], []
    monkeypatch.setattr(replay.time, "sleep", waits.append)

    def urlopen(request, timeout=None, context=None, cookie_jar=None):
        names.append(request.get_header("User-agent"))
        return website(request, context, len(names))
    monkeypatch.setattr(replay, "_urlopen_ipv4", urlopen)
    got = replay._fetch_bytes_with_retries(URL, max_attempts=3, per_attempt_timeout_s=1, total_budget_s=3, want_file=True, **more)
    assert set(names) <= {OUR_NAME} and set(waits) <= {replay._PAUSE_BETWEEN_TRIES_S} and len(waits) <= len(names)
    return got, len(names)


def _refuse(code):
    def website(request, context, n):
        raise HTTPError(request.full_url, code, "no", EmailMessage(), io.BytesIO(b"no"))
    return website


def test_a_good_answer(monkeypatch):
    got, asked = _ask(monkeypatch, lambda *a: _Answer(PDF))
    assert got[0] == PDF and asked == 1


@pytest.mark.parametrize("code", [401, 403, 404, 410])
def test_a_refusal_and_a_missing_file_are_final(monkeypatch, code):
    assert _ask(monkeypatch, _refuse(code)) == (None, 1)


@pytest.mark.parametrize("code", [429, 500, 502, 503])
def test_a_tired_server_is_asked_again(monkeypatch, code):
    assert _ask(monkeypatch, _refuse(code)) == (None, 3)
    with pytest.raises(StopIteration):                                                 # a volunteer's website is given a moment between two tries
        monkeypatch.setattr(replay, "_PAUSE_BETWEEN_TRIES_S", 7)
        monkeypatch.setattr(replay, "_urlopen_ipv4", lambda *a, **k: _refuse(code)(a[0], None, 1))
        monkeypatch.setattr(replay.time, "sleep", lambda seconds: next(iter(())) if seconds == 7 else None)
        replay._fetch_bytes_with_retries(URL, max_attempts=2, per_attempt_timeout_s=1, total_budget_s=3)
    got, asked = _ask(monkeypatch, lambda request, context, n: _Answer(PDF) if n == 2 else _refuse(code)(request, context, n))
    assert got[0] == PDF and asked == 2


DOORS = [b'<html><head><meta http-equiv="refresh" content="0;/.well-known/sgcaptcha/?r=%2F&y=ipr:40.80.212.167"></head></html>',
         b"<!DOCTYPE html><html><head><title>Just a moment...</title><script>window._cf_chl_opt={}</script>", b"<html>Verifying you are human. This may take a few seconds."]


@pytest.mark.parametrize("body", DOORS)
@pytest.mark.parametrize("status", [200, 202])
def test_a_website_that_asks_for_proof_of_a_human_is_left_alone(monkeypatch, body, status):
    """Asked again and again, SiteGround's door let one try in five to ten through, and the harvest asked up to sixty times."""
    assert _ask(monkeypatch, lambda request, context, n: _Answer(body, status, "text/html") if n == 1 else _Answer(PDF)) == (None, 1)
    assert _ask(monkeypatch, lambda *a: _Answer(PDF)) == (None, 0)                     # not for its other pages either
    assert not human_check.left_alone("https://www.foxrockparish.ie/")


def test_a_file_store_without_that_file_is_no_such_door(monkeypatch):
    """Amazon says 403 "Access Denied" for a file that is not there. 238 newsletters are kept on one such address."""
    nothing = b'<?xml version="1.0" encoding="UTF-8"?><Error><Code>AccessDenied</Code><Message>Access Denied</Message></Error>'

    def website(request, *a, **k):
        raise HTTPError(request.full_url, 403, "no", EmailMessage(), io.BytesIO(nothing))
    assert not human_check.shown(nothing) and _ask(monkeypatch, lambda request, context, n: website(request)) == (None, 1) and not human_check.left_alone(URL)
    monkeypatch.setattr("harvester.last_look.urlopen", website)
    from harvester import last_look

    assert last_look.plain_get("https://d3gxiup807zlof.cloudfront.net/x.pdf")[0] == 404


def test_an_ordinary_page_with_a_contact_form_is_no_such_door():
    assert human_check.shown(b"<html><h1>Are you a robot?</h1><div class='h-captcha'></div></html>") and human_check.shown(b"<html><h1>Access denied</h1>Please complete the CAPTCHA</html>") and not human_check.shown(b"<html><h1>403 Access denied</h1></html>")
    for body in (b"<html><script src='/_Incapsula_Resource?SWJIYLWA=1'></script><p>Welcome to our parish</p><a href='/n.pdf'>Newsletter</a>",
                 b"<html><a href='/27.pdf'>This week's newsletter</a><form>Please verify you are human: 3 + 4 = <input></form></html>",
                 b"<html>" + b"<p>Mass times and news of the parish. Captcha help below.</p>" * 40,
                 b'<html><script src="https://www.google.com/recaptcha/api.js"></script><a href="/27.pdf">Newsletter</a>', b"%PDF-1.7 checking your browser before",
                 b'<html><script src="/cdn-cgi/challenge-platform/scripts/jsd/main.js"></script>Parish newsletter'):
        assert not human_check.shown(body)
    assert not human_check.is_its_address("https://a.ie/cdn-cgi/challenge-platform/scripts/jsd/main.js")


def test_the_browser_closes_its_window_there():
    class Window:
        closed = 0

        def on(self, what, tell):
            assert what == "request"
            self.tell = tell

        async def close(self):
            self.closed += 1

    async def visit(*addresses):
        met, window = human_check.listen(), human_check.watch(Window())
        for address, page in addresses:
            window.tell(type("Request", (), {"url": address, "is_navigation_request": lambda self, page=page: page, "frame": type("Frame", (), {"parent_frame": None})})())
            await asyncio.sleep(0)
        return window.closed, met
    form = "https://challenges.cloudflare.com/cdn-cgi/challenge-platform/h/g/orchestrate/chl_api/v1"   # the little box beside a contact form
    door = "https://a.ie/.well-known/sgcaptcha/?r=%2F"
    assert asyncio.run(visit(("https://a.ie/", True), (form, False))) == (0, [])
    assert asyncio.run(visit(("https://a.ie/", True), (door, True))) == (1, [door])
    assert asyncio.run(visit(("https://b.ie/", True), ("https://www.a.ie/newsletters", True))) == (1, ["https://www.a.ie/newsletters"])   # nor in a later window
    assert asyncio.run(visit(("https://b.ie/", True), ("https://www.a.ie/logo.png", False))) == (0, [])                                  # a picture that another website shows
    with pytest.raises(PermissionError):                                                                                                 # nor by a direct download
        human_check.refuse("https://www.a.ie/27.pdf")
    assert human_check.left_alone("https://www.a.ie/newsletters") and not human_check.left_alone("https://b.ie/")


@pytest.mark.parametrize("code", [403, 503])
def test_the_door_that_comes_as_an_error(monkeypatch, code):
    """Cloudflare sends its "Just a moment..." with a 403 or a 503: 18 requests to one website before."""
    def website(request, context, n):
        raise HTTPError(request.full_url, code, "no", EmailMessage(), io.BytesIO(DOORS[1]))
    assert _ask(monkeypatch, website) == (None, 1) and human_check.left_alone(URL)


def test_a_parish_that_met_a_door_is_not_tried_again(monkeypatch, tmp_path):
    """Three more tries of its recipe would be three more visits."""
    from harvester import fetcher

    tries = []

    async def entry(*a, **k):
        tries.append(1)
        human_check.leave_alone("https://a.ie/newsletters")
        raise RuntimeError("Target page, context or browser has been closed")
    monkeypatch.setattr(fetcher, "_fetch_entry", entry)
    parish = fetcher.ParishEntry("a", "A", "F", "pdf", "https://a.ie/x.pdf", "https://a.ie/newsletters")
    result = asyncio.run(fetcher.fetch_parish(parish, tmp_path, date(2026, 12, 27), None))
    assert len(tries) == 1 and result.status == "error" and result.error == human_check.SAYS


def test_no_website_is_asked_sixty_times():
    assert replay._DROPFILES_HTTP_ATTEMPTS <= 6 and replay._PAUSE_BETWEEN_TRIES_S >= 1


def test_a_broken_certificate_is_read_once_without_checking_it(monkeypatch):
    """Muckno's chain is broken, Limavady's certificate ran out: a public page, and the paper is checked by its words."""
    def website(request, context, n):
        if context is None:
            raise URLError(ssl.SSLCertVerificationError("certificate verify failed: unable to get local issuer certificate"))
        return _Answer(PDF)
    got, asked = _ask(monkeypatch, website)
    assert got[0] == PDF and asked == 2


def test_nothing_in_the_harvest_dresses_up_as_another_browser():
    for path in [*Path("harvester").glob("*.py"), Path("main.py"), Path("scripts/batch_bulletin_probe.py")]:
        text = path.read_text(encoding="utf-8")
        for name in re.findall(r'"(Mozilla/5\.0[^"]*|curl/[^"]*)"', text):
            assert "ParishPress" in name, f"{path}: {name}"
        assert "impersonate" not in text and "webdriver" not in text and "user_agent=" not in text, path
    assert "ParishPress" in OUR_NAME and "https://www.parishpress.ie/" in OUR_NAME
