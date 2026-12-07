"""Tests for harvester.pdf_tidy and the stitcher / OCR hooks that use it (tiny generated PDFs)."""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pymupdf

from harvester import pdf_tidy
from harvester.stitcher import stitch_mega_pdf
from ocr.parish_pages import add_shortened_note, advert_pages_from_meta
from ocr.parish_splitter import drop_pages_from_fragment

LOREM = "Parish news and local happenings for this week in the parish hall. " * 3
LITURGY = (
    "First Reading A reading from the prophet Isaiah. The word of the Lord. "
    "Responsorial Psalm. Gospel Acclamation. Let us pray. " * 4
)
ADVERT = (
    "S. D. Brown Ltd. Funeral Directors 028 9267 7722  Bobby Morrison Memorial Masons 028 9267 4292 "
    "Pond Park Pharmacy 028 9262 9925 Ltd  www.example.com  Please support our advertisers. "
    "To advertise contact Tara."
)


def _make(path: Path, pages: list[str]) -> Path:
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page()
        if text:
            page.insert_textbox(pymupdf.Rect(40, 40, 550, 800), text, fontsize=10)
    doc.save(str(path))
    return path


def _result(key: str, path: Path) -> SimpleNamespace:
    return SimpleNamespace(
        key=key, display_name=key.title(), url="https://example.com/" + key,
        status="ok", file_path=path, is_stale=False, is_fallback=False,
    )


