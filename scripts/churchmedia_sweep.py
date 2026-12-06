"""Sweep ChurchMedia.tv channels for weekly newsletters (04/12/2026).

ChurchMedia (Angular app) has no public channel list, but
GET /api/search?q=<text> returns matching channels and
GET /api/getChannelAbout?slug=<slug> returns the current newsletter_url.
We search a handful of broad terms, de-duplicate channels, then read each
channel's About. Polite: 3 at a time with a short pause.

Usage: python scripts/churchmedia_sweep.py
"""
from __future__ import annotations

import concurrent.futures
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from harvester.utils import churchmedia_channel_about_url, churchmedia_newsletter_url_from_about  # noqa: E402

UA = {"User-Agent": "ParishPress-ChurchMediaSweep/1.0 (+https://www.parishpress.ie/)", "Accept": "application/json"}
TERMS = ["church", "parish", "st", "saint", "our lady", "cathedral", "holy", "sacred", "mary", "patrick",
         "a", "e", "i", "o", "u", "ch", "an", "ar", "ll", "y"]


def _get(url: str):
    time.sleep(0.4)
    with urlopen(Request(url, headers=UA), timeout=20) as r:
        return json.loads(r.read().decode("utf-8", "ignore") or "{}")


def _slug(ch: dict) -> str:
    for k in ("slug", "channel_slug", "url_slug", "username", "handle"):
        if str(ch.get(k) or "").strip():
            return str(ch[k]).strip()
    return ""


def main() -> int:
    channels: dict[str, dict] = {}
    first_keys = None
    for term in TERMS:
        try:
            data = _get(f"https://churchmedia.tv/api/search?q={quote(term)}").get("data") or []
        except Exception as exc:  # noqa: BLE001
            print(f"search {term!r}: {type(exc).__name__}")
            continue
        for ch in data if isinstance(data, list) else []:
            if first_keys is None:
                first_keys = {k: str(v)[:50] for k, v in ch.items()}
                print("SEARCH-FIELDS", json.dumps(first_keys)[:1500])
            key = str(ch.get("id") or _slug(ch) or ch.get("name"))
            channels.setdefault(key, ch)
    print(f"CHANNELS {len(channels)}")

    def about(ch: dict):
        slug = _slug(ch)
        if not slug:
            return {"name": ch.get("name"), "slug": "", "error": "no slug"}
        try:
            payload = _get(churchmedia_channel_about_url(slug))
        except Exception as exc:  # noqa: BLE001
            return {"name": ch.get("name"), "slug": slug, "error": type(exc).__name__}
        data = payload.get("data") if isinstance(payload.get("data"), dict) else {}
        # 06/12/2026 (Frank): also the parish's own website — many parishes we have
        # no website for stream on ChurchMedia, and the About lists their site.
        sites = []
        for k, v in data.items():
            for u in ([v] if isinstance(v, str) else v if isinstance(v, list) else []):
                u = str(u or "").strip()
                if re.match(r"(?i)^(https?://|www\.)", u) and not re.search(
                    r"(?i)churchmedia|facebook|fb\.com|instagram|twitter|x\.com|youtube|youtu\.be|"
                    r"\.(png|jpe?g|gif|webp|svg|mp4|m3u8)(\?|$)|amazonaws|cloudfront|stripe|paypal", u
                ):
                    sites.append((k, u))
        return {
            "name": data.get("name") or ch.get("name"),
            "slug": slug,
            "websites": sites[:6],
            "newsletter_url": churchmedia_newsletter_url_from_about(payload),
            "place": " / ".join(str(data.get(k)) for k in ("town", "city", "county", "address", "location") if data.get(k))[:120],
            "about_keys": sorted(data)[:40],
        }

    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(about, channels.values()))
    Path("churchmedia-sweep.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
    with_nl = [r for r in rows if r.get("newsletter_url")]
    print(f"SUMMARY channels={len(rows)} with_newsletter={len(with_nl)} errors={sum(1 for r in rows if r.get('error'))}")
    if rows:
        print("ABOUT-FIELDS", rows[0].get("about_keys"))
    for r in sorted(with_nl, key=lambda r: str(r.get("name"))):
        print(f"NL {r['slug']} | {r.get('name')} | {r.get('place')} | {r['newsletter_url']}")
    with_web = [r for r in rows if r.get("websites")]
    print(f"WEBSITES channels_with_site={len(with_web)}")
    for r in sorted(with_web, key=lambda r: str(r.get("name"))):
        sites = " ; ".join(f"{k}={u}" for k, u in r["websites"])
        print(f"WEB {r['slug']} | {r.get('name')} | {r.get('place')} | {sites}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
