"""Mark the Raphoe "What's on" cards against hand-read weeks (free; run by hand, needs the full git history).

    python scripts/whats_on_check.py [GIT_FOLDER]

tests/gold/whats_on/ holds the answer keys: one JSON per week, each item quoted from the newsletter by
a helper that had not seen the method (RULES.md). newsletters.json says which saved files they were read from.
"R" items must be on the page. "E" items may go either way and are never counted as missed.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import enrich_site  # noqa: E402
import whats_on_cards as cards  # noqa: E402
import whats_on_dates as dates  # noqa: E402

GOLD = ROOT / "tests" / "gold" / "whats_on"
OLD = {  # weeks-old newsletters in that week's folder: the live page never quotes them
    "2026-09-06": {"holy-cross-church", "drive-1jmslbrliw", "glenfin-parish", "kilbarron"},
    "2026-10-11": {"holy-cross-church", "rathmullan", "kilbarron", "newtownkilleaparish", "kincasslagh",
                   "drive-1hh7w-ew0v", "drive-1jmslbrliw", "drive-1rjeey-ayy"},
}


def squeeze(text: str) -> str:
    return re.sub(r"[^a-z0-9áéíóú]+", "", cards.notices_.clean(text.replace("\ufffd", "ti")).lower())


def cover(quote: str, text: str) -> float:
    words, inside = [w for w in map(squeeze, quote.split()) if len(w) > 1], squeeze(text)
    return sum(w in inside for w in words) / len(words) if words else 1.0


def read_week(week: str, git: str, folder: Path) -> dict:
    listed = json.loads((GOLD / "newsletters.json").read_text(encoding="utf-8"))[week]
    blob = lambda sha: subprocess.run(["git", "-C", git, "cat-file", "blob", sha], capture_output=True, check=True).stdout
    pages, sunday = {}, date.fromisoformat(week)
    for key, row in listed.items():
        if key in OLD.get(week, {"rathmullan", "holy-cross-church"}):
            continue
        html = blob(row["text"]).decode("utf-8", "replace") if row["text"] else ""
        if row["pdf"]:
            (folder / f"{key}.pdf").write_bytes(blob(row["pdf"]))
        issue = date.fromisoformat(row["issue"]) if row["issue"] else sunday
        pages[key] = (issue if abs((issue - sunday).days) <= 21 else sunday, html, [str(p) for p in enrich_site._paragraphs(html, fix=False)])
    known = {w for _, _, lines in pages.values() for w in re.findall(r"\w{3,}", " ".join(lines).lower())}
    return {key: (issue, cards.parish_notices(folder / f"{key}.pdf", html, lines, known)) for key, (issue, html, lines) in pages.items()}


def right_day(card: dict, item: dict) -> bool | None:
    """Does the day on the card agree with the hand reading? None when the card gives no day."""
    when, start, weekly = card["when"], item.get("start"), {d.lower() for d in item.get("weekly") or []}
    if "date" in when or "dates" in when:
        return start in when.get("dates", [when.get("date")]) or bool(start and "until" in when and when["date"] <= start <= when["until"])
    if shown := when.get("weekly") or when.get("printed"):
        return weekly <= set(shown) if weekly else bool(start and dates.NAMES[date.fromisoformat(start).weekday()] in shown)
    return None


def right_time(card: dict, item: dict) -> bool | None:
    """Is the hour on the card one the hand reading has? None when either gives no time."""
    read = [(int(m[1]) % 12, m[2] or "00") for m in re.finditer(r"(?<!\d)(\d{1,2})(?:[:.](\d\d))?(?=\s*(?:[ap]m|noon|-|–|to\b|[ir]\.?n|o.?clock|,|\)|$))", re.sub(r"\d{1,2}(?:st|nd|rd|th)?\s+(?:[A-Z][a-z]{2})|\b(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun) \d{1,2} ", " ", item["when"]), re.I)]
    return cards.clock(card["time"]) in read if card["time"] and read else None


def main(git: str = str(ROOT), gate: str = "") -> int:
    """gate: anything, to mark the way every other diocese's page is made (scripts/whats_on_gate.py)."""
    for path in sorted(GOLD.glob("2026-*.json")):
        week = path.stem
        with tempfile.TemporaryDirectory() as folder:
            read = read_week(week, git, Path(folder))
        made = cards.build(read, date.fromisoformat(week), gated=bool(gate))
        real = found = right = wrong = hours = 0
        for item in json.loads(path.read_text(encoding="utf-8")):
            if item["parish"] not in read or item["class"] != "R":
                continue
            real += 1
            name = item["title"].split(",")[0].split(" (")[0]
            start = item.get("start")
            hits = [c for c in made for s in [c, *c["also"]] if s["parish"] == item["parish"] and (
                cover(item["name_quote"], " ".join(s["lines"])) >= 0.85
                or c["kind"] == "prayer" and len(" ".join(s["lines"])) < 160 and cover(name, " ".join(s["lines"])) == 1
                and (not start or dates.NAMES[date.fromisoformat(start).weekday()][:3] in " ".join(s["lines"]).lower()))]
            if not hits:
                print(f"  {week} missed: {item['parish']}: {item['title']} ({item['when']})")
                continue
            found += 1
            verdicts = [v for c in hits if (v := right_day(c, item)) is not None]
            right += any(verdicts)
            timed = [v for c in hits if right_day(c, item) and (v := right_time(c, item)) is not None]
            hours += any(timed)
            if timed and not any(timed):
                print(f"  {week} look at the time: {item['parish']}: {item['title']} ({item['when']}), card says {[c['time'] for c in hits]}")
            if verdicts and not any(verdicts):
                wrong += 1
                print(f"  {week} look at: {item['parish']}: {item['title']} ({item['when']}), card says {hits[0]['when']}")
        print(f"{week}: {found} of {real} real events = {100 * found / real:.1f}%; day shown and right {right}, to look at {wrong}; time shown and right {hours}; {len(made)} cards")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
