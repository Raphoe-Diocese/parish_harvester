"""Recall of the What's-on / Christmas extractors against a hand-read answer key.

Used by tests/test_raphoe_recall_2026_12_07.py and by hand:
    python3 scripts/measure_raphoe_recall.py [-v]
"""
from __future__ import annotations

import html
import importlib.util
import json
import re
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
TRUTH = REPO / "tests" / "fixtures" / "raphoe_truth_2026_12_06.json"
TODAY = date(2026, 12, 7)
_STOP = {"the", "and", "church", "parish", "christmas", "with", "from", "parishes", "hall", "centre", "pm", "am"}


def _enrich():
    spec = importlib.util.spec_from_file_location("enrich_site", REPO / "scripts" / "enrich_site.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["enrich_site"] = mod
    spec.loader.exec_module(mod)
    return mod


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-zà-ÿ]{4,}", text.lower()) if w not in _STOP}


def _times(text: str) -> set[tuple[int, int, str]]:
    out = set()
    for m in re.finditer(r"\b(\d{1,2})(?:[.:](\d{2}))?\s?([ap])\.?m", text, re.I):
        out.add((int(m[1]), int(m[2] or 0), m[3].lower()))
    for m in re.finditer(r"\bmidnight\b", text, re.I):
        out.add((12, 0, "a"))
    return out


def measure(verbose: bool = False) -> dict:
    enrich = _enrich()
    truth = json.loads(TRUTH.read_text(encoding="utf-8"))["parishes"]
    # Same edition as the hand-read key. Plain paragraphs from 8210536e,
    # extracted with _paragraphs(fix=False), before time corrections.
    source = json.loads(TRUTH.with_name("raphoe_paragraphs_2026_12_06.json").read_text(encoding="utf-8"))
    if source.keys() != truth.keys():
        raise ValueError("Raphoe reference pages and answer key cover different parishes")
    res = {"ev_found": 0, "ev_total": 0, "xm_found": 0, "xm_total": 0, "junk": [], "missed": [], "per": {},
           "xmas_parishes_missing": [], "xmas_page_parishes": 0}
    for key, t in truth.items():
        page = "".join(f"<p>{html.escape(line)}</p>" for line in source[key])
        got = enrich.event_items(page, TODAY, TODAY.year)
        used: set[int] = set()
        ef = 0
        for ev in t["events"]:
            d = date.fromisoformat(ev["date"])
            tw = _words(ev["text"])
            hit = None
            for i, (gd, gt) in enumerate(got):
                if gd == d and len(tw & _words(gt)) >= 1:
                    hit = i
                    break
            if hit is None:
                res["missed"].append((key, "event", ev["date"], ev["text"]))
            else:
                ef += 1
                used.add(hit)
        for i, (gd, gt) in enumerate(got):
            if i not in used:
                # extra: not matched to any truth line with the same words (any date)
                if not any(len(_words(e["text"]) & _words(gt)) >= 2 for e in t["events"]):
                    res["junk"].append((key, gd.isoformat(), gt))
        times = enrich.christmas_mass_times(page)
        items = enrich.christmas_items(page)
        has_xmas = bool(t["christmas_times"])
        xf = 0
        for line in t["christmas_times"]:
            kind = "eve" if "Eve" in line else "day"
            tm = _times(line)
            ch = _words(re.sub(r"Christmas (?:Eve|Day)|Children's|Mass|Vigil|play", "", line))
            blob = " ".join(times[kind])
            ok = bool(tm & _times(blob)) and any(
                tm & _times(x) and (ch & _words(x)) for x in times[kind]) if ch else bool(tm & _times(blob))
            if ok:
                xf += 1
            else:
                res["missed"].append((key, "xmas", kind, line))
        res["ev_found"] += ef
        res["ev_total"] += len(t["events"])
        res["xm_found"] += xf
        res["xm_total"] += len(t["christmas_times"])
        # a parish with Christmas Mass times must appear on the page (times or items)
        on_page = bool(times["eve"] or times["day"] or items)
        if has_xmas:
            res["xmas_page_parishes"] += on_page
            if not on_page:
                res["xmas_parishes_missing"].append(key)
        res["per"][key] = (ef, len(t["events"]), xf, len(t["christmas_times"]))
    return res


if __name__ == "__main__":
    r = measure()
    print(f"events {r['ev_found']}/{r['ev_total']} = {r['ev_found']/r['ev_total']:.0%}; "
          f"xmas times {r['xm_found']}/{r['xm_total']} = {r['xm_found']/r['xm_total']:.0%}; junk candidates {len(r['junk'])}")
    for k, v in r["per"].items():
        print(f"  {k}: events {v[0]}/{v[1]} xmas {v[2]}/{v[3]}")
    if "-v" in sys.argv:
        print("MISSED"); [print("  ", m) for m in r["missed"]]
        print("EXTRA"); [print("  ", j) for j in r["junk"]]
    print("xmas parishes missing from page:", r["xmas_parishes_missing"])
