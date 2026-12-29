"""Exams for the "What's on" pages, on newsletters read by hand by a helper that had not seen the method. Practice only: nothing here
touches the site, and nothing here costs anything.

    python scripts/whats_on_exam.py mark GIT ANSWERS [SET ...] [show]      the marks (ANSWERS: "rules", or answers.jsonl, or first.jsonl+second.jsonl)
    python scripts/whats_on_exam.py questions GIT OUT.jsonl [SET ...]      the questions for the reader (scripts/whats_on_reader.py)
    python scripts/whats_on_exam.py again GIT ANSWERS OUT.jsonl [SET ...]  the ones worth a second reading
    python scripts/whats_on_exam.py new GIT NAME SEED COMMIT:TODAY ...     draws a set nobody has tested on, for a helper to read by hand

GIT is a clone with the whole history: the newsletters are taken from it (tests/gold/whats_on_all/newsletters.json says which).
Sets: A to E, 24 or 25 newsletters each from every diocese but Raphoe, and R, Raphoe's five weeks (tests/gold/whats_on).
The questions go to the API worker as a batch (see notes/WHATS_ON.md); its answers.jsonl comes back here.
A set is only an exam once: after a rule or the question was changed because of it, draw a new one.
"""
from __future__ import annotations

import json
import random
import re
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
import enrich_site  # noqa: E402
import whats_on_cards as cards  # noqa: E402
import whats_on_check as check  # noqa: E402
import whats_on_reader as reader  # noqa: E402

GOLD = ROOT / "tests" / "gold" / "whats_on_all"
LISTED = GOLD / "newsletters.json"
OWNER_LEAVES_OUT = re.compile(r"anam cara|\bCOPD\b", re.I)  # support groups: in some hand readings, never on the page


def _git(git: str, *args: str) -> bytes:
    return subprocess.run(["git", "-C", git, *args], capture_output=True, check=True).stdout


def _notices(pdf: bytes, page: str) -> list[dict]:
    lines = [str(p) for p in enrich_site._paragraphs(page, fix=False)]
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "a.pdf"
        path.write_bytes(pdf)
        return cards.parish_notices(path, page, lines, {w for w in re.findall(r"\w{3,}", " ".join(lines).lower())})


def papers(git: str, name: str) -> dict:
    """{key: (newsletter date, notices, today)} of a set."""
    if name.startswith("2026-"):
        with tempfile.TemporaryDirectory() as folder:
            return {k: (issue, found, date.fromisoformat(name)) for k, (issue, found) in check.read_week(name, git, Path(folder)).items()}
    out = {}
    for key, row in json.loads(LISTED.read_text(encoding="utf-8"))[name].items():
        page = _git(git, "cat-file", "blob", row["text"]).decode("utf-8", "replace")
        out[key] = (date.fromisoformat(row["issue"]), _notices(_git(git, "cat-file", "blob", row["pdf"]), page), date.fromisoformat(row["today"]))
    return out


def key_of(name: str) -> list[dict]:
    path = check.GOLD / f"{name}.json" if name.startswith("2026-") else GOLD / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def sets(asked: list[str]) -> list[str]:
    everything = [*sorted(json.loads(LISTED.read_text(encoding="utf-8"))), "R"]
    names = [a for a in asked if a in everything or a.startswith("2026-")] or everything
    return [w for n in names for w in (sorted(p.stem for p in check.GOLD.glob("2026-*.json")) if n == "R" else [n])]


def answers(files: str) -> dict[str, str]:
    """{"SET:key": answer} from the worker's answers.jsonl, a second reading put after the first."""
    out: dict[str, str] = {}
    for path in files.split("+") if files != "rules" else []:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            key = row["custom_id"].replace("__", ":", 1)
            out[key] = reader.AGAIN.join(t for t in (out.get(key), row.get("text")) if t)
    return out


def about(card: dict, words: str, item: dict) -> bool:
    """Is this card the event of the hand reading? Its words are there, or its name and its day agree."""
    said = f"{card['heading']} {words}"
    return check.cover(item["name_quote"], said) >= 0.85 or max(check.cover(item["title"].split(" (")[0], said), check.cover(card["heading"], f"{item['title']} {item['name_quote']}")) >= 0.75 \
        and bool(check.right_day(card, item) or item["when"][:12] in words)


