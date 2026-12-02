"""A recipe returning last week's file still gets the scanner's current one.

02/12/2026: Monkstown, Newmarket, Cloyne and Donaghmore-Knockea stayed stale
because the discovery fallback only ran when the recipe failed outright.
"""
from __future__ import annotations

import asyncio
import tempfile
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from harvester import fetcher
from harvester.fetcher import FetchResult, ParishEntry

TARGET = date(2026, 11, 29)
NEW = "https://monkstownparish.ie/wp-content/uploads/2026/11/Monkstown-Newsletter-2026-11-29-AD01-V1.pdf"
OLD = "https://monkstownparish.ie/wp-content/uploads/2026/10/Monkstown-Newsletter-2026-10-25.pdf"


def _entry() -> ParishEntry:
    return ParishEntry(key="monkstown", display_name="Monkstown", pattern="A",
                       content_type="pdf", example_url=OLD)


class StaleDiscoveryRescueTests(unittest.TestCase):
    def _run(self, fallback_url, still_stale):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "monkstown.pdf"
            dest.write_bytes(b"%PDF-old")
            result = FetchResult(key="monkstown", display_name="Monkstown", status="ok",
                                 url=OLD, file_path=dest, file_type="pdf")

            def fake_fallback(key, target, origins, out):
                if fallback_url:
                    Path(out).write_bytes(b"%PDF-new")
                return fallback_url

            with patch.object(fetcher, "freshness_after_unknown_url",
                              return_value=SimpleNamespace(status="stale", extracted_date=date(2026, 10, 25), reason="date_behind_of_target")), \
                    patch("harvester.discovery_fallback.fetch_verified_discovery_pdf", side_effect=fake_fallback), \
                    patch.object(fetcher, "_is_real_pdf", return_value=True), \
                    patch.object(fetcher, "_retry_pdf_still_stale", return_value=still_stale), \
                    patch.object(fetcher, "suggest_retry_strategy", return_value="manual_review"):
                out = asyncio.run(fetcher._recover_stale_bulletin(
                    result, _entry(), TARGET, dest, None, {"start_url": "https://monkstownparish.ie/"}, {}))
            return out, dest.read_bytes(), list(Path(tmp).iterdir())

    def test_scanner_file_replaces_stale_file(self):
        out, body, files = self._run(NEW, still_stale=False)
        self.assertEqual(out.status, "ok")
        self.assertEqual(out.url, NEW)
        self.assertEqual(out.diagnosis["recovery"], "batch_discovery_after_stale")
        self.assertEqual(body, b"%PDF-new")
        self.assertEqual([p.name for p in files], ["monkstown.pdf"])

    def test_rescue_that_is_itself_stale_is_refused(self):
        out, body, files = self._run(NEW, still_stale=True)
        self.assertNotEqual(out.url, NEW)
        self.assertEqual(body, b"%PDF-old")
        self.assertEqual([p.name for p in files], ["monkstown.pdf"])

    def test_no_scanner_row_keeps_stale_path(self):
        out, body, _files = self._run(None, still_stale=False)
        self.assertNotEqual(out.url, NEW)
        self.assertEqual(body, b"%PDF-old")


if __name__ == "__main__":
    unittest.main()
