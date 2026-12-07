from __future__ import annotations

import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

import harvester.site_builder as site_builder


class SiteBuilderTests(unittest.TestCase):
    def test_run_writes_live_and_placeholder_pages(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            docs = root / "docs"
            recipes = root / "parishes" / "recipes"
            bulletins = docs / "bulletins"
            report = root / "Bulletins" / "report.json"
            parishes_dir = root / "parishes"

            (recipes / "derry").mkdir(parents=True, exist_ok=True)
            (recipes / "derry" / "ardmoreparish.json").write_text(
                json.dumps(
                    {
                        "parish_key": "ardmoreparish",
                        "parish_name": "Ardmore",
                        "start_url": "https://example.com/ardmore",
                    }
                ),
                encoding="utf-8",
            )
            parishes_dir.mkdir(parents=True, exist_ok=True)
            (parishes_dir / "raphoe_diocese_bulletin_urls.txt").write_text(
                "\n".join(
                    [
                        "# --- Parish of Raphoe ---",
                        "# key: drive-raphoe-town",
                        "# page: https://drive.google.com/file/d/abc/view",
                        "https://drive.usercontent.google.com/download?id=abc&export=download",
                    ]
                ),
                encoding="utf-8",
            )
            bulletins.mkdir(parents=True, exist_ok=True)
            (bulletins / "derry-2026-05-22.html").write_text(
                '<div id="ocr-panel">Line one</div><div class="note-box">note</div>',
                encoding="utf-8",
            )
            report.parent.mkdir(parents=True, exist_ok=True)
            report.write_text(
                json.dumps({"downloaded": [{"parish": "ardmoreparish"}]}),
                encoding="utf-8",
            )

            # A per-parish page already generated for this diocese this week
            # (see ocr.parish_pages) — the diocese A-Z grid should link to it.
            parish_status_path = parishes_dir / "parish_status.json"
            parish_status_path.write_text(
                json.dumps(
                    {
                        "parishes": {
                            "ardmoreparish": {
                                "outcome": "ok",
                                "diocese": "Derry Diocese",
                                "display_name": "Ardmore",
                                "url": "https://example.com/ardmore",
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )
            derry_parish_pages_dir = docs / "parishes" / "derry"
            derry_parish_pages_dir.mkdir(parents=True, exist_ok=True)
            (derry_parish_pages_dir / "ardmoreparish.html").write_text(
                "<html><body>Ardmore parish page</body></html>", encoding="utf-8"
            )

            old = (site_builder.RECIPES_DIR, site_builder.BULLETINS_DIR, site_builder.RELIABILITY_PATH, site_builder.REPO_ROOT)
            site_builder.RECIPES_DIR = recipes
            site_builder.BULLETINS_DIR = bulletins
            site_builder.RELIABILITY_PATH = docs / "reliability.json"
            site_builder.REPO_ROOT = root
            try:
                site_builder.run(report_path=report, docs_dir=docs)
            finally:
                site_builder.RECIPES_DIR, site_builder.BULLETINS_DIR, site_builder.RELIABILITY_PATH, site_builder.REPO_ROOT = old

            derry_page = (docs / "dioceses" / "derry" / "index.html").read_text(encoding="utf-8")
            raphoe_page = (docs / "dioceses" / "raphoe" / "index.html").read_text(encoding="utf-8")
            armagh_page = (docs / "dioceses" / "armagh" / "index.html").read_text(encoding="utf-8")

            self.assertIn("Download all (PDF)", derry_page)
            self.assertIn("Open PDF", derry_page)
            self.assertIn("Open text in new tab", derry_page)
            self.assertNotIn("Distraction-free view", derry_page)
            self.assertIn("pdf-wait-note", derry_page)
            self.assertIn("Tap to read the text version", derry_page)
            self.assertIn("mobile-jump", derry_page)
            self.assertIn('id="ocr-search"', derry_page)
            self.assertIn("Line one", derry_page)
            self.assertIn("DERRY", derry_page)
            self.assertIn("Derry parish newsletters", derry_page)
            self.assertIn("Welcome to the Diocese of Derry.", derry_page)
            self.assertIn("1 of 1 parishes have a newsletter here this week", derry_page)
            self.assertNotIn("Bishop", derry_page)
            self.assertIn("Parish of Raphoe", raphoe_page)
            self.assertIn("We're still collecting newsletters for this diocese", armagh_page)

            # Same canonical viewer design used for every trained live diocese page.
            self.assertIn('id="panel-pdf"', derry_page)
            self.assertIn('id="panel-ocr"', derry_page)

            # A-Z grid links to the already-generated internal parish page
            # (ocr.parish_pages) — parish name only, no separate "Site" link.
            self.assertIn('href="../../parishes/derry/ardmoreparish.html"', derry_page)
            self.assertNotIn("🔗 Site", derry_page)
            self.assertNotIn("callout-tip", derry_page)
            self.assertIn("min-height: 850px", derry_page)
            self.assertIn("height: 850px", derry_page)
            self.assertIn("max-height: 850px", derry_page)
            self.assertIn("Georgia", derry_page)
            self.assertIn("pdf-inpage-viewer", derry_page)
            self.assertIn("/assets/pdf-inpage-viewer.js", derry_page)
            self.assertIn('data-pdf-url="/mega_pdf/derry_mega_bulletin.pdf"', derry_page)
            self.assertNotRegex(derry_page, r"<iframe[^>]+src=")
            self.assertIn('data-pdf-src="/mega_pdf/derry_mega_bulletin.pdf"', derry_page)
            self.assertIn('data-pdf-preview="/mega_pdf/derry_mega_bulletin_p1.jpg"', derry_page)
            self.assertIn('rel="preload"', derry_page)
            self.assertIn("/mega_pdf/derry_mega_bulletin_p1.jpg", derry_page)

    def test_disabled_parishes_have_no_external_az_href(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            recipes = root / "parishes" / "recipes" / "derry"
            recipes.mkdir(parents=True)
            (recipes / "greencastleparish.json").write_text(
                json.dumps(
                    {
                        "parish_key": "greencastleparish",
                        "display_name": "Greencastle",
                        "start_url": "https://greencastleparish.com/",
                    }
                ),
                encoding="utf-8",
            )
            (recipes / "ardmoreparish.json").write_text(
                json.dumps(
                    {
                        "parish_key": "ardmoreparish",
                        "display_name": "Ardmore",
                        "start_url": "https://example.com/ardmore",
                    }
                ),
                encoding="utf-8",
            )
            (root / "parishes" / "parish_status.json").write_text(
                json.dumps(
                    {
                        "parishes": {
                            "greencastleparish": {
                                "outcome": "disabled",
                                "display_name": "Greencastle",
                            },
                            "ardmoreparish": {
                                "outcome": "ok",
                                "display_name": "Ardmore",
                            },
                        }
                    }
                ),
                encoding="utf-8",
            )
            report = root / "Bulletins" / "report.json"
            report.parent.mkdir(parents=True)
            report.write_text(
                json.dumps({"downloaded": [{"parish": "ardmoreparish"}]}),
                encoding="utf-8",
            )
            old_root = site_builder.REPO_ROOT
            old_recipes = site_builder.RECIPES_DIR
            site_builder.REPO_ROOT = root
            site_builder.RECIPES_DIR = root / "parishes" / "recipes"
            try:
                self.assertEqual(
                    site_builder._disabled_status_keys(),
                    {"greencastleparish"},
                )
                urls = [item["url"] for item in site_builder._parish_links("derry")]
                self.assertNotIn("https://greencastleparish.com/", urls)
                self.assertIn("https://example.com/ardmore", urls)
                merged, _stats = site_builder._parish_links_with_harvest("derry", report)
                self.assertNotIn(
                    "https://greencastleparish.com/",
                    [item["url"] for item in merged],
                )
            finally:
                site_builder.REPO_ROOT = old_root
                site_builder.RECIPES_DIR = old_recipes

    def test_mega_pdf_url_stamps_harvest_clock(self) -> None:
        self.assertEqual(
            site_builder._mega_pdf_url(
                "raphoe",
                same_origin=True,
                week="2026-09-06",
                harvested_at="2026-09-10T23:24:25+00:00",
            ),
            "/mega_pdf/raphoe_mega_bulletin.pdf?d=2026-09-06&h=20260910T2324",
        )

    def test_ocr_links_only_use_the_requested_bulletin_week(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            folder = Path(tmpdir)
            for week in ("2026-11-08", "2026-11-16", "2026-11-15"):
                (folder / f"raphoe-{week}-ocr.html").write_text(
                    f'<main><div class="ocr-body">{week}</div></main>', encoding="utf-8"
                )
            with patch.object(site_builder, "BULLETINS_DIR", folder):
                self.assertEqual(
                    site_builder._ocr_content_for_diocese("raphoe", "2026-11-15"),
                    ("2026-11-15", True),
                )
                self.assertEqual(
                    site_builder._ocr_standalone_url("raphoe", "2026-11-15"),
                    "/bulletins/raphoe-2026-11-15-ocr.html",
                )
                self.assertEqual(
                    site_builder._ocr_content_for_diocese("raphoe", "2026-11-22"),
                    ("", False),
                )

    def test_short_ocr_filename_is_used_when_the_folder_name_is_longer(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            folder = Path(tmpdir)
            (folder / "ardagh-2026-10-18-ocr.html").write_text("ok", encoding="utf-8")
            (folder / "galway-2026-10-18-ocr.html").write_text("ok", encoding="utf-8")
            old = site_builder.BULLETINS_DIR
            site_builder.BULLETINS_DIR = folder
            try:
                ardagh = site_builder._latest_ocr_standalone("ardagh-and-clonmacnoise")
                galway = site_builder._latest_ocr_standalone("galway-kilmacduagh-and-kilfenora")
            finally:
                site_builder.BULLETINS_DIR = old
        self.assertEqual(ardagh.name, "ardagh-2026-10-18-ocr.html")
        self.assertEqual(galway.name, "galway-2026-10-18-ocr.html")


if __name__ == "__main__":
    unittest.main()
