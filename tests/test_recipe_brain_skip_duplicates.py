import json
import tempfile
import unittest
from pathlib import Path

from harvester.recipe_brain import load_skip_recipes


class SkipDuplicatesTests(unittest.TestCase):
    def test_duplicate_of_recipes_are_not_rescanned(self):
        # 03/12/2026: hub scan re-activated achonry/cloghanbanagherparish,
        # a deliberate duplicate of ardagh/cloghanbanagher.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.json").write_text(json.dumps({"skip": True, "duplicate_of": "x"}))
            (root / "b.json").write_text(json.dumps({"skip": True}))
            keys = [Path(r["_path"]).stem for r in load_skip_recipes(root)]
            self.assertEqual(keys, ["b"])

    def test_achonry_cloghan_copy_stays_skipped(self):
        path = Path(__file__).resolve().parents[1] / "parishes/recipes/achonry/cloghanbanagherparish.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertTrue(data["skip"])
        self.assertEqual(data["duplicate_of"], "cloghanbanagher")


if __name__ == "__main__":
    unittest.main()
