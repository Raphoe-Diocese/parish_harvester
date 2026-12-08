"""Step 5/6: Armagh 8 Nov PDF in /2026/11/; Ashbourne 32nd Sunday under /2025/08/."""
from __future__ import annotations

import json
import unittest
from pathlib import Path


class ArmaghAshbournePinTests(unittest.TestCase):
    def test_armagh_uses_current_sunday_browser_first_not_stale_8_nov_pin(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/armagh/armaghparish.json").read_text(
                encoding="utf-8-sig"
            )
        )
        self.assertEqual(recipe["start_url"], "https://armaghparish.net/parish-bulletin/")
        self.assertEqual(recipe["site_type"], "wp_json_newest_media")
        self.assertEqual(recipe["playbook_type"], "pdf_download_list")
        self.assertIn("/2026/11/15th-November.pdf", recipe["example_url"])
        self.assertTrue(all("8th-November.pdf" not in str(step) for step in recipe["steps"]))

    def test_donaghmoyne_pins_32nd_allsaints_pdf(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/clogher/donaghmoyne.json").read_text(
                encoding="utf-8-sig"
            )
        )
        self.assertIn("32nd-of-Ordinary-Time-All-Saints-Sunday-08th-November-2026.pdf", recipe["start_url"])
        self.assertNotIn("21st-of-Ordinary-Time", recipe["start_url"])
        self.assertNotEqual(recipe["site_type"], "predicted_dated_pdf")

    def test_roslea_uses_dated_pdf_template_not_stale_pin(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/clogher/roslea.json").read_text(encoding="utf-8-sig")
        )
        self.assertIn("Bulletin-Sunday-8th-November-2026.pdf", recipe["example_url"])
        self.assertNotIn("category/parish-bulletin", recipe["start_url"])
        self.assertEqual(recipe["site_type"], "predicted_dated_pdf")
        self.assertEqual(recipe["playbook_type"], "dated_pdf_bulletin")

    def test_ashbourne_scrapes_newsletters_page_not_a_pinned_sunday(self) -> None:
        """08/12/2026 identity review: the 32nd-Sunday pin kept Ashbourne on 08/11."""
        recipe = json.loads(
            Path("parishes/recipes/meath/ashbourne.json").read_text(
                encoding="utf-8-sig"
            )
        )
        self.assertEqual(recipe["site_type"], "archive_pdf_with_printed_date")
        self.assertTrue(recipe["start_url"].endswith("/newsletters/"))
        self.assertFalse(recipe["start_url"].lower().endswith(".pdf"))
        self.assertTrue(all(step.get("action") != "download" for step in recipe["steps"]))


if __name__ == "__main__":
    unittest.main()
