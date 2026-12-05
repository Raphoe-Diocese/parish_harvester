#!/usr/bin/env python3
"""Write upload/parishes.json for the parish uploader page (GAMEPLAN G1).

The upload page (docs/upload/) reads it to greet the parish by name and link
its current newsletter page; the Apps Script's makeUploadLinks() reads it to
list every parish's private link. Public data only: keys and names that are
already on parishpress.ie (and each parish's public website, which the
Apps Script's email finder, Outreach.gs, reads). Parishes that share another parish's newsletter
(harvester/parish_aliases.py) are left out — the shared parish uploads.

Usage: build_upload_parish_list.py <site dir> [parish_status.json]
Standard library only (runs in deploy-pages.yml without pip install).
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from harvester.parish_aliases import ALIAS_TO_CANONICAL  # noqa: E402


def websites(parishes_dir: Path) -> dict[str, str]:
    """Each parish's own website, from the public contacts files (Facebook left out)."""
    out: dict[str, str] = {}
    for path in sorted(parishes_dir.glob("*_contacts.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        for key, row in data.items():
            url = str((row or {}).get("website") or "").strip() if isinstance(row, dict) else ""
            if url.startswith(("http://", "https://")) and "facebook.com" not in url.lower():
                out[key] = url
    return out


def build(site: Path, status_path: Path, dioceses_path: Path) -> dict:
    sites = websites(dioceses_path.parent)
    status = json.loads(status_path.read_text(encoding="utf-8")).get("parishes") or {}
    dioceses = json.loads(dioceses_path.read_text(encoding="utf-8")).get("dioceses") or []
    by_name = {d["display_name"]: d for d in dioceses}
    # parish_status uses a few longer names than dioceses.json.
    by_name["Galway, Kilmacduagh and Kilfenora Diocese"] = by_name.get("Galway Diocese")
    rows = []
    for key, row in status.items():
        if key in ALIAS_TO_CANONICAL or not isinstance(row, dict):
            continue
        diocese = by_name.get(str(row.get("diocese") or ""))
        if not diocese and str(row.get("diocese_key") or ""):
            diocese = next((d for d in dioceses if d["key"] == row["diocese_key"]), None)
        if not diocese:
            continue
        page_rel = f"parishes/{diocese['key']}/{key}.html"
        rows.append({
            "key": key,
            "name": str(row.get("display_name") or key),
            "diocese": diocese["key"],
            "diocese_name": diocese["display_name"],
            "page": "/" + page_rel if (site / page_rel).exists() else "",
            "website": sites.get(key, ""),
            # Outreach.gs looks for the parishes we could NOT get first.
            "found": str(row.get("category") or "") == "ok",
        })
    rows.sort(key=lambda r: (r["diocese_name"], r["name"].lower()))
    return {"generated": date.today().isoformat(), "parishes": rows}


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    site = Path(argv[1])
    status_path = Path(argv[2]) if len(argv) > 2 else REPO / "parishes" / "parish_status.json"
    payload = build(site, status_path, REPO / "parishes" / "dioceses.json")
    out = site / "upload" / "parishes.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"upload/parishes.json: {len(payload['parishes'])} parishes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
