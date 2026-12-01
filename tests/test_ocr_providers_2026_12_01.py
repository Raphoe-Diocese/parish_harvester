"""01/12/2026: Gemini model list, provider switch-off, GitHub Models text answer."""
import types

import pytest

from harvester import gemini_models as gm
from ocr import convert_bulletin as cb


def test_default_gemini_list_prefers_flash_lite(monkeypatch):
    monkeypatch.delenv("GEMINI_MODELS", raising=False)
    models = gm.gemini_models()
    assert models and all("lite" in m for m in models)
    assert "gemini-2.5-flash" not in models and "gemini-1.5-flash" not in models


def test_gemini_models_env_override(monkeypatch):
    monkeypatch.setenv("GEMINI_MODELS", "a, b")
    assert gm.gemini_models() == ["a", "b"]


def test_missing_model_error_detected():
    assert gm.is_model_missing_error(Exception("404 models/x is not found"))
    assert not gm.is_model_missing_error(Exception("429 You exceeded your current quota"))


@pytest.mark.parametrize(
    "message",
    [
        "429 You exceeded your current quota, please check your plan",
        "Rate limit reached for model in organization on tokens per day (TPD): Limit 200000",
        "Error code: 429 - Your account is not active, please check your billing details",
        "GitHub Models answered with text, not JSON: 'Too large'",
    ],
)
def test_out_for_the_run(message):
    assert cb._is_out_for_the_run(Exception(message))


def test_per_minute_limit_is_not_out_for_the_run():
    assert not cb._is_out_for_the_run(Exception("Rate limit reached on tokens per minute (TPM)"))


def test_dead_provider_skipped_after_first_failure(monkeypatch, tmp_path):
    monkeypatch.setattr(cb, "_PROVIDER_OFF_DIR", tmp_path)
    for key in ("GEMINI_API_KEY", "GROQ_API_KEY", "GITHUB_TOKEN", "OPENAI_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.setenv("GROQ_API_KEY", "y")
    calls = {"gemini": 0, "groq": 0}

    def dead_gemini(images):
        calls["gemini"] += 1
        raise RuntimeError("429 You exceeded your current quota")

    def good_groq(images):
        calls["groq"] += 1
        return [["text"]], "Groq"

    monkeypatch.setattr(cb, "ocr_images_with_gemini", dead_gemini)
    monkeypatch.setattr(cb, "ocr_images_with_groq", good_groq)
    for _ in range(3):
        pages, provider = cb.ocr_selected_images_with_fallbacks([object()])
        assert provider == "Groq"
    assert calls == {"gemini": 1, "groq": 3}


def test_github_models_text_answer_raises_clear_error(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "t")

    class FakeClient:
        def __init__(self, **kw):
            self.chat = types.SimpleNamespace(
                completions=types.SimpleNamespace(create=lambda **k: "Request Entity Too Large")
            )

    import openai

    monkeypatch.setattr(openai, "OpenAI", FakeClient)
    monkeypatch.setattr(cb, "_groq_image_b64", lambda image: "AAAA")
    with pytest.raises(RuntimeError, match="answered with text"):
        cb.ocr_images_with_github_models([object()])
