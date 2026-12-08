#!/usr/bin/env python
"""Whole-site check: does every published newsletter belong to its parish, and is it this week's?

Writes docs/IDENTITY_CHECK.md, <out>/<diocese>.json and 60 dpi page-1 PNGs for every
SUSPECT / NO_TEXT parish (<out>/png/<diocese>__<key>.png).

Identity classes: OK, LIKELY_OK, SHARED, SUSPECT, NO_TEXT.
Date classes:     THIS_WEEK, OLD (with date), UNDATED.

    python scripts/verify_parish_identity.py [--out /home/claude/identity] [--diocese raphoe]
"""
from __future__ import annotations

import argparse
import html as htmllib
import json
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import warnings

warnings.filterwarnings("ignore")
import pymupdf  # noqa: E402

from harvester import bulletin_freshness as bf  # noqa: E402
from harvester import parish_identity as pid  # noqa: E402
from harvester.shared_bulletins import is_declared_shared  # noqa: E402

DOCS = ROOT / "docs"
SHINGLE = 5
CLASSES = ["OK", "LIKELY_OK", "SHARED", "SUSPECT", "NO_TEXT", "LINK_ONLY"]
# Fixed in main by the other agent before this check ran (07-08/12/2026).
ALREADY_FIXED = {
    "kerry": "Milltown/Listry copy removed from 9 parishes (d7a0945, 5c38f09); Kilgarvan quarantine (4f8be4a)",
    "elphin": "Ahascragh/Caltra quarantine rule (0aafb21, 3e89999)",
    "kilmore": "Dromahair Ballyovey/Caltra copies quarantined (3e89999)",
    "down_and_connor": "Ballycastle (Loughguile copy) quarantine (0aafb21)",
}


strip_source_card = pid.strip_source_card


def pdf_pages(path: Path, limit: int | None = None) -> list[str]:
    try:
        with pymupdf.open(path) as doc:
            return [strip_source_card(doc[i].get_text()) for i in range(min(len(doc), limit or len(doc)))]
    except Exception:
        return []


def ocr_html_text(path: Path) -> str:
    if not path.is_file():
        return ""
    t = path.read_text(encoding="utf-8", errors="replace")
    m = re.search(r'id="ocr-text">(.*?)</div>\s*<p class="note-box"', t, re.S)
    body = m[1] if m else ""
    if "data-no-bulletin" in body:
        return ""
    body = re.sub(r"<header.*?</header>", " ", body, flags=re.S)
    body = re.sub(r"<(?:p|h\d|li|br)[^>]*>", "\n", body)
    text = htmllib.unescape(re.sub(r"<[^>]+>", " ", body)).strip()
    text = re.sub(r"^Page \d+\s*", "", text)
    text = re.sub(r"\s*\S[^\n]{0,90}?\s+https?://\S+\s*$", "", text)  # trailing source card
    return text


def pdf_raw(path: Path, i: int) -> str:
    try:
        with pymupdf.open(path) as doc:
            return doc[i].get_text()
    except Exception:
        return ""


def shingles(text: str) -> set[int]:
    w = pid.normalize(text).split()
    return {hash(" ".join(w[i:i + SHINGLE])) for i in range(max(0, len(w) - SHINGLE + 1))}


