"""Audit every Christmas Mass line and event the public pages would show.

For each diocese (or all) it lists what is shown next to the newsletter words it
came from, and flags anything that could put a wrong time on air:

* a time or date in the shown text that is not printed verbatim in the source snippet,
* a Christmas date outside 24-26 December, a weekday that does not match 2026, or another year,
* two entries for the same parish with conflicting times,
* an event dated in the past,
* a newsletter older than the last two Sundays.

Curated data (parishes/christmas_2026/*.json) is validated too (scripts/check_christmas_curated.py).
It also lists what was held back for review, and why. Output is outside the repo:
/tmp/audit_<diocese>.md for each diocese, plus /tmp/audit_summary.md.

Usage:
    python scripts/audit_christmas_events.py [diocese-slug|all] [--site docs] [--status parishes/parish_status.json]
                                              [--today YYYY-MM-DD] [--out /tmp]
Exit status is 1 when any mismatch is found (so it can gate a release).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("enrich_site", HERE / "enrich_site.py")
es = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("enrich_site", es)
_spec.loader.exec_module(es)
_cspec = importlib.util.spec_from_file_location("check_christmas_curated", HERE / "check_christmas_curated.py")
cc = importlib.util.module_from_spec(_cspec)
sys.modules.setdefault("check_christmas_curated", cc)
_cspec.loader.exec_module(cc)


def _norm_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", re.sub(r"\(.*?\)", "", name.lower()))


def _clock_flags(shown: str, source: str) -> list[str]:
    """Times and dates of ``shown`` that are not printed exactly so in ``source``."""
    flags = []
    at = 0
    for m in es._CLOCK.finditer(shown):
        i = source.find(m.group(0), at)
        if i < 0:
            flags.append(f"time '{m.group(0)}' not in source snippet")
        else:
            at = i + len(m.group(0))
    for rx in (es._DATE_DM, es._DATE_MD, es._DATE_NUM, es._DATE_ORD):
        for m in rx.finditer(shown):
            if m.group(0) not in source:
                flags.append(f"date '{m.group(0)}' not in source snippet")
    return flags


def audit_christmas(entries: dict, today: date) -> tuple[list[dict], dict]:
    """Rows of shown Christmas lines (with flags) per diocese slug."""
    year = es.christmas_year(today)
    rows: dict[str, list[dict]] = {}
    seen_names: dict[tuple[str, str], list[dict]] = {}
    for diocese, plist in entries["by_diocese"].items():
        slug = entries["slug_for"][diocese]
        for e in plist:
            for day, label in (("eve", "Christmas Eve"), ("day", "Christmas Day")):
                for i, (line, src) in enumerate(zip(e["times"][day], e["time_sources"][day], strict=True)):
                    if e.get("publisher_schedule"):
                        shown, original = [set(es._duplicate_event_clocks(t)) for t in (line, src)]
                        links = e["time_urls"].get(day, ())
                        link = links[i] if i < len(links) else ""
                        flags = []
                        if not shown or not shown <= original:
                            flags.append("reviewed Mass clock does not match the official timetable")
                        proof = next((v for r in es.publisher_schedules(today, year)
                                      if r["key"] == e["key"] and r["folder"] == e["folder"] and
                                      r["schedule_url"] == e["publisher_schedule"]
                                      for v in r["services"]
                                      if v["day"] == day and v["url"] == link and v["excerpt"] == src), None)
                        if not proof:
                            flags.append("reviewed Mass has no exact approved publisher source")
                        if proof and proof.get("source_type") == "bulletin":
                            source = f"Original bulletin: {src} ({link})"
                        else:
                            source = f"Official timetable: {src} ({e['publisher_schedule']})"
                        if proof and proof.get("pdf_excerpt"):
                            source += f"; separately corroborated by the printed bulletin: {proof['pdf_excerpt']} ({link})"
                        rows.setdefault(slug, []).append({"parish": e["name"], "key": e["key"], "date_uk": e["date_uk"],
                                                          "day": label, "line": line, "source": source, "flags": flags})
                        continue
                    if e.get("pdf_reviewed_times") or day in e.get("pdf_recovered_days", ()):
                        # Reviewed PDF entries have normalized display times;
                        # compare clocks rather than punctuation in the source.
                        shown, original = [set(es._duplicate_event_clocks(t)) for t in (line, src)]
                        links = e["time_urls"].get(day, ())
                        link = links[i] if i < len(links) else ""
                        flags = []
                        if not shown or not shown <= original:
                            flags.append("reviewed Mass time is not in the original PDF excerpt")
                        expected = f"/parishes/{e['folder']}/{e['key']}.pdf#page="
                        if not re.fullmatch(re.escape(expected) + r"[1-9]\d*", link):
                            flags.append("reviewed Mass is missing its exact original PDF page link")
                        rows.setdefault(slug, []).append({"parish": e["name"], "key": e["key"], "date_uk": e["date_uk"],
                                                          "day": label, "line": line, "source": src, "flags": flags})
                        continue
                    if e.get("curated"):  # validated by check_christmas_curated.py instead
                        rows.setdefault(slug, []).append({"parish": e["name"], "key": e["key"], "date_uk": e["date_uk"],
                                                          "day": label, "line": line, "source": src, "flags": []})
                        continue
                    flags = _clock_flags(line, src)
                    if not src:
                        flags.append("no source snippet")
                    for m in es._DEC_DATE.finditer(line):
                        d = int(m.group("d") or m.group("d2"))
                        if d not in (24, 25, 26):
                            flags.append(f"Christmas line dated {d} December")
                    if prob := es._date_problem(line, year, strict_days=False):
                        flags.append(prob)
                    row = {"parish": e["name"], "key": e["key"], "date_uk": e["date_uk"], "day": label,
                           "line": line, "source": src, "flags": flags}
                    rows.setdefault(slug, []).append(row)
                    seen_names.setdefault((slug, _norm_name(e["name"])), []).append(row)
    # the same parish twice with different times
    for (slug, _), group in seen_names.items():
        keys = {r["key"] for r in group}
        if len(keys) > 1:
            by_day: dict[str, set[str]] = {}
            for r in group:
                by_day.setdefault(r["day"], set()).add(r["line"])
            if any(len(v) > 1 for v in by_day.values()):
                for r in group:
                    r["flags"].append("same parish listed under several newsletters with conflicting times")
    return rows, {}


def audit_events(entries: dict, today: date) -> dict[str, list[dict]]:
    rows: dict[str, list[dict]] = {}
    seen: dict[tuple[str, str], list[dict]] = {}
    for slug, entry in entries["by_slug"].items():
        for ev in entry["events"]:
            for p in ev["parishes"]:
                notice = p.get("notice", ev["text"])
                if p.get("reviewed"):
                    # These are human-reviewed transcriptions, not exact OCR
                    # quotes. Their source may be a scanned bulletin page.
                    flags = [] if p.get("source") and p.get("url") else ["no reviewed bulletin source"]
                else:
                    flags = _clock_flags(notice, p.get("source", ""))
                    if not p.get("source"):
                        flags.append("no source snippet")
                if ev["date"] < today:
                    flags.append(f"event dated in the past ({ev['date']:%d/%m/%Y})")
                row = {"parish": p["name"], "key": p["key"], "date_uk": p["date_uk"], "event_date": ev["date"],
                       "text": notice, "source": p.get("source", ""), "flags": flags}
                rows.setdefault(slug, []).append(row)
    return rows


def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def write_reports(site: Path, status: dict, today: date, out: Path, only: str = "all") -> dict[str, dict]:
    xm = es.christmas_entries(site, status, today, link=False)
    ev = es.event_entries(site, status, today, link=False)
    xrows, _ = audit_christmas(xm, today)
    erows = audit_events(ev, today)
    slugs = sorted(set(xrows) | set(erows) | {r["slug"] for r in xm["review"]} | {r["slug"] for r in ev["review"]})
    if only != "all":
        slugs = [s for s in slugs if s == only]
    summary: dict[str, dict] = {}
    out.mkdir(parents=True, exist_ok=True)
    for slug in slugs:
        xr, er = xrows.get(slug, []), erows.get(slug, [])
        xheld = [r for r in xm["review"] if r["slug"] == slug]
        eheld = [r for r in ev["review"] if r["slug"] == slug]
        mism = sum(1 for r in xr if r["flags"]) + sum(1 for r in er if r["flags"])
        held_x = sum(len(r["held"]) + len(r.get("held_items", [])) + (0 if r["held"] or not r["whole"] else 1) for r in xheld)
        held_e = sum(len(r["held"]) for r in eheld)
        summary[slug] = {"christmas_shown": len(xr), "christmas_held": held_x, "events_shown": len(er),
                         "events_held": held_e, "mismatches": mism}
        lines = [f"# Audit: {slug} (today {today:%d/%m/%Y})", "",
                 f"Christmas lines shown: {len(xr)}; held back: {held_x}. Events shown: {len(er)}; held back: {held_e}. "
                 f"MISMATCHES: {mism}", "", "## Christmas lines shown", "",
                 "| Parish | Newsletter | Day | Shown | Source snippet | Flags |", "|---|---|---|---|---|---|"]
        for r in sorted(xr, key=lambda r: (r["parish"].lower(), r["day"])):
            lines.append(f"| {_cell(r['parish'])} | {r['date_uk']} | {r['day']} | {_cell(r['line'])} | "
                         f"{_cell(r['source'])} | {_cell('; '.join(r['flags'])) or 'ok'} |")
        lines += ["", "## Events shown", "", "| Parish | Newsletter | Event date | Shown | Source snippet | Flags |",
                  "|---|---|---|---|---|---|"]
        for r in sorted(er, key=lambda r: (r["event_date"], r["parish"].lower())):
            lines.append(f"| {_cell(r['parish'])} | {r['date_uk']} | {r['event_date']:%d/%m/%Y} | {_cell(r['text'])} | "
                         f"{_cell(r['source'])} | {_cell('; '.join(r['flags'])) or 'ok'} |")
        lines += ["", "## Held back for review (NOT shown publicly)", ""]
        for r in sorted(xheld, key=lambda r: r["name"].lower()):
            lines.append(f"- **{r['name']}** (newsletter {r['date_uk'] or 'unknown'})"
                         + (f": WHOLE NEWSLETTER: {r['whole']}" if r["whole"] else ""))
            lines += [f"  - [{h['day']}] {h['line']} <- {h['reason']}" for h in r["held"] if not r["whole"]]
            lines += [f"  - [notice] {t}" for t in r.get("held_items", [])]
        for r in sorted(eheld, key=lambda r: r["name"].lower()):
            lines.append(f"- **{r['name']}** events (newsletter {r['date_uk'] or 'unknown'})"
                         + (f": WHOLE NEWSLETTER: {r['whole']}" if r["whole"] else ""))
            lines += [f"  - [{h['date']}] {h['text']} <- {h['reason']}" for h in r["held"] if not r["whole"]]
        (out / f"audit_{slug}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    head = ["# Audit summary", "", "| Diocese | Christmas shown | held | Events shown | held | Mismatches |", "|---|---|---|---|---|---|"]
    tot = dict.fromkeys(("christmas_shown", "christmas_held", "events_shown", "events_held", "mismatches"), 0)
    for slug, s in summary.items():
        head.append(f"| {slug} | {s['christmas_shown']} | {s['christmas_held']} | {s['events_shown']} | {s['events_held']} | {s['mismatches']} |")
        for k in tot:
            tot[k] += s[k]
    head.append(f"| **all** | {tot['christmas_shown']} | {tot['christmas_held']} | {tot['events_shown']} | {tot['events_held']} | {tot['mismatches']} |")
    (out / "audit_summary.md").write_text("\n".join(head) + "\n", encoding="utf-8")
    summary["__total__"] = tot
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("diocese", nargs="?", default="all")
    ap.add_argument("--site", default="docs")
    ap.add_argument("--status", default="parishes/parish_status.json")
    ap.add_argument("--today", default=date.today().isoformat())
    ap.add_argument("--out", default="/tmp")
    ap.add_argument("--curated", default=str(HERE.parent / "parishes" / "christmas_2026"))
    args = ap.parse_args(argv)
    status = json.loads(Path(args.status).read_text(encoding="utf-8"))
    summary = write_reports(Path(args.site), status, date.fromisoformat(args.today), Path(args.out), args.diocese)
    for slug, s in summary.items():
        if slug == "__total__":
            continue
        print(f"{slug:34} xmas shown {s['christmas_shown']:3} held {s['christmas_held']:3} | events shown {s['events_shown']:3} "
              f"held {s['events_held']:3} | mismatches {s['mismatches']}")
    t = summary["__total__"]
    print(f"TOTAL xmas shown {t['christmas_shown']} held {t['christmas_held']} | events shown {t['events_shown']} "
          f"held {t['events_held']} | MISMATCHES {t['mismatches']}")
    cerrors, cstats = cc.check_all(Path(args.curated), Path(args.site), date.fromisoformat(args.today))
    creport = cc.report(cerrors, cstats)
    print(creport)
    Path(args.out).mkdir(parents=True, exist_ok=True)
    (Path(args.out) / "audit_curated.md").write_text(creport + "\n", encoding="utf-8")
    return 1 if t["mismatches"] or any(cerrors.values()) else 0


if __name__ == "__main__":
    raise SystemExit(main())