class ChaffTests(unittest.TestCase):
    def test_blank_page_dropped_first_page_and_dated_pages_kept(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = _make(Path(tmp) / "a.pdf", ["", LOREM, "", "Mass 6pm", "", "6th December"])
            rep, _ = pdf_tidy.analyse(src)
            self.assertEqual(rep.kept, [0, 1, 3, 5])  # page 1 blank kept; short Mass / date kept
            self.assertEqual([i for i, k, _ in rep.dropped if k == "blank"], [2, 4])

    def test_tidy_writes_shorter_file_and_unchanged_returns_not_changed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = _make(Path(tmp) / "a.pdf", [LOREM, "", LOREM + " 10am"])
            out = Path(tmp) / "out.pdf"
            rep = pdf_tidy.tidy_pdf(src, out)
            self.assertTrue(rep.changed)
            self.assertEqual(len(pymupdf.open(str(out))), 2)
            same = _make(Path(tmp) / "b.pdf", [LOREM, LOREM + " different 10am"])
            rep2 = pdf_tidy.tidy_pdf(same, Path(tmp) / "never.pdf")
            self.assertFalse(rep2.changed)
            self.assertFalse((Path(tmp) / "never.pdf").exists())


class FillerTests(unittest.TestCase):
    def test_liturgy_filler_dropped_only_in_long_newsletters(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            long_pages = [LOREM + " Mass 10am"] + [LITURGY + " one", LITURGY + " two"] + [LOREM + " 9th December" + str(i) for i in range(5)]
            rep, _ = pdf_tidy.analyse(_make(Path(tmp) / "l.pdf", long_pages))
            self.assertEqual([i for i, k, _ in rep.dropped if k == "filler"], [1, 2])
            short = [LOREM + " Mass 10am"] + [LITURGY] + [LOREM + " 9th December"] * 3
            rep2, _ = pdf_tidy.analyse(_make(Path(tmp) / "s.pdf", short))
            self.assertEqual(rep2.dropped, [])

    def test_liturgy_page_with_mass_times_or_notices_is_kept(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pages = [LOREM] + [LITURGY + " Weekday Mass 10.00am"] + [LITURGY + " Baptisms: contact the parish office"] + [LOREM + " 6th December"] * 5
            rep, _ = pdf_tidy.analyse(_make(Path(tmp) / "k.pdf", pages))
            self.assertEqual(rep.dropped, [])

    def test_first_page_never_dropped(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pages = [LITURGY] + [LOREM + " 6th December"] * 6
            rep, _ = pdf_tidy.analyse(_make(Path(tmp) / "f.pdf", pages))
            self.assertIn(0, rep.kept)


class AdvertTests(unittest.TestCase):
    def test_advert_page_flagged_but_kept(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rep, _ = pdf_tidy.analyse(_make(Path(tmp) / "ad.pdf", [LOREM + " Mass 10am", ADVERT]))
            self.assertEqual(rep.advert, [1])
            self.assertEqual(rep.kept, [0, 1])
            self.assertEqual(rep.dropped, [])

    def test_page_with_mass_times_or_dates_never_advert(self) -> None:
        self.assertFalse(pdf_tidy.is_advert_page(ADVERT + " Sunday Mass 10.30am"))
        self.assertFalse(pdf_tidy.is_advert_page(ADVERT + " 6th December"))
        self.assertFalse(pdf_tidy.is_advert_page(LOREM))
        self.assertTrue(pdf_tidy.is_advert_page("To advertise contact Tara", n_images=21))


class FlattenDetectionTests(unittest.TestCase):
    def _pdf_with_font(self, tmp: str, ordering: str, to_unicode: bool) -> Path:
        from pypdf import PdfWriter
        from pypdf.generic import ArrayObject, DictionaryObject, NameObject, StreamObject, TextStringObject, NumberObject

        w = PdfWriter()
        page = w.add_blank_page(width=200, height=200)
        info = DictionaryObject({
            NameObject("/Registry"): TextStringObject("Adobe"),
            NameObject("/Ordering"): TextStringObject(ordering),
            NameObject("/Supplement"): NumberObject(4),
        })
        cid = w._add_object(DictionaryObject({
            NameObject("/Subtype"): NameObject("/CIDFontType0"),
            NameObject("/CIDSystemInfo"): info,
        }))
        font = DictionaryObject({
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type0"),
            NameObject("/Encoding"): NameObject("/Identity-H"),
            NameObject("/DescendantFonts"): ArrayObject([cid]),
        })
        if to_unicode:
            stream = StreamObject()
            stream.set_data(b"")
            font[NameObject("/ToUnicode")] = w._add_object(stream)
        page[NameObject("/Resources")] = DictionaryObject({
            NameObject("/Font"): DictionaryObject({NameObject("/F1"): w._add_object(font)})
        })
        path = Path(tmp) / "f.pdf"
        with path.open("wb") as fh:
            w.write(fh)
        return path

    def test_japan1_without_tounicode_flagged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(pdf_tidy.needs_flatten_fonts(self._pdf_with_font(tmp, "Japan1", False)), {0})

    def test_identity_or_tounicode_not_flagged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(pdf_tidy.needs_flatten_fonts(self._pdf_with_font(tmp, "Identity", False)), set())
            self.assertEqual(pdf_tidy.needs_flatten_fonts(self._pdf_with_font(tmp, "Japan1", True)), set())

    def test_flatten_keeps_invisible_text_layer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = _make(Path(tmp) / "t.pdf", [LOREM + " Mass 10am"])
            doc = pymupdf.open()
            pdf_tidy._flatten_page(doc, pymupdf.open(str(src))[0])
            self.assertIn("parish", doc[0].get_text().lower())
            self.assertTrue(doc[0].get_images())


class StitchIntegrationTests(unittest.TestCase):
    def test_stitch_uses_trimmed_file_and_records_index(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            cur = t / "current"
            cur.mkdir()
            pages = [LOREM + " Mass 10am"] + [LITURGY + " one", LITURGY + " two"] + [LOREM + " 9th December " + str(i) for i in range(4)] + [ADVERT]
            _make(cur / "bigparish.pdf", pages)
            _make(cur / "smallparish.pdf", [LOREM + " Mass 9am"])
            out = t / "m.pdf"
            from unittest import mock

            with mock.patch("harvester.stitcher._max_bulletin_pages_for_parish", return_value=16):
                stitch_mega_pdf(
                    [_result("bigparish", cur / "bigparish.pdf"), _result("smallparish", cur / "smallparish.pdf")],
                    cur, t, date(2026, 12, 6), output_path=out,
                )
            idx = json.loads((t / "m.pages.json").read_text())["parishes"]
            big, small = idx["bigparish"], idx["smallparish"]
            self.assertEqual(big["shortened_from"], 8)
            self.assertEqual(big["left_out"], "readings and articles")
            self.assertEqual(big["end_page"] - big["start_page"] + 1, 6)
            self.assertEqual(big["advert_pages"], [big["end_page"]])
            self.assertTrue((t / big["full_pdf"]).exists())
            self.assertEqual(len(pymupdf.open(str(t / big["full_pdf"]))), 8)
            self.assertEqual(small["start_page"], big["end_page"] + 1)  # page numbers stay in line
            self.assertEqual(len(pymupdf.open(str(out))), small["end_page"])
            self.assertNotIn("shortened_from", small)


class OcrHookTests(unittest.TestCase):
    FRAG = (
        '<p class="page-label">Page 1</p><p>Mass times 10am</p>'
        '<p class="page-label">Page 2</p><p>Funeral Directors Ltd 028 111</p>'
        '<p class="page-label">Page 3</p><p>Notices</p>'
    )

    def test_drop_pages_from_fragment(self) -> None:
        out = drop_pages_from_fragment(self.FRAG, {2})
        self.assertIn("Mass times", out)
        self.assertIn("Notices", out)
        self.assertNotIn("Funeral", out)
        self.assertEqual(drop_pages_from_fragment(self.FRAG, set()), self.FRAG)

    def test_advert_pages_from_meta(self) -> None:
        self.assertEqual(advert_pages_from_meta({"a": {"advert_pages": [4]}, "b": {}}), {4})

    def test_shortened_note(self) -> None:
        page = '<p class="meta">This week</p><div></div>'
        out = add_shortened_note(page, 17, "readings and articles", "x-full.pdf")
        self.assertIn("Shortened from 17 pages: readings and articles left out", out)
        self.assertIn('href="x-full.pdf"', out)
        self.assertEqual(add_shortened_note(out, 17, "x", "x-full.pdf"), out)


if __name__ == "__main__":
    unittest.main()
