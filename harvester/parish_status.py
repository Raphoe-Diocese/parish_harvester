"""
parish_status.py — Single source of truth for parish harvest health.

Builds parishes/parish_status.json from report.json, evidence files,
consecutive failures, and recipe metadata. The extension Problems tab reads
this file instead of merging report + localStorage.
"""
from __future__ import annotations

import json
import re
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import BULLETINS_DIR, CURRENT_DIR, PARISHES_DIR, REPORT_JSON
from .fetcher import parse_evidence_file
from .parish_aliases import DRIVE_FOLDER_LISTING_ERROR, is_drive_folder_listing
from .report import _load_recipe_meta_for_key, _recipe_is_inactive

SCHEMA_VERSION = 1
PARISH_STATUS_PATH = PARISHES_DIR / "parish_status.json"

_DIOCESE_LABELS: dict[str, str] = {
    "achonry_diocese": "Achonry Diocese",
    "ardagh_diocese": "Ardagh and Clonmacnoise Diocese",
    "armagh_diocese": "Armagh Diocese",
    "cashel_and_emly_diocese": "Cashel and Emly Diocese",
    "clogher_diocese": "Clogher Diocese",
    "cloyne_diocese": "Cloyne Diocese",
    "cork_and_ross": "Cork and Ross Diocese",
    "derry_diocese": "Derry Diocese",
    "down_and_connor": "Down & Connor Diocese",
    "dromore_diocese": "Dromore Diocese",
    "dublin_diocese": "Dublin Archdiocese",
    "elphin_diocese": "Elphin Diocese",
    "ferns_diocese": "Ferns Diocese",
    "galway_diocese": "Galway, Kilmacduagh and Kilfenora Diocese",
    "kerry_diocese": "Kerry Diocese",
    "kildare_and_leighlin_diocese": "Kildare and Leighlin Diocese",
    "killala_diocese": "Killala Diocese",
    "killaloe_diocese": "Killaloe Diocese",
    "kilmore_diocese": "Kilmore Diocese",
    "limerick_diocese": "Limerick Diocese",
    "clonfert_diocese": "Clonfert Diocese",
    "meath_diocese": "Meath Diocese",
    "ossory_diocese": "Ossory Diocese",
    "raphoe_diocese": "Raphoe Diocese",
    "tuam_diocese": "Tuam Archdiocese",
    "waterford_and_lismore_diocese": "Waterford and Lismore Diocese",
}

_RECIPE_FOLDER_DIOCESE: dict[str, str] = {
    "achonry": "Achonry Diocese",
    "ardagh": "Ardagh and Clonmacnoise Diocese",
    "armagh": "Armagh Diocese",
    "cashel_and_emly": "Cashel and Emly Diocese",
    "clogher": "Clogher Diocese",
    "cloyne": "Cloyne Diocese",
    "cork_and_ross": "Cork and Ross Diocese",
    "derry": "Derry Diocese",
    "down_and_connor": "Down & Connor Diocese",
    "dromore": "Dromore Diocese",
    "dublin": "Dublin Archdiocese",
    "elphin": "Elphin Diocese",
    "ferns": "Ferns Diocese",
    "galway": "Galway, Kilmacduagh and Kilfenora Diocese",
    "kerry": "Kerry Diocese",
    "kildare_and_leighlin": "Kildare and Leighlin Diocese",
    "killala": "Killala Diocese",
    "killaloe": "Killaloe Diocese",
    "kilmore": "Kilmore Diocese",
    "limerick": "Limerick Diocese",
    "clonfert": "Clonfert Diocese",
    "meath": "Meath Diocese",
    "ossory": "Ossory Diocese",
    "raphoe": "Raphoe Diocese",
    "tuam": "Tuam Archdiocese",
    "waterford_and_lismore": "Waterford and Lismore Diocese",
}

NO_EVIDENCE_ERROR = (
    "Recipe on GitHub but no evidence-file row — harvest never sees this parish."
)
MISSING_REPORT_ROW_ERROR = (
    "Evidence row exists but this week's harvest report has no row for this "
    "parish — the report was rebuilt without it. The next harvest re-checks it."
)
SHARED_BULLETIN_ERROR = (
    "Shares the bulletin of {canonical} — harvested once under that key."
)


def _recipe_harvest_note(recipe_meta: dict | None) -> str:
    if not isinstance(recipe_meta, dict):
        return ""
    return str(recipe_meta.get("harvest_note") or "").strip()


