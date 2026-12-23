"""Which of this week's papers are for a later Sunday too? Before Christmas many parishes bring out one paper for two or three Sundays.

python -m scripts.also_for_later_sundays 2026-12-27
                lists, by exact file, every accepted paper that prints that Sunday's Masses. The proof is what the readers
                wrote down when they read each paper in full (parishes/christmas_2026/*.json), checked against the paper.
                A paper that announces another one for that Sunday ("notices for next weekend's newsletter by Tuesday") is
                left out, and its words are shown.
python -m scripts.also_for_later_sundays 2026-12-27 --next
                changes nothing: prints what every accepted paper says about the next one. Read this before the list is used.
python -m scripts.also_for_later_sundays 2026-12-27 --read bandon "Sunday 27th December 11am"
                one paper that a person looked at, with the words on it that prove it
python -m scripts.also_for_later_sundays 2026-12-27 --none bandon "No newsletter until 10th January"
                the same, and those words say that no other paper comes out for that Sunday
python -m scripts.also_for_later_sundays 2026-12-27 --coming trim "Next week we will publish an excerpt"
                its words say that another one is coming for that Sunday: this paper is never kept for it

Written to parishes/also_for_later_sundays.json. The harvest keeps such a paper when the parish has nothing newer
(harvester/keep_this_week.py), and the parish's page says that it is the paper of the earlier Sunday and for this one too.
A new paper has another fingerprint, so an entry never outlives its paper. No reading service is used.
"""
from __future__ import annotations

import argparse
import html
import json
import re
from datetime import date, timedelta
from pathlib import Path

from harvester.keep_this_week import later_sundays_json
from harvester.parish_status import PARISH_STATUS_PATH

READINGS = Path("parishes/christmas_2026")
PAGES = Path("docs/parishes")
ABOUT = ("Papers of an earlier Sunday that are for a later Sunday too, by exact file, with the words that prove it. no_other: its own "
         "words that no other comes out for that Sunday. another_is_coming: papers that announce another one for that Sunday, never "
         "kept for it. Written by scripts/also_for_later_sundays.py; read by harvester/keep_this_week.py.")
COMING = "another_is_coming"
PAPER = r"(?:news\s?-?\s?letters?|bulletins?|nuachtlitir|parish (?:news|notes))"


def _text(folder: str, key: str, pages: Path) -> str:
    """The words of the parish's paper as they stand on its text page."""
    try:
        page = (pages / folder / f"{key}-ocr.html").read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style)\b.*?</\1>", " ", page))))


def announced(words: str, sunday: date) -> str:
    """The words by which a paper announces another one for *sunday*; '' when it does not.

    23/12/2026: of the 432 papers first listed for 27/12, 21 said that a new one was coming for that very Sunday.
    """
    ordinal = r"\s?(?:st|nd|rd|th)?\b"
    that_day = rf"(?:{(sunday - timedelta(days=1)).day}{ordinal}\s?[/&-]\s?)?{sunday.day}{ordinal}"
    before_it = rf"\b(?:{'|'.join(str((sunday - timedelta(days=n)).day) for n in (6, 5, 4, 3))}){ordinal}"
    for way in (rf"{PAPER}\W*(?:(?:for|of|on|dated?s?|next|the|sun(?:day)?|weekend)\W*)*{that_day}",
                rf"next week(?:end)?\W?s? {PAPER}\W[^.!?]{{0,40}}\b(?:must|need|by|submitted|received)\b",
                rf"{PAPER}\W[^.!?]{{0,30}}next week(?:end)?\W[^.!?]{{0,60}}\b(?:must|need|given|by|submitted|received)\b",
                r"next week we (?:will|shall) (?:publish|print|carry)",
                rf"joint {PAPER} next week",
                rf"{PAPER}\W[^.!?]{{0,90}}\b(?:by|no later than|before)\b[^.!?]{{0,60}}{before_it}",
                rf"{PAPER}\W[^.!?]{{0,60}}\b(?:printed|published|available|out)\b[^.!?]{{0,30}}\b(?:christmas eve|on (?:wednes|thurs)day this)"):
        for m in re.finditer(way, words, re.I):
            if not re.search(r"\b(?:no|not|last|until)\b", words[max(0, m.start() - 45):m.start()], re.I):
                return words[max(0, m.start() - 60):m.end() + 40].strip()
    return ""


