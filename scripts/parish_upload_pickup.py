#!/usr/bin/env python3
"""Which dioceses need a re-harvest because a parish uploaded (GAMEPLAN G1).

parish-uploads.yml lists the Drive folder "Uploaded by parishes" with
``rclone lsf`` and runs::

    parish_upload_pickup.py find <listing.txt> --new-out new.txt
        → prints harvest.yml diocese choices (one per line) for uploads not
          yet seen, and writes those upload names to new.txt
    parish_upload_pickup.py mark new.txt
        → adds them to parishes/parish_uploads_seen.json (after the
          re-harvests were started), dropping names older than 30 days

Standard library only. The seen file holds upload file names only
("2026-12-03 14-23-05 raphoeparish.pdf"): no parish data, no links.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from harvester.parish_aliases import ALIAS_TO_CANONICAL  # noqa: E402
from harvester.parish_uploads import parse_upload_name  # noqa: E402

SEEN_PATH = REPO / "parishes" / "parish_uploads_seen.json"
KEEP_DAYS = 30
# Uploads older than this when first listed are not worth a re-harvest of
# their own (the weekly harvest still uses them inside their week).
FRESH_HOURS = 48


def load_seen(path: Path = SEEN_PATH) -> dict[str, str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    seen = data.get("seen") if isinstance(data, dict) else None
    return {str(k): str(v) for k, v in (seen or {}).items()}


def save_seen(seen: dict[str, str], path: Path = SEEN_PATH, now: datetime | None = None) -> None:
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=KEEP_DAYS)
    kept = {}
    for name, first in seen.items():
        parsed = parse_upload_name(name)
        if parsed and parsed[1] >= cutoff:
            kept[name] = first
    payload = {
        "about": "Parish uploads already picked up (parish-uploads.yml). GAMEPLAN G1.",
        "seen": dict(sorted(kept.items())),
    }
    path.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")


def diocese_by_key(status_path: Path, dioceses_path: Path) -> dict[str, str]:
    """Parish key → harvest.yml diocese choice (evidence file stem)."""
    status = json.loads(status_path.read_text(encoding="utf-8")).get("parishes") or {}
    dioceses = json.loads(dioceses_path.read_text(encoding="utf-8")).get("dioceses") or []
    stem_by_name = {}
    for d in dioceses:
        stem = Path(d.get("evidence_file") or "").name.replace("_bulletin_urls.txt", "")
        if stem:
            stem_by_name[d["display_name"]] = stem
    stem_by_name.setdefault("Galway, Kilmacduagh and Kilfenora Diocese", stem_by_name.get("Galway Diocese", ""))
    out = {}
    for key, row in status.items():
        stem = stem_by_name.get(str((row or {}).get("diocese") or ""))
        if stem:
            out[key] = stem
    return out


def find_new(names: list[str], seen: dict[str, str], key_to_diocese: dict[str, str],
             now: datetime | None = None) -> tuple[list[str], list[str]]:
    """Return (new upload names, dioceses to re-harvest, sorted)."""
    now = now or datetime.now(timezone.utc)
    new_names: list[str] = []
    dioceses: set[str] = set()
    for name in names:
        name = name.strip()
        parsed = parse_upload_name(name)
        if not parsed or name in seen:
            continue
        key, when = parsed
        new_names.append(name)
        if now - when > timedelta(hours=FRESH_HOURS):
            continue
        key = ALIAS_TO_CANONICAL.get(key, key)
        diocese = key_to_diocese.get(key)
        if diocese:
            dioceses.add(diocese)
        else:
            print(f"Upload for unknown parish key: {name}", file=sys.stderr)
    return sorted(new_names), sorted(dioceses)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("find")
    f.add_argument("listing")
    f.add_argument("--new-out", required=True)
    m = sub.add_parser("mark")
    m.add_argument("names")
    args = ap.parse_args(argv)

    if args.cmd == "find":
        names = Path(args.listing).read_text(encoding="utf-8").splitlines()
        new_names, dioceses = find_new(
            names,
            load_seen(),
            diocese_by_key(REPO / "parishes" / "parish_status.json", REPO / "parishes" / "dioceses.json"),
        )
        Path(args.new_out).write_text("".join(n + "\n" for n in new_names), encoding="utf-8")
        for d in dioceses:
            print(d)
        return 0

    seen = load_seen()
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for name in Path(args.names).read_text(encoding="utf-8").splitlines():
        if name.strip():
            seen.setdefault(name.strip(), stamp)
    save_seen(seen)
    return 0


if __name__ == "__main__":
    sys.exit(main())
