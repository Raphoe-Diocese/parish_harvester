"""Borris (25 pages) and Portlaoise (80 pages) were rejected on 20/12/2026
as 'Too many pages' because their recipes allowed only 20 and 28."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from harvester.config import MIN_PDF_BYTES
from harvester.fetcher import _is_real_pdf, recipe_max_bulletin_pages
from tests.test_fetcher_capture_reliability import _make_pdf_with_pages

ROOT = Path(__file__).resolve().parents[1]
RECIPES = ROOT / "parishes/recipes/kildare_and_leighlin"


def _limit(key: str) -> int:
    meta = json.loads((RECIPES / f"{key}.json").read_text(encoding="utf-8"))
    return recipe_max_bulletin_pages(meta)


class PageLimitTests(unittest.TestCase):
    def _accepts(self, key: str, pages: int) -> bool:
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "b.pdf"
            _make_pdf_with_pages(pdf, pages)
            with pdf.open("ab") as fh:
                fh.write(b"\n% " + b"0" * MIN_PDF_BYTES)
            return _is_real_pdf(pdf, key, max_pages=_limit(key))

    def test_borris_25_pages_accepted(self) -> None:
        self.assertGreaterEqual(_limit("borris"), 25)
        self.assertTrue(self._accepts("borris", 25))

    def test_portlaoise_80_pages_accepted(self) -> None:
        self.assertGreaterEqual(_limit("portlaoise"), 80)
        self.assertTrue(self._accepts("portlaoise", 80))

    def test_huge_file_still_rejected(self) -> None:
        self.assertFalse(self._accepts("borris", 101))
        self.assertFalse(self._accepts("portlaoise", 101))

    def test_typo_cannot_exceed_hard_ceiling(self) -> None:
        self.assertEqual(recipe_max_bulletin_pages({"max_bulletin_pages": 5000}), 100)

    def test_other_parishes_keep_default(self) -> None:
        self.assertEqual(recipe_max_bulletin_pages({}), 4)


if __name__ == "__main__":
    unittest.main()
