"""Parish office opening times, as printed in the newsletter (Frank, 02/01/2027).

Run by hand: ``python3 scripts/office_hours.py`` reads the last weeks' newsletter text pages from git and
saves ``parishes/office_hours.json``. Check the result by hand before using it. First: git fetch --shallow-since="6 weeks ago" origin main.
A time is kept only when the same words are printed in at least 3 different weeks. No AI, no guessing.
"""
from __future__ import annotations

import html
import json
import re
import subprocess
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "parishes" / "office_hours.json"

_DAY = r"(?:mon|tues?|wed(?:nes)?|thur?s?|fri|satur|sat|sun)(?:day)?s?\b\.?"
_TIME = r"(?:\d{1,2}(?:[.:]\d{2})?\s?(?:a\.?m\.?|p\.?m\.?|noon)|\d{1,2}[.:]\d{2}|12 ?noon|noon)"
_WORD = rf"(?:{_DAY}|{_TIME}|\d{{1,2}}(?=\s?(?:-|–|—|to)\s?\d)|to|and|from|only|closed|morning|afternoon|each|every|weekdays?|half[- ]day|-|–|—|&|,|;|:|\.|/|\||\(|\))"
_START = re.compile(
    r"\b(?:opening (?:hours|times) (?:of|for) (?:the )?(?:(?:parish|pastoral) (?:centre )?)?office|"
    r"(?:(?:parish|pastoral|sacristy) (?:centre )?)?office(?:'s)?\W{0,3}"
    r"(?:(?:is |will be )?open(?:s|ing)?(?: hours| times)?|(?:opening )?(?:hours|times)))\b"
    r"\s*(?:are|is|:|-|–|\()?\s*(?:from\s+)?", re.I)
_RUN = re.compile(rf"(?:\s*{_WORD})+", re.I)


def hours_in(text: str) -> str:
    """The days and times printed straight after "Office hours", word for word, or ""."""
    text = " ".join(text.split())
    for m in _START.finditer(text):
        run = _RUN.match(text, m.end())
        said = run[0].strip(" ,;:.-–—&|(/") if run else ""
        said = re.sub(r"\s+(?:and|from|to|each|every)$", "", said, flags=re.I)
        said = re.sub(r"\s*\(?closed\)?$|\s+\d$", "", said, flags=re.I).strip(" ,;:.-–—&|(/")
        if said.count(")") > said.count("("):
            said = said.replace(")", "") if "(" not in said else said.rstrip(")")
        if said.count("(") > said.count(")"):
            said += ")"
        days, times = re.findall(_DAY, said, re.I), re.findall(_TIME, said, re.I)
        if 10 <= len(said) <= 160 and times and (days or re.search("weekday", said, re.I)) and re.search(_TIME + "|closed", said, re.I):
            return said
    return ""


def _same(said: str) -> str:
    return re.sub(r"[^a-z0-9]", "", said.lower().replace("noon", "pm").replace("to", "-"))


def agreed(weeks: dict[tuple, str], need: int = 3) -> str:
    """The newest wording of the times printed in at least ``need`` weeks; "" when there are none; a tie goes to the later one."""
    seen = defaultdict(list)
    for week, said in weeks.items():
        seen[_same(said)].append((week, said))
    best = sorted((v for v in seen.values() if len(v) >= need), key=lambda v: (len(v), max(v)), reverse=True)
    return max(best[0])[1] if best else ""


def _git(*args: str, stdin: bytes | None = None) -> bytes:
    return subprocess.run(["git", "-C", str(ROOT), *args], input=stdin, capture_output=True, check=True, timeout=900).stdout


# Dropped by hand check on 02/01/2027: another body's hours, or not seen on three newsletter dates.
_SKIP = {"cooley", "ballincollig", "ballinora", "kilmurry", "mooncoin", "castledergparish", "drumquinparish",
         "parishofaghyaran"}
# Two offices in one newsletter: the parish's own, as printed.
_FIXED = {"lurganstpauls": "Monday to Friday 9.00am to 12.30pm"}


def main(weeks: int = 6) -> None:
    since = (date.today() - timedelta(weeks=weeks)).isoformat()
    log = _git("log", "--no-renames", "--raw", "--no-abbrev", f"--since={since}", "--format=@%cs", "--", "docs/parishes")
    blobs: dict[tuple, str] = {}
    when = ""
    for line in log.decode("utf-8", "replace").splitlines():
        if line.startswith("@"):
            when = line[1:]
            continue
        if not line.startswith(":"):
            continue
        meta, name = line.split("\t", 1)
        m = re.fullmatch(r"docs/parishes/([\w-]+)/([\w-]+?)-ocr\.html", name)
        blob = meta.split()[3]
        if m and set(blob) != {"0"}:
            blobs.setdefault((m[1], m[2], date.fromisoformat(when).isocalendar()[:2]), blob)
    wanted = sorted(set(blobs.values()))
    for i in range(0, len(wanted), 500):     # a partial clone fetches them in bunches
        _git("-c", "fetch.negotiationAlgorithm=noop", "fetch", "origin", "--no-tags", "--no-write-fetch-head",
             "--filter=blob:none", "--stdin", stdin="\n".join(wanted[i:i + 500]).encode())
    found: dict[tuple, dict] = defaultdict(dict)
    for (dio, parish, week), blob in blobs.items():
        page = _git("cat-file", "blob", blob).decode("utf-8", "replace")
        page = re.sub(r"(?s)<(script|style|nav|header|footer)\b.*?</\1>", " ", page)
        said = hours_in(html.unescape(re.sub(r"<[^>]+>", " ", page)))
        if said:
            found[(dio, parish)][week] = said
    out: dict[str, dict] = {}
    for (dio, parish), by_week in sorted(found.items()):
        if parish not in _SKIP and (said := agreed(by_week)):
            out.setdefault(dio, {})[parish] = _FIXED.get(parish, said)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"printed at all: {len(found)} newsletters; same in 3 weeks: {sum(map(len, out.values()))}")


if __name__ == "__main__":
    main()
