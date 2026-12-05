"""Long Chrome token gets 202 (no 'sgcaptcha') or 502; short tokens get 200.

Cong Cross & The Neale (05/12/2026, SiteGround): the harvester kept retrying
the Chrome token and gave up, so replay fell back to an old October PDF.
"""
from __future__ import annotations

import io
from unittest import mock
from urllib.error import HTTPError

from harvester import replay


class _Resp(io.BytesIO):
    headers = {"content-type": "application/json"}

    def __init__(self, body, status):
        super().__init__(body)
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _ok(r):
    body = r.read()
    return (body, {"content-type": "application/json"}) if r.status == 200 else None


def _run(fake):
    with mock.patch.object(replay, "_urlopen_ipv4", side_effect=fake), \
         mock.patch.object(replay, "_ok_http_body", side_effect=_ok), \
         mock.patch.object(replay, "_chrome_file_or_none", return_value=None):
        return replay._fetch_bytes_with_retries(
            "https://congcrossnealeparish.com/wp-json/wp/v2/media",
            max_attempts=3, per_attempt_timeout_s=5.0, total_budget_s=20.0,
        )


def test_plain_202_challenge_tries_short_tokens():
    def fake(request, timeout=None, context=None, cookie_jar=None):
        if "Chrome/" in (request.get_header("User-agent") or ""):
            return _Resp(b"<html>please wait</html>", 202)
        return _Resp(b'[{"source_url": "6th-December-2026.pdf"}]', 200)

    got = _run(fake)
    assert got is not None and b"6th-December" in got[0]


def test_502_to_chrome_tries_short_tokens():
    def fake(request, timeout=None, context=None, cookie_jar=None):
        if "Chrome/" in (request.get_header("User-agent") or ""):
            raise HTTPError(request.full_url, 502, "Bad Gateway", {}, None)
        return _Resp(b'[{"source_url": "6th-December-2026.pdf"}]', 200)

    got = _run(fake)
    assert got is not None and b"6th-December" in got[0]
