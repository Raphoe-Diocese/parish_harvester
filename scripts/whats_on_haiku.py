"""TRIAL, not live: the What's on reading done by Claude Haiku 5.5 instead of a free reader.

Same question and same checks as scripts/whats_on_auto.py; only the call differs. It costs
money (ANTHROPIC_API_KEY), so nothing schedules it and it stops at a spending cap.

    python scripts/whats_on_haiku.py OUT_DIR --pages DIR --issues FILE
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import whats_on_auto as auto

reader, page = auto.reader, auto.page

MODEL = "claude-haiku-5-5"
MAX_TOKENS = 64000  # thinking counts toward it; the Cathedral's newsletter needs more than 16,000
# US dollars per million tokens, prompts up to 100,000 tokens (platform.claude.com pricing, 28/12/2026)
PRICE_IN, PRICE_OUT = 0.10, 0.50
CAP_USD = 0.50


class Stop(Exception):
    """The key or the credit does not work: no point trying again."""


def cost(calls: list[dict]) -> float:
    return sum(c["input"] * PRICE_IN + c["output"] * PRICE_OUT for c in calls) / 1_000_000


def ask(prompt: str, key: str, call: dict) -> dict:
    data = reader._post("https://api.anthropic.com/v1/messages", {
        "model": MODEL, "max_tokens": MAX_TOKENS, "messages": [{"role": "user", "content": prompt}],
    }, {"x-api-key": key, "anthropic-version": "2023-06-01"}, timeout=900)
    used = data.get("usage") or {}
    call["input"] = sum(used.get(k) or 0 for k in
                        ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    call["output"] = used.get("output_tokens") or 0
    call["stop"] = data.get("stop_reason")
    call["model"] = data.get("model") or MODEL
    call["raw"] = "".join(b.get("text", "") for b in data.get("content") or [] if b.get("type") == "text")
    if call["stop"] != "end_turn":
        raise ValueError(f"answer stopped early: {call['stop']}")
    return reader.parse_answer(call["raw"])


def read(prompt: str, key: str, spent: list[dict]) -> dict | None:
    """One answer, with one retry for a technical failure."""
    for _ in range(2):
        if cost(spent) >= CAP_USD:
            raise Stop(f"spending cap ${CAP_USD} reached")
        call = {"model": MODEL, "input": 0, "output": 0, "stop": None, "error": ""}
        spent.append(call)
        try:
            return ask(prompt, key, call)
        except Exception as exc:  # noqa: BLE001
            call["error"] = f"{type(exc).__name__}: {exc}"[:900]
            print(f"    failed: {call['error']}", flush=True)
            if str(exc).startswith(("400 ", "401 ", "402 ", "403 ", "404 ")):
                raise Stop(str(exc)) from None
            time.sleep(30)
    return None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--pages", required=True)
    ap.add_argument("--issues", required=True)
    args = ap.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key:
        print("No ANTHROPIC_API_KEY: nothing made.")
        return 1
    newsletters = auto.read_newsletters(Path(args.pages), json.loads(Path(args.issues).read_text(encoding="utf-8")))
    answers, calls, spent, stopped = {}, {}, [], ""
    for name, (lines, issue) in newsletters.items():
        print(f"{name}: {len(lines)} lines, {issue}", flush=True)
        before = len(spent)
        try:
            answers[name] = read(auto.build_prompt(lines, issue), key, spent)
        except Stop as exc:
            stopped = str(exc)
            print(f"STOPPED: {stopped}", flush=True)
        calls[name] = spent[before:]
        (out / "answers.json").write_text(
            json.dumps({"answers": answers, "calls": calls}, ensure_ascii=False, indent=1), encoding="utf-8")
        if stopped:
            break
    data, notes = auto.make_list(answers, newsletters)
    page._check(data)
    (out / "haiku_page.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    report = [f"{len(data['cards'])} cards, {len(data['lotto'])} draws from "
              f"{sum(a is not None for a in answers.values())} of {len(newsletters)} newsletters; "
              f"{len(spent)} calls, {sum(c['input'] for c in spent)} input + {sum(c['output'] for c in spent)} "
              f"output tokens, ${cost(spent):.4f}", stopped, ""]
    report += [f"- {name}: in {c['input']} out {c['output']} {c['stop']} {c['error'][:300]}"
               for name, made in calls.items() for c in made]
    report += ["", "## Dropped, marked or changed by the checks", ""] + [f"- {note}" for note in notes]
    (out / "haiku.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print(report[0])
    return 1 if stopped else 0


if __name__ == "__main__":
    sys.exit(main())
