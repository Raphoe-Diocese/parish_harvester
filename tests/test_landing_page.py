from __future__ import annotations

import html
import json
import re
import tempfile
import unittest
from pathlib import Path

import harvester.site_builder as site_builder


class LandingPageTests(unittest.TestCase):
    def test_landing_lists_all_dioceses_and_statuses(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            docs = root / "docs"
            recipes = root / "parishes" / "recipes"
            bulletins = docs / "bulletins"
            report = root / "Bulletins" / "report.json"

            (recipes / "derry").mkdir(parents=True, exist_ok=True)
            (recipes / "down_and_connor").mkdir(parents=True, exist_ok=True)
            (root / "parishes").mkdir(parents=True, exist_ok=True)
            (recipes / "derry" / "ardmoreparish.json").write_text(
                json.dumps({"parish_key": "ardmoreparish", "parish_name": "Ardmore", "start_url": "https://example.com/a"}),
                encoding="utf-8",
            )
            (recipes / "down_and_connor" / "antrimparish.json").write_text(
                json.dumps({"parish_key": "antrimparish", "parish_name": "Antrim", "start_url": "https://example.com/b"}),
                encoding="utf-8",
            )
            (root / "parishes" / "raphoe_diocese_bulletin_urls.txt").write_text(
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
                '<div id="ocr-panel">Derry text</div><div class="note-box">note</div>',
                encoding="utf-8",
            )
            (bulletins / "down_and_connor-2026-05-22.html").write_text(
                '<div id="ocr-panel">Down text</div><div class="note-box">note</div>',
                encoding="utf-8",
            )
            report.parent.mkdir(parents=True, exist_ok=True)
            report.write_text(
                json.dumps({"downloaded": [{"parish": "ardmoreparish"}, {"parish": "antrimparish"}]}),
                encoding="utf-8",
            )
            (docs / "reliability.json").write_text(
                json.dumps(
                    {
                        "parishes": {
                            "ardmoreparish": {"success_rate": 0.9},
                            "antrimparish": {"success_rate": 0.4},
                        }
                    }
                ),
                encoding="utf-8",
            )
            (root / "parishes" / "parish_status.json").write_text(
                json.dumps(
                    {
                        "parishes": {
                            "ardmoreparish": {
                                "outcome": "ok",
                                "display_name": "Ardmore",
                            },
                            "antrimparish": {
                                "outcome": "ok",
                                "display_name": "Antrim",
                            },
                        }
                    }
                ),
                encoding="utf-8",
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

            index_html = (docs / "index.html").read_text(encoding="utf-8")

            # The live dioceses are prominent, near the top, each with a
            # one-click link to its collated (mega) bulletin and its text
            # bulletin — not a full-size "coming soon" card.
            self.assertIn("Live dioceses", index_html)
            self.assertEqual(index_html.count("live-card\""), 26)  # Clonfert added 05/12/2026
            self.assertIn("Clogher Diocese", index_html)
            self.assertIn("Derry Diocese", index_html)
            self.assertIn("Down &amp; Connor Diocese", index_html)
            self.assertNotIn("Down and Connor Diocese", index_html)
            self.assertIn("Raphoe Diocese", index_html)
            self.assertIn("Cork and Ross Diocese", index_html)
            self.assertIn("Achonry Diocese", index_html)
            self.assertIn("Ardagh and Clonmacnoise Diocese", index_html)
            self.assertIn("Armagh Diocese", index_html)
            self.assertIn("Cashel &amp; Emly Diocese", index_html)
            self.assertIn("Cloyne Diocese", index_html)
            self.assertIn("Dromore Diocese", index_html)
            self.assertIn("Elphin Diocese", index_html)
            self.assertIn("Ferns Diocese", index_html)
            self.assertIn("Killala Diocese", index_html)
            self.assertIn("Killaloe Diocese", index_html)
            self.assertIn("Kilmore Diocese", index_html)
            self.assertIn("Meath Diocese", index_html)
            self.assertIn("Dublin Diocese", index_html)
            self.assertIn("Ossory Diocese", index_html)
            self.assertIn("Tuam Diocese", index_html)
            self.assertIn("Waterford &amp; Lismore Diocese", index_html)
            self.assertIn("Galway Kilmacduagh &amp; Kilfenora Diocese", index_html)
            self.assertIn("Kerry Diocese", index_html)
            self.assertIn("Kildare &amp; Leighlin Diocese", index_html)
            self.assertIn("Limerick Diocese", index_html)
            # Live cards must be A–Z by short name (not discovery order).
            live_headings = re.findall(
                r'<article class="live-card">.*?<h2[^>]*>(.*?)</h2>',
                index_html,
                flags=re.S,
            )
            live_names = [html.unescape(re.sub(r"<[^>]+>", "", h)).strip() for h in live_headings]
            self.assertEqual(live_names, sorted(live_names, key=str.casefold))
            self.assertEqual(live_names[0], "Achonry Diocese")
            self.assertIn('class="is-long"', index_html)
            self.assertIn("white-space: nowrap", index_html)
            self.assertNotIn("16:00", index_html)
            self.assertIn("🟢 Bulletins available", index_html)
            self.assertIn("⚪ Availability unknown", index_html)
            # Derry + Down & Connor have recipes and parish_status ok → 1/1.
            # Raphoe (evidence only) and Clogher (no recipes) stay —/—.
            # Cork fixture may also land as —/— or a count depending on recipes.
            self.assertEqual(index_html.count("1/1 available"), 2)
            self.assertGreaterEqual(index_html.count("—/— available"), 2)
            self.assertEqual(index_html.count("🟢 Bulletins available"), 2)
            self.assertGreaterEqual(index_html.count("⚪ Availability unknown"), 2)
            self.assertNotIn("30/57", index_html)
            self.assertIn("font-weight: 600", index_html)
            self.assertNotIn("Reliability available", index_html)
            self.assertNotIn("No data yet", index_html)
            self.assertIn(".live-card-eyebrow {", index_html)
            self.assertIn("align-items: stretch", index_html)
            self.assertIn("height: 100%", index_html)
            self.assertIn("margin-top: auto", index_html)
            self.assertIn("<h2>Raphoe Diocese</h2>", index_html)
            self.assertNotIn('<h2 class="is-long">Raphoe Diocese</h2>', index_html)
            self.assertIn('href="/favicon.png"', index_html)
            self.assertIn("Open newsletters", index_html)
            self.assertIn("Download all (PDF)", index_html)
            self.assertNotRegex(index_html, r"_mega_bulletin\.pdf\" target=\"_blank\"")
            self.assertIn(">Text<", index_html)
            self.assertIn("live-card-photo", index_html)
            self.assertIn("St Macartan", index_html)
            self.assertIn("Welcome to Parish Press", index_html)
            self.assertIn("ongoing project", index_html)
            self.assertIn("may be incomplete", index_html)
            self.assertIn("original PDF", index_html)
            self.assertNotIn("auto-collected", index_html.lower())
            self.assertNotIn("hero-slide-credit", index_html)
            self.assertNotIn("COST_DASHBOARD", index_html)
            self.assertNotIn("Browse the full OCR bulletin archive", index_html)
            self.assertNotIn("/search/", index_html)
            self.assertNotIn("/calendars/", index_html)
            self.assertNotIn("/feeds/", index_html)
            self.assertNotIn("/badges/", index_html)
            self.assertNotIn("/subscribe/", index_html)
            self.assertFalse((docs / "subscribe" / "index.html").exists())

            # Every canonical diocese is LIVE (Kilfenora covered under Galway).
            # Do not show an empty coming-soon list.
            self.assertNotIn("More dioceses — coming soon", index_html)
            self.assertNotIn("kilfenora-and-kilmacduagh", index_html)
            self.assertIn("Limerick Diocese", index_html)
            self.assertIn("dioceses/limerick/", index_html)
            self.assertNotIn("Parish of Raphoe", index_html)

            links = re.findall(r'href="dioceses/([a-z0-9-]+)/"', index_html)
            self.assertEqual(len(links), 26)  # Clonfert added 05/12/2026
            self.assertNotIn("kilfenora-and-kilmacduagh", links)
            self.assertIn("limerick", links)
            for key in links:
                self.assertTrue((docs / "dioceses" / key / "index.html").exists(), key)

            # Homepage hero image/gradient slider: auto-advancing carousel
            # with prev/next controls and reduced-motion support — plain
            # CSS/vanilla JS, no framework. Dot indicators removed (Frank
            # 23/09/2026: 26 dots would be a distraction).
            self.assertIn('data-hero-slider', index_html)
            self.assertEqual(
                index_html.count('aria-roledescription="slide"'), len(site_builder.HERO_SLIDES)
            )
            self.assertIn('hero-prev', index_html)
            self.assertIn('hero-next', index_html)
            self.assertNotIn('hero-dots', index_html)
            self.assertNotIn('hero-dot', index_html)
            self.assertIn('prefers-reduced-motion', index_html)
            self.assertIn('matchMedia', index_html)
            self.assertIn('id="scroll-top-btn"', index_html)
            self.assertIn("Back to top", index_html)

            self.assertIn('upload.wikimedia.org', index_html)
            self.assertIn('Wikimedia Commons', index_html)
            self.assertIn('photo-credit', index_html)
            self.assertIn('font-size: 0.65rem', index_html)
            self.assertNotIn('hero-slide-credit', index_html)


class FaviconAssetTests(unittest.TestCase):
    def test_docs_favicon_png_exists_and_is_real(self) -> None:
        favicon = Path(__file__).resolve().parent.parent / "docs" / "favicon.png"
        self.assertTrue(favicon.exists(), "docs/favicon.png must ship with Pages")
        self.assertGreater(favicon.stat().st_size, 1000)


class LiveCardHeadingTests(unittest.TestCase):
    def test_down_and_connor_uses_ampersand_and_is_long(self) -> None:
        html_out = site_builder._live_card_heading_html("Down and Connor")
        self.assertIn("Down &amp; Connor Diocese", html_out)
        self.assertIn('class="is-long"', html_out)
        self.assertNotIn("Down and Connor Diocese", html_out)

    def test_raphoe_is_not_long(self) -> None:
        html_out = site_builder._live_card_heading_html("Raphoe")
        self.assertEqual(html_out, "<h2>Raphoe Diocese</h2>")

    def test_live_card_ready_line_uses_placeholder_count(self) -> None:
        self.assertEqual(site_builder._ready_count_text(None, None), "—/—")
        self.assertEqual(site_builder._ready_count_text(30, 57), "30/57")
        self.assertEqual(site_builder._card_counts_from_summary(None), (None, None))
        self.assertEqual(
            site_builder._card_counts_from_summary(
                site_builder.DioceseWeekSummary(
                    diocese_display_name="Raphoe", found=0, total=0
                )
            ),
            (None, None),
        )
        self.assertEqual(
            site_builder._card_counts_from_summary(
                site_builder.DioceseWeekSummary(
                    diocese_display_name="Raphoe", found=12, total=32
                )
            ),
            (12, 32),
        )
        self.assertEqual(site_builder._count_dot(None, None), "⚪")
        self.assertEqual(site_builder._count_dot(30, 57), "🟡")
        self.assertEqual(site_builder._count_dot(50, 57), "🟢")
        self.assertEqual(site_builder._count_dot(10, 57), "🔴")
        html = site_builder._landing_page(
            [
                {"key": "clogher", "name": "Clogher", "dot": "⚪", "updated": "16/08/2026"},
                {"key": "derry", "name": "Derry", "dot": "🟡", "updated": "16/08/2026",
                 "ready_count": 30, "total_count": 57},
                {"key": "raphoe", "name": "Raphoe", "dot": "⚪", "updated": "16/08/2026",
                 "ready_count": 50, "total_count": 57},
                {"key": "down-and-connor", "name": "Down and Connor", "dot": "⚪", "updated": "16/08/2026",
                 "ready_count": 10, "total_count": 57},
                {"key": "killala", "name": "Killala", "dot": "🔴", "updated": "16/08/2026",
                 "ready_count": 0, "total_count": 22},
            ]
        )
        self.assertIn("⚪ Availability unknown", html)
        self.assertIn("🟡 Bulletins available", html)
        self.assertIn("🟢 Bulletins available", html)
        self.assertIn("🔴 Bulletins available", html)
        self.assertIn("🔴 No bulletins available yet", html)
        self.assertIn("0/22 available", html)
        self.assertIn("—/— available", html)
        self.assertIn("30/57 available", html)
        self.assertIn("50/57 available", html)
        self.assertIn("10/57 available", html)
        self.assertNotIn("Reliability available", html)
        self.assertNotIn("No data yet", html)
        self.assertIn("font-weight: 600", html)
        self.assertRegex(html, r"\.live-card-eyebrow\s*\{[^}]*white-space:\s*nowrap")


class HeroSliderRenderTests(unittest.TestCase):
    def test_hero_slider_html_uses_gradient_when_no_image(self) -> None:
        original = site_builder.HERO_SLIDES
        try:
            site_builder.HERO_SLIDES = [
                site_builder.HeroSlide(
                    image=None,
                    gradient="linear-gradient(135deg, #000, #fff)",
                    eyebrow="Test",
                    title="Test title",
                    subtitle="Test subtitle",
                )
            ]
            markup = site_builder._hero_slider_html()
        finally:
            site_builder.HERO_SLIDES = original
        self.assertIn('linear-gradient', markup)
        self.assertNotIn('url(', markup)

    def test_hero_slider_html_uses_photo_when_image_set(self) -> None:
        original = site_builder.HERO_SLIDES
        try:
            site_builder.HERO_SLIDES = [
                site_builder.HeroSlide(
                    image="assets/hero/slide-1.jpg",
                    gradient="linear-gradient(135deg, #000, #fff)",
                    eyebrow="Test",
                    title="Test title",
                    subtitle="Test subtitle",
                )
            ]
            markup = site_builder._hero_slider_html()
        finally:
            site_builder.HERO_SLIDES = original
        self.assertIn("url('assets/hero/slide-1.jpg')", markup)
        self.assertIn("Test title", markup)

    def test_hero_slider_html_supports_full_url_image_and_custom_position(self) -> None:
        original = site_builder.HERO_SLIDES
        try:
            site_builder.HERO_SLIDES = [
                site_builder.HeroSlide(
                    image="https://upload.wikimedia.org/wikipedia/commons/thumb/x/y/photo.jpg/1280px-photo.jpg",
                    position="center 25%",
                    gradient="linear-gradient(135deg, #000, #fff)",
                    eyebrow="Test",
                    title="Test title",
                    subtitle="Test subtitle",
                )
            ]
            markup = site_builder._hero_slider_html()
        finally:
            site_builder.HERO_SLIDES = original
        self.assertIn(
            "url('https://upload.wikimedia.org/wikipedia/commons/thumb/x/y/photo.jpg/1280px-photo.jpg') "
            "center 25%/cover no-repeat",
            markup,
        )

    def test_hero_slider_html_keeps_photo_credits_off_the_image(self) -> None:
        original = site_builder.HERO_SLIDES
        try:
            site_builder.HERO_SLIDES = [
                site_builder.HeroSlide(
                    image="assets/hero/slide-1.jpg",
                    credit="Photo: Jane Doe / Wikimedia Commons / CC BY-SA 4.0",
                    gradient="linear-gradient(135deg, #000, #fff)",
                    eyebrow="Test",
                    title="Test title",
                    subtitle="Test subtitle",
                ),
                site_builder.HeroSlide(
                    image="assets/hero/slide-2.jpg",
                    credit=None,
                    gradient="linear-gradient(135deg, #000, #fff)",
                    eyebrow="Test 2",
                    title="Test title 2",
                    subtitle="Test subtitle 2",
                ),
            ]
            markup = site_builder._hero_slider_html()
        finally:
            site_builder.HERO_SLIDES = original
        self.assertNotIn("hero-slide-credit", markup)
        self.assertNotIn("Jane Doe", markup)

    def test_default_hero_slides_are_real_cathedral_photos_with_cc_credit(self) -> None:
        self.assertEqual(len(site_builder.HERO_SLIDES), 26)
        for slide in site_builder.HERO_SLIDES:
            self.assertTrue(slide.image and slide.image.startswith("https://upload.wikimedia.org/"))
            self.assertTrue(slide.credit and "Wikimedia Commons" in slide.credit)
            self.assertTrue(any(lic in slide.credit for lic in ("CC BY-SA", "CC BY")))
            self.assertTrue(slide.diocese_key)

        titles = {slide.title for slide in site_builder.HERO_SLIDES}
        self.assertIn("St Macartan's Cathedral, Monaghan", titles)
        self.assertIn("Cathedral of St. Eunan and St. Columba, Letterkenny", titles)
        self.assertIn("St Eugene's Cathedral, Derry", titles)
        self.assertIn("St Peter's Cathedral, Belfast", titles)
        self.assertIn("Cathedral of St Mary and St Anne, Cork", titles)
        self.assertIn("Cathedral of the Annunciation and St Nathy, Ballaghaderreen", titles)
        self.assertIn("St Mel's Cathedral, Longford", titles)
        self.assertIn("St Patrick's Cathedral, Armagh", titles)
        self.assertIn("Cathedral of the Assumption, Thurles", titles)
        self.assertIn("St Colman's Cathedral, Cobh", titles)
        self.assertIn("Cathedral of St Patrick and St Colman, Newry", titles)
        self.assertIn("Cathedral of the Immaculate Conception, Sligo", titles)
        self.assertIn("St Aidan's Cathedral, Enniscorthy", titles)
        self.assertIn("St Muredach's Cathedral, Ballina", titles)
        self.assertIn("Cathedral of Saints Peter and Paul, Ennis", titles)
        self.assertIn("Cathedral of St Patrick and St Felim, Cavan", titles)
        self.assertIn("Cathedral of Christ the King, Mullingar", titles)
        self.assertIn("St Mary's Pro-Cathedral, Dublin", titles)
        self.assertIn("St Mary's Cathedral, Kilkenny", titles)
        self.assertIn("Cathedral of the Assumption, Tuam", titles)
        self.assertIn("Holy Trinity Cathedral, Waterford", titles)
        self.assertIn(
            "Cathedral of Our Lady Assumed into Heaven and St Nicholas, Galway", titles
        )
        self.assertIn("St Mary's Cathedral, Killarney", titles)
        self.assertIn("Cathedral of the Assumption, Carlow", titles)
        self.assertIn("St John's Cathedral, Limerick", titles)
        self.assertIn("St Brendan's Cathedral, Loughrea", titles)

        eyebrows = {slide.eyebrow for slide in site_builder.HERO_SLIDES}
        self.assertEqual(
            eyebrows,
            {
                "Clogher Diocese",
                "Clonfert Diocese",
                "Raphoe Diocese",
                "Derry Diocese",
                "Down & Connor Diocese",
                "Cork and Ross Diocese",
                "Achonry Diocese",
                "Ardagh and Clonmacnoise Diocese",
                "Armagh Diocese",
                "Cashel and Emly Diocese",
                "Cloyne Diocese",
                "Dromore Diocese",
                "Elphin Diocese",
                "Ferns Diocese",
                "Killala Diocese",
                "Killaloe Diocese",
                "Kilmore Diocese",
                "Meath Diocese",
                "Dublin Diocese",
                "Ossory Diocese",
                "Tuam Diocese",
                "Waterford and Lismore Diocese",
                "Galway Kilmacduagh and Kilfenora Diocese",
                "Kerry Diocese",
                "Kildare and Leighlin Diocese",
                "Limerick Diocese",
            },
        )

    def test_hero_slider_html_empty_when_no_slides(self) -> None:
        original = site_builder.HERO_SLIDES
        try:
            site_builder.HERO_SLIDES = []
            markup = site_builder._hero_slider_html()
        finally:
            site_builder.HERO_SLIDES = original
        self.assertEqual(markup, "")


if __name__ == "__main__":
    unittest.main()