def _with_harvest_note(
    diagnosis: dict | None,
    recipe_meta: dict | None,
    error_text: str = "",
) -> tuple[dict | None, str]:
    """Copy recipe harvest_note into diagnosis and the visible error line."""
    note = _recipe_harvest_note(recipe_meta)
    if not note:
        return diagnosis, error_text
    diag = dict(diagnosis) if isinstance(diagnosis, dict) else {}
    diag["harvest_note"] = note
    visible = f"{note} {error_text}".strip() if error_text else note
    return diag, visible

_HEADER_RE = re.compile(r"^#\s*-{2,}\s*(.+?)\s*-{2,}\s*$", re.IGNORECASE)


def _diocese_label(stem: str) -> str:
    key = stem.removesuffix("_bulletin_urls")
    return _DIOCESE_LABELS.get(key, key.replace("_", " ").title())


def _load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return default


def _parse_disabled_keys(parishes_dir: Path) -> set[str]:
    """Return parish keys marked DISABLED in evidence files."""
    disabled: set[str] = set()
    for path in sorted(parishes_dir.glob("*_bulletin_urls.txt")):
        diocese_stem = path.stem.replace("_bulletin_urls", "")
        cur_name: str | None = None
        cur_key: str | None = None
        is_disabled = False

        for raw_line in path.read_text(encoding="utf-8-sig").splitlines():
            line = raw_line.strip()
            header = _HEADER_RE.match(line)
            if header:
                if cur_name and is_disabled and cur_key:
                    disabled.add(cur_key)
                cur_name = header.group(1).strip()
                cur_key = None
                is_disabled = False
                continue
            if not cur_name:
                continue
            if line.startswith("#"):
                ll = line.lower()
                if ll.startswith("# key:"):
                    cur_key = line.split(":", 1)[1].strip()
                elif re.match(r"^#\s*disabled", ll):
                    is_disabled = True
                continue
            if line.startswith("http") and not cur_key:
                from .fetcher import _url_to_key

                cur_key = _url_to_key(line, cur_name)

        if cur_name and is_disabled and cur_key:
            disabled.add(cur_key)
    return disabled


def _failure_category(error_text: str, diagnosis: dict | None = None) -> str:
    text = str(error_text or "")
    diag = diagnosis if isinstance(diagnosis, dict) else {}
    if re.search(r"Stale bulletin rejected", text, re.I):
        return "bulletin too old (recipe worked)"
    if re.search(r"blocking automated access", text, re.I):
        return "site blocking automated access"
    if re.search(r"Recipe for .* is outdated", text, re.I):
        return "recipe outdated"
    if re.search(r"admin/non-bulletin|not a weekly bulletin", text, re.I):
        return "no recipe — wrong scrape" if diag.get("step_count") == 0 else "wrong file scraped"
    if re.search(r"Recipe replay failed", text, re.I):
        return "recipe replay failed"
    if re.search(r"needs_retraining|marked for manual|recipe_blocked", text, re.I):
        return "recipe blocked"
    if diag.get("step_count") == 0:
        return "no recipe on GitHub"
    if re.search(r"getaddrinfo|Name or service not known|ENOTFOUND|Could not resolve host", text, re.I):
        return "dns"
    if re.search(r"SSL|certificate", text, re.I):
        return "ssl"
    if re.search(r"timeout|Timeout|TimeoutError", text, re.I):
        return "timeout"
    if re.search(r"Recipe download step did not find|Recipe finished without downloading", text, re.I):
        return "recipe_drift"
    if re.search(r"no PDF|html_link", text, re.I):
        return "no_pdf"
    return "other"


def _row_last_tested_at(
    item: dict,
    *,
    generated_at: str,
    previous_row: dict | None = None,
) -> str:
    """Stamp this harvest (or this parish's Send & test), never another parish's patch.

    ``report.last_patched_at`` is one parish's rebuild time. Using it as a
    fallback made 158 rows share Castleblayney's stamp (GAMEPLAN H4) so the
    Trainer treated a neighbour's finish as this parish's result.
    """
    item_ts = str(item.get("last_tested_at") or "").strip()
    if item_ts:
        return item_ts
    prev_ts = str((previous_row or {}).get("last_tested_at") or "").strip()
    if prev_ts:
        return prev_ts
    return generated_at


