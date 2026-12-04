"""Tidy recipes the Parish Trainer pushed under the wrong key or pinned to one week.

Two trainer habits stop a fix from ever reaching the harvest (04/12/2026):

1. Orphans. When the trainer does not recognise a website it invents a key
   from the hostname ("aughavascloone") and files it under whichever diocese
   was picked last ("cork_and_ross"). No evidence row has that key, so the
   harvest never runs it. We match the recipe's addresses against the
   evidence files and move it onto the parish that is actually harvested.

2. Pins. A recorded download of this week's file ("..._6th_December.pdf",
   "NL1777.pdf") breaks next week. When the recipe starts on a listing page,
   we turn the download into "scrape the listing for the newest file in the
   same folder".

Usage: python scripts/tidy_trainer_recipes.py [--dry-run]
Prints one line per change. Exit code 0 always (it is a tidy-up, not a gate).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from harvester.diocese_intro import recipe_folder_name  # noqa: E402
from harvester.fetcher import parse_evidence_file  # noqa: E402
from harvester.parish_aliases import ALIAS_TO_CANONICAL  # noqa: E402
from harvester.report import _recipe_is_inactive  # noqa: E402

PARISHES = REPO / "parishes"
RECIPES = PARISHES / "recipes"
FROZEN_PINS = REPO / "tests" / "data" / "dated_pin_recipes.txt"

# Hosts that carry many parishes: a host match alone proves nothing there.
SHARED_HOSTS = {
    "drive.google.com", "docs.google.com", "facebook.com", "m.facebook.com",
    "dropbox.com", "onedrive.live.com", "1drv.ms", "mcn.live",
    "parishpress.net", "parishpress.ie", "wordpress.com", "wixsite.com",
}
DOC_EXT = re.compile(r"\.(pdf|docx?|jpe?g|png)(\?|$)", re.I)
_MONTH = (
    r"(january|february|march|april|may|june|july|august|september|october|november|december"
    r"|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)"
)
DATED = re.compile(
    r"(20\d\d[-_/.]?[01]\d[-_/.]?[0-3]\d)"
    r"|([0-3]?\d(st|nd|rd|th)?[-_ ]?" + _MONTH + r")"
    r"|(" + _MONTH + r"[-_ ]?[0-3]?\d(st|nd|rd|th)?\b)",
    re.I,
)
NUMBERED = re.compile(r"/[A-Za-z_-]*\d{3,}[A-Za-z_-]*\.(pdf|docx?)$", re.I)
YEAR_MONTH_TAIL = re.compile(r"(/20\d\d)(/[01]?\d)?/?$")


def _host(url: str) -> str:
    try:
        return (urlparse(url).hostname or "").lower().removeprefix("www.")
    except ValueError:
        return ""


def _norm(url: str) -> str:
    u = str(url or "").strip()
    if not u.startswith("http"):
        return ""
    p = urlparse(u)
    host = (p.hostname or "").lower().removeprefix("www.")
    path = (p.path or "/").rstrip("/") or "/"
    q = f"?{p.query}" if p.query else ""
    return f"{host}{path}{q}".lower()


def _shared(host: str) -> bool:
    return any(host == h or host.endswith("." + h) for h in SHARED_HOSTS)


def evidence_index():
    """key -> evidence stem, plus url/host -> set of keys."""
    key_stem: dict[str, str] = {}
    by_url: dict[str, set[str]] = {}
    by_host: dict[str, set[str]] = {}
    for path in sorted(PARISHES.glob("*_bulletin_urls.txt")):
        stem = path.stem.replace("_bulletin_urls", "")
        try:
            entries = parse_evidence_file(stem, PARISHES)
        except (FileNotFoundError, ValueError):
            continue
        for e in entries:
            key_stem.setdefault(e.key, stem)
            for u in [e.bulletin_page, e.example_url, *e.all_urls]:
                n = _norm(u)
                if n:
                    by_url.setdefault(n, set()).add(e.key)
                h = _host(u)
                if h and not _shared(h):
                    by_host.setdefault(h, set()).add(e.key)
    return key_stem, by_url, by_host


def recipe_urls(meta: dict) -> list[str]:
    urls = [meta.get("start_url"), meta.get("example_url")]
    for s in meta.get("steps") or []:
        if isinstance(s, dict):
            urls += [s.get("url"), s.get("href")]
    return [str(u) for u in urls if u and str(u).startswith("http")]


def match_parish(meta: dict, by_url, by_host) -> str | None:
    urls = recipe_urls(meta)
    hits: set[str] = set()
    for u in urls:
        hits |= by_url.get(_norm(u), set())
    if not hits:
        for u in urls:
            h = _host(u)
            if h and not _shared(h):
                hits |= by_host.get(h, set())
    hits = {ALIAS_TO_CANONICAL.get(k, k) for k in hits}
    return next(iter(hits)) if len(hits) == 1 else None


def folder_pattern(url: str) -> str:
    """'/wp-content/uploads/2026/12/X.pdf' -> '/wp-content/uploads/'."""
    path = urlparse(url).path or "/"
    folder = path.rsplit("/", 1)[0]
    folder = YEAR_MONTH_TAIL.sub("", folder)
    return (folder.rstrip("/") + "/") if folder.strip("/") else ""


def is_pinned(meta: dict) -> str:
    """Return the pinned download URL if the recipe downloads one week's file."""
    start = str(meta.get("start_url") or "")
    for s in meta.get("steps") or []:
        if not isinstance(s, dict) or s.get("action") not in {"goto", "download"}:
            continue
        u = str(s.get("url") or "")
        if not u or _norm(u) == _norm(start):
            continue
        name = urlparse(u).path
        if DATED.search(u) or NUMBERED.search(name):
            return u
    return ""


