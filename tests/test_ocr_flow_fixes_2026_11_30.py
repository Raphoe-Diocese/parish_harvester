"""Regression tests for the 30/11/2026 OCR flow fixes."""
from __future__ import annotations

import json
import unittest
from pathlib import Path
from unittest.mock import patch

from ocr.convert_bulletin import clean_ocr_line
from ocr.text_extract import extract_all_page_lines, prefer_pymupdf_page_lines

REPO = Path(__file__).resolve().parent.parent


class PerPageExtractionTests(unittest.TestCase):
    def test_one_broken_pypdf_page_does_not_lose_the_pdf(self):
        """PyPDF2 'Odd-length string' / KeyError('/Subtype') on one page used
        to wipe Tier-0 text for Ardagh, Armagh, Clogher, Cork & Ross, Dublin."""
        import ocr.text_extract as te

        class BadPage:
            def extract_text(self):
                raise KeyError("/Subtype")

        class Reader:
            def __init__(self, *_a, **_k):
                self.pages = [BadPage()]

        with patch.object(te, "PdfReader", Reader):
            lines = te._extract_pypdf_pages("whatever.pdf")
        self.assertEqual(lines, [[]])

    def test_pymupdf_wins_over_pypdf_ligature_splits(self):
        pymu = [["Tea, coffee and a light lunch from 11am."]]
        pypdf = [["Tea, cof fee and a light lunch from 1 1am. extra extra"]]
        self.assertEqual(prefer_pymupdf_page_lines(pymu, pypdf), pymu)

    def test_pypdf_fills_an_empty_pymupdf_page(self):
        pypdf = [["Weekend Masses Saturday 6pm Sunday 10am and 12 noon in the parish church."]]
        self.assertEqual(prefer_pymupdf_page_lines([[]], pypdf), pypdf)


class CleanupRuleTests(unittest.TestCase):
    def test_irish_mutations_are_never_split(self):
        for text in ("Beidh an tAifreann ar siúl", "i dTeach Pobail", "ár nAthair", "na hÉireann"):
            self.assertEqual(clean_ocr_line(text), text)

    def test_brands_and_mac_names_are_kept(self):
        self.assertEqual(clean_ocr_line("Watch on YouTube or WhatsApp"), "Watch on YouTube or WhatsApp")
        self.assertEqual(clean_ocr_line("Ann MacBride and Joe McGinley"), "Ann MacBride and Joe McGinley")

    def test_glued_words_are_split(self):
        self.assertEqual(clean_ocr_line("Friday 4thDecember"), "Friday 4th December")
        self.assertEqual(clean_ocr_line("As AnnouncedYouth 2000"), "As Announced Youth 2000")

    def test_letter_spaced_headings_keep_word_breaks(self):
        self.assertEqual(clean_ocr_line("a s k  f o r  h e l p"), "ask for help")
        self.assertEqual(clean_ocr_line("P A R I S H  N E W S"), "PARISH NEWS")

    def test_superscript_ordinals(self):
        self.assertEqual(clean_ocr_line("Tuesday 1“ Dec"), "Tuesday 1st Dec")
        self.assertEqual(clean_ocr_line("Monday 30\" November"), "Monday 30th November")
        self.assertEqual(clean_ocr_line("ar an Mháirt 8\" Nollaig"), "ar an Mháirt 8ú Nollaig")

    def test_punctuation_spacing(self):
        self.assertEqual(clean_ocr_line("St Nathy’ s Hall"), "St Nathy’s Hall")
        self.assertEqual(clean_ocr_line("Tuesday , 1st Dec"), "Tuesday, 1st Dec")
        self.assertEqual(clean_ocr_line("6pm – 1 1:30pm"), "6pm – 11:30pm")


class VisionQualityGateTests(unittest.TestCase):
    def test_tesseract_junk_does_not_replace_a_readable_page(self):
        from ocr.sparse_page_ocr import replacement_is_better, text_word_quality

        good = [
            "Weekend Masses: Saturday Vigil 6pm in St Connell's Church, Glenties. "
            "Sunday 10am in Fintown and 11.30am in Glenties. Parish webcams are live "
            "at all times. The Saint Vincent de Paul annual appeal takes place next weekend "
            "at the church gates after each Mass. We really appreciate your help and support."
        ] * 2
        junk = [
            "Wewpaye:- Paiisi h webcams Baers rennet Das anne Doheny Sth Thursd lay "
            "suheequent Raptions thet wil MAGES mureen ecieaone Epler olin paroc HIAL "
            "Jtgerara Cunnuignane Facevoun mmaamiimmiimiiinl ishonmusnce Poegat Grey tp"
        ] * 3
        if text_word_quality(good) is None:
            self.skipTest("wordfreq not installed")
        self.assertFalse(replacement_is_better(junk, good))


