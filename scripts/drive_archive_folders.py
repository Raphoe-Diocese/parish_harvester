#!/usr/bin/env python3
"""Record the Google Drive address of every archive folder (05/12/2026, Frank:
"what's the point of having an archive if nobody knows about it").

The archive job (archive-to-drive.yml) lays the week out as
<Diocese>/<Parish>/ and copies it to the "Parish Press archive" shared drive.
This script joins:

  * the folder names the layout used (``build_drive_archive.py --map``), and
  * ``rclone lsjson --dirs-only --max-depth 2 archive:`` (path → Drive id)

into ``parishes/drive_archive_folders.json``:

  {"raphoe": {"name": "Raphoe Diocese", "folder_id": "...", "public": false,
              "parishes": {"ardara": {"name": "Ardara", "folder_id": "..."}}}}

``public`` says whether the diocese folder opens for someone who is not
signed in. The website only links folders that are public, so no visitor is
sent to a Google sign-in page. Sharing is Frank's decision, made in Drive.

    python scripts/drive_archive_folders.py --map _folder_map.json \\
        --dirs _dirs.json --out parishes/drive_archive_folders.json [--probe]
"""
from __future__ import annotations

import argparse
import json
import urllib.error
import urllib.request
from pathlib import Path

FOLDER_URL = "https://drive.google.com/drive/folders/{}"


def folder_url(folder_id: str) -> str:
    return FOLDER_URL.format(folder_id)


def join(folder_map: dict, dirs: list[dict], previous: dict | None = None) -> dict:
    """Folder names + rclone listing → {diocese key: {..., folder_id, parishes}}."""
    ids = {str(d.get("Path") or "").strip("/"): str(d.get("ID") or "") for d in dirs if d.get("IsDir", True)}
    previous = previous or {}
    out: dict = {}
    for slug, entry in sorted(folder_map.items()):
        dname = entry.get("name") or ""
        old = previous.get(slug) or {}
        row = {
            "name": dname,
            "folder_id": ids.get(dname) or old.get("folder_id") or "",
            "public": bool(old.get("public")),
            "parishes": {},
        }
        old_parishes = old.get("parishes") or {}
        for key, pname in sorted((entry.get("parishes") or {}).items()):
            pid = ids.get(f"{dname}/{pname}") or (old_parishes.get(key) or {}).get("folder_id") or ""
            if pid:
                row["parishes"][key] = {"name": pname, "folder_id": pid}
        # A parish with no newsletter this week keeps its address: its older issues are still in Drive.
        # (Until 21/12/2026 it was dropped, and 181 parishes lost their archive link.)
        for key, known in old_parishes.items():
            if key not in row["parishes"] and (known or {}).get("folder_id"):
                row["parishes"][key] = known
        row["parishes"] = dict(sorted(row["parishes"].items()))
        if row["folder_id"]:
            out[slug] = row
    for slug, old in previous.items():  # a diocese with nothing this week
        if slug not in out and (old or {}).get("folder_id"):
            out[slug] = old
    return dict(sorted(out.items()))


def opens_without_sign_in(folder_id: str, name: str = "", timeout: float = 20.0) -> bool:
    """True when the folder page loads for a visitor who is not signed in.

    A private folder answers with a redirect to accounts.google.com (or 404).
    A public one loads with the folder's own name in the page title. (Every
    Drive page carries a "Sign in" button, so a ServiceLogin link proves
    nothing — that fooled the first check on 05/12/2026.)
    """
    class _NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):  # noqa: D401 - urllib hook
            return None

    opener = urllib.request.build_opener(_NoRedirect)
    req = urllib.request.Request(folder_url(folder_id), headers={"User-Agent": "Mozilla/5.0 ParishPress archive check"})
    try:
        with opener.open(req, timeout=timeout) as resp:
            body = resp.read(400_000).decode("utf-8", "replace")
            return resp.status == 200 and is_public_folder_page(body, name)
    except urllib.error.HTTPError:
        return False
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def is_public_folder_page(body: str, name: str = "") -> bool:
    import re

    m = re.search(r"<title>([^<]*)</title>", body or "", re.I)
    import html as _html

    title = _html.unescape(m.group(1) if m else "").strip()
    if not title.endswith("- Google Drive") or "you need access" in (body or "").lower()[:20000]:
        return False
    return not name or title.startswith(name)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--map", required=True)
    parser.add_argument("--dirs", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--probe", action="store_true", help="check which diocese folders open without signing in")
    args = parser.parse_args()
    folder_map = json.loads(Path(args.map).read_text(encoding="utf-8"))
    dirs = json.loads(Path(args.dirs).read_text(encoding="utf-8"))
    out_path = Path(args.out)
    try:
        previous = json.loads(out_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        previous = {}
    data = join(folder_map, dirs, previous)
    if args.probe:
        for row in data.values():
            row["public"] = opens_without_sign_in(row["folder_id"], row.get("name") or "")
    out_path.write_text(json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    public = sum(1 for r in data.values() if r.get("public"))
    parishes = sum(len(r["parishes"]) for r in data.values())
    print(f"Archive folders: {len(data)} dioceses ({public} open to the public), {parishes} parish folders.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
