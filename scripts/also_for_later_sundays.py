"""Which of this week's papers are for a later Sunday too? Before Christmas most parishes bring out one paper for two or three Sundays.

python -m scripts.also_for_later_sundays 2026-12-27
                lists, by exact file, every accepted paper that prints that Sunday's Masses. The proof is what the readers
                wrote down when they read each paper in full (parishes/christmas_2026/*.json), checked against the paper.
python -m scripts.also_for_later_sundays 2026-12-27 --read bandon "No newsletter until 10th January"
                one paper that a person looked at, with the words on it that prove it

Written to parishes/also_for_later_sundays.json. The harvest keeps such a paper when it finds nothing newer
(harvester/keep_this_week.py), and the parish's page says that it is the paper of the earlier Sunday and for this one too.
A new paper has another fingerprint, so an entry never outlives its paper. No reading service is used.
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import date
from pathlib import Path

from harvester.keep_this_week import later_sundays_json
from harvester.parish_status import PARISH_STATUS_PATH

READINGS = Path("parishes/christmas_2026")
PAGES = Path("docs/parishes")
ABOUT = ("Papers of an earlier Sunday that are for a later Sunday too, by exact file, with the words that prove it. "
         "Written by scripts/also_for_later_sundays.py; read by harvester/keep_this_week.py.")


def _text(folder: str, key: str, pages: Path) -> str:
    """The words of the parish's paper as they stand on its text page."""
    try:
        page = (pages / folder / f"{key}-ocr.html").read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", page)))


def readings(sunday: date, folder: Path = READINGS) -> dict[str, tuple[str, dict]]:
    """{parish: (diocese folder, what was read)} for the papers whose readers wrote down a Mass on *sunday*."""
    out = {}
    for path in sorted(folder.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for key, row in (data.get("parishes") or {}).items():
            masses = [s for s in row.get("services") or [] if s.get("date") == sunday.isoformat() and "mass" in str(s.get("kind")).lower()]
            if masses and "from this newsletter" in str(row.get("checked_by")):
                out[key] = (str(data.get("diocese") or path.stem), {"newsletter_date": row.get("newsletter_date"), "masses": masses})
    return out


def on_its_front(key: str, status: dict, path: Path) -> str:
    """The date on the front of the paper that is up: this week's, or an earlier one when it was already kept for this week."""
    week, sha = str(status.get("target_date") or ""), (status["parishes"].get(key) or {}).get("last_pdf_sha256")
    earlier = (json.loads(path.read_text(encoding="utf-8")).get(week) or {}).get(key) if path.is_file() else None
    return earlier["printed"] if earlier and earlier.get("sha256") == sha else week


def proven(sunday: date, status: dict, read: dict[str, tuple[str, dict]], pages: Path = PAGES,
           path: Path = Path("none")) -> tuple[dict[str, dict], dict[str, str]]:
    """(entries, {parish: why not}). The paper must still be the one that was read: of the same week, and with that day in its words."""
    week = str(status.get("target_date") or "")
    entries, left = {}, {}
    for key, (folder, row) in sorted(read.items()):
        have = status["parishes"].get(key) or {}
        if have.get("outcome") != "ok" or have.get("last_pdf_week") != week or not have.get("last_pdf_sha256"):
            left[key] = "no paper of this week is up"
            continue
        if not week or not 0 < (sunday - date.fromisoformat(week)).days <= 14:
            left[key] = "that Sunday is not in the two weeks after this one"
            continue
        said = "; ".join(" ".join(filter(None, (str(m.get("time") or ""), str(m.get("church") or "")))) for m in row["masses"][:4])
        words = _text(folder, key, pages)
        if words.strip() and not re.search(rf"(?<!\d){sunday.day}(?!\d)|holy family|naofa|next sunday", words, re.I):
            left[key] = f"the paper that is up does not name the {sunday.day}th ({said})"
            continue
        entries[key] = {"sha256": have["last_pdf_sha256"], "printed": on_its_front(key, status, path),
                        "why": f"Masses of Sunday {sunday:%d/%m/%Y}: {said}"}
    return entries, left


def write(sunday: date, entries: dict[str, dict], path: Path, week: str = "") -> None:
    """The week in hand (*week*) and the Sundays after it are kept: an entry of a week that has passed is of no more use."""
    held = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    held = {day: rows for day, rows in held.items() if re.fullmatch(r"\d{4}-\d\d-\d\d", day) and day >= (week or sunday.isoformat())}
    held[sunday.isoformat()] = dict(sorted(entries.items()))
    path.write_text(json.dumps({"about": ABOUT, **dict(sorted(held.items()))}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None, status_path: Path = PARISH_STATUS_PATH, readings_dir: Path = READINGS, pages: Path = PAGES) -> int:
    ask = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ask.add_argument("sunday", type=date.fromisoformat)
    ask.add_argument("--read", nargs=2, metavar=("PARISH", "WORDS"), action="append", default=[])
    said = ask.parse_args(argv)
    if said.sunday.weekday() != 6:
        ask.error("that is not a Sunday")
    path = later_sundays_json(status_path)
    status = json.loads(Path(status_path).read_text(encoding="utf-8"))
    held = (json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}).get(said.sunday.isoformat()) or {}
    # What a person looked at stays while that paper is still the parish's; the rest is made again from the readings.
    entries = {key: row for key, row in held.items() if row.get("by") == "a person"
               and (status["parishes"].get(key) or {}).get("last_pdf_sha256") == row.get("sha256")}
    if not said.read:
        made, left = proven(said.sunday, status, readings(said.sunday, readings_dir), pages, path)
        entries = {**made, **entries}
        for key, why in left.items():
            if key not in entries:
                print(f"  not {key}: {why}")
    else:
        entries = {**held, **entries}
        for key, words in said.read:
            row = status["parishes"].get(key) or {}
            if row.get("outcome") != "ok" or row.get("last_pdf_week") != status.get("target_date") or not row.get("last_pdf_sha256"):
                raise SystemExit(f"{key}: no paper of {status.get('target_date')} is up")
            entries[key] = {"sha256": row["last_pdf_sha256"], "printed": on_its_front(key, status, path), "why": words, "by": "a person"}
    write(said.sunday, entries, path, str(status.get("target_date") or ""))
    print(f"{len(entries)} papers of {status.get('target_date')} are for {said.sunday} too")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
