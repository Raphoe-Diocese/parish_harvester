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
# Tried in order. 02/12/2026: every events call got "HTTP Error 404" from
# llama-3.3-70b-versatile, so all ~1,300 parishes fell through to Gemini and
# used up its free daily OCR allowance. Override with GROQ_TEXT_MODELS.
GROQ_TEXT_MODELS = (
    GROQ_MODEL,
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "llama-3.1-8b-instant",
    # qwen/qwen3.8-27b left out on purpose (03/12/2026): it is the OCR
    # vision model, and events text used up its 200,000 daily tokens
    # before the scanned pages were read.
)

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


_GROQ_WORKING: str | None = None
_GROQ_DEAD = False
_GROQ_MISSING: set[str] = set()
_GROQ_NEXT = 0
_GROQ_RESTING_UNTIL = 0.0
# When every Groq model is at its per-minute limit, leave Groq alone this long.
GROQ_REST_SECONDS = 20.0


def _groq_text_models() -> list[str]:
    raw = (os.getenv("GROQ_TEXT_MODELS") or "").strip()
    if raw:
        return [m.strip() for m in raw.split(",") if m.strip()]
    return list(GROQ_TEXT_MODELS)


def _groq(prompt: str, api_key: str) -> str | None:
    """Groq across a list of free models.

    - A retired model (404) is dropped for the rest of the run.
    - A busy model (429, per-minute limit) hands the call to the next model:
      each free Groq model has its own per-minute allowance, so spreading
      calls gets far more events read than one model (02/12/2026: 19 of 20
      calls to gpt-oss-120b in Kerry were 429 and fell through to Gemini).
    - When every model is busy, Groq rests for GROQ_REST_SECONDS.
    - When every model is missing, Groq is off for the rest of the process.
    """
    global _GROQ_WORKING, _GROQ_DEAD, _GROQ_NEXT, _GROQ_RESTING_UNTIL
    import time

    if _GROQ_DEAD or time.monotonic() < _GROQ_RESTING_UNTIL:
        return None
    models = [m for m in _groq_text_models() if m not in _GROQ_MISSING]
    first = _GROQ_NEXT % len(models) if models else 0
    busy = 0
    for step in range(len(models)):
        position = (first + step) % len(models)
        model = models[position]
        result, status = _openai_compat_status(prompt, api_key, GROQ_URL, model, "Groq")
        if result is not None:
            _GROQ_WORKING = model
            _GROQ_NEXT = position
            return result
        if status == "missing":
            _GROQ_MISSING.add(model)
        elif status == "busy":
            busy += 1
    alive = [m for m in _groq_text_models() if m not in _GROQ_MISSING]
    if not alive:
        logger.warning("Groq AI provider: no model in the list exists — Groq off for this run")
        _GROQ_DEAD = True
    elif busy == len(models):
        _GROQ_RESTING_UNTIL = time.monotonic() + GROQ_REST_SECONDS
    _GROQ_NEXT = first + 1
    return None


def _openai_compat_status(
    prompt: str, api_key: str, url: str, model: str, label: str
) -> tuple[str | None, bool]:
    """Like :func:`_openai_compat`; status is ok, missing (404), busy (429) or error."""
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.1,
    }
    if model.startswith("openai/gpt-oss"):
        # Reasoning models spent their whole reply on hidden reasoning and
        # answered "" for long bulletins (02/12/2026: dromahair, clara, …).
        payload["reasoning_effort"] = "low"
    req = request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "parishpress-harvester/1.0 (+https://www.parishpress.ie/)",
        },
    )
    try:
        with request.urlopen(req, timeout=TIMEOUT_SECONDS) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        content = body["choices"][0]["message"]["content"]
        if isinstance(content, str):
            import re

            content = re.sub(r"<think>.*?</think>", "", content, flags=re.S | re.I).strip()
        if not content:
            # An empty answer is a failure, not "no events": try another model.
            logger.warning("%s AI provider (%s) answered with empty text", label, model)
            return None, "error"
        return content, "ok"
    except error.HTTPError as exc:
        missing = exc.code == 404
        if not missing and exc.code == 400:
            try:
                detail = exc.read().decode("utf-8", "replace").lower()
            except Exception:  # noqa: BLE001
                detail = ""
            missing = "model" in detail and ("not found" in detail or "decommissioned" in detail or "does not exist" in detail)
        logger.warning("%s AI provider failed (%s): %s", label, model, exc)
        if missing:
            return None, "missing"
        return None, "busy" if exc.code == 429 else "error"
    except Exception as exc:  # noqa: BLE001
        logger.warning("%s AI provider failed (%s): %s", label, model, exc)
        return None, "error"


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
        result = _groq(prompt, groq_key)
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
