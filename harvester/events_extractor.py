from __future__ import annotations

"""Extract dated community events from parish bulletin OCR text.

Uses the ai_router multi-provider fallback (Gemini → Groq → Mistral).
On AI failure returns ``[]`` and logs honestly — never invents events.

Output schema per event::

    {
        "title": str,
        "date_iso": "YYYY-MM-DD",
        "time_24h_or_null": "HH:MM" | null,
        "location_or_null": str | null,
        "description": str,
        "category": "mass"|"confession"|"meeting"|"fundraiser"|"sacrament"|"social"|"youth"|"other"
    }
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any

MAX_INPUT_CHARS = 12_000

_SOCIAL_KEYWORDS = (
    "bingo", "ceili", "céili", "dance", "raffle", "coffee morning", "fundraiser",
    "quiz night", "table quiz", "whist drive", "concert", "walk of hope",
    "car wash", "bring and buy", "jumble sale",
)

_EVENTS_PROMPT = (
    "From this Catholic parish bulletin text, extract every dated community event. "
    "Include social events (bingo, ceili/céili, dances, raffles, coffee mornings, fundraisers, quizzes) "
    "as well as masses and sacraments. "
    "Do NOT invent events. Do NOT translate Irish/Gaeilge to English — keep titles as printed. "
    "Return a JSON array. Each item: "
    '{"title", "date_iso", "time_24h_or_null", "location_or_null", "description", "category"}. '
    "Categories: mass, confession, meeting, fundraiser, sacrament, social, youth, other. "
    "Only include events with a real date (YYYY-MM-DD). "
    "Return [] if no events found. JSON only, no prose."
)

VALID_CATEGORIES = frozenset(
    {"mass", "confession", "meeting", "fundraiser", "sacrament", "social", "youth", "other"}
)


def _validate_date_iso(value: Any) -> bool:
    """Return True if *value* is a string parseable as YYYY-MM-DD."""
    if not isinstance(value, str):
        return False
    try:
        datetime.strptime(value.strip(), "%Y-%m-%d")
        return True
    except ValueError:
        return False


def _validate_event(item: Any) -> dict | None:
    """Return a cleaned event dict or None if the item is structurally invalid."""
    if not isinstance(item, dict):
        return None
    if not _validate_date_iso(item.get("date_iso")):
        return None
    title = str(item.get("title") or "").strip()
    if not title:
        return None
    category = str(item.get("category") or "other").strip().lower()
    if category not in VALID_CATEGORIES:
        category = "other"
    return {
        "title": title,
        "date_iso": item["date_iso"].strip(),
        "time_24h_or_null": item.get("time_24h_or_null") or None,
        "location_or_null": item.get("location_or_null") or None,
        "description": str(item.get("description") or "").strip(),
        "category": category,
    }


def _parse_events_json(raw: str) -> list[dict] | None:
    """Try to extract a JSON array from the AI response text.

    Also reads replies that are not a bare array (02/12/2026: 38 replies in
    one OCR run were dropped as "non-list"): ``{"events": [...]}`` objects,
    ``<think>`` blocks before the JSON, and arrays cut off mid-way when the
    reply hit its length limit (the complete events before the cut are kept).
    """
    import re

    text = re.sub(r"<think>.*?</think>", "", raw or "", flags=re.S | re.I).strip()
    # Strip markdown code fences if present
    if text.startswith("```"):
        lines = text.splitlines()
        text = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
    try:
        whole = json.loads(text)
    except (json.JSONDecodeError, ValueError):
        whole = None
    if isinstance(whole, list):
        return whole
    if isinstance(whole, dict):
        for key in ("events", "items", "data", "results"):
            if isinstance(whole.get(key), list):
                return whole[key]
        lists = [value for value in whole.values() if isinstance(value, list)]
        if len(lists) == 1:
            return lists[0]
        return [] if not whole else None
    # Find first '[' … last ']'
    start = text.find("[")
    if start == -1:
        return None
    end = text.rfind("]")
    if end > start:
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            pass
    # Cut off mid-array: keep every complete object before the cut.
    body = text[start:]
    cut = len(body)
    for _ in range(50):
        cut = body.rfind("}", 0, cut)
        if cut == -1:
            return None
        try:
            salvaged = json.loads(body[: cut + 1] + "]")
        except json.JSONDecodeError:
            continue
        return salvaged if isinstance(salvaged, list) else None
    return None


def extract_events(
    text: str,
    parish_name: str,
    parish_key: str,
    diocese: str,
    ai_router: Any = None,
) -> list[dict]:
    """Return events for callers that consume only the list."""
    return extract_events_with_status(text, parish_name, parish_key, diocese, ai_router)[0]


def extract_events_with_status(
    text: str, parish_name: str, parish_key: str, diocese: str, ai_router: Any = None,
) -> tuple[list[dict], str | None, str | None]:
    """Return validated events, the responding provider and any extraction error."""
    if os.getenv("PARISH_EVENTS_DISABLE", "").strip() == "1":
        print(f"[events_extractor] Skipped for {parish_key} — PARISH_EVENTS_DISABLE=1")
        return [], None, "extraction_disabled"

    if ai_router is None:
        from harvester import ai_router as _default_router  # lazy import

        ai_router = _default_router

    truncated = (text or "")[:MAX_INPUT_CHARS]
    keyword_hint = ""
    lower = truncated.lower()
    hits = [word for word in _SOCIAL_KEYWORDS if word in lower]
    if hits:
        keyword_hint = f"\nHint: bulletin mentions {', '.join(hits[:8])} — include matching dated events.\n"
    prompt = f"{_EVENTS_PROMPT}{keyword_hint}\n\nParish: {parish_name}\n\n{truncated}"

    try:
        raw_text, provider = ai_router.call_ai(prompt)
    except Exception as exc:  # noqa: BLE001
        print(f"[events_extractor] AI call raised unexpected error for {parish_key}: {exc}")
        return [], None, "provider_error"

    if raw_text is None:
        print(f"[events_extractor] AI unavailable for {parish_key} — returning []")
        return [], provider, "provider_unavailable"

    raw_items = _parse_events_json(raw_text)
    if not isinstance(raw_items, list):
        snippet = " ".join(str(raw_text).split())
        print(
            f"[events_extractor] AI ({provider}) returned non-list for {parish_key} — returning [] "
            f"(reply starts: {snippet[:120]!r}, ends: {snippet[-60:]!r})"
        )
        return [], provider, "invalid_response"

    valid: list[dict] = []
    dropped = 0
    for item in raw_items:
        cleaned = _validate_event(item)
        if cleaned is None:
            dropped += 1
        else:
            valid.append(cleaned)

    if dropped:
        print(f"[events_extractor] {parish_key}: dropped {dropped} invalid items (no parseable date_iso).")

    print(
        f"[events_extractor] {parish_key}: {len(valid)} event(s) extracted via {provider or 'unknown'}."
    )
    return valid, provider, "invalid_event_items" if dropped else None


def write_events_json(
    events: list[dict],
    parish_key: str,
    parish_name: str,
    diocese: str,
    bulletin_date: str,
    ai_provider: str | None,
    error: str | None,
    repo_root: Path,
    source_text_sha: str | None = None,
) -> None:
    """Write the events output file for a single parish."""
    from datetime import timezone

    generated_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    payload = {
        "generated_at": generated_at,
        "parish_key": parish_key,
        "parish_name": parish_name,
        "diocese": diocese,
        "source_bulletin_date": bulletin_date,
        "events": events,
        "ai_provider": ai_provider,
        "error": error,
    }
    if source_text_sha:
        payload["source_text_sha"] = source_text_sha
    out_path = events_json_path(repo_root, diocese, parish_key)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    import os
    import tempfile

    fd, tmp = tempfile.mkstemp(prefix=f"{parish_key}-", suffix=".tmp", dir=out_path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2)
            fh.write("\n")
        os.replace(tmp, out_path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


# Errors that say nothing about the bulletin, only that no AI answered.
PROVIDER_ERRORS = frozenset({"provider_unavailable", "provider_error"})


def events_json_path(repo_root: Path, diocese: str, parish_key: str) -> Path:
    return repo_root / "Bulletins" / "events" / diocese / f"{parish_key}.json"


def source_text_sha(text: str) -> str:
    import hashlib

    return hashlib.sha256((text or "")[:MAX_INPUT_CHARS].encode("utf-8")).hexdigest()


def load_saved_events(repo_root: Path, diocese: str, parish_key: str) -> dict | None:
    try:
        data = json.loads(events_json_path(repo_root, diocese, parish_key).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def reusable_saved_events(saved: dict | None, bulletin_date: str, text_sha: str) -> bool:
    """Saved events were read from exactly this week's text: no AI call needed."""
    return bool(
        saved
        and saved.get("source_bulletin_date") == bulletin_date
        and saved.get("source_text_sha") == text_sha
        and not saved.get("error")
        and isinstance(saved.get("events"), list)
    )


def keep_saved_events_on_outage(saved: dict | None, bulletin_date: str, error: str | None) -> bool:
    """No AI answered this time, but this week's events were read earlier.

    01–02/12/2026: OCR re-runs hit Gemini's daily limit and replaced good
    event lists with ``[]`` + "provider_unavailable". Keep the good list.
    """
    return bool(
        error in PROVIDER_ERRORS
        and saved
        and saved.get("source_bulletin_date") == bulletin_date
        and not saved.get("error")
        and saved.get("events")
    )
