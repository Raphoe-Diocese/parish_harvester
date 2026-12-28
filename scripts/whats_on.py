"""TRIAL, not live: a reader-picked "What's on" list for Raphoe (27/12/2026).

A free reader (Gemini, then Groq) only answers with line numbers and dates.
Every word of an event is copied from the newsletter by this file, the date
or weekday must be printed in or beside those lines, and every dated line
left over is listed. Nothing here writes to docs/ or changes the site.

Usage: python scripts/whats_on.py OUT_DIR [SAVED_results.json]
With a saved file the saved answers are checked again and nothing is called.

       python scripts/whats_on.py --save results.json [YYYY-MM-DD]
Writes parishes/whats_on/raphoe.json, the list the Raphoe "What's on" page
shows (scripts/enrich_site.py). Calls nothing.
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

from enrich_site import WHATS_ON_DIR, _paragraphs, newsletter_date  # noqa: E402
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
_MORE = rf"(?:\s*(?:,|&|and|agus|to|-|–)\s*(?:(?:\w+day|d[ée]\s+\w+)\s+)?\d{{1,2}}{_ORD})"
_DAY_MONTH = re.compile(  # "1st January", "Wednesday 30, Thursday 31 December"
    rf"(?<![\w.:/€£])(\d{{1,2}}{_ORD}{_MORE}*)"
    rf"\s*(?:of\s+)?(?:mí\s+(?:na\s+)?)?({_MONTH})(?!\w)", re.I)
_MONTH_DAY = re.compile(rf"(?<!\w)({_MONTH})\.?\s+(\d{{1,2}}){_ORD}(?![\w:]|\.\d)", re.I)
_NUMERIC = re.compile(r"(?<![\w.:/€£])(\d{1,2})([./])(\d{1,2})(?:\2(20\d\d|\d\d))?(?![\w/]|\.\d)")
_RESTARTS = re.compile(r"\b(?:start(?:s|ing)? (?:back|again)|resum\w+|restart\w*)\b(.{0,60})", re.I)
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
        month = _MONTH_NAMES[m[2].lower()]
        found += [_resolve(int(d), month, issue) for d in re.findall(r"\d{1,2}", m[1])]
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


# Worship is not a "What's on" item. A concert, carols, cribs or a play held with it still is.
_RELIGIOUS = re.compile(
    r"\b(holy hours?|rosary|adoration|devotions?|prayer (?:group|meeting|service|vigil)s?|baptism\w*|confessions?"
    r"|novena|legion of mary|veneration|benediction|stations of the cross|paidr[íi]n|adhradh|faoistin|baisteadh)\b", re.I)
_STILL_WELCOME = re.compile(
    r"\b(carols?|concerts?|recital|cribs?|nativity|epiphany play|ceolchoirm|carúil|mainséar)\b", re.I)
_MASS = re.compile(r"\b(mass|masses|aifreann|vigil)\b", re.I)
_RECURS = re.compile(r"\b(every|each|weekly|gach|meets?|(?:mon|tues|wednes|thurs|fri|satur|sun)days)\b", re.I)
_MONTHLY = re.compile(
    r"\b(first|1st|second|2nd|third|3rd|fourth|4th|last)\s+(" + "|".join(WEEKDAYS) + r")\s+(?:night\s+|evening\s+)?"
    r"(?:of|in)\s+(?:each|every|the)\s+month", re.I)
# A reader's reason that is plainly worship or parish book-keeping is not asked about again.
_SETTLED = re.compile(r"\b(mass|masses|confession|intention|anniversar|month'?s mind|rota|minister|reader|rosary|adoration"
                      r"|death|deceased|funeral|baptism|prayer|collection|aifreann)", re.I)
_PLACE = re.compile(r"\b(cent(?:re|er)|hall|halla|hotel|house|club|museum|library|theatre|ionad|teach|shed|cdp)\b", re.I)
_CONTACT_ONLY = re.compile(r"^(?:tel\.?:?\s*)?[\d\s()+/-]{6,}$|^(?:www\.|https?://)\S+$|^\S+@\S+$", re.I)


def religious(text: str) -> str:
    """The word that makes it worship, or ''."""
    found = _RELIGIOUS.search(text)
    return found[1].lower() if found and not _STILL_WELCOME.search(text) else ""


def monthly_dates(which: str, weekday: str) -> list[date]:
    """Each "last Tuesday of the month" (and the like) inside the window."""
    days = [WINDOW[0] + timedelta(n) for n in range((WINDOW[1] - WINDOW[0]).days + 1)]
    nth = {"first": 1, "1st": 1, "second": 2, "2nd": 2, "third": 3, "3rd": 3, "fourth": 4, "4th": 4}.get(which)
    return [d for d in days if WEEKDAYS[d.weekday()] == weekday
            and ((d.day - 1) // 7 + 1 == nth if nth else (d + timedelta(7)).month != d.month)]


def _with_place_heading(lines: list[str], start: int, end: int) -> int:
    """Take in the venue heading above a notice that names no place of its own."""
    if _PLACE.search(" ".join(lines[start - 1:end])):
        return start
    at = start - 1  # 1-based number of the line above
    while at > 0 and _CONTACT_ONLY.search(lines[at - 1]):
        at -= 1
    above = lines[at - 1] if at > 0 else ""
    if (len(above) <= 70 and _PLACE.search(above) and not re.search(r"[.!?]$", above)
            and not weekdays_in(above) and not re.search(r"\d(?:[.:]\d\d|\s*[ap]\.?m\b)", above, re.I)):
        return at
    return start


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
        head = _with_place_heading(lines, start, end)
        beside = " \n".join(lines[max(0, start - 1 - BESIDE):end + BESIDE])
        event = {"parish": parish, "start": start, "end": end, "lines": words,
                 "issue": issue.isoformat(), "date": None, "until": None, "weekly": []}

        def hold(why: str) -> None:
            held.append({**event, "why": why})

        def keep(**when_is) -> None:
            good.append({**event, "start": head, "lines": lines[head - 1:end], **when_is})

        if word := religious(inside):
            hold(f"religious ({word})")
            continue
        if found := _MONTHLY.search(inside):
            which, weekday = found[1].lower(), found[2].lower()
            if days := monthly_dates(which, weekday):
                keep(date=days[0].isoformat(), monthly=f"{which} {weekday} of the month")
            continue
        # A holiday notice has closing dates too: the day the groups come back is the one to list.
        back = sorted(d for m in _RESTARTS.finditer(inside) for d in dates_in(m[1], issue)
                      if WINDOW[0] <= d <= WINDOW[1])
        if back and not _UNTIL.search(inside):
            keep(date=back[0].isoformat(), restart=True)
            continue
        weekly = [str(w).strip().lower() for w in item.get("weekly") or []]
        printed_days = sorted(d for d in dates_in(inside, issue) if WINDOW[0] <= d <= WINDOW[1])
        if weekly and printed_days and not _RECURS.search(inside) and not _UNTIL.search(inside):
            keep(date=printed_days[0].isoformat(), dates=[d.isoformat() for d in printed_days])
            continue
        if weekly:
            missing = [w for w in weekly if w not in weekdays_in(beside)]
            if missing:
                hold(f"weekly day not printed there: {missing}")
            else:
                keep(weekly=weekly)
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
            if not when or when >= until or when not in dates_in(beside, issue):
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
        keep(date=when.isoformat(), until=until.isoformat() if until else None)
    return _once_each(good), held


def _once_each(events: list[dict]) -> list[dict]:
    """One entry per notice, however many days the reader gave for it."""
    seen: dict[tuple, dict] = {}
    for event in events:
        # The same words printed twice in one newsletter are one notice too.
        first = seen.setdefault(" ".join(event["lines"][-3:]), event)
        if first is not event and not first.get("restart") and event["date"] and first["date"] and event["date"] != first["date"]:
            first["dates"] = sorted({*first.get("dates", [first["date"]]), event["date"]})
            first["date"] = first["dates"][0]
    return list(seen.values())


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


def turned_down(answer: dict, lines: list[str], issue: date, events: list[dict]) -> list[dict]:
    """Every dated line the reader rejected, with its reason."""
    in_events = {n for e in events if "start" in e for n in range(e["start"], e["end"] + 1)}
    out = {}
    for item in answer.get("rejected") or []:
        try:
            first = int(item.get("start", item.get("line")))
            last = int(item.get("end", first))
        except (AttributeError, TypeError, ValueError):
            continue
        for n in range(max(first, 1), min(last, len(lines)) + 1):
            if n not in in_events and is_dated(lines[n - 1], issue):
                out[n] = {"line": n, "text": lines[n - 1], "reason": str(item.get("reason", ""))[:80]}
    return [out[n] for n in sorted(out)]


def worth_a_second_look(rejected: list[dict], issue: date) -> list[int]:
    """Turned-down lines that are not worship and not only about days gone by."""
    out = []
    for item in rejected:
        text = item["text"]
        days = dates_in(text, issue)
        running = _UNTIL.search(text) and max(days, default=WINDOW[0] - timedelta(1)) >= WINDOW[0]
        if not running and (religious(text) or _SETTLED.search(item["reason"])
                            or (_MASS.search(text) and not _STILL_WELCOME.search(text))):
            continue
        if days and max(days) < WINDOW[0]:
            continue
        out.append(item["line"])
    return out


def second_prompt(lines: list[str], issue: date, numbers: list[int]) -> str:
    near = sorted({m for n in numbers for m in range(n - 6, n + 7) if 1 <= m <= len(lines)})
    return f"""{_rules(issue)}