def about_the_next(words: str) -> list[str]:
    """Every sentence of a paper that says something about a next, last or missing paper, or by when to send notices."""
    out = []
    for m in re.finditer(rf"[^.!?•*]{{0,170}}\b{PAPER}\b[^.!?•*]{{0,190}}|[^.!?•*]{{0,60}}next week we (?:will|shall)[^.!?•*]{{0,90}}", words, re.I):
        if re.search(r"\b(?:next|no|last|until|deadline|resume|by|before|january|jan|eanáir|christmas eve|weeks)\b", m[0], re.I):
            out.append(m[0].strip())
    return out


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
        if another := announced(words, sunday):
            left[key] = f"it says that another one is coming: {another}"
            continue
        entries[key] = {"sha256": have["last_pdf_sha256"], "printed": on_its_front(key, status, path),
                        "why": f"Masses of Sunday {sunday:%d/%m/%Y}: {said}"}
    return entries, left


def write(sunday: date, entries: dict[str, dict], path: Path, week: str = "", coming: dict[str, dict] | None = None) -> None:
    """The week in hand (*week*) and the Sundays after it are kept: an entry of a week that has passed is of no more use."""
    held = _held(path)
    old_coming = held.pop(COMING, None) or {}
    keep = lambda days: {day: rows for day, rows in days.items() if re.fullmatch(r"\d{4}-\d\d-\d\d", day) and day >= (week or sunday.isoformat())}  # noqa: E731
    days, announcing = keep(held), keep(old_coming)
    days[sunday.isoformat()] = dict(sorted(entries.items()))
    if coming is not None:
        announcing[sunday.isoformat()] = dict(sorted(coming.items()))
    path.write_text(json.dumps({"about": ABOUT, **dict(sorted(days.items())), COMING: {d: r for d, r in sorted(announcing.items()) if r}},
                               ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _held(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def main(argv: list[str] | None = None, status_path: Path = PARISH_STATUS_PATH, readings_dir: Path = READINGS, pages: Path = PAGES) -> int:
    ask = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ask.add_argument("sunday", type=date.fromisoformat)
    ask.add_argument("--next", action="store_true")
    for way in ("--read", "--none", "--coming"):
        ask.add_argument(way, nargs=2, metavar=("PARISH", "WORDS"), action="append", default=[])
    said = ask.parse_args(argv)
    if said.sunday.weekday() != 6:
        ask.error("that is not a Sunday")
    path, day = later_sundays_json(status_path), said.sunday.isoformat()
    status = json.loads(Path(status_path).read_text(encoding="utf-8"))
    have = lambda key: status["parishes"].get(key) or {}  # noqa: E731
    if said.next:
        for page in sorted(pages.glob("*/*-ocr.html")):
            key = page.name.removesuffix("-ocr.html")
            if have(key).get("outcome") == "ok":
                for line in about_the_next(_text(page.parent.name, key, pages)):
                    print(f"{key}: {line}")
        return 0
    held = _held(path)
    still = lambda rows: {key: row for key, row in (rows or {}).items() if have(key).get("last_pdf_sha256") == row.get("sha256")}  # noqa: E731
    coming = still((held.get(COMING) or {}).get(day))
    # What a person looked at stays while that paper is still the parish's; the rest is made again from the readings.
    entries = {key: row for key, row in still(held.get(day)).items() if row.get("by") == "a person"}
    by_hand = said.read + said.none + said.coming
    if not by_hand:
        made, left = proven(said.sunday, status, readings(said.sunday, readings_dir), pages, path)
        entries = {**made, **entries}
        for key, why in left.items():
            if key not in entries and key not in coming:
                print(f"  not {key}: {why}")
    else:
        entries = {**(held.get(day) or {}), **entries}
        for key, words in by_hand:
            row = have(key)
            if row.get("outcome") != "ok" or row.get("last_pdf_week") != status.get("target_date") or not row.get("last_pdf_sha256"):
                raise SystemExit(f"{key}: no paper of {status.get('target_date')} is up")
        for key, words in said.read + said.none:
            coming.pop(key, None)
            old = entries.get(key) or {"sha256": have(key)["last_pdf_sha256"], "printed": on_its_front(key, status, path), "why": words}
            entries[key] = {**old, "by": "a person", "no_other": words}
            if [key, words] in said.read:
                entries[key] = {**entries[key], "why": words}
                entries[key].pop("no_other")
        for key, words in said.coming:
            coming[key] = {"sha256": have(key)["last_pdf_sha256"], "words": words}
    entries = {key: row for key, row in entries.items() if key not in coming}
    write(said.sunday, entries, path, str(status.get("target_date") or ""), coming)
    print(f"{len(entries)} papers of {status.get('target_date')} are for {said.sunday} too; {sum('no_other' in row for row in entries.values())} "
          f"say that no other comes out; {len(coming)} say that another one is coming")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
