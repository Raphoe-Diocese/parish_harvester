"""Which Gemini models to try, in order — one list for OCR and the AI router.

Checked 01/12/2026: free Gemini Flash is down to 20 requests a day, while
Flash-Lite keeps 500 a day. ``gemini-2.5-flash`` (OCR) hit 429 quota errors
every run and ``gemini-1.5-flash`` (AI router) answers 404 (model gone).
Google renames models often, so try a short list and use the first that
answers; a 404 / "not found" moves to the next name.

Override with ``GEMINI_MODELS="model-a,model-b"`` (repo variable or env).
"""
from __future__ import annotations

import os

DEFAULT_GEMINI_MODELS = (
    "gemini-flash-lite-latest",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash-lite",
)


def gemini_models() -> list[str]:
    raw = os.environ.get("GEMINI_MODELS", "").strip()
    if raw:
        return [m.strip() for m in raw.split(",") if m.strip()]
    return list(DEFAULT_GEMINI_MODELS)


def is_model_missing_error(exc_or_text) -> bool:
    text = str(exc_or_text).lower()
    return (
        "404" in text
        or "not found" in text
        or "notfound" in type(exc_or_text).__name__.lower()
        or "is not supported" in text
    )
