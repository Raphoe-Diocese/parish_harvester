"""03/12/2026: make the free AI readers last all 25 dioceses."""

from __future__ import annotations

import pytest
from PIL import Image

import ocr.convert_bulletin as cb
from ocr import reader_count, vision_cache


@pytest.fixture
def readers(monkeypatch, tmp_path):
    monkeypatch.setattr(cb, "_PROVIDER_OFF_DIR", tmp_path / "off")
    (tmp_path / "off").mkdir()
    monkeypatch.setattr(cb, "_pace", lambda name: None)
    # GITHUB_WORKSPACE wins over OCR_REPO_ROOT in ocr.quota_log.repo_root(); on a
    # GitHub runner the tests would read and write the real Bulletins/ cache.
    monkeypatch.delenv("GITHUB_WORKSPACE", raising=False)
    monkeypatch.setenv("OCR_REPO_ROOT", str(tmp_path))
    for key in ("GEMINI_API_KEY", "GROQ_API_KEY", "GITHUB_TOKEN", "OPENAI_API_KEY", "OCR_SPACE_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    calls: dict[str, int] = {}

    def make(name, *, fail_after=None, error="429 exceeded your current quota"):
        def read(images):
            calls[name] = calls.get(name, 0) + 1
            if fail_after is not None and calls[name] > fail_after:
                raise RuntimeError(error)
            return [[f"{name} line"]], name
        return read

    return calls, make, tmp_path


def _pages(n):
    return [Image.new("RGB", (4, 4), (i, 0, 0)) for i in range(n)]


def test_pages_read_before_a_reader_runs_out_are_kept(readers, monkeypatch):
    calls, make, _ = readers
    monkeypatch.setenv("GROQ_API_KEY", "g")
    monkeypatch.setenv("OCR_SPACE_API_KEY", "o")
    monkeypatch.setattr(cb, "ocr_images_with_groq", make("Groq", fail_after=3, error="Limit 200000 tokens per day (TPD)"))
    monkeypatch.setattr(cb, "ocr_images_with_ocrspace", make("OCR.space"))
    pages, top = cb.ocr_selected_images_with_fallbacks(_pages(5))
    assert [p[0] for p in pages] == ["Groq line"] * 3 + ["OCR.space line"] * 2
    assert cb.LAST_SPARSE_READERS == ["Groq"] * 3 + ["OCR.space"] * 2
    assert top == "Groq"


def test_a_page_read_before_is_not_sent_again(readers, monkeypatch):
    calls, make, root = readers
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.setattr(cb, "ocr_images_with_gemini", make("Gemini fallback (m)"))
    cb.ocr_selected_images_with_fallbacks(_pages(2))
    cb.ocr_selected_images_with_fallbacks(_pages(2))  # forced re-read, same pixels
    assert calls == {"Gemini fallback (m)": 2}
    assert cb.LAST_SPARSE_READERS == ["Saved read (Gemini fallback (m))"] * 2
    assert reader_count.page_counts("Tier0+x", 10, [0, 1], cb.LAST_SPARSE_READERS) == {
        "PDF text": 8,
        reader_count.SAVED: 2,
    }


def test_saved_plain_ocr_is_upgraded_by_an_ai_reader_but_reused_when_none_left(readers, monkeypatch):
    calls, make, root = readers
    monkeypatch.setenv("OCR_SPACE_API_KEY", "o")
    monkeypatch.setattr(cb, "ocr_images_with_ocrspace", make("OCR.space"))
    cb.ocr_selected_images_with_fallbacks(_pages(1))
    # Next run: no AI reader has allowance; the saved OCR.space read is used.
    cb.ocr_selected_images_with_fallbacks(_pages(1))
    assert calls == {"OCR.space": 1}
    # A run where Gemini has allowance: the page is read again, properly.
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.setattr(cb, "ocr_images_with_gemini", make("Gemini fallback (m)"))
    pages, _ = cb.ocr_selected_images_with_fallbacks(_pages(1))
    assert pages == [["Gemini fallback (m) line"]]
    assert vision_cache.load(root)[vision_cache.image_key(_pages(1)[0])]["reader"] == "Gemini fallback (m)"


def test_unread_page_keeps_its_pdf_text(readers):
    pages, top = cb.ocr_selected_images_with_fallbacks(_pages(2))
    assert (pages, top) == (None, None)
    assert cb.LAST_SPARSE_READERS == [None, None]


def test_gemini_moves_to_the_next_model_when_one_days_allowance_is_gone(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    monkeypatch.setenv("GEMINI_MODELS", "model-a,model-b")
    monkeypatch.setattr(cb, "_GEMINI_WORKING_MODEL", None)
    monkeypatch.setattr(cb, "_GEMINI_SPENT_MODELS", set())
    monkeypatch.setattr(cb, "_groq_image_b64", lambda image: "AAAA")
    asked = []

    class Model:
        def __init__(self, name, key):
            self.name = name

        def generate_content(self, payload):
            asked.append(self.name)
            if self.name == "model-a":
                raise RuntimeError("429 GenerateRequestsPerDayPerProjectPerModel-FreeTier")
            return type("A", (), {"text": "Mass at 10"})()

    monkeypatch.setattr(cb, "_GeminiRestModel", Model)
    pages, provider = cb.ocr_images_with_gemini([object(), object()])
    assert pages == [["Mass at 10"], ["Mass at 10"]]
    assert asked == ["model-a", "model-b", "model-b"]
    assert provider == "Gemini fallback (model-b)"


def test_events_do_not_use_the_ocr_vision_model():
    from harvester.ai_router import GROQ_TEXT_MODELS

    assert not set(GROQ_TEXT_MODELS) & set(cb.GROQ_VISION_MODELS)
