import html
import re
import tempfile
import unittest
from datetime import date
from pathlib import Path
from urllib.parse import unquote

from scripts.enrich_site import build_events, event_entries


SOURCE = "https://sjparish.ie/newsletter/first-sunday-of-advent-29th-november-2026/"
NOTICE = "Stamullen Community Choir will hold a Concert on Saturday, 12th December at 7.30pm in St Patrick's National School, Stamullen."
STATUS = {"parishes": {"stamullen": {"diocese": "Meath Diocese", "outcome": "failed"}}}


class ReviewedStamullenNotice(unittest.TestCase):
    def test_primary_views_and_broadcast_clipboard_use_original(self):
        with tempfile.TemporaryDirectory() as temp:
            site = Path(temp) / "site"
            site.mkdir()
            self.assertEqual(build_events(site, STATUS, date(2026, 12, 10)), 1)
            for route in ("events/meath/index.html", "events/meath/broadcast/index.html"):
                body = html.unescape((site / route).read_text())
                self.assertIn(NOTICE, body)
                self.assertIn("12/12/2026", body)
                self.assertIn("newsletter dated 29/11/2026", body)
                self.assertIn("Original parish newsletter (web)", body)
                self.assertNotIn("Original bulletin PDF", body)
                url = re.search(r'href="([^"]+#:~:text=[^"]+)"', body).group(1)
                self.assertEqual(unquote(url), SOURCE + "#:~:text=" + NOTICE)
            broadcast = (site / "events/meath/broadcast/index.html").read_text()
            clipboard = html.unescape(re.search(r'id="pp-plain"[^>]*>(.*?)</textarea>', broadcast, re.S).group(1))
            self.assertIn("Draft for checking, not for broadcast or print", clipboard)
            self.assertIn(unquote(url), unquote(clipboard))

    def test_does_not_show_expired_event_or_wrong_diocese(self):
        with tempfile.TemporaryDirectory() as temp:
            site = Path(temp)
            wrong = {"parishes": {"stamullen": {"diocese": "Dublin Archdiocese", "outcome": "ok"}}}
            self.assertEqual(event_entries(site, STATUS, date(2026, 12, 13))["by_slug"], {})
            self.assertEqual(event_entries(site, wrong, date(2026, 12, 10))["by_slug"], {})
