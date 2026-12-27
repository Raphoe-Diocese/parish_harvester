"""TRIAL, not live: a reader-picked "What's on" list for Raphoe (27/12/2026).

A free reader (Gemini, then Groq) only answers with line numbers and dates.
Every word of an event is copied from the newsletter by this file, the date
or weekday must be printed in or beside those lines, and every dated line
left over is listed. Nothing here writes to docs/ or changes the site.

Usage: python scripts/whats_on.py OUT_DIR
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from enrich_site import _paragraphs  # noqa: E402
from harvester.gemini_models import gemini_models, is_model_missing_error  # noqa: E402

WINDOW = (date(2026, 12, 27), date(2027, 2, 7))
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODELS = ("openai/gpt-oss-120b", "openai/gpt-oss-20b")  # as harvester/ai_router.py
ATTEMPTS = 3  # one call and at most two retries per parish
BESIDE = 2  # lines either side of a range that may carry its date
LONGEST = 16

WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
_WD_PATTERNS = (
    r"mon(?:days?)?|luain", r"tue(?:s|sdays?)?|m[áa]irt", r"wed(?:s|nesdays?)?|c[ée]adaoine?",
    r"thu(?:rs?|rsdays?)?|d[ée]ardaoin|diardaoin", r"fri(?:days?)?|aoine", r"saturdays?|satharn|sathairn",
    r"sundays?|domhnaigh|domhnach",
)
_WD_RE = [re.compile(rf"(?<!\w)(?:{p})(?!\w)", re.I) for p in _WD_PATTERNS]
_MONTH_NAMES = {
    "jan": 1, "january": 1, "eanáir": 1, "eanair": 1, "feb": 2, "february": 2, "feabhra": 2,
    "mar": 3, "march": 3, "márta": 3, "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6,
    "jul": 7, "july": 7, "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
    "nollag": 12, "nollaig": 12,
}
_MONTH = "(?:" + "|".join(sorted(_MONTH_NAMES, key=len, reverse=True)) + ")"
_ORD = r"(?:st|nd|rd|th|ú|adh|d)?"
_DAY_MONTH = re.compile(
    rf"(?<![\w.:/€£])(\d{{1,2}}){_ORD}(?:\s*(?:&|and|-|–)\s*(?:\w+day\s+)?(\d{{1,2}}){_ORD})?"
    rf"\s*(?:of\s+)?(?:mí\s+(?:na\s+)?)?({_MONTH})(?!\w)", re.I)
_MONTH_DAY = re.compile(rf"(?<!\w)({_MONTH})\.?\s+(\d{{1,2}}){_ORD}(?![\w:]|\.\d)", re.I)
_NUMERIC = re.compile(r"(?<![\w.:/€£])(\d{1,2})([./])(\d{1,2})(?:\2(20\d\d|\d\d))?(?![\w/]|\.\d)")
_UNTIL = re.compile(r"\b(?:until|till|up to|ends? on|go dt[íi])\b(.{0,30})", re.I)


def _resolve(day: int, month: int, issue: date, year: int | None = None) -> date | None:
    """The printed day and month; without a year, the one nearest after the issue."""
    for y in ([year] if year else [issue.year - 1, issue.year, issue.year + 1]):
        try:
            found = date(y, month, day)
        except ValueError:
            continue
        if year or -90 <= (found - issue).days <= 275:
            return found
    return None


def dates_in(text: str, issue: date) -> set[date]:
    found = []
    for m in _DAY_MONTH.finditer(text):
        month = _MONTH_NAMES[m[3].lower()]
        found += [_resolve(int(d), month, issue) for d in (m[1], m[2]) if d]
    for m in _MONTH_DAY.finditer(text):
        found.append(_resolve(int(m[2]), _MONTH_NAMES[m[1].lower()], issue))
    for m in _NUMERIC.finditer(text):
        # "11.30" is a time: a dotted date needs its year or must not look like one.
        if m[2] == "." and not m[4]:
            continue
        year = int(m[4]) % 100 + 2000 if m[4] else None
        found.append(_resolve(int(m[1]), int(m[3]), issue, year))
    return {d for d in found if d}


def weekdays_in(text: str) -> set[str]:
    return {name for name, rx in zip(WEEKDAYS, _WD_RE) if rx.search(text)}


def is_dated(text: str, issue: date) -> bool:
    return bool(weekdays_in(text) or dates_in(text, issue))


def numbered_lines(page_html: str) -> list[str]:
    return _paragraphs(page_html, fix=False)


def page_meta(page_html: str) -> tuple[str, date]:
    name = re.search(r'data-parish-name="([^"]*)"', page_html)
    issue = re.search(r'class="ocr-parish-date">\s*(\d\d)/(\d\d)/(20\d\d)', page_html)
    return (name[1] if name else "?",
            date(int(issue[3]), int(issue[2]), int(issue[1])) if issue else WINDOW[0])


def _whole_sentences(lines: list[str], start: int, end: int) -> tuple[int, int]:
    """Widen a range that starts or stops in the middle of a sentence."""
    def runs_on(a: str, b: str) -> bool:
        return not re.search(r"[.!?:]\W*$", a) and b[:1].islower()
    while start > 1 and runs_on(lines[start - 2], lines[start - 1]):
        start -= 1
    while end < len(lines) and runs_on(lines[end - 1], lines[end]):
        end += 1
    return start, end


def _iso(value) -> date | None:
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


def verify(answer: dict, lines: list[str], issue: date, parish: str) -> tuple[list[dict], list[dict]]:
    """(events to list, events held back with the reason). Words come from ``lines`` only."""
    good, held = [], []
    for item in answer.get("events") or []:
        try:
            start, end = int(item["start"]), int(item["end"])
        except (KeyError, TypeError, ValueError):
            held.append({"parish": parish, "why": f"no line numbers: {item}"[:160]})
            continue
        if not 1 <= start <= end <= len(lines) or end - start >= LONGEST:
            held.append({"parish": parish, "start": start, "end": end, "why": "bad or over-long line range"})
            continue
        start, end = _whole_sentences(lines, start, end)
        words = lines[start - 1:end]
        inside = " \n".join(words)
        beside = " \n".join(lines[max(0, start - 1 - BESIDE):end + BESIDE])
        event = {"parish": parish, "start": start, "end": end, "lines": words,
                 "issue": issue.isoformat(), "date": None, "until": None, "weekly": []}

        def hold(why: str) -> None:
            held.append({**event, "why": why})

        weekly = [str(w).strip().lower() for w in item.get("weekly") or []]
        if weekly:
            missing = [w for w in weekly if w not in weekdays_in(beside)]
            if missing:
                hold(f"weekly day not printed there: {missing}")
            else:
                good.append({**event, "weekly": weekly})
            continue

        when, until = _iso(item.get("date")), _iso(item.get("until"))
        ends = set()
        for m in _UNTIL.finditer(inside):
            ends |= dates_in(m[1], issue)
        if ends:
            until = max(ends)
        if until:
            if until not in dates_in(beside, issue):
                hold(f"end date {until} not printed there")
                continue
            if not when or when not in dates_in(beside, issue):
                when = max(issue, WINDOW[0])
        elif not when:
            hold("no date, end date or weekly day")
            continue
        else:
            own = dates_in(inside, issue)
            printed = when in (own or dates_in(beside, issue))
            by_weekday = (not own and WEEKDAYS[when.weekday()] in weekdays_in(beside)
                          and timedelta(0) <= when - issue <= timedelta(days=7))
            if not (printed or by_weekday):
                hold(f"date {when} not printed there")
                continue
        if (until or when) < WINDOW[0] or when > WINDOW[1]:
            hold(f"outside the window ({when})")
            continue
        good.append({**event, "date": when.isoformat(), "until": until.isoformat() if until else None})
    return good, held


def unaccounted(answer: dict, lines: list[str], issue: date, events: list[dict]) -> list[tuple[int, str]]:
    """Dated lines that are in no event and have no rejection."""
    covered: set[int] = set()
    for event in events:
        if "start" in event:
            covered.update(range(event["start"], event["end"] + 1))
    for item in answer.get("rejected") or []:
        try:
            first = int(item.get("start", item.get("line")))
            covered.update(range(first, int(item.get("end", first)) + 1))
        except (AttributeError, TypeError, ValueError):
            continue
    return [(n, text) for n, text in enumerate(lines, 1) if n not in covered and is_dated(text, issue)]


_COMMON = set("""the and for with from will all are our your you this that have has was were been being they their
every each week weeks weekly night evening morning day days held hold holding take takes place taking everyone welcome
please come join more information contact details further also again new next year years happy christmas parish
church hall centre group groups support thank thanks monday tuesday wednesday thursday friday saturday sunday january
february march december nollag quiz bingo snowball prizes raffle jackpot club""".split())


def _keywords(event: dict) -> set[str]:
    text = " ".join(event["lines"]).lower()
    return {w for w in re.findall(r"[^\W\d_]{3,}", text) if w not in _COMMON}


def same_event(a: dict, b: dict) -> bool:
    if (a["date"], a["weekly"]) != (b["date"], b["weekly"]) and not (a["until"] and a["until"] == b["until"]):
        return False
    one, two = _keywords(a), _keywords(b)
    shared = len(one & two)
    return shared >= 3 and shared / min(len(one), len(two)) >= 0.5


def merge(events: list[dict]) -> list[dict]:
    """One entry per event; the fullest newsletter's words are shown, the rest are named."""
    merged: list[dict] = []
    for event in sorted(events, key=lambda e: -sum(map(len, e["lines"]))):
        for kept in merged:
            if event["parish"] not in kept["parishes"] and same_event(kept, event):
                kept["parishes"].append(event["parish"])
                kept["also"].append({k: event[k] for k in ("parish", "start", "end")})
                break
        else:
            merged.append({**event, "parishes": [event["parish"]], "also": []})
    return sorted(merged, key=lambda e: (e["date"] is None, e["date"] or "", e["parish"]))


