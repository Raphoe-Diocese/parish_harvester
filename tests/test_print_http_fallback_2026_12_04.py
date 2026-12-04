"""Print a post from plain HTTP when the harvest browser is refused (Stamullen, 04/12/2026)."""
import unittest
from unittest import mock

from harvester import replay


class WithBaseHref(unittest.TestCase):
    def test_inserts_base_after_head(self):
        out = replay._with_base_href("<html><head><title>x</title></head></html>", "https://sjparish.ie/newsletter/a/")
        self.assertIn('<head><base href="https://sjparish.ie/newsletter/a/"><title>', out)

    def test_keeps_existing_base(self):
        html = '<head><base href="https://a/"></head>'
        self.assertEqual(replay._with_base_href(html, "https://b/"), html)


class HttpHtmlForPrint(unittest.TestCase):
    def test_html_only(self):
        with mock.patch.object(replay, "_fetch_bytes_with_retries", return_value=(b"%PDF", {"content-type": "application/pdf"})):
            self.assertEqual(replay._http_html_for_print("https://x/"), "")
        with mock.patch.object(replay, "_fetch_bytes_with_retries", return_value=(b"<html><head></head><p>Notices</p></html>", {"content-type": "text/html; charset=utf-8"})):
            self.assertIn("<p>Notices</p>", replay._http_html_for_print("https://x/"))
        with mock.patch.object(replay, "_fetch_bytes_with_retries", return_value=None):
            self.assertEqual(replay._http_html_for_print("https://x/"), "")


if __name__ == "__main__":
    unittest.main()