_BULLETIN_DATE_IN_ERROR_RE = re.compile(r"bulletin date (\d{4}-\d{2}-\d{2})")


def _row_bulletin_dates(item: dict) -> tuple[str | None, str | None]:
    """Record a proved bulletin date. Return (ISO, DD/MM/YYYY) or (None, None).

    Never invent a Sunday. Read the report field, diagnosis, stale-error text,
    then the URL — in that order.
    """
    iso = str(item.get("bulletin_date") or "").strip()
    if iso == "unknown":
        iso = ""
    if not iso:
        diagnosis = item.get("diagnosis")
        if isinstance(diagnosis, dict):
            iso = str(diagnosis.get("bulletin_date") or "").strip()
            if iso == "unknown":
                iso = ""
    if not iso:
        blob = " ".join(
            str(item.get(k) or "") for k in ("error", "reason")
        )
        match = _BULLETIN_DATE_IN_ERROR_RE.search(blob)
        if match:
            iso = match.group(1)
    if not iso:
        url = str(item.get("url") or item.get("start_url") or "")
        if url:
            from .bulletin_freshness import extract_bulletin_date

            extracted = extract_bulletin_date(url)
            if extracted is not None:
                iso = extracted.isoformat()
    if not iso:
        return None, None
    from .utils import format_uk_date

    return iso, format_uk_date(iso)


def _row_file_bytes(item: dict, key: str) -> int | None:
    """PDF size for an ok row: report file_bytes, else the file on disk."""
    raw = item.get("file_bytes")
    if raw is not None and raw != "":
        try:
            value = int(raw)
            if value >= 0:
                return value
        except (TypeError, ValueError):
            pass
    file_name = str(item.get("file") or f"{key}.pdf").strip() or f"{key}.pdf"
    for candidate in (
        CURRENT_DIR / file_name,
        CURRENT_DIR / f"{key}.pdf",
        BULLETINS_DIR / f"{key}.pdf",
    ):
        try:
            if candidate.is_file():
                return int(candidate.stat().st_size)
        except OSError:
            continue
    return None


def _outcome_from_report_item(section: str, item: dict) -> str:
    if section == "downloaded":
        return "ok"
    if section == "stale_rejected":
        return "stale"
    if section == "html_links":
        return "html_only"
    if section == "skipped":
        return "skipped"
    error = str(item.get("error") or "")
    if re.search(r"Stale bulletin rejected", error, re.I):
        return "stale"
    return "failed"


def _iter_recipe_files(parishes_dir: Path) -> list[tuple[str, dict, str]]:
    """Return (parish_key, recipe dict, diocese label) for each recipe JSON."""
    recipes_dir = parishes_dir / "recipes"
    if not recipes_dir.is_dir():
        return []
    found: list[tuple[str, dict, str]] = []
    for path in sorted(recipes_dir.glob("*/*.json")):
        data = _load_json(path, {})
        if not isinstance(data, dict):
            continue
        key = str(data.get("parish_key") or path.stem).strip()
        if not key:
            continue
        folder = path.parent.name
        diocese = _RECIPE_FOLDER_DIOCESE.get(folder, "")
        found.append((key, data, diocese))
    return found


def _build_parish_index(parishes_dir: Path) -> dict[str, dict[str, str]]:
    """Map parish key → {display_name, diocese}."""
    index: dict[str, dict[str, str]] = {}
    for path in sorted(parishes_dir.glob("*_bulletin_urls.txt")):
        diocese_stem = path.stem.replace("_bulletin_urls", "")
        label = _diocese_label(path.stem)
        try:
            entries = parse_evidence_file(diocese_stem, parishes_dir)
        except FileNotFoundError:
            continue
        for entry in entries:
            index[entry.key] = {
                "display_name": entry.display_name,
                "diocese": label,
            }
    return index


def _first_seen_field(evidence: dict, previous: dict) -> dict:
    """``last_pdf_first_seen``: the day we first saw this exact file (07/12/2026).

    Kilbarron posted its 06/12 paper on Friday 04/12; a late pickup for the
    29/11 week saved it as that week's file, and Sunday's harvest then refused
    it as "unchanged from last week". Knowing when the file first appeared
    lets the freshness check tell an early next issue from a stale leftover.
    """
    digest = str(evidence.get("last_pdf_sha256") or "")
    if not digest:
        return {}
    if digest == str(previous.get("last_pdf_sha256") or ""):
        seen = str(previous.get("last_pdf_first_seen") or "")
    else:
        seen = str(evidence.get("last_pdf_first_seen") or "") or (
            datetime.now(timezone.utc).date().isoformat()
        )
    return {"last_pdf_first_seen": seen[:10]} if seen else {}


