"""GAMEPLAN E4 step 1: no NEW recipe may pin a dated bulletin address.

A recipe whose goto/download step names one week's file ("…November-8th.pdf",
"Sunday_Message_20261108.pdf") either breaks next week or keeps fetching the
old issue. The parishes already pinned are frozen in
``tests/data/dated_pin_recipes.txt`` and are fixed in batches; this test fails
only when a new pin appears. Delete a line when its recipe is fixed.
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from harvester.report import _recipe_is_inactive

REPO = Path(__file__).resolve().parent.parent
_MONTH = (
    r"(january|february|march|april|may|june|july|august|september|october|november|december"
    r"|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)"
)
DATED = re.compile(
    r"(20\d\d[-_/.]?[01]\d[-_/.]?[0-3]\d)"
    r"|([0-3]?\d(st|nd|rd|th)?[-_ ]?" + _MONTH + r")"
    r"|(" + _MONTH + r"[-_ ]?[0-3]?\d(st|nd|rd|th)?\b)",
    re.I,
)


def dated_pin_keys(recipes_dir: Path) -> set[str]:
    keys: set[str] = set()
    for path in recipes_dir.glob("*/*.json"):
        try:
            meta = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(meta, dict) or _recipe_is_inactive(meta):
            continue
        for step in meta.get("steps") or []:
            if isinstance(step, dict) and step.get("action") in {"goto", "download"}:
                if DATED.search(str(step.get("url") or "")):
                    keys.add(f"{path.parent.name}/{path.stem}")
                    break
    return keys


FROZEN_PATH = REPO / "tests" / "data" / "dated_pin_recipes.txt"


class DatedPinRatchetTests(unittest.TestCase):
    def test_no_new_dated_pins(self):
        frozen = {
            line.strip()
            for line in FROZEN_PATH.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.startswith("#")
        }
        found = dated_pin_keys(REPO / "parishes" / "recipes")
        self.assertEqual(sorted(found - frozen), [], "New recipe pins a dated file — use a listing page or pattern.")


if __name__ == "__main__":
    unittest.main()
