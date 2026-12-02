from __future__ import annotations

import io
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image

from ocr.convert_bulletin import _image_png_bytes, ocr_images_with_gemini


def _ppm_page() -> Image.Image:
    rgb = Image.new("RGB", (8, 8), "white")
    buf = io.BytesIO()
    rgb.save(buf, format="PPM")
    buf.seek(0)
    return Image.open(buf)


class GeminiPngTests(unittest.TestCase):
    def test_ppm_encodes_as_png(self) -> None:
        ppm = _ppm_page()
        self.assertEqual(ppm.format, "PPM")
        data = _image_png_bytes(ppm)
        self.assertTrue(data.startswith(b"\x89PNG"), "Gemini must receive PNG bytes")

    def test_gemini_sends_png_mime_not_raw_ppm(self) -> None:
        captured: list = []

        class FakeModel:
            def generate_content(self, parts):
                captured.append(parts)
                return SimpleNamespace(text="Mass times")

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}):
            with patch("ocr.convert_bulletin._GeminiRestModel", lambda name, key: FakeModel()):
                pages, provider = ocr_images_with_gemini([_ppm_page()])
        self.assertTrue(provider.startswith("Gemini fallback"))
        self.assertEqual(pages, [["Mass times"]])
        # 01/12/2026: a small JPEG (same as Groq) — still a real encoded
        # image, never raw PPM.
        self.assertEqual(captured[0][1]["mime_type"], "image/jpeg")
        self.assertTrue(captured[0][1]["data"].startswith(b"\xff\xd8"))
        self.assertNotEqual(captured[0][1].get("mime_type"), "image/x-portable-pixmap")

    def test_rest_model_builds_inline_jpeg_request(self) -> None:
        import json

        from ocr.convert_bulletin import _GeminiRestModel

        sent = {}

        class FakeResponse:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self):
                return json.dumps(
                    {"candidates": [{"content": {"parts": [{"text": "Mass "}, {"text": "times"}]}}]}
                ).encode()

        def fake_urlopen(request, timeout=0):
            sent["url"] = request.full_url
            sent["key"] = request.get_header("X-goog-api-key")
            sent["body"] = json.loads(request.data)
            return FakeResponse()

        with patch("urllib.request.urlopen", fake_urlopen):
            answer = _GeminiRestModel("gemini-x", "secret").generate_content(
                ["Read this", {"mime_type": "image/jpeg", "data": b"\xff\xd8abc"}]
            )
        self.assertEqual(answer.text, "Mass times")
        self.assertNotIn("secret", sent["url"])
        self.assertEqual(sent["key"], "secret")
        parts = sent["body"]["contents"][0]["parts"]
        self.assertEqual(parts[0], {"text": "Read this"})
        self.assertEqual(parts[1]["inline_data"]["mime_type"], "image/jpeg")


if __name__ == "__main__":
    unittest.main()