def build_prompt(lines: list[str], issue: date) -> str:
    dated = [n for n, text in enumerate(lines, 1) if is_dated(text, issue)]
    return f"""Below is one Irish parish newsletter dated {issue:%A %d %B %Y}, one numbered line each. It may be in English, Irish or both.
Find every COMMUNITY EVENT a member of the public could attend or join, from {WINDOW[0]:%d %B %Y} to {WINDOW[1]:%d %B %Y}:
quizzes, bingo, coffee mornings, concerts, plays, displays and exhibitions (also ones already open that run "until" a date),
courses, programmes, club and group meetings or restarts, walks, fundraisers, and things that happen every week.
Irish-language notices count the same as English ones. Read every line to the end of the newsletter.
NOT events: Masses, confessions, adoration, rosary, prayers, Mass intentions, anniversaries, deaths, baptisms, rotas,
office closures, collections, donations, results, thank-yous and things already over.

Do not write out any newsletter words. Answer with JSON only:
{{"events":[{{"start":12,"end":15,"date":"2027-01-06","until":null,"weekly":[]}}],
 "rejected":[{{"start":20,"end":48,"reason":"Mass times"}}]}}

Rules for events:
- start and end are the first and last line of the WHOLE notice: its heading, date, time, place and contact. One event each.
- date is the day it happens (YYYY-MM-DD), only as printed. For something running until a day, give that day in "until".
- For something every week, leave date null and give English weekday names in "weekly", e.g. ["tuesday"].

Rules for rejected:
- Every one of these lines has a date or weekday and must be inside either an event or a rejected range: {dated}
- reason is at most six words.

NEWSLETTER
""" + "\n".join(f"{n} {text}" for n, text in enumerate(lines, 1))