A first reader turned down lines {numbers}. Check each one again, using the lines around it.
Return only events that include one of those lines. An empty list is a good answer if none is an event.
Answer with JSON only:
{{"events":[{{"start":12,"end":15,"date":"2027-01-06","until":null,"weekly":[]}}]}}

PART OF THE NEWSLETTER
""" + "\n".join(f"{m} {lines[m - 1]}" for m in near)


def add_second(good: list[dict], answer: dict, lines: list[str], issue: date, parish: str,
               numbers: list[int]) -> tuple[list[dict], list[dict]]:
    found, held = verify(answer, lines, issue, parish)
    taken = {n for e in good for n in range(e["start"], e["end"] + 1)}
    for event in found:
        span = set(range(event["start"], event["end"] + 1))
        if span & set(numbers) and not span & taken:
            good.append({**event, "second_look": True})
            taken |= span
    return good, held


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


def _rules(issue: date) -> str:
    return f"""This is an Irish parish newsletter dated {issue:%A %d %B %Y}, numbered one line each. English, Irish or both.
Today is {WINDOW[0]:%A %d %B %Y}. We want every COMMUNITY EVENT a member of the public could attend or join, from today to {WINDOW[1]:%d %B %Y}:
quizzes, bingo, coffee mornings, concerts, carol services, plays, cribs and nativity displays, courses, programmes,
club and group meetings, walks, fundraisers, groups or classes starting back after Christmas, and weekly groups.
- "until 6 January" means it is STILL RUNNING today, up to 6 January {WINDOW[0].year + 1}. Include it.
- A group that meets every week (for example a Men's Shed) is an event, even with no calendar date.
- "All groups start back week beginning 11 January" is an event, even inside a notice about holiday closures.
NOT events: Masses, confessions, Holy Hour, adoration, rosary, devotions, prayer groups, baptism or baptism preparation,
Mass intentions, anniversaries, deaths, rotas, office closures, collections, donations, results, thank-yous, things over.
"""


def build_prompt(lines: list[str], issue: date) -> str:
    dated = [n for n, text in enumerate(lines, 1) if is_dated(text, issue)]
    return f"""{_rules(issue)}
Read every line to the end. Do not write out any newsletter words. Answer with JSON only:
{{"events":[{{"start":12,"end":15,"date":"2027-01-06","until":null,"weekly":[]}}],
 "rejected":[{{"start":20,"end":48,"reason":"Mass times"}}]}}

Rules for events:
- start and end are the first and last line of the WHOLE notice: its venue or group heading, date, time, place and
  contact. One event each.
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


def _post(url: str, body: dict, headers: dict, timeout: int = 180) -> dict:
    request = urllib.request.Request(
        url, data=json.dumps(body).encode("utf-8"), method="POST",
        headers={"Content-Type": "application/json",
                 "User-Agent": "parishpress-harvester/1.0 (+https://www.parishpress.ie/)", **headers})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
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

    def read(self, prompt: str, attempts: int = ATTEMPTS) -> tuple[dict | None, list[dict]]:
        calls: list[dict] = []
        gemini_failed = 0
        for attempt in range(attempts):
            # The last attempt goes to Groq when there is one.
            use_gemini = bool(self.gemini) and not (self.groq and (attempt == attempts - 1 or gemini_failed >= 2))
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


# The owner's decisions on what is not a "What's on" item (27/12/2026).
_SUPPORT_GROUP = re.compile(
    r"(?i:\b(?:alcoholics|narcotics|gamblers|overeaters) anonymous\b|\bal-?anon\b|\bsupport groups?\b)"
    r"|\bAA\b(?=.{0,30}[Mm]eeting)")
_PARISH_GROUP = re.compile(
    r"\b(?:liturgy|ministry|ministers?|readers?|pastoral(?! cent)|sacristans?|altar (?:society|servers?))\b"
    r".{0,30}\b(?:group|team|committee|council|meets?|meeting)\b", re.I)
_LOTTO = re.compile(r"\blotto\b|\bnext draw\b|\bwinning (?:numbers|€)|\bthis week['’]?s numbers\b", re.I)
_CHOIR_FOR_CHRISTMAS = re.compile(r"(?=.*\bchoir\b)(?=.*\bpracti[cs]es?\b)(?=.*\bchristmas\b)", re.I | re.S)


def owner_leaves_out(text: str, today: date) -> str:
    """Why the owner does not want this on "What's on", or ''."""
    if _SUPPORT_GROUP.search(text):
        return "support group"
    if _PARISH_GROUP.search(text):
        return "parish group meeting"
    if _LOTTO.search(text):
        return "lotto results or draw notice"
    if word := religious(text):
        return f"devotional ({word})"
    christmas_over = today.month == 1 or (today.month, today.day) > (12, 25)
    if christmas_over and _CHOIR_FOR_CHRISTMAS.search(text):
        return "choir practice for past Christmas Masses"
    return ""


def publish_list(results: dict, status: dict, pages: Path, today: date) -> tuple[dict, list[dict]]:
    """(the list to commit, what the owner's rules left out). Words are the newsletter's own."""
    rows = status.get("parishes") or {}
    issues = {key: day.isoformat() for key in results["parishes"]
              if (day := newsletter_date(rows.get(key) or {}))}
    events, left = [], []
    for event in results["events"]:
        sources = []
        for at in [event, *event["also"]]:
            key = at["parish"]
            lines = (event["lines"] if at is event else
                     numbered_lines((pages / f"{key}-ocr.html").read_text(encoding="utf-8"))[at["start"] - 1:at["end"]])
            if why := owner_leaves_out(" \n".join(lines), today):
                left.append({"parish": key, "why": why, "words": " ".join(lines)})
            elif key in issues:
                sources.append({"parish": key, "newsletter": issues[key], "lines": lines})
        if sources:
            when = {k: event[k] for k in ("date", "until", "dates", "weekly") if event.get(k)}
            events.append({**when, "sources": sources})
    return {"schema_version": 1, "diocese": "raphoe", "newsletters": issues, "events": events}, left


def save(results_path: str, today: date) -> int:
    results = json.loads(Path(results_path).read_text(encoding="utf-8"))
    status = json.loads((ROOT / "parishes/parish_status.json").read_text(encoding="utf-8"))
    data, left = publish_list(results, status, ROOT / "docs/parishes/raphoe", today)
    WHATS_ON_DIR.mkdir(parents=True, exist_ok=True)
    (WHATS_ON_DIR / "raphoe.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for item in left:
        print(f"left out [{item['why']}] {item['parish']}: {item['words'][:80]}")
    print(f"{len(data['events'])} events saved, {len(left)} left out")
    return 0


def _when(event: dict) -> str:
    if event["weekly"]:
        return "every " + ", ".join(event["weekly"])
    if event.get("monthly"):
        return f"{event['monthly']}, next {event['date']}"
    if event.get("dates"):
        return ", ".join(event["dates"])
    return event["date"] + (f" until {event['until']}" if event["until"] else "")


def report(results: dict) -> str:
    out = ["# What's on - TRIAL (not live)", "", f"Window {WINDOW[0]} to {WINDOW[1]}.", ""]
    for event in results["events"]:
        look = ", found on second look" if event.get("second_look") else ""
        out += [f"## {_when(event)} - {', '.join(event['parishes'])} (lines {event['start']}-{event['end']}{look})", "",
                *[f"> {line}" for line in event["lines"]], ""]
    out += ["## Held back or left out by the checks", ""]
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


def rejected_report(results: dict) -> str:
    out = ["# Dated lines the reader turned down", "",
           "`*` = sent for a second look. `+` = listed as an event after that.", ""]
    for key, info in results["parishes"].items():
        listed = {n for e in results["events"] for s in [e, *e["also"]]
                  if key == s.get("parish") for n in range(s["start"], s["end"] + 1)}
        out += [f"## {key}", ""]
        for item in info["rejected"]:
            n = item["line"]
            mark = "+" if n in listed else "*" if n in info["second_look"] else " "
            out.append(f"- {mark} {n} [{item['reason']}] {item['text'][:200]}")
        out.append("")
    return "\n".join(out) + "\n"


def main(out_dir: str, saved: str | None = None) -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    old = json.loads(Path(saved).read_text(encoding="utf-8"))["parishes"] if saved else {}
    readers = Readers()
    if not (saved or readers.gemini or readers.groq):
        print("No GEMINI_API_KEY or GROQ_API_KEY.")
        return 1
    events, held, parishes = [], [], {}
    for page in sorted((ROOT / "docs/parishes/raphoe").glob("*-ocr.html")):
        key = page.name.removesuffix("-ocr.html")
        source = page.read_text(encoding="utf-8")
        name, issue = page_meta(source)
        lines = numbered_lines(source)
        print(f"{key}: {len(lines)} lines", flush=True)
        if saved:
            answer, calls, again = old[key]["answer"], old[key]["calls"], old[key].get("second_answer")
        else:
            answer, calls = readers.read(build_prompt(lines, issue))
            again = None
        good, back = verify(answer or {}, lines, issue, key)
        rejected = turned_down(answer or {}, lines, issue, good + back)
        look = worth_a_second_look(rejected, issue)
        if look and not saved:
            again, more = readers.read(second_prompt(lines, issue, look), attempts=2)
            calls += [{**c, "second": True} for c in more]
        if again:
            good, also_back = add_second(good, again, lines, issue, key, look)
            back += also_back
        parishes[key] = {"name": name, "issue": issue.isoformat(), "read": answer is not None,
                         "calls": calls, "answer": answer, "second_answer": again, "rejected": rejected,
                         "second_look": look,
                         "unaccounted": unaccounted(answer or {}, lines, issue, good + back)}
        events += good
        held += back
    held = list({(h["parish"], h.get("start"), h.get("end"), h["why"]): h for h in held}.values())
    results = {"events": merge(events), "held": held, "parishes": parishes}
    (out / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / "report.md").write_text(report(results), encoding="utf-8")
    (out / "rejected.md").write_text(rejected_report(results), encoding="utf-8")
    print(f"{len(results['events'])} events, {len(held)} held back")
    return 0 if any(p["read"] for p in parishes.values()) else 1


if __name__ == "__main__":
    if sys.argv[1] == "--save":
        sys.exit(save(sys.argv[2], date.fromisoformat(sys.argv[3]) if len(sys.argv) > 3 else date.today()))
    sys.exit(main(*sys.argv[1:3]))
