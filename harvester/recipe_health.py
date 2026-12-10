"""
recipe_health.py — Auto-flag recipes inactive from DNS site health (Phase 2).

Only marks recipes when site_health.json shows 2+ consecutive NXDOMAIN strikes.
Slow sites, HTTP-only sites, and transient errors are never auto-inactivated.
Manual ``skip`` / ``inactive`` flags on recipes are preserved.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from .site_health import DEFAULT_HEALTH_PATH, hostname_from_url, load_health, should_mark_inactive

PARISHES_DIR = Path(__file__).resolve().parent.parent / "parishes"


def _recipe_paths(parishes_dir: Path) -> list[Path]:
    recipes_dir = parishes_dir / "recipes"
    if not recipes_dir.is_dir():
        return []
    # Recipes live under parishes/recipes/<diocese>/<key>.json — must recurse
    # or this silently checks zero recipes (see 2026-07-30 audit).
    return sorted(recipes_dir.glob("**/*.json"))


def apply_dns_inactive_flags(
    *,
    parishes_dir: Path | None = None,
    health_path: Path = DEFAULT_HEALTH_PATH,
) -> dict[str, object]:
    """
    Set ``status: inactive`` on recipes whose parish has DNS-dead health.

    Returns summary with keys: checked, flagged, skipped_manual.
    """
    parishes_dir = parishes_dir or PARISHES_DIR
    health = load_health(health_path)
    parishes_health: dict = health.get("parishes") or {}

    checked = 0
    flagged: list[str] = []
    reactivated: list[str] = []
    skipped_manual: list[str] = []

    for recipe_path in _recipe_paths(parishes_dir):
        try:
            meta = json.loads(recipe_path.read_text(encoding="utf-8-sig"))
        except Exception:
            continue
        if not isinstance(meta, dict):
            continue

        key = str(meta.get("parish_key") or recipe_path.stem).strip()
        if not key:
            continue
        checked += 1

        status = str(meta.get("status", "")).lower()
        auto_inactive = status == "inactive" and meta.get("inactive_reason") == "dns_nxdomain_2_strike"
        if meta.get("skip") or (not auto_inactive and status in {"inactive", "dead_url", "needs_retraining"}):
            skipped_manual.append(key)
            continue

        health_entry = parishes_health.get(key)
        if not isinstance(health_entry, dict):
            continue

        # The record must identify the exact currently configured host.
        active_host = hostname_from_url(str(meta.get("start_url") or meta.get("url") or ""))
        checked_host = str(health_entry.get("hostname") or "").strip().lower()
        if not active_host or active_host != checked_host:
            continue

        if auto_inactive:
            if health_entry.get("last_result") == "ok" and health_entry.get("status") == "ok":
                meta.pop("status", None)
                meta.pop("inactive_reason", None)
                meta.pop("inactive_at", None)
                recipe_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                reactivated.append(key)
            continue

        if not should_mark_inactive(health_entry):
            continue

        meta["status"] = "inactive"
        meta["inactive_reason"] = "dns_nxdomain_2_strike"
        meta["inactive_at"] = (
            datetime.now(timezone.utc).replace(microsecond=0).isoformat()
        )
        recipe_path.write_text(
            json.dumps(meta, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        flagged.append(key)

    return {
        "checked": checked,
        "flagged": flagged,
        "reactivated": reactivated,
        "skipped_manual": skipped_manual,
    }
