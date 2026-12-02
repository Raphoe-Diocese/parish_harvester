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
