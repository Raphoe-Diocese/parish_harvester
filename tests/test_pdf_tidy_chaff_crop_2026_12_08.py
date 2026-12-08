import tempfile
import unittest
from datetime import date
from pathlib import Path

import pymupdf

from harvester import pdf_tidy as T

LOREM = "Parish news and local happenings for this week in the parish hall. " * 3


def _doc(path, builders):
    doc = pymupdf.open()
    for b in builders:
        page = doc.new_page()
        b(page)
    doc.save(str(path))
    return path


def text_page(page, text=LOREM, rect=(40, 40, 550, 800)):
    page.insert_textbox(pymupdf.Rect(*rect), text, fontsize=10)


def dark_block(page):
    page.draw_rect(pymupdf.Rect(0, 0, 595, 842), color=None, fill=(0, 0, 0))


def dark_with_signal(page):
    dark_block(page)
    page.insert_text((50, 50), "Mass 10.30am", fontsize=11, color=(1, 1, 1))


def small_block(page):
    text_page(page, "Mass times Saturday 6pm Sunday 10am " + LOREM * 3, rect=(40, 40, 300, 300))


class ChaffTests(unittest.TestCase):
    def test_dark_block_dropped_but_not_page_one_or_with_times(self):
        with tempfile.TemporaryDirectory() as t:
            src = _doc(Path(t) / "a.pdf", [dark_block, text_page, dark_block, dark_with_signal])
            rep, _ = T.analyse(src)
            self.assertEqual([i for i, _, _ in rep.dropped], [2])
            self.assertIn(0, rep.kept)
            self.assertIn(3, rep.kept)
            self.assertIn("dark", rep.dropped[0][2])

    def test_dark_page_one_kept(self):
        with tempfile.TemporaryDirectory() as t:
            rep, _ = T.analyse(_doc(Path(t) / "a.pdf", [dark_block]))
            self.assertEqual(rep.dropped, [])


class CropTests(unittest.TestCase):
    def test_small_content_cropped_text_kept(self):
        with tempfile.TemporaryDirectory() as t:
            src = _doc(Path(t) / "a.pdf", [text_page, small_block])
            out = Path(t) / "o.pdf"
            rep = T.tidy_pdf(src, out)
            self.assertEqual(list(rep.cropped), [1])
            a, b = pymupdf.open(str(src)), pymupdf.open(str(out))
            self.assertEqual(len(b), 2)
            self.assertEqual(sorted(w[4] for w in a[1].get_text("words")), sorted(w[4] for w in b[1].get_text("words")))
            self.assertLess(b[1].rect.height, a[1].rect.height)
            self.assertAlmostEqual(b[1].rect.width, a[1].rect.width, places=1)

    def test_full_page_not_cropped(self):
        with tempfile.TemporaryDirectory() as t:
            rep, _ = T.analyse(_doc(Path(t) / "a.pdf", [text_page, lambda p: text_page(p, LOREM * 40)]))
            self.assertEqual(rep.cropped, {})

    def test_crop_never_cuts_text(self):
        with tempfile.TemporaryDirectory() as t:
            src = _doc(Path(t) / "a.pdf", [small_block])
            page = pymupdf.open(str(src))[0]
            crop = T.crop_rect_for(page)
            for w in page.get_text("words"):
                self.assertTrue(crop.contains(pymupdf.Rect(w[:4])))


class StaleTests(unittest.TestCase):
    def test_newest_date(self):
        tgt = date(2026, 12, 6)
        self.assertEqual(T.newest_text_date("Week ending Sunday 22nd November", tgt), date(2026, 11, 22))
        self.assertEqual(T.newest_text_date("22 Nov and 4th December", tgt), date(2026, 12, 4))

    def test_stale_web_capture_flagged(self):
        with tempfile.TemporaryDirectory() as t:
            src = _doc(Path(t) / "a.pdf", [lambda p: text_page(p, "https://x.ie/news Newsletter for 22nd November " + LOREM)])
            rep, _ = T.analyse(src, date(2026, 12, 6))
            self.assertEqual(rep.stale_web_date, date(2026, 11, 22))
            self.assertTrue(any("older than this week" in l for l in rep.log_lines("x")))
            rep2, _ = T.analyse(src, None)
            self.assertIsNone(rep2.stale_web_date)

    def test_current_web_capture_not_flagged(self):
        with tempfile.TemporaryDirectory() as t:
            src = _doc(Path(t) / "a.pdf", [lambda p: text_page(p, "https://x.ie/news 22nd November 6th December " + LOREM)])
            rep, _ = T.analyse(src, date(2026, 12, 6))
            self.assertIsNone(rep.stale_web_date)


if __name__ == "__main__":
    unittest.main()