class ParishPagesAllDiocesesTests(unittest.TestCase):
    def test_every_diocese_key_maps_to_its_status_name(self):
        from ocr.parish_pages import DIOCESE_STATUS_NAMES

        dioceses = json.loads((REPO / "parishes" / "dioceses.json").read_text(encoding="utf-8"))
        for row in dioceses["dioceses"]:
            self.assertIn(row["key"], DIOCESE_STATUS_NAMES, row["key"])

    def test_vision_cap_is_raised_with_mistral(self):
        from ocr import sparse_page_ocr

        with patch.dict("os.environ", {"MISTRAL_API_KEY": "x"}):
            self.assertGreater(sparse_page_ocr.vision_page_cap(), 10)
        with patch.dict("os.environ", {}, clear=True):
            self.assertEqual(sparse_page_ocr.vision_page_cap(), 10)


class MistralSdkTests(unittest.TestCase):
    def test_requirements_pin_an_sdk_with_ocr(self):
        text = (REPO / "requirements.txt").read_text(encoding="utf-8")
        self.assertNotIn("mistralai==1.0.3", text)
        self.assertIn("mistralai>=1.5.1", text)


if __name__ == "__main__":
    unittest.main()


class MistralFailFastTests(unittest.TestCase):
    def test_failed_mistral_drops_the_cap_back_to_ten(self):
        from ocr import sparse_page_ocr as spo

        spo.MISTRAL_DISABLED_MARKER.unlink(missing_ok=True)
        try:
            with patch.dict("os.environ", {"MISTRAL_API_KEY": "x"}):
                self.assertTrue(spo.mistral_usable())
                self.assertEqual(spo.vision_page_cap(), spo.MAX_MISTRAL_VISION_PAGES_PER_PDF)
                spo.mark_mistral_unusable("402 Payment Required")
                self.assertFalse(spo.mistral_usable())
                self.assertEqual(spo.vision_page_cap(), spo.MAX_VISION_PAGES_PER_PDF)
        finally:
            spo.MISTRAL_DISABLED_MARKER.unlink(missing_ok=True)


class GroqVisionTests(unittest.TestCase):
    def test_retired_model_falls_through_and_think_blocks_are_removed(self):
        from types import SimpleNamespace

        from PIL import Image

        import ocr.convert_bulletin as cb

        calls = []

        class Completions:
            def create(self, model, **_kwargs):
                calls.append(model)
                if model == "qwen/qwen3.8-27b":
                    raise RuntimeError("Error code: 404 - model_not_found")
                msg = SimpleNamespace(content="<think>reading…</think>\n## Weekend Masses\nSaturday 6pm")
                return SimpleNamespace(choices=[SimpleNamespace(message=msg)])

        class FakeOpenAI:
            def __init__(self, **_kwargs):
                self.chat = SimpleNamespace(completions=Completions())

        with patch.dict("os.environ", {"GROQ_API_KEY": "x", "GROQ_VISION_MODELS": ""}), \
                patch("openai.OpenAI", FakeOpenAI):
            pages, provider = cb.ocr_images_with_groq([Image.new("RGB", (40, 40), "white")])
        self.assertEqual(calls, ["qwen/qwen3.8-27b", "qwen/qwen3.6-27b"])
        self.assertEqual(pages, [["## Weekend Masses", "Saturday 6pm"]])
        self.assertEqual(provider, "Groq qwen/qwen3.6-27b")

    def test_workflows_pass_the_groqnov2026_secret(self):
        for name in ("ocr-bulletin.yml", "harvest.yml"):
            text = (REPO / ".github" / "workflows" / name).read_text(encoding="utf-8")
            self.assertIn("secrets.GROQNOV2026", text, name)
        ocr = (REPO / ".github" / "workflows" / "ocr-bulletin.yml").read_text(encoding="utf-8")
        self.assertIn("models: read", ocr)
