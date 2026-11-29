from __future__ import annotations

import json
import unittest
from pathlib import Path

from scripts.guard_ok_count import guard, ok_count


class GuardOkCountTests(unittest.TestCase):
    def _write(self, path: Path, ok: int, extra: int = 0, week: str = "") -> None:
        parishes = {
            f"ok{i}": {"outcome": "ok"} for i in range(ok)
        }
        parishes.update(
            {f"stale{i}": {"outcome": "stale"} for i in range(extra)}
        )
        path.write_text(
            json.dumps({"target_date": week, "summary": {"ok": ok}, "parishes": parishes}),
            encoding="utf-8",
        )

    def test_ok_count_uses_summary(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "status.json"
            self._write(path, 12, extra=3)
            self.assertEqual(ok_count(path), 12)

    def test_allows_small_drop(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            before = root / "before.json"
            after = root / "after.json"
            self._write(before, 100)
            self._write(after, 95)
            allowed, msg = guard(before, after)
            self.assertTrue(allowed)
            self.assertIn("95", msg)

    def test_warns_on_drop_over_ten_percent(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            before = root / "before.json"
            after = root / "after.json"
            self._write(before, 400)
            self._write(after, 300)
            allowed, msg = guard(before, after)
            self.assertTrue(allowed)
            self.assertIn("::warning::", msg)
            self.assertIn("previous=400, current=300", msg)

    def test_missing_previous_allows(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            after = root / "after.json"
            self._write(after, 10)
            allowed, _msg = guard(root / "missing.json", after)
            self.assertTrue(allowed)


    def test_sunday_publication_policy(self) -> None:
        import tempfile

        cases = (
            ("new Sunday", "2026-11-22", 338, True),
            ("same Sunday", "2026-11-29", 338, True),
            ("one usable newsletter", "2026-11-22", 1, True),
            ("older Sunday", "2026-12-06", 377, False),
            ("empty candidate", "2026-11-22", 0, False),
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            before = root / "before.json"
            after = root / "after.json"
            manifest = root / "manifest.json"
            self._write(before, 377)
            for name, published, count, expected in cases:
                with self.subTest(name=name):
                    self._write(after, count, week="2026-11-29")
                    manifest.write_text(json.dumps({"target_date": published}))
                    allowed, message = guard(
                        before, after, published_manifest=manifest
                    )
                    self.assertEqual(allowed, expected, message)
                    if allowed:
                        self.assertIn("::warning::", message)


    def test_retry_publication_against_recorded_run_counts(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            before = root / "before.json"
            after = root / "after.json"
            manifest = root / "manifest.json"
            self._write(before, 417, week="2026-11-29")
            self._write(after, 373, week="2026-11-29")
            manifest.write_text(json.dumps({"target_date": "2026-11-15"}))
            allowed, message = guard(before, after, published_manifest=manifest)
            self.assertTrue(allowed, message)
            self.assertIn("::warning::", message)


if __name__ == "__main__":
    unittest.main()