def parse_answer(text: str) -> dict:
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    answer = json.loads(text[text.index("{"):text.rindex("}") + 1])
    if not isinstance(answer.get("events"), list):
        raise ValueError("no events list")
    return answer


def _post(url: str, body: dict, headers: dict) -> dict:
    request = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"), method="POST",
        headers={"Content-Type": "application/json",
                 "User-Agent": "parishpress-harvester/1.0 (+https://www.parishpress.ie/)", **headers})
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"{exc.code} {exc.reason}: {exc.read().decode('utf-8', 'replace')[:700]}") from None


def ask_gemini(prompt: str, model: str, key: str) -> tuple[str, dict, str]:
    data = _post(GEMINI_URL.format(model=model), {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0, "responseMimeType": "application/json"},
    }, {"x-goog-api-key": key})
    used = data.get("usageMetadata") or {}
    usage = {"input": used.get("promptTokenCount", 0),
             "output": used.get("candidatesTokenCount", 0) + used.get("thoughtsTokenCount", 0),
             "total": used.get("totalTokenCount", 0)}
    candidate = (data.get("candidates") or [{}])[0]
    text = "".join(p.get("text", "") for p in (candidate.get("content") or {}).get("parts") or [])
    return text, usage, candidate.get("finishReason") or ""


def ask_groq(prompt: str, model: str, key: str) -> tuple[str, dict, str]:
    data = _post(GROQ_URL, {
        "model": model, "temperature": 0, "reasoning_effort": "low", "max_completion_tokens": 3500,
        "response_format": {"type": "json_object"},
        "messages": [{"role": "user", "content": prompt}],
    }, {"Authorization": f"Bearer {key}"})
    used = data.get("usage") or {}
    usage = {"input": used.get("prompt_tokens", 0), "output": used.get("completion_tokens", 0),
             "total": used.get("total_tokens", 0)}
    choice = data["choices"][0]
    return choice["message"].get("content") or "", usage, choice.get("finish_reason") or ""


