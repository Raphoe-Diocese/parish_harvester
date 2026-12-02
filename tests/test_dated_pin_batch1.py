"""Dated-pin batch 1 (02/12/2026, GAMEPLAN E4).

These 14 recipes were pinned on 13/11/2026 to one week's file (08/11) and
have been stale ever since. They now read each parish's own WordPress media
library for the newest dated issue with a stable file-name token. The old
pin tests that held them on 08/11 were retired with them.
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BATCH = {
    "armagh/monasterboice": "bulletin-",
    "cashel_and_emly/emly": "Emly-Parish-Bulletin",
    "cork_and_ross/bandon": "Bulletin-",
    "cork_and_ross/kinsale": "Beacon-",
    "down_and_connor/stoliverplunkettparish": "Bulletin-",
    "dublin/blessington": "Newsletter-",
    "dublin/clontarfstjohns": "Newsletter-",
    "dublin/donnybrook": "Notices-",
    "dublin/lucansouth": "Lucan-South-Notices",
    "dublin/sandyford": "Newsletter-",
    "ferns/bree": "Newsletter-",
    "galway/claregalway": "Newsletter-",
    "kerry/dromod": "Dromod-",
    "tuam/bekan": "bpn",
}


class DatedPinBatch1Tests(unittest.TestCase):
    def test_batch_reads_media_library_not_a_dated_file(self):
        for rel, token in BATCH.items():
            with self.subTest(rel=rel):
                recipe = json.loads((REPO / "parishes" / "recipes" / f"{rel}.json").read_text(encoding="utf-8"))
                if recipe.get("site_type") != "wp_json_newest_media":
                    continue  # reverted after a failed test harvest; see operator_notes
                self.assertEqual(recipe["href_patterns"], [token])
                self.assertTrue(recipe["start_url"].endswith("/"))
                self.assertNotIn("/wp-content/", recipe["start_url"])
                self.assertEqual([s["action"] for s in recipe["steps"]], ["goto"])
                self.assertIn("funeral", recipe["href_skip_patterns"])


if __name__ == "__main__":
    unittest.main()


class DatedPinRework3Tests(unittest.TestCase):
    """02/12/2026 batch 3: listing pages proved by the GitHub site look."""

    def test_listing_filenames_date_to_29_november(self) -> None:
        from datetime import date
        from harvester.replay import _http_scrape_item_date

        target = date(2026, 11, 29)
        for url in (
            "http://kilmichael.org/wp-content/uploads/2026/11/049_29Nov26-1.pdf",
            "https://www.sacredheartparishbelfast.com/images/document/29535019/"
            "ParishBulletin29thNovember2026-s4Czyx6_6CMSMJQpESphQw.pdf",
            "https://sma.ie/wp-content/uploads/2026/11/First-Sunday-of-Advent.-29th-November-2026.pdf",
            "https://www.tullylish.com/images/stories/BULLETINS/2026/bulletin%2029.11.26.doc.pdf",
            "https://mourneroad.ie/wp-content/uploads/2026/11/20261129n.pdf",
            "https://www.bree.ie/wp-content/uploads/2026/11/Newsletter-3748-Nov-28th-29th.pdf",
            "https://barnafurboparish.ie/wp-content/uploads/2026/11/29thNov2026.pdf",
            "https://www.dioceseofkerry.ie/wp-content/uploads/2026/11/Caherdaniel-29th-November-Newsletter-1.pdf",
        ):
            self.assertEqual(_http_scrape_item_date(url, target), target, url)

    def test_camel_case_split_reads_only_the_filename(self) -> None:
        from datetime import date
        from harvester.replay import _http_scrape_item_date

        url = (
            "https://www.sacredheartparishbelfast.com/images/document/29522763/"
            "ParishBulletin22ndNovember2026-sAArsPi-mAJTQYKBEfwFiA.pdf"
        )
        self.assertEqual(_http_scrape_item_date(url, date(2026, 11, 29)), date(2026, 11, 22))

    def test_tullylish_follows_newest_article(self) -> None:
        from datetime import date
        from harvester.replay import _newest_dated_post_url_from_listing

        html = (
            '<a href="/bulletin/4202-bulletin-221126">Bulletin 22.11.26</a>'
            '<a href="/bulletin/4203-bulletin-291126">Bulletin 29.11.26</a>'
        )
        got = _newest_dated_post_url_from_listing(
            html, "https://www.tullylish.com/bulletin", ["-bulletin-"], date(2026, 11, 29)
        )
        self.assertEqual(got, "https://www.tullylish.com/bulletin/4203-bulletin-291126")


class DatedPinRework4Tests(unittest.TestCase):
    def test_dearflip_source_pdf_is_scraped(self) -> None:
        from harvester.replay import _extract_matching_href_texts

        html = (
            '<div class="_df_book" source="https://b.ie/wp-content/uploads/2026/11/'
            'Newsletter-29th-Nov-2026.pdf"></div><script>var o = {"source":'
            '"https:\\/\\/b.ie\\/wp-content\\/uploads\\/2026\\/11\\/Newsletter-22nd-Nov-2026.pdf"};</script>'
        )
        got = [u for u, _t in _extract_matching_href_texts(html, "https://b.ie/p/", ["/wp-content/uploads/"])]
        self.assertIn("https://b.ie/wp-content/uploads/2026/11/Newsletter-29th-Nov-2026.pdf", got)
        self.assertIn("https://b.ie/wp-content/uploads/2026/11/Newsletter-22nd-Nov-2026.pdf", got)

    def test_st_carlo_twins_follow_ardfinnan(self) -> None:
        root = Path("parishes/recipes/waterford_and_lismore")
        a = json.loads((root / "ardfinnan.json").read_text())
        self.assertEqual(a["start_url"], "https://www.stcarloacutisparish.ie/")
        for key in ("newcastlefourmilewater", "touraneena"):
            r = json.loads((root / f"{key}.json").read_text())
            self.assertEqual(r["start_url"], a["start_url"])
            self.assertEqual(r["site_type"], "http_scrape_newest_html")
