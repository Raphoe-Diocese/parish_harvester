"""no_evidence cleanup (02/12/2026).

Ten parishes showed ``no_evidence``. None was really missing an evidence row:
Arklow had a row but an older report copy dropped it; Grange Park, Moone and
Kilmacrenan share a neighbour's bulletin; six were duplicate recipes saved
under a second key.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from harvester.parish_aliases import ALIAS_TO_CANONICAL
from harvester.parish_status import _build_parish_index, _iter_recipe_files, build_parish_status
from harvester.report import _recipe_is_inactive

REPO = Path(__file__).resolve().parent.parent

REPORT = {
    "target_date": "2026-11-29",
    "downloaded": [{"parish": "edenmore", "display_name": "Edenmore", "url": "https://x.example/a.pdf"}],
    "failed": [],
    "stale_rejected": [],
    "html_links": [],
    "skipped": [],
}


def _recipe(folder: Path, key: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{key}.json").write_text(
        json.dumps({"parish_key": key, "display_name": key.title(), "start_url": f"https://{key}.example/",
                    "steps": [{"action": "goto", "url": f"https://{key}.example/"}]}),
        encoding="utf-8",
    )


class StatusMissingRowTests(unittest.TestCase):
    def _build(self, setup) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            parishes_dir = Path(tmp) / "parishes"
            setup(parishes_dir)
            return build_parish_status(
                REPORT, parishes_dir=parishes_dir, consecutive_failures={}, disabled_keys=set()
            )

    def test_shared_bulletin_alias_is_not_no_evidence(self):
        self.assertEqual(ALIAS_TO_CANONICAL["grangepark"], "edenmore")
        status = self._build(lambda d: _recipe(d / "recipes" / "dublin", "grangepark"))
        row = status["parishes"]["grangepark"]
        self.assertEqual(row["outcome"], "skipped")
        self.assertFalse(row["actionable"])
        self.assertEqual(row["diagnosis"]["reason"], "shared_bulletin")
        self.assertEqual(row["diagnosis"]["shared_with"], "edenmore")
        self.assertNotIn("grangepark", status["actionable_keys"])

    def test_evidence_row_but_no_report_row_says_so(self):
        def setup(d: Path) -> None:
            _recipe(d / "recipes" / "dublin", "arklow")
            (d / "dublin_diocese_bulletin_urls.txt").write_text(
                "# --- Arklow ---\n# key: arklow\nhttps://www.arklowparish.ie/\n", encoding="utf-8"
            )

        row = self._build(setup)["parishes"]["arklow"]
        self.assertEqual(row["outcome"], "no_evidence")
        self.assertTrue(row["actionable"])
        self.assertEqual(row["diagnosis"]["reason"], "missing_report_row")
        self.assertIn("Evidence row exists", row["error"])


class RepoRecipeEvidenceTests(unittest.TestCase):
    def test_every_active_recipe_has_an_evidence_row_or_is_a_shared_alias(self):
        """GAMEPLAN E2: a live recipe the harvest never sees is invisible work."""
        parishes = REPO / "parishes"
        index = _build_parish_index(parishes)
        orphans = sorted(
            key
            for key, meta, _diocese in _iter_recipe_files(parishes)
            if key not in index and key not in ALIAS_TO_CANONICAL and not _recipe_is_inactive(meta)
        )
        self.assertEqual(orphans, [])


if __name__ == "__main__":
    unittest.main()