class Readers:
    """Free readers only: Gemini first, Groq as the fallback."""

    def __init__(self) -> None:
        self.gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
        self.groq_key = os.environ.get("GROQ_API_KEY", "").strip()
        self.gemini = gemini_models() if self.gemini_key else []
        self.groq = list(GROQ_MODELS) if self.groq_key else []
        self.last = {"gemini": 0.0, "groq": 0.0}

    def _wait(self, service: str, gap: float) -> None:
        time.sleep(max(0.0, self.last[service] + gap - time.monotonic()))

    def read(self, prompt: str) -> tuple[dict | None, list[dict]]:
        calls: list[dict] = []
        gemini_failed = 0
        for attempt in range(ATTEMPTS):
            # The last attempt goes to Groq when there is one.
            use_gemini = self.gemini and not (self.groq and (attempt == ATTEMPTS - 1 or gemini_failed >= 2))
            if use_gemini:
                service, model, gap = "gemini", self.gemini[0], 6
            elif self.groq:
                service, model, gap = "groq", self.groq[0], 65
            else:
                break
            self._wait(service, gap)
            call = {"model": model, "input": 0, "output": 0, "total": 0, "error": ""}
            calls.append(call)
            try:
                ask, key = (ask_gemini, self.gemini_key) if use_gemini else (ask_groq, self.groq_key)
                text, usage, ended = ask(prompt, model, key)
                call.update(usage)
                call["raw"] = text
                if ended.lower() not in ("stop", ""):
                    raise ValueError(f"answer stopped early: {ended}")
                return parse_answer(text), calls
            except Exception as exc:  # noqa: BLE001
                call["error"] = f"{type(exc).__name__}: {exc}"[:600]
                print(f"    {model} failed: {call['error'][:300]}", flush=True)
                gemini_failed += use_gemini
                models = self.gemini if use_gemini else self.groq
                if is_model_missing_error(exc) or re.search(r"per[_ ]?day|\(TPD\)", str(exc), re.I):
                    models.remove(model)
                elif "429" in str(exc) or "503" in str(exc):
                    time.sleep(40)
            finally:
                self.last[service] = time.monotonic()
        return None, calls


def report(results: dict) -> str:
    out = ["# What's on - TRIAL (not live)", "", f"Window {WINDOW[0]} to {WINDOW[1]}.", ""]
    for event in results["events"]:
        when = ("every " + ", ".join(event["weekly"]) if event["weekly"]
                else event["date"] + (f" until {event['until']}" if event["until"] else ""))
        where = ", ".join(event["parishes"])
        out += [f"## {when} - {where} (lines {event['start']}-{event['end']})", "",
                *[f"> {line}" for line in event["lines"]], ""]
    out += ["## Held back by the checks", ""]
    out += [f"- {h['parish']} {h.get('start', '?')}-{h.get('end', '?')}: {h['why']} | "
            f"{' '.join(h.get('lines', []))[:200]}" for h in results["held"]]
    out += ["", "## Dated lines nobody accounted for", ""]
    for key, info in results["parishes"].items():
        out += [f"- {key} {n}: {text[:160]}" for n, text in info.get("unaccounted", [])]
    out += ["", "## Calls and tokens", "", "| parish | calls | input | output | total | failed |", "|---|---|---|---|---|---|"]
    for key, info in results["parishes"].items():
        calls = info["calls"]
        sums = [sum(c[k] for c in calls) for k in ("input", "output", "total")]
        failed = "; ".join(f"{c['model']}: {c['error'][:120]}" for c in calls if c["error"])
        out.append(f"| {key}{'' if info['read'] else ' (NOT READ)'} | {len(calls)} | {sums[0]} | {sums[1]} | {sums[2]} | {failed} |")
    return "\n".join(out) + "\n"


def main(out_dir: str) -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    readers = Readers()
    if not (readers.gemini or readers.groq):
        print("No GEMINI_API_KEY or GROQ_API_KEY.")
        return 1
    events, held, parishes = [], [], {}
    for page in sorted((ROOT / "docs/parishes/raphoe").glob("*-ocr.html")):
        key = page.name.removesuffix("-ocr.html")
        source = page.read_text(encoding="utf-8")
        name, issue = page_meta(source)
        lines = numbered_lines(source)
        print(f"{key}: {len(lines)} lines", flush=True)
        answer, calls = readers.read(build_prompt(lines, issue))
        good, back = verify(answer or {}, lines, issue, key)
        parishes[key] = {"name": name, "issue": issue.isoformat(), "read": answer is not None,
                         "calls": calls, "answer": answer,
                         "unaccounted": unaccounted(answer or {}, lines, issue, good + back)}
        events += good
        held += back
    results = {"events": merge(events), "held": held, "parishes": parishes}
    (out / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "report.md").write_text(report(results), encoding="utf-8")
    print(f"{len(results['events'])} events, {len(held)} held back")
    return 0 if any(p["read"] for p in parishes.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