def _date_class(pages: list[str], target: date, pdf_path: Path | None, url: str, status_date: str | None) -> dict:
    """THIS_WEEK / OLD / UNDATED from the printed date (front page first)."""
    if pages and any(p.strip() for p in pages):
        found, way = bf.issue_date_from_pages(pages, target, url=None)
        if found is not None:
            return {"cls": "THIS_WEEK", "date": found.isoformat(), "how": way}
        old = None
        try:
            old = bf.text_date_before_harvest_week(pages[0], target)
            if old is None:
                for p in pages[1:4]:
                    old = bf.text_date_before_harvest_week(p, target)
                    if old or bf._printed_issue_stamp_dates(p):
                        break
        except Exception:
            old = None
        if old is None and way == "front_outside":
            ds = bf._front_page_issue_dates(pages[0])
            old = max(ds) if ds else None
        if old is not None:
            # A paper dated up to a week back can still explicitly cover the target Sunday.
            if pdf_path is not None and (target - old).days <= 7:
                try:
                    if bf._issue_schedule_covers_target_sunday(pdf_path, target, old):
                        return {"cls": "THIS_WEEK", "date": old.isoformat(), "how": "covers_target_sunday"}
                except Exception:
                    pass
            if bf.range_covering_target(pages[0][:600], target):
                return {"cls": "THIS_WEEK", "date": old.isoformat(), "how": "range_covers_target"}
            return {"cls": "OLD", "date": old.isoformat(), "how": "printed"}
    if pages and any(p.strip() for p in pages):
        hd = bf.despaced_header_date(pages[0])
        if hd is not None:
            if bf.week_window(target)[0] <= hd <= target:
                return {"cls": "THIS_WEEK", "date": hd.isoformat(), "how": "header (letter-spaced text)"}
            return {"cls": "OLD" if hd < target else "AHEAD", "date": hd.isoformat(), "how": "header (letter-spaced text)"}
        # No printed issue date: read the Sunday dates the Mass schedule names.
        txt = " ".join(pages[:4])
        sundays = set()
        mon = "(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
        for m in re.finditer(rf"\bsun(?:day)?\.?,?\s+(?:the\s+)?(\d{{1,2}})(?:st|nd|rd|th)?\s*(?:of\s+)?{mon}\b", txt, re.I):
            try:
                sundays.add(date(target.year, bf._MONTH_NUMBER_BY_ABBR[m.group(2)[:3].lower()], int(m.group(1))))
            except (ValueError, KeyError):
                pass
        if target in sundays:
            return {"cls": "THIS_WEEK", "date": target.isoformat(), "how": "schedule names Sunday of target date"}

    if status_date:
        try:
            d = date.fromisoformat(status_date)
            if d >= bf.week_window(target)[0] and d <= target:
                return {"cls": "UNDATED", "date": None, "how": f"status says {d.isoformat()} (not printed)"}
            if (target - d).days > 400 or d > target:
                return {"cls": "UNDATED", "date": None, "how": f"implausible status date {d.isoformat()} ignored"}
            return {"cls": "OLD", "date": d.isoformat(), "how": "status/url date (not printed)"}
        except ValueError:
            pass
    return {"cls": "UNDATED", "date": None, "how": ""}


def date_evidence(pages: list[str], iso: str | None) -> str:
    """Raw snippet where the printed date appears."""
    if not iso or not pages:
        return ""
    y, m, d = (int(x) for x in iso.split("-"))
    mon = ["", "jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"][m]
    pats = [rf"(?<!\d){d}(?:st|nd|rd|th)?[\s,./-]*{mon}[a-z]*\.?[\s,]*(?:{y}|{y % 100:02d})?", rf"(?<!\d)0?{d}[/.-]0?{m}[/.-](?:{y}|{y % 100:02d})(?!\d)",
            rf"{mon}[a-z]*\.?\s*{d}(?:st|nd|rd|th)?\b"]
    for pg in pages[:4]:
        flat = re.sub(r"\s+", " ", pg)
        for pat in pats:
            mm = re.search(pat, flat, re.I)
            if mm:
                return flat[max(0, mm.start() - 50): mm.end() + 50]
    return ""


