"""Groq's free allowance: a model used up for the day is dropped; a busy minute is not (Frank 27/12/2026)."""
from email.message import Message
from urllib import error

from harvester import ai_router as ar


def _refuse(wait):
    def opener(req, timeout=0):
        headers = Message()
        headers["retry-after"] = wait
        raise error.HTTPError(req.full_url, 429, "Too Many Requests", headers, None)

    return opener


def test_a_long_wait_drops_the_model_and_a_short_one_does_not(monkeypatch):
    for wait, status in (("5", "busy"), ("3600", "spent")):
        monkeypatch.setattr(ar.request, "urlopen", _refuse(wait))
        assert ar._openai_compat_status("p", "k", ar.GROQ_URL, ar.GROQ_MODEL, "Groq") == (None, status)


def test_only_the_models_the_free_plan_still_has_are_asked():
    assert ar.GROQ_TEXT_MODELS == ("openai/gpt-oss-120b", "openai/gpt-oss-20b")
