from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory

from harvester.shared_bulletins import reject_wrong_copies
from scripts import enrich_site as events, withhold_misfiled_kerry as holds


class ReaderAccuracy(TestCase):
    def test_sibling_even_in_single_parish_batch(self):
        with TemporaryDirectory() as tmp, patch("harvester.bulletin_freshness.pdf_text_sha256", return_value=""):
            f = Path(tmp) / "sheet.pdf"
            f.write_bytes(b"fixture")
            for filename in ("Carraig", "Glanmire", "Wgh", "Glounthaune"):
                result = SimpleNamespace(status="ok", file_path=f, key="glounthaune",
                    url=f"https://parishestogether.ie/images/newsletters/{filename}-20-12-26.pdf")
                self.assertEqual(bool(reject_wrong_copies([result], date(2026, 12, 20))), filename != "Glounthaune")

            result.url = "https://parishestogether.ie/images/newsletters/Carraig-20-12-26.pdf"
            owner = SimpleNamespace(status="ok", file_path=f, key="carraignabhfear", url=result.url)
            day = date(2026, 12, 20)
            self.assertEqual(set(reject_wrong_copies([owner, result], day)), {"glounthaune"})
            saved = dict(outcome="ok", last_pdf_week=str(day), url=result.url)
            self.assertFalse(reject_wrong_copies([owner], day, {"glounthaune": saved}))

    def test_edenderry_replacement_is_allowed(self):
        with TemporaryDirectory() as tmp, patch("harvester.bulletin_freshness.pdf_text_sha256", return_value=""):
            f = Path(tmp) / "parishes/kildare_and_leighlin/edenderry.pdf"
            f.parent.mkdir(parents=True)
            f.write_bytes(b"replacement issue")
            incident = next(i for i in holds.PARISH_IDENTITY_HOLDS if "edenderry" in i.names)
            self.assertFalse(holds.apply_incident(Path(tmp), {"target_date": "2026-12-13"}, incident))
            self.assertTrue(f.exists())
            for filename in ("Edenderry-Parish-Logo-Footer.png", "Newsletter.png"):
                result = SimpleNamespace(status="ok", file_path=f, key="edenderry",
                    url=f"https://www.edenderryparish.ie/wp-content/uploads/2026/12/{filename}")
                self.assertEqual(bool(reject_wrong_copies([result], date(2026, 12, 20))), "Logo" in filename)

    def test_only_wrong_edition_withheld(self):
        incident = next(i for i in holds.PARISH_IDENTITY_HOLDS if "glounthaune" in i.names)
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "parishes/cork_and_ross"
            folder.mkdir(parents=True)
            page = folder / "glounthaune.html"
            status = {"parishes": {"glounthaune": {"outcome": "ok"}}}
            page.write_text("Glounthaune Parish, Sacred Heart Church")
            self.assertFalse(holds.apply_incident(Path(tmp), status, incident))
            page.write_text("CARRAIG NA BHFEAR PARISH Church of the Immaculate Conception Sunday 13th December 2026")
            self.assertEqual(holds.apply_incident(Path(tmp), status, incident), {"glounthaune"})
            self.assertIn("parishestogether.ie/notices/newsletters", page.read_text())
            self.assertEqual(status["parishes"]["glounthaune"]["outcome"], "failed")

    def test_events(self):
        stub = "Scoil Bhríde presents Christmas Carols after"
        self.assertTrue(events._event_problem(stub, stub))
        a = "Tickets still available for Carrick Day Care Centre Christmas Party at the Blue Haven Hotel on Thursday 17th December from 2pm."
        b = "Carrick Day Care Centre Christmas Party, Blue Haven Hotel, Thursday 17th December 2pm."
        def row(t, key):
            return dict(text=t, date=date(2026, 12, 17), parishes=[dict(key=key, href=key)])
        merged = events._merge_published_notices([row(a, "A"), row(b, "B")])
        self.assertEqual(len(merged), 1)
        self.assertEqual(len(merged[0]["parishes"]), 2)
        third = a.replace("Blue Haven Hotel", "Blue Haven")
        merged = events._merge_published_notices([row(a, "A"), row(b, "B"), row(third, "C")])
        self.assertEqual(len(merged), 1)
        self.assertEqual({p["href"] for p in merged[0]["parishes"]}, {"A", "B", "C"})
        self.assertFalse(events._same_published_notice(row(a, "A"), row(b.replace("2pm", "5pm"), "B")))
        self.assertFalse(events._same_published_notice(row(a, "A"), row(b.replace("Blue", "Green"), "B")))
        concert = row(third.replace("Party", "Concert"), "D")
        concert["parishes"][0].update(reviewed=True, url="/source?pdf_context=concert")
        self.assertFalse(events._same_published_notice(row(b, "B"), concert))
