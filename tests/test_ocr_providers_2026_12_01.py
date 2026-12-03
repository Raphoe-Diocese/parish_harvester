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
    monkeypatch.setattr(cb, "_pace", lambda name: None)
    monkeypatch.setenv("OCR_REPO_ROOT", str(tmp_path))
    from PIL import Image

    for shade in range(3):
        image = Image.new("RGB", (4, 4), (shade, shade, shade))
        pages, provider = cb.ocr_selected_images_with_fallbacks([image])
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


def test_ocrspace_is_last_and_parses(monkeypatch):
    import io
    import json
    from urllib import request

    from PIL import Image

    monkeypatch.setenv("OCR_SPACE_API_KEY", " key\n")
    sent = {}

    class Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fake_urlopen(req, timeout=0):
        sent["data"] = req.data
        return Resp(json.dumps({"ParsedResults": [{"ParsedText": "Mass times\r\n\r\nSunday 10am"}]}).encode())

    monkeypatch.setattr(request, "urlopen", fake_urlopen)
    monkeypatch.setattr("time.sleep", lambda s: None)
    pages, provider = cb.ocr_images_with_ocrspace([Image.new("RGB", (3000, 4000), "white")])
    assert provider == "OCR.space fallback"
    assert pages == [["Mass times", "Sunday 10am"]]  # short lines stay apart
    assert b"apikey=key&" in sent["data"]
    assert len(sent["data"]) < 1_100_000


def test_ocrspace_error_raises(monkeypatch):
    import io
    import json
    from urllib import request

    from PIL import Image

    monkeypatch.setenv("OCR_SPACE_API_KEY", "k")

    class Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(
        request,
        "urlopen",
        lambda req, timeout=0: Resp(json.dumps({"IsErroredOnProcessing": True, "ErrorMessage": ["File too large"]}).encode()),
    )
    with pytest.raises(RuntimeError, match="File too large"):
        cb.ocr_images_with_ocrspace([Image.new("RGB", (10, 10))])


def test_ocrspace_reflow_joins_wrapped_lines_and_keeps_titles():
    lines = [
        "Ballyroan",
        "https://www.ballyroanparish.ie",
        "Church of the Holy Spirit",
        "・T",
        "PARISH NEWSLETTER",
        "»Gospel Reflection",
        "In today's Gospel, Jesus calls us to be",
        "watchful and ready for his coming. He",
        "reminds us that we do not know the day or",
        "the hour.",
        "Mass Times",
        "Saturday 6.30pm (Vigil)",
        "Sunday 10am and 12 noon",
        "Mass will be celebrated this week by Fr",
        "John Doherty, our new curate.",
        "The collection for the parish-",
        "ioners' fund will be taken up next",
        "Sunday. Thank you.",
    ]
    assert cb.reflow_ocrspace_lines(lines) == [
        "Ballyroan",
        "https://www.ballyroanparish.ie",
        "Church of the Holy Spirit",
        "PARISH NEWSLETTER",
        "Gospel Reflection",
        "In today's Gospel, Jesus calls us to be watchful and ready for his coming. "
        "He reminds us that we do not know the day or the hour.",
        "Mass Times",
        "Saturday 6.30pm (Vigil)",
        "Sunday 10am and 12 noon",
        "Mass will be celebrated this week by Fr John Doherty, our new curate.",
        "The collection for the parishioners' fund will be taken up next Sunday. Thank you.",
    ]


def test_ocrspace_reflow_dash_open_word_and_stray_letter():
    lines = [
        "It is a time to keep our lamps lit",
        "- to",
        "be people of hope.",
        "The Meaning of Advent p",
        "Advent comes from the",
        'Latin word adventus, which means "coming."',
        "St Andrew, Apostle",
        "- Rosary 7pm",
    ]
    assert cb.reflow_ocrspace_lines(lines) == [
        "It is a time to keep our lamps lit - to be people of hope.",
        "The Meaning of Advent",
        'Advent comes from the Latin word adventus, which means "coming."',
        "St Andrew, Apostle",
        "- Rosary 7pm",
    ]


def test_gemini_waits_out_a_per_minute_limit(monkeypatch):
    calls = {"n": 0}

    class Model:
        def generate_content(self, payload):
            calls["n"] += 1
            if calls["n"] < 3:
                raise RuntimeError("429 You exceeded your current quota. quota_metric: generate_content_free_tier_requests, PerMinutePerProjectPerModel-FreeTier")
            return "ok"

    slept = []
    monkeypatch.setattr(cb.time, "sleep", lambda s: slept.append(s))
    assert cb._gemini_generate_with_minute_retry(Model(), ["x"]) == "ok"
    assert calls["n"] == 3 and len(slept) == 2


def test_gemini_daily_limit_is_raised_and_switches_off(monkeypatch):
    class Model:
        def generate_content(self, payload):
            raise RuntimeError("429 You exceeded your current quota. GenerateRequestsPerDayPerProjectPerModel-FreeTier")

    monkeypatch.setattr(cb.time, "sleep", lambda s: None)
    with pytest.raises(RuntimeError) as err:
        cb._gemini_generate_with_minute_retry(Model(), ["x"])
    assert "daily quota used up" in str(err.value)
    assert cb._is_out_for_the_run(err.value)
