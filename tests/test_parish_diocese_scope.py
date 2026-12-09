import tempfile
import unittest
from datetime import date
from pathlib import Path

from scripts import enrich_site as site_tools


class ParishDioceseScopeTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.site = Path(temp.name)
        self.status = {"parishes": {"donaghmore": {
            "display_name": "Donaghmore", "outcome": "ok", "diocese": "Dromore Diocese",
            "bulletin_date_uk": "06/12/2026",
        }}}

    def write(self, folder, name, body):
        path = self.site / "parishes" / folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
        return path

    def test_foreign_ocr_cannot_supply_events_or_christmas_rows(self):
        wrong = self.write("armagh", "donaghmore-ocr.html", "<p>Wrong parish</p>")
        self.assertEqual(site_tools._scoped_ocr_pages(self.site, self.status["parishes"]), {})
        today = date(2026, 12, 9)
        self.assertFalse(site_tools.christmas_entries(self.site, self.status, today, link=False)["by_diocese"])
        self.assertFalse(site_tools.event_entries(self.site, self.status, today, link=False)["by_slug"])
        right = self.write("dromore", "donaghmore-ocr.html", "<p>Correct parish</p>")
        self.assertEqual(site_tools._scoped_ocr_pages(self.site, self.status["parishes"]), {"donaghmore": right})
        self.assertEqual(wrong.read_text(), "<p>Wrong parish</p>")

    def test_missing_diocese_cannot_resolve_an_ambiguous_slug(self):
        rows = {"donaghmore": {"outcome": "ok"}}
        self.write("armagh", "donaghmore-ocr.html", "<p>First</p>")
        self.write("dromore", "donaghmore-ocr.html", "<p>Second</p>")
        self.assertEqual(site_tools._scoped_ocr_pages(self.site, rows), {})

    def test_holding_page_does_not_inherit_dated_title_or_social_preview(self):
        wrong = self.write("armagh", "donaghmore.html",
                           '<head><title>Donaghmore | Dromore</title>'
                           '<meta property="og:title" content="Dromore" /></head>'
                           '<body><h1>Donaghmore</h1></body>')
        right = self.write("dromore", "donaghmore.html", "<head><title>Donaghmore</title></head><body></body>")
        site_tools.improve_pages(self.site, self.status)
        self.assertIn("<title>Donaghmore Parish Newsletter | Armagh | Parish Press</title>", wrong.read_text())
        self.assertIn('property="og:title" content="Donaghmore Parish Newsletter | Armagh | Parish Press"', wrong.read_text())
        self.assertNotIn("06/12/2026", wrong.read_text())
        self.assertNotIn("Dromore", wrong.read_text())
        self.assertIn("06/12/2026 | Dromore", right.read_text())

    def test_folders_match_current_diocese_spellings(self):
        expected = {
            "Down & Connor Diocese": "down_and_connor", "Dublin Archdiocese": "dublin",
            "Ardagh and Clonmacnoise Diocese": "ardagh", "Cork and Ross Diocese": "cork_and_ross",
            "Galway, Kilmacduagh and Kilfenora Diocese": "galway",
        }
        for name, folder in expected.items():
            with self.subTest(name=name):
                self.assertEqual(site_tools._status_diocese_folder({"diocese": name}), folder)