def build_parish_status(
    report: dict,
    *,
    parishes_dir: Path | None = None,
    consecutive_failures: dict | None = None,
    disabled_keys: set[str] | None = None,
    previous_status: dict | None = None,
) -> dict:
    """
    Merge report buckets into one parish_status.json document.

    Re-apply the same quality gate used by the harvest and mega stitch. Older
    reports and partial parish patches may still contain false successful
    directory prints, future-week files or diocesan admin documents. The
    extension must never call those rows "ok" simply because the report has
    not yet been rebuilt by a full harvest. Keep the caller\'s report intact.
    """
    from .report_quality import (
        reject_directory_downloads,
        reject_duplicate_page_renders,
        reject_future_dated_downloads,
        reject_known_diocesan_admin_downloads,
    )

    report = deepcopy(report)
    reject_directory_downloads(report)
    reject_future_dated_downloads(report)
    reject_known_diocesan_admin_downloads(report)
    reject_duplicate_page_renders(report)

    parishes_dir = parishes_dir or PARISHES_DIR
    consecutive_failures = consecutive_failures or _load_json(
        parishes_dir / "consecutive_failures.json", {}
    )
    disabled_keys = disabled_keys if disabled_keys is not None else _parse_disabled_keys(parishes_dir)
    parish_index = _build_parish_index(parishes_dir)
    previous_parishes = (
        previous_status.get("parishes")
        if isinstance(previous_status, dict) and isinstance(previous_status.get("parishes"), dict)
        else {}
    )

    target_date = str(report.get("target_date") or "")
    generated_at = str(report.get("generated_at") or "").strip() or (
        datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    )
    parishes: dict[str, dict] = {}

    def _upsert(key: str, payload: dict) -> None:
        key = key.strip()
        if not key:
            return
        meta = parish_index.get(key, {})
        existing = parishes.get(key, {})
        merged = {
            **existing,
            **payload,
            "display_name": payload.get("display_name") or meta.get("display_name") or key,
            "diocese": payload.get("diocese") or meta.get("diocese") or "",
        }
        parishes[key] = merged

    downloaded_keys = {
        str(item.get("parish") or "").strip()
        for item in (report.get("downloaded") or [])
        if isinstance(item, dict) and item.get("parish")
    }

    for section in ("downloaded", "stale_rejected", "failed", "html_links", "skipped"):
        for item in report.get(section) or []:
            if not isinstance(item, dict):
                continue
            key = str(item.get("parish") or "").strip()
            if not key:
                continue
            outcome = _outcome_from_report_item(section, item)
            error_text = str(item.get("error") or item.get("reason") or "")
            row_url = str(item.get("url") or item.get("start_url") or "")
            if outcome == "ok" and is_drive_folder_listing(row_url):
                outcome = "failed"
                error_text = DRIVE_FOLDER_LISTING_ERROR
                downloaded_keys.discard(key)
            diagnosis = item.get("diagnosis") if isinstance(item.get("diagnosis"), dict) else None
            category = _failure_category(error_text, diagnosis)
            if outcome == "html_only":
                category = "no_pdf"
            elif outcome == "ok":
                category = "ok"

            actionable = (
                key not in downloaded_keys
                and key not in disabled_keys
                and outcome in {"failed", "stale", "html_only"}
            )
            recipe_meta = _load_recipe_meta_for_key(key, parishes_dir)
            if _recipe_is_inactive(recipe_meta):
                actionable = False
                if outcome == "failed":
                    outcome = "skipped"

            diagnosis, error_text = _with_harvest_note(diagnosis, recipe_meta, error_text)
            bulletin_date, bulletin_date_uk = _row_bulletin_dates(item)
            prev_row = previous_parishes.get(key)
            slice_missing = (
                outcome == "ok"
                and isinstance(prev_row, dict)
                and bool(prev_row.get("slice_missing"))
            )
            file_bytes = _row_file_bytes(item, key) if outcome == "ok" else None
            previous_pdf = prev_row if isinstance(prev_row, dict) else {}
            pdf_evidence = item if outcome == "ok" and item.get("last_pdf_sha256") else previous_pdf
            # Persist the actual downloaded file fingerprint even when the
            # report row omitted it. Permanent bulletin URLs may keep both
            # their name and size while their bytes change each week.
            if outcome == "ok" and not item.get("last_pdf_sha256"):
                from .bulletin_freshness import pdf_sha256

                file_name = str(item.get("file") or f"{key}.pdf").strip() or f"{key}.pdf"
                for candidate in (
                    CURRENT_DIR / file_name,
                    CURRENT_DIR / f"{key}.pdf",
                    BULLETINS_DIR / f"{key}.pdf",
                ):
                    if candidate.is_file():
                        digest = pdf_sha256(candidate)
                        if digest:
                            pdf_evidence = {**previous_pdf, "last_pdf_sha256": digest}
                        break
            _upsert(
                key,
                {
                    "outcome": outcome,
                    "category": category,
                    "error": error_text or None,
                    "slice_missing": slice_missing,
                    "url": row_url,
                    "bulletin_date": bulletin_date,
                    "bulletin_date_uk": bulletin_date_uk,
                    "last_tested_at": _row_last_tested_at(
                        item,
                        generated_at=generated_at,
                        previous_row=previous_parishes.get(key),
                    ),
                    "consecutive_failures": int(consecutive_failures.get(key) or 0),
                    "diagnosis": diagnosis,
                    "actionable": actionable,
                    "display_name": str(
                        item.get("display_name")
                        or parish_index.get(key, {}).get("display_name")
                        or key
                    ),
                    "diocese": parish_index.get(key, {}).get("diocese") or "",
                    "recipe_steps": (
                        diagnosis.get("step_count")
                        if isinstance(diagnosis, dict) and diagnosis.get("step_count") is not None
                        else (len(recipe_meta.get("steps") or []) if recipe_meta else None)
                    ),
                    **({"file_bytes": file_bytes} if file_bytes is not None else {}),
                    **(
                        {"gate_would_hold": item["gate_would_hold"]}
                        if outcome == "ok" and isinstance(item.get("gate_would_hold"), dict)
                        else {}
                    ),
                    **(
                        {"kept_current": item["kept_current"]}
                        if outcome == "ok" and isinstance(item.get("kept_current"), dict)
                        else {}
                    ),
                    **{
                        field: pdf_evidence[field]
                        for field in ("last_pdf_sha256", "last_pdf_text_sha256", "last_pdf_week")
                        if pdf_evidence.get(field)
                    },
                    **_first_seen_field(pdf_evidence, previous_pdf),
                },
            )

    for key in disabled_keys:
        meta = parish_index.get(key, {})
        _upsert(
            key,
            {
                "outcome": "disabled",
                "category": "disabled",
                "actionable": False,
                "consecutive_failures": int(consecutive_failures.get(key) or 0),
                "display_name": meta.get("display_name") or key,
                "diocese": meta.get("diocese") or "",
                "last_tested_at": _row_last_tested_at(
                    {},
                    generated_at=generated_at,
                    previous_row=previous_parishes.get(key),
                ),
            },
        )

    from .parish_aliases import ALIAS_TO_CANONICAL

    for key, meta, diocese in _iter_recipe_files(parishes_dir):
        if key in parishes or _recipe_is_inactive(meta):
            continue
        canonical = ALIAS_TO_CANONICAL.get(key)
        if canonical and canonical != key:
            # Grange Park / Moone / Kilmacrenan print one bulletin with a
            # neighbour. The report keeps them only in shared coverage, so they
            # are not missing evidence and not work for the Problems tab.
            detail = SHARED_BULLETIN_ERROR.format(canonical=canonical)
            _upsert(
                key,
                {
                    "outcome": "skipped",
                    "category": "skipped",
                    "error": detail,
                    "url": str(meta.get("start_url") or ""),
                    "bulletin_date": None,
                    "bulletin_date_uk": None,
                    "last_tested_at": generated_at,
                    "consecutive_failures": int(consecutive_failures.get(key) or 0),
                    "diagnosis": {
                        "reason": "shared_bulletin",
                        "detail": detail,
                        "shared_with": canonical,
                    },
                    "actionable": False,
                    "display_name": str(meta.get("display_name") or key),
                    "diocese": diocese,
                    "recipe_steps": len(meta.get("steps") or []),
                },
            )
            continue
        # Arklow 01/12/2026: the evidence row was fine but an older report
        # copy had dropped its row. Say what actually happened.
        missing_error = MISSING_REPORT_ROW_ERROR if key in parish_index else NO_EVIDENCE_ERROR
        diagnosis, error_text = _with_harvest_note(
            {
                "reason": "missing_report_row" if key in parish_index else "no_evidence",
                "detail": missing_error,
            },
            meta,
            missing_error,
        )
        _upsert(
            key,
            {
                "outcome": "no_evidence",
                "category": "no_evidence",
                "error": error_text or missing_error,
                "url": str(meta.get("start_url") or ""),
                "bulletin_date": None,
                "bulletin_date_uk": None,
                "last_tested_at": generated_at,
                "consecutive_failures": int(consecutive_failures.get(key) or 0),
                "diagnosis": diagnosis,
                "actionable": True,
                "display_name": str(meta.get("display_name") or key),
                "diocese": diocese,
                "recipe_steps": len(meta.get("steps") or []),
            },
        )

    _apply_needs_frank(parishes, parishes_dir)
    actionable_keys = sorted(
        key for key, row in parishes.items() if row.get("actionable") is True
    )
    kept_current_keys = sorted(
        key for key, row in parishes.items() if isinstance(row.get("kept_current"), dict)
    )
    gate_held_keys = _gate_held_keys(parishes)
    summary = {
        "total": len(parishes),
        "ok": sum(1 for row in parishes.values() if row.get("outcome") == "ok"),
        "actionable": len(actionable_keys),
        "disabled": sum(1 for row in parishes.values() if row.get("outcome") == "disabled"),
    }

    return {
        "schema_version": SCHEMA_VERSION,
        "target_date": target_date,
        "generated_at": generated_at,
        "last_patched_at": report.get("last_patched_at"),
        "summary": summary,
        "parishes": parishes,
        "actionable_keys": actionable_keys,
        # Parishes whose newer file was refused by harvester/current_guard.py
        # (older, undated or not a newsletter) so the current-week file stayed.
        "kept_current_keys": kept_current_keys,
        # Parishes whose new file failed a proof in harvester/gate.py and was held;
        # the reasons are in each row's diagnosis["gate_held"].
        "gate_held_keys": gate_held_keys,
    }


