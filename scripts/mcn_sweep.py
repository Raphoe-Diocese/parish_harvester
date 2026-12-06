"""Sweep MCN.live church profiles for weekly newsletters (04/12/2026).

Many parishes with no website (or Facebook only) upload their newsletter to
their MCN webcam page. MCN exposes each church's profile as JSON at
POST https://mcn.live/Website/ProfileDataByJson/{churchId}. Church ids are
small integers. This reads them politely (3 at a time, short pause) and
writes one line per church that has a newsletter.

Usage: python scripts/mcn_sweep.py --first 1 --last 1200 --out mcn-sweep.json
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import re
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from harvester.utils import mcn_newsletter_stated_date, mcn_newsletter_url_from_profile  # noqa: E402

API = "https://mcn.live/Website/ProfileDataByJson/{id}"
HEADERS = {
    "User-Agent": "ParishPress-MCNSweep/1.0 (+https://www.parishpress.ie/)",
    "Content-Type": "application/json;charset=UTF-8",
    "Accept": "application/json",
}
_NAME_HINTS = ("name", "title", "church", "parish", "town", "county", "location", "address", "diocese", "url", "slug")


def _flat_strings(obj, prefix="", depth=0):
    if depth > 2:
        return
    if isinstance(obj, dict):
        for k, v in obj.items():
            key = f"{prefix}.{k}" if prefix else str(k)
            if isinstance(v, (str, int)) and not isinstance(v, bool):
                yield key, v
            elif isinstance(v, dict):
                yield from _flat_strings(v, key, depth + 1)


def profile(church_id: int) -> dict | None:
    time.sleep(0.4)
    try:
        req = Request(API.format(id=church_id), data=b"{}", method="POST", headers=HEADERS)
        with urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode("utf-8", "ignore") or "{}")
    except Exception as exc:  # noqa: BLE001 — a sweep keeps going
        return {"id": church_id, "error": type(exc).__name__}
    if not isinstance(payload, dict) or not payload:
        return None
    info = {
        k: (str(v)[:120])
        for k, v in _flat_strings(payload)
        if any(h in k.lower() for h in _NAME_HINTS) and str(v).strip()
        and not k.lower().startswith("newsletter")
    }
    # 06/12/2026 (Frank): the church's own website, for parishes we have no site for.
    sites = []
    for k, v in _flat_strings(payload):
        u = str(v or "").strip()
        if re.match(r"(?i)^(https?://|www\.)", u) and not re.search(
            r"(?i)mcn\.live|mcnmedia|facebook|fb\.com|instagram|twitter|x\.com|youtube|youtu\.be|"
            r"\.(png|jpe?g|gif|webp|svg|mp4|m3u8|pdf)(\?|$)|amazonaws|cloudfront|stripe|paypal|google\.com/maps", u
        ) and u not in [x for _, x in sites]:
            sites.append((k, u))
    url = mcn_newsletter_url_from_profile(payload)
    stated = mcn_newsletter_stated_date(payload)
    nl = payload.get("newsletter") if isinstance(payload.get("newsletter"), dict) else {}
    return {
        "id": church_id,
        "info": info,
        "newsletter_url": url,
        "websites": sites[:6],
        "newsletter_title": str((nl or {}).get("newsLetterTitle") or (nl or {}).get("newsLetterName") or "")[:120],
        "stated_date": stated.isoformat() if stated else None,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--first", type=int, default=1)
    ap.add_argument("--last", type=int, default=1200)
    ap.add_argument("--out", default="mcn-sweep.json")
    ap.add_argument("--keys-of", type=int, default=153, help="print the raw field names of this church once")
    ap.add_argument("--ids", default="", help="space-separated church ids instead of a range")
    a = ap.parse_args()

    try:
        req = Request(API.format(id=a.keys_of), data=b"{}", method="POST", headers=HEADERS)
        with urlopen(req, timeout=20) as resp:
            raw = json.loads(resp.read().decode("utf-8", "ignore") or "{}")
        print("FIELDS", json.dumps({k: str(v)[:60] for k, v in _flat_strings(raw)})[:3000])
    except Exception as exc:  # noqa: BLE001
        print("FIELDS error", exc)

    rows, errors = [], 0
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        ids = [int(x) for x in a.ids.split()] if a.ids.strip() else range(a.first, a.last + 1)
        for row in pool.map(profile, ids):
            if not row:
                continue
            if row.get("error"):
                errors += 1
                continue
            rows.append(row)
    with_nl = [r for r in rows if r.get("newsletter_url")]
    Path(a.out).write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"SUMMARY profiles={len(rows)} with_newsletter={len(with_nl)} errors={errors}")
    for r in sorted(with_nl, key=lambda r: r.get("stated_date") or ""):
        name = r["info"].get("name") or r["info"].get("churchName") or next(iter(r["info"].values()), "")
        names = sorted({str(v) for k, v in r["info"].items() if k.split(".")[-1].lower() in ("churchname", "town", "countyname", "slug", "parishname", "dioceseName".lower()) and str(v).strip()})
        print(f"NL {r['id']} | {r.get('stated_date')} | {r.get('newsletter_title')} | {' / '.join(names)[:200]}")
    with_web = [r for r in rows if r.get("websites")]
    print(f"WEBSITES profiles_with_site={len(with_web)}")
    for r in with_web:
        names = sorted({str(v) for k, v in r["info"].items() if k.split(".")[-1].lower() in ("churchname", "town", "countyname", "parishname", "diocesename") and str(v).strip()})
        sites = " ; ".join(f"{k}={u}" for k, u in r["websites"])
        print(f"WEB {r['id']} | {' / '.join(names)[:160]} | {sites}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
