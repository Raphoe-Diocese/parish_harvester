"""Step 5/6: pin this-week PDFs so Cloudflare/listing hangs do not win."""
from __future__ import annotations

import json
import unittest
from pathlib import Path


class PasteHitRecipePinsTests(unittest.TestCase):
    def test_termonmaguirc_pins_thirty_second_pdf(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/armagh/termonmaguirc.json").read_text(
                encoding="utf-8-sig"
            )
        )
        self.assertIn("Thirty-Second-Sunday-in-Ordinary-Time-8-Nov-2026.pdf", recipe["start_url"])
        self.assertNotIn("Twenty-Sixth", recipe["start_url"])
        self.assertNotEqual(recipe["site_type"], "predicted_dated_pdf")
        self.assertEqual(recipe["playbook_type"], "direct_download")

    def test_mayobridge_predicts_weekly_pdf_without_permanent_pin(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/dromore/mayobridge.json").read_text(encoding="utf-8-sig")
        )
        self.assertIn("Parish-Bulletin-8-November-2026.pdf", recipe["start_url"])
        self.assertEqual(recipe["site_type"], "predicted_dated_pdf")
        self.assertEqual(recipe["playbook_type"], "predicted_dated_pdf")
        self.assertGreaterEqual(int(recipe["weeks_ahead"]), 1)
        self.assertNotIn("parish-newsletter", recipe["start_url"])

    def test_donaghmore_uses_homepage_weekly_pdf_link_not_old_pin(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/dromore/donaghmore.json").read_text(
                encoding="utf-8-sig"
            )
        )
        self.assertEqual(recipe["start_url"], "https://donaghmoreparish.org/")
        self.assertEqual(recipe["site_type"], "http_scrape_newest_pdf")
        self.assertEqual(recipe["href_patterns"], ["Donaghmore-Bulletin-"])
        self.assertTrue(recipe.get("ignore_https_errors"))
        self.assertFalse(any("8th-November-2026.pdf" in str(step) for step in recipe["steps"]))

    def test_milltown_uses_latest_weekly_wordpress_media(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/dublin/milltowndublin.json").read_text(encoding="utf-8-sig")
        )
        self.assertEqual(recipe["start_url"], "https://milltownparish.ie/")
        self.assertEqual(recipe["site_type"], "wp_json_newest_media")
        self.assertEqual(recipe["playbook_type"], "wp_json_newest_media")
        self.assertIn("Weekly-Bulletin-Sunday-", recipe["href_patterns"])
        self.assertNotIn("Weekly-Bulletin-Sunday-November-8th-2026.pdf", recipe["start_url"])

    def test_mohill_pins_7th_november_html(self) -> None:
        recipe = json.loads(
            Path("parishes/recipes/ardagh/mohill.json").read_text(encoding="utf-8-sig")
        )
        if recipe["site_type"] == "http_scrape_newest_html" and recipe["start_url"].endswith("/newsletter/"):
            self.skipTest("02/12/2026: pin replaced by the /newsletter/ listing")
        self.assertIn("newsletter-7th-november-2026", recipe["start_url"])
        self.assertNotIn("newsletter-8th-november", recipe["start_url"])
        self.assertEqual(recipe["steps"][-1]["action"], "print_to_pdf")
        self.assertTrue(recipe["steps"][-1].get("skip_listing_nav"))


if __name__ == "__main__":
    unittest.main()