def date_class(pages, target, pdf_path, url, status_date):
    res = _date_class(pages, target, pdf_path, url, status_date)
    gate = bf.old_issue_from_pages(pages, target, date.fromisoformat(status_date) if status_date else None) if pages else None
    if gate is not None and res["cls"] != "OLD":
        res = {"cls": "OLD", "date": gate.isoformat(), "how": "harvest gate: printed issue date before this week, front page does not name the Sunday"}
    if res.get("date"):
        gap = (date.fromisoformat(res["date"]) - target).days
        if res["cls"] in ("OLD", "AHEAD") and (gap < -400 or gap > 14):
            res = {"cls": "UNDATED", "date": None, "how": f"implausible parsed date {res['date']} ignored ({res['how']})"}
    if res["cls"] == "OLD" and res["date"] and date.fromisoformat(res["date"]) > target:
        res = {**res, "cls": "AHEAD"}
    res["evidence"] = date_evidence(pages, res.get("date"))
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/home/claude/identity")
    ap.add_argument("--diocese", help="only this diocese slug")
    ap.add_argument("--no-png", action="store_true")
    args = ap.parse_args()
    out = Path(args.out)
    (out / "png").mkdir(parents=True, exist_ok=True)
    if not args.diocese:
        for old in (out / "png").glob("*.png"):
            old.unlink()

    status = pid.load_status()
    target = date.fromisoformat(status["target_date"])
    slugs = pid.diocese_slugs()
    rows = status["parishes"]

    # Mega PDF page ranges
    mega: dict[str, dict] = {}
    mega_pages: dict[str, list[str]] = {}
    for slug in slugs.values():
        idx = DOCS / "mega_pdf" / f"{slug}_mega_bulletin.pages.json"
        pdf = DOCS / "mega_pdf" / f"{slug}_mega_bulletin.pdf"
        if idx.is_file() and pdf.is_file():
            mega[slug] = json.loads(idx.read_text(encoding="utf-8"))
            mega_pages[slug] = pdf_pages(pdf)

    records: list[dict] = []
    for key, row in rows.items():
        if row.get("outcome") not in ("ok", "stale"):
            continue
        slug = slugs.get(row.get("diocese", ""))
        if not slug or (args.diocese and slug != args.diocese):
            continue
        folder = DOCS / "parishes" / slug
        pdf = folder / f"{key}.pdf"
        ocr_txt = ocr_html_text(folder / f"{key}-ocr.html")
        rng = (mega.get(slug, {}).get("parishes") or {}).get(key)
        mpages = []
        if rng:
            mp = mega_pages[slug]
            mpages = mp[rng["start_page"] - 1: rng["end_page"]]
        ppages = pdf_pages(pdf) if pdf.is_file() else []
        if not (ppages or mpages or ocr_txt):
            continue  # nothing published for this parish
        ok_len = lambda ps: sum(len(p.strip()) for p in ps) >= 60
        src = "pdf" if ok_len(ppages) else "mega" if ok_len(mpages) else "ocr" if len(ocr_txt) >= 60 else "none"
        pages = ppages if src == "pdf" else mpages if src == "mega" else [ocr_txt] if src == "ocr" else (ppages or mpages or [""])
        first = pages[0] if pages else ""
        full = " ".join(pages)
        records.append({
            "key": key, "diocese": slug, "diocese_name": row.get("diocese"), "display_name": row.get("display_name") or key,
            "outcome": row.get("outcome"), "url": row.get("url") or "", "status_bulletin_date": row.get("bulletin_date"),
            "text_source": src, "pdf": str(pdf.relative_to(ROOT)) if pdf.is_file() else None,
            "mega_pages": [rng["start_page"], rng["end_page"]] if rng else None,
            "first_page": first, "full": full, "ppages": ppages, "mpages": mpages,
        })

    # --- identity
    by_dio_others: dict[tuple, dict] = {}
    for r in records:
        terms = pid.own_terms(r["key"], r["display_name"], r["diocese"], r["url"])
        own_all = set().union(*terms.values())
        r["terms"] = {k: sorted(v) for k, v in terms.items() if v}
        others = pid.other_parish_names(r["key"], r["diocese_name"], own_all)
        ev = pid.judge(r["first_page"], r["full"], terms, others)
        r["ev"] = ev
        if len(r["first_page"].strip()) < 40 and len(r["full"].strip()) < 80:
            r["cls"], r["reason"] = "NO_TEXT", "no extractable text (image-only?)"
            if r["pdf"] and "http" in pdf_raw(ROOT / r["pdf"], 0) or r["mpages"] and r["mega_pages"]:
                r["cls"], r["reason"] = "LINK_ONLY", "page is only a source-link card (no newsletter text published)"
            continue
        m, p1, anyw, oth = ev["own_in_masthead"], ev["own_in_page1"], ev["own_anywhere"], ev["other_in_masthead"]
        decl = [k for k in (oth or {}).get("parishes", []) if is_declared_shared(r["key"], k)]
        if m and oth:
            r["cls"] = "SHARED"
            r["reason"] = ("declares shared bulletin" if decl else "masthead names own parish AND " + ", ".join(oth["parishes"]) + " (undeclared joint)")
        elif m and not ev["weak_only"]:
            r["cls"], r["reason"] = "OK", f"own name in masthead ({m['term']!r}, {m['kind']}, {m['how']})"
        elif m:
            r["cls"], r["reason"] = "LIKELY_OK", f"only a generic/domain term in masthead ({m['term']!r}, {m['kind']})"
        elif oth and decl:
            r["cls"], r["reason"] = "SHARED", f"declared partner {decl} in masthead"
        elif oth:
            r["cls"], r["reason"] = "SUSPECT", f"another parish in masthead: {oth['term']!r} ({', '.join(oth['parishes'])})" + ("; own name only in body" if anyw else "; own name absent")
        elif anyw:
            r["cls"] = "LIKELY_OK"
            r["reason"] = f"own name present but not in masthead ({anyw['term']!r}, {anyw['kind']}, {anyw['how']})" + ("; generic/domain only" if ev["weak_only"] else "")
        else:
            r["cls"], r["reason"] = "SUSPECT", "own parish/town/church name not found anywhere"

    # --- duplicates (shingle similarity > 0.9) across all published texts
    sh = {r["key"] + "@" + r["diocese"]: shingles(r["full"]) for r in records if r["cls"] not in ("NO_TEXT", "LINK_ONLY")}
    inv: dict[int, list[str]] = defaultdict(list)
    for k, s in sh.items():
        for h in s:
            inv[h].append(k)
    cand: dict[tuple, int] = defaultdict(int)
    for h, ks in inv.items():
        if 1 < len(ks) <= 12:
            for i, a in enumerate(ks):
                for b in ks[i + 1:]:
                    cand[(a, b) if a < b else (b, a)] += 1
    rec_by = {r["key"] + "@" + r["diocese"]: r for r in records}
    for (a, b), n in cand.items():
        sa, sb = sh[a], sh[b]
        if not sa or not sb or n / min(len(sa), len(sb)) < 0.8:
            continue
        j = len(sa & sb) / len(sa | sb)
        if j <= 0.9:
            continue
        ra, rb = rec_by[a], rec_by[b]
        for me, other in ((ra, rb), (rb, ra)):
            me.setdefault("dups", []).append({"with": other["key"], "diocese": other["diocese"], "similarity": round(j, 3),
                                              "declared": is_declared_shared(me["key"], other["key"])})
    for r in records:
        for d in r.get("dups", []):
            other = rec_by[d["with"] + "@" + d["diocese"]]
            if d["declared"]:
                if r["cls"] in ("OK", "LIKELY_OK"):
                    r["cls"] = "SHARED"
                    r["reason"] += f"; same text as declared partner {d['with']}"
                continue
            both = r["ev"]["own_anywhere"] and other["ev"]["own_anywhere"]
            if r["cls"] == "SUSPECT" or r["cls"] == "NO_TEXT":
                r["reason"] += f"; near-identical ({d['similarity']}) to {d['with']} ({d['diocese']}), undeclared"
            elif not r["ev"]["own_in_masthead"] or not other["ev"]["own_in_masthead"] or d["diocese"] != r["diocese"] and not both:
                if not r["ev"]["own_in_masthead"]:
                    r["cls"] = "SUSPECT"
                    r["reason"] += f"; near-identical ({d['similarity']}) to {d['with']} ({d['diocese']}), undeclared"
            else:
                r["cls"] = "SHARED"
                r["reason"] += f"; both parishes named, near-identical to {d['with']} (undeclared joint)"

    # --- year + dates
    for r in records:
        years = sorted({int(y) for y in re.findall(r"(?<!\d)(20[12]\d)(?!\d)", r["first_page"])})
        r["years"] = years
        r["year_ok"] = (2026 in years) if years else None
        if years and max(years) < 2026 and r["cls"] in ("OK", "LIKELY_OK"):
            r["year_flag"] = f"printed years {years}, no 2026"
        pd_ = date_class(r["ppages"], target, ROOT / r["pdf"] if r["pdf"] else None, r["url"], r["status_bulletin_date"]) if r["ppages"] else None
        md_ = date_class(r["mpages"], target, None, r["url"], None) if r["mpages"] else None
        base = pd_ or md_ or date_class([r["first_page"]] if r["first_page"] else [], target, None, r["url"], r["status_bulletin_date"])
        if base["cls"] == "UNDATED" and r["status_bulletin_date"] and r["status_bulletin_date"] < bf.week_window(target)[0].isoformat() \
                and (target - date.fromisoformat(r["status_bulletin_date"])).days <= 400:
            base = {**base, "cls": "OLD", "date": r["status_bulletin_date"], "how": "status bulletin_date (no printed date read)"}
        r["date"] = base
        r["date_in_mega"] = md_
        r["date_parish_page"] = pd_
        if r["cls"] in ("OK", "LIKELY_OK") and r.get("year_flag") and r["date"]["cls"] != "THIS_WEEK":
            r["cls"] = "SUSPECT"
            r["reason"] += "; " + r["year_flag"]

    try:
        from scripts.withhold_misfiled_kerry import INCIDENTS
        handled = {(i.diocese, k) for i in INCIDENTS for k in i.names}
    except Exception:  # noqa: BLE001
        handled = set()
    for r in records:
        r["handled_at_deploy"] = (r["diocese"], r["key"]) in handled

    # --- evidence + png
    for r in records:
        hit = r["ev"].get("other_in_masthead") if r["cls"] == "SUSPECT" and r["ev"].get("other_in_masthead") else (r["ev"].get("own_in_masthead") or r["ev"].get("own_anywhere"))
        r["snippet"] = pid.evidence_snippet(r["first_page"], hit["term"]) if hit else re.sub(r"\s+", " ", r["first_page"])[:200]
        r["masthead"] = re.sub(r"\s+", " ", r["first_page"]).strip()[:pid.MASTHEAD_CHARS]
        r["png"] = None
        if r["cls"] in ("SUSPECT", "NO_TEXT") and not args.no_png:
            dest = out / "png" / f"{r['diocese']}__{r['key']}.png"
            try:
                if r["pdf"]:
                    with pymupdf.open(ROOT / r["pdf"]) as d:
                        d[0].get_pixmap(dpi=60).save(dest)
                elif r["mega_pages"]:
                    with pymupdf.open(DOCS / "mega_pdf" / f"{r['diocese']}_mega_bulletin.pdf") as d:
                        d[r["mega_pages"][0] - 1].get_pixmap(dpi=60).save(dest)
                else:
                    dest = None
                r["png"] = str(dest) if dest else None
            except Exception as e:  # noqa: BLE001
                r["png_error"] = str(e)

    # --- outputs
    per_dio: dict[str, list[dict]] = defaultdict(list)
    for r in records:
        per_dio[r["diocese"]].append(r)
    for slug, lst in per_dio.items():
        slim = []
        for r in sorted(lst, key=lambda x: x["key"]):
            slim.append({k: v for k, v in r.items() if k not in ("first_page", "full", "ppages", "mpages")})
        (out / f"{slug}.json").write_text(json.dumps(slim, ensure_ascii=False, indent=1, default=list), encoding="utf-8")

    write_markdown(records, target, per_dio)
    tot = defaultdict(int)
    for r in records:
        tot[r["cls"]] += 1
    print(dict(tot), "parishes:", len(records))
    return 0


