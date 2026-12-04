"""tidy_trainer_recipes: trainer orphans move onto the harvested parish (04/12/2026)."""
from __future__ import annotations

import importlib.util
import json
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("tidy", REPO / "scripts" / "tidy_trainer_recipes.py")
tidy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tidy)


class TidyHelpers(unittest.TestCase):
    def test_folder_pattern_drops_year_month(self):
        self.assertEqual(
            tidy.folder_pattern("https://x.ie/wp-content/uploads/2026/12/ADVENT-6TH-DECEMBER-2026.pdf"),
            "/wp-content/uploads/",
        )
        self.assertEqual(tidy.folder_pattern("http://a.ie/uploads/NL1777.pdf"), "/uploads/")

    def test_numbered_and_dated_downloads_are_pins(self):
        listing = "http://www.aughavascloone.ie/Docdownloads.aspx?par=3&ContentId=0"
        meta = {"start_url": listing, "steps": [{"action": "download", "url": "http://www.aughavascloone.ie/uploads/NL1777.pdf"}]}
        self.assertTrue(tidy.is_pinned(meta))
        self.assertTrue(tidy.unpin(meta, tidy.is_pinned(meta), "04/12/2026"))
        self.assertEqual(meta["steps"], [{"action": "goto", "url": listing}])
        self.assertEqual(meta["href_patterns"], ["/uploads/"])

    def test_weekly_overwrite_path_is_not_a_pin(self):
        u = "http://www.attymassparish.org/newsletter_archive/latest/newsletter.pdf"
        self.assertFalse(tidy.is_pinned({"start_url": "http://www.attymassparish.org/athome/", "steps": [{"action": "download", "url": u}]}))

    def test_unpin_refuses_document_start_url(self):
        u = "https://x.ie/Newsletter_6th_December.pdf"
        self.assertFalse(tidy.unpin({"start_url": u, "steps": [{"action": "download", "url": u}]}, u, "04/12/2026"))

    def test_match_by_host_needs_one_parish(self):
        by_host = {"aughavascloone.ie": {"aughavas"}, "shared.ie": {"a", "b"}}
        self.assertEqual(tidy.match_parish({"start_url": "http://www.aughavascloone.ie/x"}, {}, by_host), "aughavas")
        self.assertIsNone(tidy.match_parish({"start_url": "http://shared.ie/x"}, {}, by_host))

    def test_shared_hosts_never_match_by_host(self):
        self.assertTrue(tidy._shared("drive.google.com"))

    def test_recent(self):
        self.assertTrue(tidy._recent(date.today().isoformat()))
        self.assertFalse(tidy._recent("2026-01-01"))


class RepoIsTidy(unittest.TestCase):
    def test_repo_needs_no_tidying(self):
        self.assertEqual([c for c in tidy.tidy(dry_run=True) if not c.startswith("left orphan")], [])


if __name__ == "__main__":
    unittest.main()
