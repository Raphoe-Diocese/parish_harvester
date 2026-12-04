"""Broken certificate chain + WAF that 403s the Chrome token (Muckno, 04/12/2026).

Verified GETs fail (missing intermediate). Unverified Chrome token: 403.
Unverified honest token: 200. The harvester must reach the last one.
"""
from __future__ import annotations

import io
import ssl
from unittest import mock
from urllib.error import HTTPError, URLError

from harvester import replay


class _Resp(io.BytesIO):
    status = 200
    headers = {"content-type": "text/html"}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _fake_urlopen(request, timeout=None, context=None, cookie_jar=None):
    ua = request.get_header("User-agent") or ""
    if context is None:
        raise URLError(ssl.SSLCertVerificationError("certificate verify failed: unable to get local issuer certificate"))
    if "Chrome/" in ua:
        raise HTTPError(request.full_url, 403, "Forbidden", {}, None)
    return _Resp(b"<!doctype html><html>Muckno bulletins</html>")


def test_unverified_short_token_after_chrome_403():
    with mock.patch.object(replay, "_urlopen_ipv4", side_effect=_fake_urlopen), \
         mock.patch.object(replay, "_ok_http_body", side_effect=lambda r: (r.read(), {"content-type": "text/html"})), \
         mock.patch.object(replay, "_chrome_file_or_none", return_value=None):
        got = replay._fetch_bytes_with_retries(
            "https://mucknoparish.ie/category/weekly-bulletin/",
            max_attempts=2, per_attempt_timeout_s=5.0, total_budget_s=20.0,
        )
    assert got is not None and b"Muckno bulletins" in got[0]
