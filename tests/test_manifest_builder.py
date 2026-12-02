from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from harvester.manifest_builder import build_manifest


class ManifestBuilderTests(unittest.TestCase):
    def test_build_manifest_includes_only_existing_mega_pdf_and_omits_missing_ocr(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "Bulletins").mkdir(parents=True, exist_ok=True)
            (root / "mega_pdf").mkdir(parents=True, exist_ok=True)
            (root / "docs" / "bulletins").mkdir(parents=True, exist_ok=True)
            (root / "parishes").mkdir(parents=True, exist_ok=True)

            report_path = root / "Bulletins" / "report.json"
            output_path = root / "docs" / "manifest.json"
            (root / "mega_pdf" / "derry_mega_bulletin.pdf").write_bytes(b"%PDF-1.4")

            report_path.write_text(
                json.dumps(
                    {
                        "target_date": "2026-05-22",
                        "downloaded": [
                            {"parish": "derry_a"},
                            {"parish": "derry_b"},
                            {"parish": "dac_a"},
                        ],
                        "html_links": [{"parish": "derry_a"}],
                        "failed": [{"parish": "derry_c"}, {"parish": "dac_b"}],
                    }
                ),
                encoding="utf-8",
            )
            (root / "parishes" / "derry_diocese_contacts.json").write_text(
                json.dumps({"derry_a": {}, "derry_b": {}, "derry_c": {}}),
                encoding="utf-8",
            )
            (root / "parishes" / "down_and_connor_contacts.json").write_text(
                json.dumps({"dac_a": {}, "dac_b": {}}),
                encoding="utf-8",
            )

            build_manifest(
                report_path=report_path,
                dioceses_in_run=["derry_diocese", "down_and_connor"],
                output_path=output_path,
            )

            manifest = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertEqual("2026-05-22", manifest["target_date"])
            self.assertIn("generated_at", manifest)
            self.assertIn("derry_diocese", manifest["dioceses"])
            # Dioceses without a mega PDF still appear; mega_pdf falls back to
            # the diocese page so the public index does not drop them.
            self.assertIn("down_and_connor", manifest["dioceses"])

            derry = manifest["dioceses"]["derry_diocese"]
            self.assertEqual("Derry Diocese", derry["display_name"])
            self.assertEqual(2, derry["downloaded"])
            self.assertEqual(1, derry["html_links"])
            self.assertEqual(1, derry["failed"])
            self.assertEqual("66.7%", derry["success_rate"])
            self.assertIn("/mega_pdf/derry_mega_bulletin.pdf", derry["mega_pdf"])
            self.assertNotIn("ocr_viewer", derry)

            dac = manifest["dioceses"]["down_and_connor"]
            self.assertEqual(dac["mega_pdf"], dac["parish_page"])
            self.assertNotIn("ocr_viewer", dac)

    def test_build_manifest_writes_reliability_tiers_without_rss_feed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "Bulletins").mkdir(parents=True, exist_ok=True)
            (root / "mega_pdf").mkdir(parents=True, exist_ok=True)
            (root / "docs" / "bulletins").mkdir(parents=True, exist_ok=True)
            (root / "parishes").mkdir(parents=True, exist_ok=True)
            (root / "recipes" / "learned").mkdir(parents=True, exist_ok=True)

            report_path = root / "Bulletins" / "report.json"
            output_path = root / "docs" / "manifest.json"
            (root / "mega_pdf" / "derry_mega_bulletin.pdf").write_bytes(b"%PDF-1.4")

            report_path.write_text(
                json.dumps(
                    {
                        "target_date": "2026-05-22",
                        "downloaded": [{"parish": "parish_green"}],
                        "html_links": [],
                        "failed": [{"parish": "parish_red"}],
                    }
                ),
                encoding="utf-8",
            )
            (root / "parishes" / "derry_diocese_contacts.json").write_text(
                json.dumps(
                    {
                        "parish_green": {},
                        "parish_amber": {},
                        "parish_red": {},
                        "parish_fallback": {},
                        "parish_grey": {},
                    }
                ),
                encoding="utf-8",
            )
            (root / "recipes" / "learned" / "parish_green.json").write_text(
                json.dumps({"success_rate": 0.8, "last_success": "2026-05-22T09:30:00Z"}),
                encoding="utf-8",
            )
            (root / "recipes" / "learned" / "parish_amber.json").write_text(
                json.dumps({"success_rate": 0.5}),
                encoding="utf-8",
            )
            (root / "recipes" / "learned" / "parish_red.json").write_text(
                json.dumps({"success_rate": 0.49}),
                encoding="utf-8",
            )
            (root / "parishes" / "consecutive_failures.json").write_text(
                json.dumps({"parish_fallback": 2}),
                encoding="utf-8",
            )

            build_manifest(
                report_path=report_path,
                dioceses_in_run=["derry_diocese"],
                output_path=output_path,
            )

            reliability = json.loads((root / "docs" / "reliability.json").read_text(encoding="utf-8"))
            parishes = reliability["parishes"]
            self.assertEqual("green", parishes["parish_green"]["tier"])
            self.assertEqual("2026-05-22", parishes["parish_green"]["last_success"])
            self.assertEqual("amber", parishes["parish_amber"]["tier"])
            self.assertEqual("red", parishes["parish_red"]["tier"])
            self.assertEqual("amber", parishes["parish_fallback"]["tier"])
            self.assertEqual("grey", parishes["parish_grey"]["tier"])
            self.assertIsNone(parishes["parish_grey"]["success_rate"])

            self.assertFalse((root / "docs" / "feeds").exists())
            self.assertFalse((root / "docs" / "search-index.json").exists())
            self.assertFalse((root / "docs" / "calendars").exists())