def _gate_held_keys(parishes: dict) -> list[str]:
    return sorted(
        key for key, row in parishes.items()
        if isinstance(row, dict) and isinstance(row.get("diagnosis"), dict) and isinstance(row["diagnosis"].get("gate_held"), dict)
    )


def load_needs_frank(parishes_dir: Path) -> dict[str, str] | None:
    """Frank's Problems list (06/12/2026): parishes Claude is genuinely stuck on.

    Frank: "just put on the really hard to find ones ... the ones that you personally
    are banging your head up against the wall" — not stale ones a volunteer will update.
    `parishes/needs_frank.json` = {"parishes": {key: "why Claude is stuck"}}. When the
    file exists, ONLY those parishes are actionable (and only while not ok this week).
    When it is missing, the old rule applies.
    """
    data = _load_json(parishes_dir / "needs_frank.json", None)
    if not isinstance(data, dict) or not isinstance(data.get("parishes"), dict):
        return None
    return {str(k): str(v.get("why") if isinstance(v, dict) else v) for k, v in data["parishes"].items()}


def _apply_needs_frank(parishes: dict, parishes_dir: Path) -> None:
    curated = load_needs_frank(parishes_dir)
    if curated is None:
        return
    for key, row in parishes.items():
        if not isinstance(row, dict):
            continue
        why = curated.get(key)
        row["actionable"] = bool(why) and row.get("outcome") not in {"ok", "disabled"}
        if why:
            row["frank_reason"] = why
        else:
            row.pop("frank_reason", None)