def mark(git: str, files: str, names: list[str], show: bool) -> int:
    given, total = answers(files), Counter()
    for name in names:
        read, tally, used, made = papers(git, name), Counter(), set(), []
        for today in sorted({t for *_, t in read.values()}):
            part = {k: (issue, found) for k, (issue, found, t) in read.items() if t == today}
            made += cards.build(part, today, gated=not name.startswith("2026-") or files != "rules", answers={k: given[f"{name}:{k}"] for k in part if f"{name}:{k}" in given})
        shown = [(c, s["parish"], " ".join(s["lines"])) for c in made for s in (c, *c["also"])]
        for item in key_of(name):
            hits = [c for c, parish, words in shown if parish == item["parish"] and about(c, words, item)]
            used |= {id(c) for c in hits}
            if item["class"] != "R" or item["parish"] not in read or OWNER_LEAVES_OUT.search(item["title"]):
                continue
            tally["real"] += 1
            tally["found"] += bool(hits)
            verdicts = [check.right_day(c, item) for c in hits]
            best = "right" if any(verdicts) else "look" if False in verdicts else "no day" if hits else "missed"
            tally[best] += 1
            if show and best != "right":
                print(f"  {best:7} {name} {item['parish'][:20]} | {item['title'][:46]} | {item['when'][:36]} <- {[(c['heading'][:30], {k: v for k, v in c['when'].items() if k != 'shown'}) for c in hits][:2]}")
        spare = [c for c in made if id(c) not in used]
        tally.update(cards=len(made), spare=len(spare))
        if show:
            for c in spare:
                print(f"  extra   {name} {c['parish'][:20]} | {c['heading'][:60]} | {c['when']}")
        print(_line(name, tally))
        total.update(tally)
    print(_line("ALL", total))
    return 0


def _line(name: str, t: Counter) -> str:
    return (f"{name}: {t['found']} of {t['real']} events = {100 * t['found'] / max(1, t['real']):.1f}% | day shown and right {t['right']}, to look at {t['look']}, "
            f"no day shown {t['no day']} | {t['cards']} cards, {t['spare']} not in the hand reading")


def _write(path: str, rows: list[dict]) -> int:
    Path(path).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"{len(rows)} questions in {path}; about {len(rows) * 0.0007:.2f} dollars to ask, at most {sum(reader.dearest(r["text"]) for r in rows):.2f}")
    return 0


def questions(git: str, out: str, names: list[str], files: str = "") -> int:
    given, rows = answers(files) if files else {}, []
    for name in names:
        for key, (issue, found, today) in papers(git, name).items():
            if (boxes := reader.boxes(found)) and (not files or reader.overlooked(key, issue, found, given.get(f"{name}:{key}", ""), today)):
                rows.append({"custom_id": f"{name}__{key}"[:64], "text": reader.question(boxes, issue)})
    return _write(out, rows)


def new(git: str, name: str, seed: str, weeks: list[str]) -> int:
    """One newsletter from each diocese, spread over the weeks, never one that is already in a set."""
    listed = json.loads(LISTED.read_text(encoding="utf-8"))
    used, chosen, text, rng = {k for n, s in listed.items() if n != name for k in s}, {}, [], random.Random(int(seed))
    by_week = []
    for week in weeks:
        commit, day = week.split(":")
        blobs = {l.split("\t")[1]: l.split()[2] for l in _git(git, "ls-tree", "-r", commit, "--", "docs/parishes").decode().splitlines()}
        status = json.loads(_git(git, "show", f"{commit}:parishes/parish_status.json"))["parishes"]
        by_week.append((date.fromisoformat(day), blobs, status))
    for n, folder in enumerate(sorted({p.split("/")[2] for _, blobs, _ in by_week for p in blobs if p.count("/") > 2} - {"raphoe"})):
        for today, blobs, status in by_week[n % len(by_week):] + by_week[:n % len(by_week)]:
            keys = [p.split("/")[-1][:-9] for p in blobs if p.startswith(f"docs/parishes/{folder}/") and p.endswith("-ocr.html")]
            rng.shuffle(keys)
            for key in keys:
                issue = str((status.get(key) or {}).get("bulletin_date") or "")
                pdf, page = (blobs.get(f"docs/parishes/{folder}/{key}{end}") for end in (".pdf", "-ocr.html"))
                if key in used or not pdf or not issue or not 0 <= (today - date.fromisoformat(issue)).days <= 4:
                    continue
                body = _git(git, "cat-file", "blob", page).decode("utf-8", "replace")
                lines = [str(p) for p in enrich_site._paragraphs(body, fix=False)]
                if 2500 < sum(map(len, lines)) < 16000 and _notices(_git(git, "cat-file", "blob", pdf), body):
                    chosen[key] = {"diocese": folder, "issue": issue, "today": today.isoformat(), "pdf": pdf, "text": page}
                    text.append(f"=== {key} ({folder}, newsletter dated {issue}; today is {today:%A %d/%m/%Y}) ===\n" + "\n".join(lines))
                    break
            else:
                continue
            break
    LISTED.write_text(json.dumps({**listed, name: chosen}, indent=1), encoding="utf-8")
    Path(f"{name}.txt").write_text("\n\n".join(text), encoding="utf-8")
    print(f"{len(chosen)} newsletters in {name}.txt: a helper reads them by tests/gold/whats_on_all/RULES.md and writes tests/gold/whats_on_all/{name}.json. Keep {name}.txt out of git.")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) < 3 or argv[0] not in ("mark", "questions", "again", "new"):
        raise SystemExit(__doc__)
    what, git, first, *rest = argv
    if what == "mark":
        return mark(git, first, sets(rest), "show" in rest)
    if what == "questions":
        return questions(git, first, sets(rest))
    if what == "again":
        return questions(git, rest[0], sets(rest[1:]), first)
    return new(git, first, rest[0], rest[1:])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