if __name__ == "__main__":
    unittest.main()


class HonestSuccessRateTests(unittest.TestCase):
    """GAMEPLAN E5: Cashel showed 100% when only 3 of 46 were found."""

    def _setup(self, root: Path) -> Path:
        for sub in ("Bulletins", "mega_pdf", "docs/bulletins", "parishes"):
            (root / sub).mkdir(parents=True, exist_ok=True)
        (root / "parishes" / "derry_diocese_contacts.json").write_text(
            json.dumps({k: {} for k in ("a", "b", "c", "d")}), encoding="utf-8"
        )
        report = root / "Bulletins" / "report.json"
        report.write_text(
            json.dumps(
                {
                    "target_date": "2026-11-29",
                    "downloaded": [{"parish": "a"}],
                    "failed": [],
                    "stale_rejected": [{"parish": "b"}, {"parish": "c"}],
                    "skipped": [{"parish": "d"}],
                }
            ),
            encoding="utf-8",
        )
        return report

    def test_rate_counts_stale_and_skipped_parishes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report = self._setup(root)
            out = root / "docs" / "manifest.json"
            build_manifest(report_path=report, dioceses_in_run=["derry_diocese"], output_path=out)
            derry = json.loads(out.read_text(encoding="utf-8"))["dioceses"]["derry_diocese"]
            self.assertEqual("25.0%", derry["success_rate"])
            self.assertEqual((1, 2, 1, 4), (derry["downloaded"], derry["stale"], derry["skipped"], derry["tracked"]))

    def test_one_diocese_run_keeps_other_dioceses_from_same_week(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report = self._setup(root)
            out = root / "docs" / "manifest.json"
            out.write_text(
                json.dumps(
                    {
                        "target_date": "2026-11-29",
                        "dioceses": {"raphoe_diocese": {"downloaded": 20}},
                    }
                ),
                encoding="utf-8",
            )
            build_manifest(report_path=report, dioceses_in_run=["derry_diocese"], output_path=out)
            rows = json.loads(out.read_text(encoding="utf-8"))["dioceses"]
            self.assertEqual({"derry_diocese", "raphoe_diocese"}, set(rows))
            out.write_text(
                json.dumps({"target_date": "2026-11-22", "dioceses": {"raphoe_diocese": {}}}),
                encoding="utf-8",
            )
            build_manifest(report_path=report, dioceses_in_run=["derry_diocese"], output_path=out)
            rows = json.loads(out.read_text(encoding="utf-8"))["dioceses"]
            self.assertEqual({"derry_diocese"}, set(rows))