def merge_single_parish_status(base: dict, mine: dict, parish_key: str) -> dict:
    """Return *base* (origin/main) with only *parish_key*'s row taken from *mine*.

    Two Send & tests that overlap each write a whole parish_status.json. The
    later push used to copy its entire file over the earlier one, so the
    earlier parish's row silently went back to last week (14/09/2026: eight
    rows lost in one afternoon). A single-parish run must only ever move its
    own row.
    """
    key = str(parish_key or "").strip()
    return merge_parish_status_rows(base, mine, {key} if key else set())


def merge_parish_status_rows(base: dict, mine: dict, parish_keys) -> dict:
    """Return *base* (origin/main) with only *parish_keys* rows taken from *mine*.

    A one-diocese run (Clogher 28/09/2026) used to copy its whole file over
    main and put Derry / Down & Connor back to ``no_evidence`` — the public
    pages then said "0 of N found". Move only the rows this run harvested.
    """
    keys = {str(k or "").strip() for k in (parish_keys or ())} - {""}
    out = json.loads(json.dumps(base)) if isinstance(base, dict) else {}
    src = mine if isinstance(mine, dict) else {}
    parishes = out.setdefault("parishes", {})
    if not isinstance(parishes, dict):
        parishes = {}
        out["parishes"] = parishes
    mine_rows = src.get("parishes") if isinstance(src.get("parishes"), dict) else {}
    for key in sorted(keys):
        if key in mine_rows:
            parishes[key] = mine_rows[key]
        else:
            parishes.pop(key, None)
    for field in ("schema_version", "target_date"):
        if src.get(field) is not None:
            out[field] = src[field]
    for field in ("generated_at", "last_patched_at"):
        candidates = [v for v in (out.get(field), src.get(field)) if isinstance(v, str) and v]
        if candidates:
            out[field] = max(candidates)
    actionable_keys = sorted(
        k for k, row in parishes.items() if isinstance(row, dict) and row.get("actionable") is True
    )
    out["actionable_keys"] = actionable_keys
    out["kept_current_keys"] = sorted(
        k for k, row in parishes.items() if isinstance(row, dict) and isinstance(row.get("kept_current"), dict)
    )
    out["gate_held_keys"] = _gate_held_keys(parishes)
    out["summary"] = {
        "total": len(parishes),
        "ok": sum(1 for row in parishes.values() if isinstance(row, dict) and row.get("outcome") == "ok"),
        "actionable": len(actionable_keys),
        "disabled": sum(
            1 for row in parishes.values() if isinstance(row, dict) and row.get("outcome") == "disabled"
        ),
    }
    return out


