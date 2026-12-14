"""Step 4 batch 1: preserve the eight source holds reviewed on 13/12/2026."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from harvester.report import _recipe_is_inactive

KEYS = [
    "bessbrook",
    "coagh",
    "crossmaglen",
    "dromintee",
    "drumcree",
    "dundalkstpatricks",
    "dungannon",
    "eglish",
    "faughart",
    "keadyderrynooseandmadden",
    "kilmore",
    "lordship",
    "magherafelt",
    "middletown",
    "pomeroy",
    "togher",
]


HELD = {"bessbrook", "coagh", "dromintee", "drumcree", "dundalkstpatricks",
        "eglish", "keadyderrynooseandmadden", "lordship"}


class UnskipMissedWeekBatch1Tests(unittest.TestCase):
    def test_batch_and_reviewed_holds(self) -> None:
        root = Path("parishes/recipes/armagh")
        by_key: dict[str, Path] = {}
        for path in root.glob("*.json"):
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            key = str(data.get("parish_key") or path.stem)
            if key in KEYS:
                by_key[key] = path
        self.assertEqual(sorted(by_key), sorted(KEYS))
        for key, path in by_key.items():
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            if key in HELD:
                self.assertTrue(data.get("skip"), key)
                self.assertEqual(data.get("status"), "inactive", key)
                self.assertTrue(_recipe_is_inactive(data), key)
                self.assertTrue(data.get("reason"), key)
                continue
            self.assertFalse(data.get("skip"), key)
            self.assertEqual(data.get("status"), "active", key)
            self.assertFalse(_recipe_is_inactive(data), key)


# Frank 12/12/2026: these 9 are Cashel & Emly diocese parish cards with no
# newsletter. Run as "missed week" they borrowed the diocese home page's
# 21/07/2026 news date and the site said "no newsletter online since 21/07/2026".
CASHEL_CARDS_SKIPPED = ["anacartydonohill", "ballinaboher", "ballinahinchkilloscully", "ballingarry", "ballybrickenbohermore", "ballylanders", "banshakilmoyler", "boherlahandualla", "borrisoleighileigh"]


class CashelCardsStaySkippedTests(unittest.TestCase):
    def test_cashel_cards_are_skipped_and_not_retried(self) -> None:
        for key in CASHEL_CARDS_SKIPPED:
            path = Path("parishes/recipes/cashel_and_emly") / f"{key}.json"
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            self.assertTrue(data.get("skip"), key)
            self.assertTrue(_recipe_is_inactive(data), key)


if __name__ == "__main__":
    unittest.main()
