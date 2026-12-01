from __future__ import annotations

"""Multi-provider AI router — Gemini Flash → Groq Llama → Mistral.

All providers are FREE tier only.  No paid dependencies.

Usage::

    from harvester.ai_router import call_ai

    text, provider = call_ai("Your prompt here")
    if text is None:
        # all providers failed or no keys configured
        ...

Returns ``(response_text, provider_name)`` on success,
or ``(None, None)`` when every provider is unavailable or fails.
"""

import json
import os
from urllib import error, request

from .logger import get_logger

logger = get_logger(__name__)

TIMEOUT_SECONDS = 30

# ---------------------------------------------------------------------------
# Gemini — model list shared with OCR (harvester/gemini_models.py).
# gemini-1.5-flash answered 404 on every call (seen 23/11–01/12/2026).
# ---------------------------------------------------------------------------
GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "{model}:generateContent?key={api_key}"
)

# ---------------------------------------------------------------------------
# Groq (free tier — LLaMA 3.3 70B, 30 req/min)
# ---------------------------------------------------------------------------
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.3-70b-versatile"

# ---------------------------------------------------------------------------
# Mistral (free tier — rate limited ~1 req/sec)
# ---------------------------------------------------------------------------
MISTRAL_URL = "https://api.mistral.ai/v1/chat/completions"
MISTRAL_MODEL = "mistral-small"


_GEMINI_WORKING: str | None = None
_GEMINI_CALLS = 0


def _gemini_call_cap() -> int:
    """Gemini text calls allowed per process (env AI_ROUTER_GEMINI_MAX, default 40)."""
    try:
        return max(0, int(os.getenv("AI_ROUTER_GEMINI_MAX", "40")))
    except ValueError:
        return 40


def _gemini(prompt: str, api_key: str) -> str | None:
    global _GEMINI_WORKING
    from harvester.gemini_models import gemini_models, is_model_missing_error

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.1},
    }
    for model in ([_GEMINI_WORKING] if _GEMINI_WORKING else gemini_models()):
        req = request.Request(
            GEMINI_URL.format(model=model, api_key=api_key),
            data=json.dumps(payload).encode("utf-8"),
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            with request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            _GEMINI_WORKING = model
            return body["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as exc:  # noqa: BLE001
            if is_model_missing_error(exc) and not _GEMINI_WORKING:
                continue
            logger.warning("Gemini AI provider failed (%s): %s", model, exc)
            return None
    logger.warning("Gemini AI provider failed: no model in the list answered")
    return None


def _openai_compat(prompt: str, api_key: str, url: str, model: str, label: str) -> str | None:
    """Shared helper for Groq and Mistral (both use OpenAI-compatible API)."""
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.1,
    }
    req = request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            # Groq's edge answers 403 to the default "Python-urllib" agent
            # (every call on 01/12/2026); a normal agent string is accepted.
            "User-Agent": "parishpress-harvester/1.0 (+https://www.parishpress.ie/)",
        },
    )
    try:
        with request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        return body["choices"][0]["message"]["content"]
    except Exception as exc:  # noqa: BLE001
        logger.warning("%s AI provider failed: %s", label, exc)
        return None


def call_ai(prompt: str) -> tuple[str | None, str | None]:
    """Try AI providers in priority order.

    Returns ``(response_text, provider_name)`` or ``(None, None)`` if every
    provider is unavailable or errors out.  Never raises.
    """
    # Text jobs (events, summaries) go to Groq first and use Gemini only a
    # little: Gemini Flash-Lite's free 500 requests/day are needed for OCR
    # of scanned pages. 01/12/2026 Dublin OCR run: 276 events calls +
    # 150 OCR calls went to Gemini in one diocese.
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    if groq_key:
        result = _openai_compat(prompt, groq_key, GROQ_URL, GROQ_MODEL, "Groq")
        if result is not None:
            return result, "groq"

    global _GEMINI_CALLS
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    if gemini_key and _GEMINI_CALLS < _gemini_call_cap():
        _GEMINI_CALLS += 1
        result = _gemini(prompt, gemini_key)
        if result is not None:
            return result, "gemini"

    mistral_key = os.getenv("MISTRAL_API_KEY", "").strip()
    if mistral_key:
        result = _openai_compat(prompt, mistral_key, MISTRAL_URL, MISTRAL_MODEL, "Mistral")
        if result is not None:
            return result, "mistral"

    logger.error("No AI provider available (no API keys set or all failed)")
    return None, None