def apply_slice_missing(
    *,
    sliced_keys: set[str] | list[str],
    missing_keys: set[str] | list[str],
    status_path: Path | None = None,
) -> dict:
    """Set ``slice_missing`` on parish_status rows. Does not change ``outcome``."""
    path = status_path or PARISH_STATUS_PATH
    data = _load_json(path, {})
    if not isinstance(data, dict):
        data = {}
    parishes = data.get("parishes")
    if not isinstance(parishes, dict):
        return data
    sliced = {str(key).strip() for key in sliced_keys if str(key).strip()}
    missing = {str(key).strip() for key in missing_keys if str(key).strip()}
    changed = False
    for key, row in parishes.items():
        if not isinstance(row, dict):
            continue
        if key in missing:
            if row.get("slice_missing") is not True:
                row["slice_missing"] = True
                changed = True
        elif key in sliced and row.get("slice_missing"):
            row["slice_missing"] = False
            changed = True
    if changed:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    return data


def write_parish_status(
    report_path: Path | None = None,
    output_path: Path | None = None,
    *,
    parishes_dir: Path | None = None,
) -> dict:
    """Load report.json, build status, write parishes/parish_status.json."""
    report_path = report_path or REPORT_JSON
    output_path = output_path or PARISH_STATUS_PATH
    parishes_dir = parishes_dir or PARISHES_DIR

    report = _load_json(report_path, {})
    if not isinstance(report, dict):
        report = {}

    consecutive = _load_json(parishes_dir / "consecutive_failures.json", {})
    previous = _load_json(output_path, {}) if output_path.exists() else {}
    status = build_parish_status(
        report,
        parishes_dir=parishes_dir,
        consecutive_failures=consecutive,
        previous_status=previous if isinstance(previous, dict) else {},
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    # Compact (06/12/2026): with indent=2 the file passed 1 MB and GitHub's contents API
    # then returns no content, so the extension (≤1.61.54) showed no parishes.
    output_path.write_text(json.dumps(status, separators=(",", ":")), encoding="utf-8")
    # When each parish's newsletter first appeared this week (harvester/arrivals.py).
    if output_path.resolve() == PARISH_STATUS_PATH.resolve():
        try:
            from harvester.arrivals import record_arrivals

            record_arrivals(status)
        except Exception as exc:  # never block the status write
            print(f"arrival log not updated: {exc}")
    return status