def uk(iso: str | None) -> str:
    return "/".join(reversed(iso.split("-"))) if iso else "?"


def write_markdown(records, target: date, per_dio) -> None:
    L = [f"# Identity and date check", "",
         f"Target Sunday {uk(target.isoformat())}. Generated by `scripts/verify_parish_identity.py` over every parish "
         "with a published newsletter (outcome ok/stale and a PDF, combined-PDF pages or text version).", "",
         "Classes: OK (own name in masthead), LIKELY_OK (own name elsewhere / only generic term), SHARED (declared or clearly joint), "
         "SUSPECT (no own name, or another parish's name in the masthead), NO_TEXT (image only, needs a look). "
         "LINK_ONLY (page is just a link to the parish's source, no newsletter text). "
         "Dates: THIS_WEEK / OLD / AHEAD (printed date later than the Sunday) / UNDATED, from the printed date on the first page "
         "(same gate the harvest now uses: `harvester.bulletin_freshness.old_issue_from_pages`).", ""]
    L += ["## Already fixed by the other agent (07-08/12/2026)", ""]
    L += [f"- {d}: {t}" for d, t in ALREADY_FIXED.items()] + ["",
          "Listowel's replacement and Dromahair's restoration are not yet verified in production; both are in the tables below.", ""]
    L += ["## Summary per diocese", "", "| Diocese | Published | OK | LIKELY_OK | SHARED | SUSPECT | NO_TEXT | LINK_ONLY | OLD/AHEAD date | UNDATED |", "|---|---|---|---|---|---|---|---|---|---|"]
    tot = defaultdict(int)
    for slug in sorted(per_dio):
        lst = per_dio[slug]
        c = {k: sum(1 for r in lst if r["cls"] == k) for k in CLASSES}
        old = sum(1 for r in lst if r["date"]["cls"] in ("OLD", "AHEAD"))
        und = sum(1 for r in lst if r["date"]["cls"] == "UNDATED")
        for k, v in c.items():
            tot[k] += v
        tot["n"] += len(lst); tot["old"] += old; tot["und"] += und
        L.append(f"| {slug} | {len(lst)} | " + " | ".join(str(c[k]) for k in CLASSES) + f" | {old} | {und} |")
    L.append(f"| **all** | {tot['n']} | " + " | ".join(str(tot[k]) for k in CLASSES) + f" | {tot['old']} | {tot['und']} |")
    L.append("")

    L += ["## OLD newsletters (not this week's)", "",
          "Rule: an OLD newsletter must not be in a combined PDF or labelled as this week's; the parish page may keep it only "
          "with the banner 'This is the newsletter from DD/MM/YYYY — this week's isn't online yet.'", "",
          "| Diocese | Parish | Printed date | How | Evidence | In parish page | In combined PDF (pages) |", "|---|---|---|---|---|---|---|"]
    for r in sorted(records, key=lambda x: (x["diocese"], x["key"])):
        d = r["date"]
        dm = None
        if d["cls"] not in ("OLD", "AHEAD"):
            continue
        L.append(f"| {r['diocese']} | {r['display_name']} (`{r['key']}`) | {uk(d["date"])}{' (AHEAD of Sunday)' if d['cls'] == 'AHEAD' else ''} | {d['how'][:45]} | {(d.get('evidence') or '')[:90].replace('|', '/')} | "
                 f"{'yes' if r['pdf'] or r['text_source'] == 'ocr' else 'no'} | "
                 f"{'yes, p.%d-%d' % tuple(r['mega_pages']) if r['mega_pages'] else 'no'} |")
    L.append("")
    L += ["## Identity: every non-OK row", "",
          "`*` = already withheld by the deploy-time quarantine (`scripts/withhold_misfiled_kerry.py`, other agent); the committed docs/ files still carry the wrong copy until Pages is rebuilt.", ""]
    for slug in sorted(per_dio):
        bad = [r for r in per_dio[slug] if r["cls"] != "OK"]
        if not bad:
            continue
        L += [f"### {slug}", "", "| Parish | Class | Reason | Evidence (page 1) |", "|---|---|---|---|"]
        for r in sorted(bad, key=lambda x: (CLASSES.index(x["cls"]), x["key"])):
            snip = r["snippet"].replace("|", "/").replace("`", "'")[:160]
            L.append(f"| {r['display_name']} (`{r['key']}`){' *' if r.get('handled_at_deploy') else ''} | {r['cls']} | {r['reason'].replace('|', '/')[:200]} | {snip} |")
        L.append("")
    (DOCS / "IDENTITY_CHECK.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