def unpin(meta: dict, pinned: str, today: str) -> bool:
    start = str(meta.get("start_url") or "")
    if not start.startswith("http") or DOC_EXT.search(start) or _host(start) != _host(pinned):
        return False
    pattern = folder_pattern(pinned)
    ext = (DOC_EXT.search(pinned).group(1).lower() if DOC_EXT.search(pinned) else "pdf")
    meta["site_type"] = "http_scrape_newest_pdf"
    meta["href_patterns"] = [p for p in [pattern] if p] or [f".{ext}"]
    meta["example_url"] = pinned
    meta["steps"] = [{"action": "goto", "url": start}]
    meta.setdefault("operator_notes", []).append(
        f"{today}: tidy_trainer_recipes turned the pinned {pinned.rsplit('/', 1)[-1]} into a "
        f"listing scrape of {start} (newest file under {meta['href_patterns'][0]}). Do not pin one week's file."
    )
    return True


def _recent(recorded: object, days: int = 3) -> bool:
    try:
        return (date.today() - date.fromisoformat(str(recorded)[:10])).days <= days
    except ValueError:
        return False


def parish_outcomes() -> dict[str, str]:
    try:
        rows = json.loads((PARISHES / "parish_status.json").read_text(encoding="utf-8"))["parishes"]
        return {k: str(v.get("outcome") or "") for k, v in rows.items()}
    except (OSError, ValueError, KeyError, AttributeError):
        return {}


def frozen_pins() -> set[str]:
    if not FROZEN_PINS.exists():
        return set()
    return {
        ln.strip() for ln in FROZEN_PINS.read_text(encoding="utf-8").splitlines()
        if ln.strip() and not ln.startswith("#")
    }


def _write(path: Path, meta: dict) -> None:
    path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def tidy(dry_run: bool = False) -> list[str]:
    today = date.today().strftime("%d/%m/%Y")
    key_stem, by_url, by_host = evidence_index()
    frozen = frozen_pins()
    status = parish_outcomes()
    changes: list[str] = []

    for path in sorted(RECIPES.glob("*/*.json")):
        try:
            meta = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(meta, dict) or _recipe_is_inactive(meta):
            continue
        key = path.stem

        # 1. Orphan: no evidence row and not a shared alias.
        if key not in key_stem and key not in ALIAS_TO_CANONICAL:
            target = match_parish(meta, by_url, by_host)
            if not target or target not in key_stem:
                changes.append(f"left orphan {path.parent.name}/{key}: no single parish matches its addresses")
                continue
            folder = recipe_folder_name(key_stem[target])
            dest = RECIPES / folder / f"{target}.json"
            if not dest.exists():
                # Folder names differ from evidence stems for a few dioceses.
                found = list(RECIPES.glob(f"*/{target}.json"))
                dest = found[0] if found else dest
            base = json.loads(dest.read_text(encoding="utf-8")) if dest.exists() else {}
            if dest.exists() and status.get(target) == "ok":
                changes.append(f"removed duplicate {path.parent.name}/{key}: {target} is already ok")
                if not dry_run:
                    path.unlink()
                continue
            merged = dict(base)
            for field in ("start_url", "site_type", "playbook_type", "href_patterns", "example_url", "steps"):
                if meta.get(field) is not None:
                    merged[field] = meta[field]
                elif field == "href_patterns":
                    merged.pop(field, None)  # old filters belonged to the old approach
            merged["parish_key"] = target
            merged["diocese"] = base.get("diocese") or dest.parent.name
            merged["display_name"] = base.get("display_name") or meta.get("display_name") or target
            merged["recorded_date"] = meta.get("recorded_date") or date.today().isoformat()
            merged.setdefault("operator_notes", []).append(
                f"{today}: re-trained in the Parish Trainer, which saved it as '{key}' in "
                f"{path.parent.name}; tidy_trainer_recipes moved it here."
            )
            pinned = is_pinned(merged)
            if pinned:
                unpin(merged, pinned, today)
            changes.append(f"moved {path.parent.name}/{key} -> {dest.parent.name}/{target}" + (" (unpinned)" if pinned else ""))
            if not dry_run:
                dest.parent.mkdir(parents=True, exist_ok=True)
                _write(dest, merged)
                path.unlink()
            continue

        # 2. New pin to one week's file — only fresh trainer pushes; older
        # recipes that pin a file may still work through rescrape fallbacks.
        rel = f"{path.parent.name}/{key}"
        if rel in frozen or not _recent(meta.get("recorded_date")):
            continue
        pinned = is_pinned(meta)
        if pinned and unpin(meta, pinned, today):
            changes.append(f"unpinned {rel}: {pinned.rsplit('/', 1)[-1]} -> listing scrape")
            if not dry_run:
                _write(path, meta)
    return changes


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    for line in tidy(dry_run=args.dry_run):
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
