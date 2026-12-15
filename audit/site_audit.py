#!/usr/bin/env python3
"""Read-only forensic audit of the live Parish Press site. Fetches only; writes under audit/<date>/ and api-data/.

    python audit/site_audit.py [--base https://www.parishpress.ie] [--out audit/2026-12-15] [--work api-data/audit] [--fresh] [--limit N]

Reuses: scripts/site_scoreboard.py (Fetcher, parse_diocese, classify_reader, pdf_targets, hrefs),
scripts/verify_parish_identity.py (date_class, date_evidence), harvester/parish_identity.py (own_terms, judge),
scripts/publication_guard.py (pdf_problem), harvester/bulletin_freshness.py (saved_bulletin_issue_date).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import re
import sys
import time
import warnings
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
if not (ROOT / "ocr").is_dir():  # sparse checkout: take the tracked ocr/ package from git into a scratch folder
    import subprocess
    _shim = ROOT / "api-data" / "shim"
    for _f in subprocess.run(["git", "-C", str(ROOT), "ls-files", "ocr"], capture_output=True, text=True).stdout.split():
        if _f.endswith(".py"):
            (_shim / _f).parent.mkdir(parents=True, exist_ok=True)
            (_shim / _f).write_bytes(subprocess.run(["git", "-C", str(ROOT), "show", f"HEAD:{_f}"], capture_output=True).stdout)
    sys.path.append(str(_shim))
warnings.filterwarnings("ignore")
import pymupdf  # noqa: E402

from harvester import bulletin_freshness as bf  # noqa: E402
from harvester import parish_identity as pid  # noqa: E402
from harvester.shared_bulletins import is_declared_shared  # noqa: E402
from scripts import site_scoreboard as sb  # noqa: E402
from scripts import verify_parish_identity as vpi  # noqa: E402
from scripts.publication_guard import pdf_problem  # noqa: E402

sb.TIMEOUT = 60  # PDFs are big
STAMP = re.compile(r"(\d{2})/(\d{2})/(\d{4})")
# severity: higher is worse for a reader. Order of the summary.
SEV = {
    "ID_SUSPECT": 100, "HOLDING_SOURCE_CURRENT_URL": 70,  "DUP_FILE": 95, "WRONG_WEEK_OLD": 92, "OLD_NO_BANNER": 90, "PDF_BAD": 88, "PDF_HTTP": 88,
    "NO_PDF_THIS_WEEK": 85, "INDEX_PAGES_MISMATCH": 84, "MEGA_BAD": 84, "NOT_NEWSLETTER": 80, "WRONG_WEEK_AHEAD": 78,
    "BANNER_DATE_MISMATCH": 70, "OLD_IN_MEGA": 68, "ID_SHARED_UNDECLARED": 36, "NOT_IN_INDEX": 64, "MEGA_PAGE_DIFFERS": 62,
    "PDF_GUARD": 60, "PAGE_BAD": 60, "OCR_MISSING": 55, "HOLDING_HAS_PDF": 50, "OLDER_PAGE_PDF_THIS_WEEK": 50,
    "TEXT_GARBLED": 45, "TEXT_REPEATED": 45, "TEXT_NAME_ONLY": 45, "TEXT_NEAR_EMPTY": 42, "UNDATED": 40, "ID_NO_TEXT": 38,
    "XMAS_HELD": 58, "XMAS_OLD_ISSUE": 56, "XMAS_DATE_DISAGREES": 57, "XMAS_UNKNOWN_PARISH": 54, "XMAS_NO_SOURCE_DATE": 30,
    "LINK_BROKEN": 52, "ANCHOR_MISSING": 35, "COUNT_MISMATCH": 48, "ID_LIKELY_OK": 5, "NOT_IN_INDEX_OLD": 10,
}


def sev(code: str) -> int:
    return SEV.get(code.split(":")[0], 30)


def uk(iso: str | None) -> str:
    return "/".join(reversed(iso.split("-"))) if iso else ""


def short(s: str, n: int = 160) -> str:
    return re.sub(r"\s+", " ", s or "").strip()[:n]


class Site:
    """Fetcher plus a disk cache so reruns while fixing the audit do not hit the server again."""

    def __init__(self, base: str, work: Path, fresh: bool):
        self.fx = sb.Fetcher(base_url=base)
        self.work, self.fresh = work, fresh
        (work / "cache").mkdir(parents=True, exist_ok=True)
        (work / "pdfs").mkdir(parents=True, exist_ok=True)

    def _cf(self, url: str) -> Path:
        return self.work / "cache" / hashlib.sha1(url.encode()).hexdigest()

    def get(self, url: str) -> tuple[int, bytes]:
        cf = self._cf(url)
        if not self.fresh and cf.with_suffix(".st").exists():
            return int(cf.with_suffix(".st").read_text()), cf.read_bytes()
        for attempt in range(6):  # 429 / 5xx / network error: back off politely, then try again
            st, body = self.fx.get(url)
            st = st or 0
            if st in (200, 403, 404, 410):
                cf.write_bytes(body)
                cf.with_suffix(".st").write_text(str(st))
                break
            time.sleep(min(90, 6 * 2 ** attempt))
        return st, body

    def page(self, url: str) -> tuple[int, str]:
        st, b = self.get(url)
        return st, b.decode("utf-8", "replace") if st == 200 else ""

    def probe(self, url: str) -> int:
        cf = self._cf("probe:" + url)
        if not self.fresh and cf.exists():
            return int(cf.read_text())
        for attempt in range(6):
            st = self.fx.probe(url)[0] or 0
            if st in (200, 403, 404, 410):
                cf.write_text(str(st))
                break
            time.sleep(min(90, 6 * 2 ** attempt))
        return st


def pmap(fn, items, workers=6):
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(fn, items))


def abs_url(base: str, h: str) -> str:
    return sb.urljoin(base, html.unescape(h).strip())


# ---------------------------------------------------------------- parish page
def parish_state(t: str, target_uk: str) -> tuple[str, str | None, str]:
    """(state, date dd/mm/yyyy, evidence). state: this_week / holding / older / older_no_banner / undated."""
    if 'name="pp-holding-page"' in t:
        m = re.search(r'<p class="holding[^"]*"[^>]*>(.*?)</p>', t, re.S)
        return "holding", None, short(re.sub(r"<[^>]+>", " ", m.group(1)) if m else "pp-holding-page meta")
    b = re.search(r'class="stale-note">\s*(.*?)</p>', t, re.S)
    if b:
        txt = html.unescape(re.sub(r"<[^>]+>", " ", b.group(1)))
        d = STAMP.search(txt)
        return "older", d.group(0) if d else None, short(txt)
    kind = sb.classify_reader(t, target_uk)
    ti = sb._TITLE.search(t)
    tt = html.unescape(ti.group(1)) if ti else ""
    d = STAMP.search(tt)
    if kind == "current":
        return "this_week", d.group(0) if d else target_uk, short(tt)
    if kind == "older":
        return "older_no_banner", d.group(0) if d else None, short(tt)
    return "undated", None, short(tt)


def own_pdf_url(t: str, page_url: str, key: str) -> str | None:
    targets = [sb.urljoin(page_url, x) for x in sorted(sb.pdf_targets(t))]
    if not targets:
        return None
    for u in targets:
        if Path(unquote(urlsplit(u).path)).stem == key:
            return u
    return targets[0]


def ocr_body(t: str) -> tuple[list[str], bool]:
    """(lines of the text version without page labels, no_bulletin marker)."""
    m = re.search(r'id="ocr-text">(.*?)</div>\s*<p class="note-box"', t, re.S)
    body = m.group(1) if m else ""
    if "data-no-bulletin" in body:
        return [], True
    body = re.sub(r"<header.*?</header>", " ", body, flags=re.S)
    lines = []
    for p in re.findall(r"<p\b[^>]*>(.*?)</p>", body, re.S):
        if 'class="page-label"' in p:
            continue
        s = short(html.unescape(re.sub(r"<[^>]+>", " ", p)), 400)
        if s:
            lines.append(s)
    # page-label paragraphs carry the class on the <p> itself; drop "Page N" lines too
    return [x for x in lines if not re.fullmatch(r"Page \d+", x)], False


STOP = set("the and of to in for a is on at with will be mass our all are this that from by as you we it an your have 15 sunday week please parish church".split())


def text_flags(lines: list[str], name: str, pdf_pages: int | None) -> tuple[list[str], str]:
    n = len(lines)
    chars = sum(len(x) for x in lines)
    ev = f"{n} lines, {chars} chars"
    out = []
    if (n == 0 or chars < 150) and pdf_pages:
        out.append("TEXT_NEAR_EMPTY")
    elif pdf_pages and pdf_pages >= 2 and chars < 60 * pdf_pages:
        out.append("TEXT_NEAR_EMPTY")
        ev += f" for {pdf_pages} PDF pages"
    if n < 3:
        return out, ev
    norm = [re.sub(r"[^a-z0-9]+", " ", x.lower()).strip() for x in lines]
    top, topn = Counter(norm).most_common(1)[0]
    uniq = len(set(norm)) / n
    nm = re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()
    nameish = sum(1 for x in norm if x in ("", nm) or x.replace(" ", "").isdigit() or (nm and x.startswith(nm) and len(x) < len(nm) + 8))
    if n >= 3 and (topn / n >= 0.25 or uniq < 0.35):
        out.append("TEXT_REPEATED")
        ev += f"; '{top[:40]}' x{topn}, unique {uniq:.0%}"
    if n >= 3 and nameish / n >= 0.7:
        out.append("TEXT_NAME_ONLY")
        ev += f"; {nameish}/{n} lines are name/page numbers"
    toks = re.findall(r"[a-z]+", " ".join(norm))
    if len(toks) >= 80:
        ratio = sum(1 for x in toks if x in STOP) / len(toks)
        if ratio < 0.06:
            out.append("TEXT_GARBLED")
            ev += f"; only {ratio:.0%} common words"
    return out, ev


# ---------------------------------------------------------------- document type
def doc_type(pages: list[str], npages: int) -> tuple[str, str]:
    full = re.sub(r"\s+", " ", " ".join(pages)).lower()
    head = re.sub(r"\s+", " ", pages[0] if pages else "").lower()[:500]
    words = len(full.split())

    def has(text, *phrases):
        for p in phrases:
            if p in text:
                return p
        return None

    if words < 25 and "http" in full:
        return "link_only", "only a source link, no newsletter text"
    if words < 15:
        return "no_text", f"{words} words in {npages} page(s)"
    for src, label in ((head, "head"), (full, "body")):
        p = has(src, "income and expenditure", "statement of accounts", "financial statements", "audited accounts", "parish accounts")
        if p and (label == "head" or full.count("income") + full.count("expenditure") >= 8):
            return "accounts", f"'{p}' ({label})"
    p = has(head, "safeguarding")
    if p and "newsletter" in head and full.count("mass") < 8:
        return "safeguarding_newsletter", f"'safeguarding' + 'newsletter' on page 1; only {full.count('mass')} 'mass'"
    p = has(head, "prayer card")
    if p or (npages <= 2 and words < 250 and "prayer" in head and "mass" not in full):
        return "prayer_card", f"'{p or 'prayer'}' on page 1, {words} words, {npages} page(s)"
    p = has(head, "archive", "past newsletters", "previous newsletters", "newsletter archive")
    if p and words < 400:
        return "archive_listing", f"'{p}' on page 1, {words} words"
    xm = full.count("christmas")
    if xm >= 3 and words < 450 and "newsletter" not in full and "bulletin" not in full and "readings" not in full:
        return "christmas_timetable_only", f"'christmas' x{xm}, {words} words, no 'newsletter'/'readings'"
    if npages <= 1 and words < 120 and "mass" not in full:
        return "poster", f"{words} words, 1 page, no 'mass'"
    sig = [w for w in ("newsletter", "bulletin", "mass", "sunday", "readings", "intentions") if w in full]
    if not sig:
        return "unclear", f"{words} words, none of newsletter/mass/sunday/readings"
    return "newsletter", "has " + "/".join(sig[:3])


NOT_NEWSLETTER = {"accounts", "safeguarding_newsletter", "prayer_card", "archive_listing", "christmas_timetable_only", "poster", "link_only", "unclear"}


def identity(key: str, name: str, folder: str, url: str, pages: list[str]) -> tuple[str, str, dict]:
    first = pages[0] if pages else ""
    full = " ".join(pages)
    status = pid.load_status()["parishes"]
    dnames = {v: k for k, v in pid.diocese_slugs().items()}  # repo key -> "Meath Diocese"
    dname = dnames.get(folder) or (status.get(key, {}).get("diocese") or "")
    terms = pid.own_terms(key, name, folder, url)
    own_all = set().union(*terms.values())
    others = pid.other_parish_names(key, dname, own_all)
    ev = pid.judge(first, full, terms, others)
    if len(first.strip()) < 40 and len(full.strip()) < 80:
        return "NO_TEXT", "no extractable text (image-only?)", ev
    m, anyw, oth = ev["own_in_masthead"], ev["own_anywhere"], ev["other_in_masthead"]
    decl = [k for k in (oth or {}).get("parishes", []) if is_declared_shared(key, k)]
    if m and oth:
        if decl:
            return "SHARED", "declares shared bulletin", ev
        return "SHARED", "masthead names own parish AND " + ", ".join(oth["parishes"]) + " (undeclared joint)", ev
    if m and not ev["weak_only"]:
        return "OK", f"own name in masthead ({m['term']!r})", ev
    if m:
        return "LIKELY_OK", f"only a generic/domain term in masthead ({m['term']!r})", ev
    if oth and decl:
        return "SHARED", f"declared partner {decl} in masthead", ev
    if oth:
        return "SUSPECT", f"another parish in masthead: {oth['term']!r} ({', '.join(oth['parishes'])})" + ("; own name only in body" if anyw else "; own name absent"), ev
    if anyw:
        return "LIKELY_OK", f"own name present but not in masthead ({anyw['term']!r})", ev
    return "SUSPECT", "own parish/town/church name not found anywhere", ev


# ---------------------------------------------------------------- main
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://www.parishpress.ie")
    ap.add_argument("--out", default="audit/2026-12-15")
    ap.add_argument("--work", default="api-data/audit")
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--limit", type=int, default=0, help="only the first N parishes per diocese (testing)")
    a = ap.parse_args()
    out, work = ROOT / a.out, ROOT / a.work
    out.mkdir(parents=True, exist_ok=True)
    S = Site(a.base, work, a.fresh)
    base = a.base.rstrip("/")
    pages_rows: list[dict] = []
    notes: list[str] = []

    def prob(page, problem, evidence="", link=""):
        pages_rows.append({"page": page, "problem": problem, "evidence": short(evidence, 300), "link": link})

    # ---- target week
    st, mj = S.page(base + "/manifest.json")
    manifest = json.loads(mj) if st == 200 else {}
    target_iso = manifest.get("target_date") or "2026-12-13"
    target = date.fromisoformat(target_iso)
    target_uk = uk(target_iso)
    notes.append(f"Target week per live manifest.json: Sunday {target_uk}")

    # ---- home, dioceses
    st, home = S.page(base + "/")
    if st != 200:
        prob("/", "PAGE_BAD", f"home status {st}")
    slugs: list[str] = []
    for h in sb.hrefs(home):
        mm = re.match(r"^/dioceses/([^/]+)/?$", h)
        if mm and mm.group(1) not in slugs:
            slugs.append(mm.group(1))
    notes.append(f"{len(slugs)} diocese pages linked from the home page")
    dio_html: dict[str, str] = {}
    dio_info: dict[str, dict] = {}
    for slug, (st, t) in zip(slugs, pmap(lambda s: S.page(f"{base}/dioceses/{s}/"), slugs)):
        if st != 200:
            prob(f"/dioceses/{slug}/", "PAGE_BAD", f"status {st}")
            continue
        dio_html[slug] = t
        info = sb.parse_diocese(t)
        info["name"] = (re.search(r"<title>.*?\|\s*([^|]+?)\s*\|\s*Parish Press", t, re.S) or [0, slug])[1] if False else slug
        dio_info[slug] = info

    # parish list per diocese: every distinct parish page linked from the diocese page (list + not-posted + no-newsletter sections)
    parishes: list[dict] = []
    for slug, info in dio_info.items():
        t = dio_html[slug]
        names = dict((abs_url(f"{base}/dioceses/{slug}/", h), n) for n, h in info["parishes"])
        allp: dict[str, str] = dict(names)
        for h, label in re.findall(r'<a href="([^"]*parishes/[^"]+\.html)">(.*?)</a>', t, re.S):
            u = abs_url(f"{base}/dioceses/{slug}/", h)
            if re.search(r"-(?:ocr|pdf)\.html$", u):
                continue
            allp.setdefault(u, html.unescape(re.sub(r"<[^>]+>", "", label)).strip())
        info["linked_pages"] = len(allp)
        info["listed_pages"] = len(names)
        for i, (u, n) in enumerate(allp.items()):
            if a.limit and i >= a.limit:
                break
            p = urlsplit(u).path
            if not p.startswith("/parishes/"):
                prob(f"/dioceses/{slug}/", "LINK_BROKEN", f"parish link goes off-site or elsewhere: {u}", u)
                continue
            parishes.append({"diocese_slug": slug, "folder": p.split("/")[2], "key": Path(p).stem, "name": n, "url": u, "listed": u in names})

    # ---- fetch parish pages + text versions
    print(f"fetching {len(parishes)} parish pages", flush=True)
    res = pmap(lambda r: (S.page(r["url"]), S.page(r["url"][:-5] + "-ocr.html")), parishes)
    for r, ((st, t), (ost, ot)) in zip(parishes, res):
        r.update(status=st, html=t, ocr_status=ost, ocr_html=ot)

    # ---- mega indexes
    mega: dict[str, dict] = {}
    for slug, info in dio_info.items():
        links = [abs_url(f"{base}/dioceses/{slug}/", h) for h in info["mega_links"]]
        mi: dict = {"url": links[0] if links else None}
        if links:
            stem = Path(urlsplit(links[0]).path).name.rsplit(".", 1)[0]
            pst, pj = S.page(f"{base}/mega_pdf/{stem}.pages.json")
            mi["index_status"] = pst
            mi["index"] = (json.loads(pj).get("parishes") or {}) if pst == 200 else {}
            mst, body = S.get(links[0])
            mi["status"] = mst
            mi["pages"] = None
            if mst == 200:
                try:
                    f = work / "pdfs" / f"MEGA_{slug}.pdf"
                    f.write_bytes(body)
                    with pymupdf.open(f) as d:
                        mi["pages"] = len(d)
                        mi["text"] = [d[i].get_text() for i in range(len(d))]
                except Exception as e:  # noqa: BLE001
                    mi["error"] = str(e)[:100]
        mega[slug] = mi

    # ---- parish PDFs
    def get_pdf(r):
        r["pdf_url"] = own_pdf_url(r["html"], r["url"], r["key"]) if r["status"] == 200 else None
        r["held_link"] = None
        if r["pdf_url"] and r["status"] == 200 and parish_state(r["html"], target_uk)[0] == "holding":
            r["held_link"], r["pdf_url"] = r["pdf_url"], None  # holding page: the link is the parish's own last file, not ours
        r["pdf_status"], r["pdf_opens"], r["pdf_pages"], r["pdf_text"], r["pdf_sha"] = 0, False, None, [], ""
        if not r["pdf_url"]:
            return
        st, body = S.get(r["pdf_url"])
        r["pdf_status"] = st
        if st != 200:
            return
        r["pdf_sha"] = hashlib.sha256(body).hexdigest()
        f = work / "pdfs" / f"{r['folder']}__{r['key']}.pdf"
        f.write_bytes(body)
        r["pdf_file"] = f
        if not body.startswith(b"%PDF"):
            r["pdf_err"] = "not a PDF: starts " + repr(body[:20])
            return
        try:
            with pymupdf.open(f) as d:
                if d.needs_pass or not len(d):
                    r["pdf_err"] = "encrypted or empty"
                    return
                r["pdf_pages"] = len(d)
                r["pdf_text"] = [pid.strip_source_card(d[i].get_text()) for i in range(len(d))]
                r["pdf_opens"] = True
        except Exception as e:  # noqa: BLE001
            r["pdf_err"] = str(e)[:100]

    print("downloading PDFs", flush=True)
    pmap(get_pdf, parishes)

    # duplicates across the whole site
    by_sha: dict[str, list[dict]] = defaultdict(list)
    by_first: dict[str, list[dict]] = defaultdict(list)
    for r in parishes:
        if r["pdf_opens"]:
            by_sha[r["pdf_sha"]].append(r)
            ft = re.sub(r"\W+", " ", r["pdf_text"][0].lower()).strip()
            if len(ft) > 200:
                by_first[hashlib.sha1(ft.encode()).hexdigest()].append(r)

    # ---- per-parish rows
    rows: list[dict] = []
    first_pages: list[dict] = []
    used_ids: set[str] = set()
    for r in parishes:
        pr: list[str] = []
        ev: list[str] = []
        row = {"diocese": r["diocese_slug"], "parish_key": r["key"], "parish_name": r["name"], "page_url": r["url"], "state": "", "pdf_url": r.get("pdf_url") or "",
               "pdf_opens": "", "pages": "", "index_pages": "", "printed_date": "", "date_class": "", "identity_class": "", "doc_type": "", "text_ok": "", "problems": "", "evidence": ""}
        rows.append(row)
        if r["status"] != 200:
            row["state"] = f"http_{r['status']}"
            pr.append("PAGE_BAD")
            ev.append(f"parish page status {r['status']}")
            row["problems"], row["evidence"] = ";".join(pr), " | ".join(ev)
            r["pr"] = pr
            continue
        state, bdate, sev_ev = parish_state(r["html"], target_uk)
        row["state"] = state
        r["state"], r["bdate"] = state, bdate
        if state == "older_no_banner":
            pr.append("OLD_NO_BANNER")
            ev.append(f"title shows {bdate}, no banner: {sev_ev}")
        if state == "undated":
            pr.append("UNDATED")
            ev.append(f"page shows no date: {sev_ev}")
        if state == "this_week" and not r["pdf_url"]:
            pr.append("NO_PDF_THIS_WEEK")
            ev.append("page says this week but has no PDF link")
        hl = r.get("held_link")
        if state == "holding" and hl:
            if urlsplit(hl).netloc.endswith("parishpress.ie"):
                pr.append("HOLDING_HAS_PDF")
                ev.append(f"holding page still links our own file {hl}")
            elif re.search(r"131226|13122026|2026-12-13|13-12-2026|13\.12\.26|13_12_26|131220?26", hl):
                pr.append("HOLDING_SOURCE_CURRENT_URL")
                ev.append(f"holding page says no newsletter, but its 'last newsletter found' link looks like this week's: {hl}")
        slug = r["diocese_slug"]
        mi = mega.get(slug, {})
        ent = (mi.get("index") or {}).get(r["key"])
        if r["pdf_url"]:
            if r["pdf_status"] != 200:
                pr.append("PDF_HTTP")
                ev.append(f"PDF {r['pdf_url']} -> HTTP {r['pdf_status']}")
            elif not r["pdf_opens"]:
                pr.append("PDF_BAD")
                ev.append(r.get("pdf_err", "does not open"))
            row["pdf_opens"] = "yes" if r["pdf_opens"] else "no"
        lines, nob = ocr_body(r["ocr_html"]) if r["ocr_status"] == 200 else ([], False)
        from_pdf = r["pdf_opens"]
        text_pages = ["\n".join(lines)] if (not from_pdf and state != "holding" and len(lines) >= 5) else []
        if from_pdf or text_pages:
            pages = r["pdf_text"] if from_pdf else text_pages
            npg = r["pdf_pages"] if from_pdf else 1
            if from_pdf:
                row["pages"] = r["pdf_pages"]
                g = pdf_problem(r["pdf_file"], {}, target)
                if g:
                    pr.append("PDF_GUARD")
                    ev.append(f"publication_guard.pdf_problem: {g}")
            else:
                ev.append("(no PDF: judged from the text version)")
            dc = vpi.date_class(pages, target, r.get("pdf_file"), "", None)
            if dc["cls"] in ("OLD", "AHEAD"):  # a printed week range such as "13 - 19 December 2026" covers the target Sunday
                for m_ in re.finditer(r"(\d{1,2})(?:st|nd|rd|th)?\s*(?:-|\u2013|to)\s*(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?" + target.strftime("%B")[:3] + r"[a-z]*", re.sub(r"\s+", " ", pages[0][:800]), re.I):
                    if int(m_.group(1)) <= target.day <= int(m_.group(2)):
                        dc = {"cls": "THIS_WEEK", "date": target_iso, "how": "week range on page 1 covers the Sunday", "evidence": m_.group(0)}
                        break
            if dc["cls"] == "UNDATED":
                nm = re.search(r"(?<!\d)" + str(target.day) + r"(?:st|nd|rd|th)?\s*(?:of\s+)?" + target.strftime("%B")[:3] + r"[a-z]*\.?\s*(?:" + str(target.year) + r")?|third sunday (?:of )?advent|gaudete|" + target.strftime("%d/%m/") + r"(?:" + str(target.year) + "|" + str(target.year)[2:] + ")", re.sub(r"\s+", " ", " ".join(pages[:2])), re.I)
                if nm:
                    s0 = re.sub(r"\s+", " ", " ".join(pages[:2]))
                    dc = {"cls": "THIS_WEEK_WEAK", "date": target_iso, "how": "fallback: text names the Sunday, not a dated issue line", "evidence": s0[max(0, nm.start() - 40): nm.end() + 40]}
            if dc["cls"] == "UNDATED" and from_pdf:
                try:
                    d2, way = bf.saved_bulletin_issue_date(r["pdf_file"], target=target)
                    if d2:
                        dc = {"cls": "THIS_WEEK" if bf.week_window(target)[0] <= d2 <= target else "OLD" if d2 < target else "AHEAD",
                              "date": d2.isoformat(), "how": f"saved_bulletin_issue_date:{way}", "evidence": vpi.date_evidence(pages, d2.isoformat())}
                except Exception:  # noqa: BLE001
                    pass
            row["printed_date"] = uk(dc.get("date"))
            row["date_class"] = dc["cls"]
            r["dc"] = dc
            dtxt = f"printed {uk(dc.get('date')) or 'no date'} ({dc['how']}): {short(dc.get('evidence', ''), 110)}"
            if dc["cls"] == "OLD":
                if state == "this_week":
                    pr.append("WRONG_WEEK_OLD")
                    ev.append("page says this week but PDF is OLD; " + dtxt)
                elif state == "older_no_banner":
                    ev.append(dtxt)
                elif state == "older" and dc.get("date") and uk(dc["date"]) != bdate:
                    pr.append("BANNER_DATE_MISMATCH")
                    ev.append(f"banner {bdate or 'has no readable date'} but " + dtxt)
            elif dc["cls"] == "AHEAD":
                pr.append("WRONG_WEEK_AHEAD")
                ev.append("PDF is the following edition; " + dtxt)
            elif dc["cls"] == "THIS_WEEK" and state == "older":
                pr.append("OLDER_PAGE_PDF_THIS_WEEK")
                ev.append(f"banner says older ({bdate}) but the {'PDF' if from_pdf else 'text version'} is this week; " + dtxt)
            elif dc["cls"] == "UNDATED" and state == "this_week":
                pr.append("UNDATED")
                ev.append("no printed date found in the PDF")
            # identity
            icls, reason, _ = identity(r["key"], r["name"], r["folder"], r["url"], pages)
            row["identity_class"] = icls
            if icls == "SUSPECT":
                pr.append("ID_SUSPECT")
                ev.append(reason + "; masthead: " + short(pages[0], 90))
            elif icls == "NO_TEXT":
                pr.append("ID_NO_TEXT")
                ev.append(reason)
            elif icls == "SHARED" and "undeclared" in reason:
                pr.append("ID_SHARED_UNDECLARED")
                ev.append(reason)
            elif icls == "LIKELY_OK":
                ev.append("identity: " + reason) if False else None
            # doc type
            dt, dwhy = doc_type(pages, npg)
            row["doc_type"] = dt
            if dt in NOT_NEWSLETTER:
                pr.append("NOT_NEWSLETTER")
                ev.append(f"{dt}: {dwhy}")
            # duplicates
            same = [] if not from_pdf else [o for o in by_sha[r["pdf_sha"]] if o is not r] + [o for o in by_first.get(hashlib.sha1(re.sub(r"\W+", " ", pages[0].lower()).strip().encode()).hexdigest(), []) if o is not r]
            same = {(o["folder"], o["key"]): o for o in same}
            bad = [o for (f_, k_), o in same.items() if not is_declared_shared(r["key"], k_)]
            if bad:
                pr.append("DUP_FILE")
                ev.append("same file/first page as " + ", ".join(f"{o['folder']}/{o['key']}" for o in bad[:4]))
            # first pages
            if from_pdf:
              cid = re.sub(r"[^A-Za-z0-9_-]", "_", f"{r['folder']}__{r['key']}")[:64]
              if cid in used_ids:
                  cid = cid[:55] + "_" + hashlib.sha1(f"{r['folder']}{r['key']}".encode()).hexdigest()[:8]
              used_ids.add(cid)
              dn = (re.search(r"\|\s*([^|]+?)\s*\|\s*Parish Press", r["html"]) or [0, r["folder"]])[1]
              first_pages.append({"custom_id": cid, "text": f"Parish: {r['name']} ({dn}). Target week: Sunday {target_uk}.\n" + (pages[0] or "(no extractable text on page 1)")[:3000]})
            # mega page index
            if ent and from_pdf:
                ip = int(ent["end_page"]) - int(ent["start_page"]) + 1
                row["index_pages"] = ip
                if ip != r["pdf_pages"]:
                    pr.append("INDEX_PAGES_MISMATCH")
                    ev.append(f"index lists {ip} pages (p.{ent['start_page']}-{ent['end_page']}), PDF has {r['pdf_pages']}")
                mt = mi.get("text")
                if mt and ent["end_page"] <= len(mt):
                    a_ = set(re.findall(r"[a-z]{3,}", pages[0].lower()))
                    b_ = set(re.findall(r"[a-z]{3,}", mt[ent["start_page"] - 1].lower()))
                    if len(a_) >= 20 and len(b_) >= 20 and len(a_ & b_) / min(len(a_), len(b_)) < 0.5:
                        pr.append("MEGA_PAGE_DIFFERS")
                        ev.append(f"mega p.{ent['start_page']} shares only {len(a_ & b_) / min(len(a_), len(b_)):.0%} of words with PDF page 1")
            elif mi.get("index") and state == "this_week" and from_pdf:
                pr.append("NOT_IN_INDEX")
                ev.append("this-week PDF but parish absent from the collated PDF index")
        if ent and not row["index_pages"]:
            row["index_pages"] = int(ent["end_page"]) - int(ent["start_page"]) + 1
        if ent and state in ("older", "older_no_banner", "holding"):
            pr.append("OLD_IN_MEGA")
            ev.append(f"state {state} but listed in collated PDF p.{ent['start_page']}-{ent['end_page']}")
        # text version
        if r["ocr_status"] != 200:
            if state != "holding":
                pr.append("OCR_MISSING")
                ev.append(f"text page {r['url'][:-5]}-ocr.html -> HTTP {r['ocr_status']}")
            row["text_ok"] = "missing" if state != "holding" else "n/a (holding)"
        elif nob and state in ("this_week",):
            pr.append("TEXT_NEAR_EMPTY")
            ev.append("text version says no bulletin although page is this week")
            row["text_ok"] = "no"
        else:
            tf, tev = text_flags(lines, r["name"], r.get("pdf_pages"))
            row["text_ok"] = "yes" if not tf else "no"
            if tf and state != "holding":
                pr += tf
                ev.append("text: " + tev)
        row["problems"], row["evidence"] = ";".join(dict.fromkeys(pr)), " | ".join(ev)[:900]
        r["pr"] = pr

    # ---- diocese-level checks
    state_by_url = {r["url"]: r.get("state") for r in parishes}
    for slug, info in dio_info.items():
        mine = [r for r in parishes if r["diocese_slug"] == slug and r["status"] == 200]
        n_this = sum(1 for r in mine if r.get("state") == "this_week")
        n_old = sum(1 for r in mine if r.get("state") in ("older", "older_no_banner"))
        n_hold = sum(1 for r in mine if r.get("state") == "holding")
        pg = f"/dioceses/{slug}/"
        if info["linked_pages"] != info["total_declared"] and not a.limit:
            prob(pg, "COUNT_MISMATCH", f"page declares {info['total_declared']} parishes, links {info['linked_pages']} distinct parish pages ({info['listed_pages']} in the main list)")
        if info["this_week_declared"] != n_this and not a.limit:
            ex = [r["name"] for r in mine if r.get("state") == "this_week"][:0]
            prob(pg, "COUNT_MISMATCH", f"page says {info['this_week_declared']} have a newsletter this week; {n_this} parish pages are in the this-week state ({n_old} older, {n_hold} holding)")
        if info["stale"] != n_old and not a.limit:
            prob(pg, "COUNT_MISMATCH", f"'not posted yet' list has {info['stale']} entries; {n_old} parish pages show an older issue")
        mi = mega.get(slug, {})
        if not mi.get("url"):
            prob(pg, "MEGA_BAD", "no collated PDF link on the diocese page")
        else:
            if mi.get("status") != 200:
                prob(pg, "MEGA_BAD", f"collated PDF HTTP {mi.get('status')}", mi["url"])
            elif not mi.get("pages"):
                prob(pg, "MEGA_BAD", f"collated PDF does not open: {mi.get('error')}", mi["url"])
            if mi.get("index_status") != 200:
                prob(pg, "MEGA_BAD", f"page index (pages.json) HTTP {mi.get('index_status')}", mi["url"])
            elif mi.get("pages"):
                last = max([int(v["end_page"]) for v in mi["index"].values()] or [0])
                if last != mi["pages"]:
                    prob(pg, "MEGA_BAD", f"collated PDF has {mi['pages']} pages but its index ends at page {last}", mi["url"])
                pdf_n = sum(1 for r in mine if r["pdf_opens"])
                known = {r["key"] for r in mine}
                for k in mi["index"]:
                    if k not in known and not a.limit:
                        prob(pg, "MEGA_BAD", f"collated index lists '{k}' but the diocese page has no such parish page", mi["url"])
                notes.append(f"{slug}: collated PDF {mi['pages']} pages, index {len(mi['index'])} parishes, {pdf_n} parish PDFs open, {n_this} this-week pages")

    # ---- links on diocese, home, christmas, events, contacts pages
    sources: dict[str, str] = {"/": home}
    for slug, t in dio_html.items():
        sources[f"/dioceses/{slug}/"] = t
    sub: dict[str, list[str]] = {"christmas": [], "events": [], "directory": []}
    for sec in sub:
        st, t = S.page(f"{base}/{sec}/")
        if st != 200:
            prob(f"/{sec}/", "PAGE_BAD", f"status {st}")
            continue
        sources[f"/{sec}/"] = t
        for h in sb.hrefs(t):
            mm = re.match(rf"^/{sec}/([^/#?]+)/?$", h)
            if mm and mm.group(1) not in sub[sec]:
                sub[sec].append(mm.group(1))
        missing = [s for s in dio_info if s not in sub[sec]]
        if missing:
            prob(f"/{sec}/", "COUNT_MISMATCH", f"no {sec} page linked for diocese(s): {', '.join(missing)}")
        extra = [s for s in sub[sec] if s not in dio_info]
        if extra:
            prob(f"/{sec}/", "COUNT_MISMATCH", f"{sec} page(s) with no diocese page: {', '.join(extra)}")
    for sec in ("christmas", "events"):
        for slug in sub[sec]:
            for suffix in ("", "broadcast/"):
                st, t = S.page(f"{base}/{sec}/{slug}/{suffix}")
                if st != 200:
                    if suffix == "" or st != 404:
                        prob(f"/{sec}/{slug}/{suffix}", "PAGE_BAD", f"status {st}")
                    continue
                sources[f"/{sec}/{slug}/{suffix}"] = t
    for slug in sub["directory"]:
        st, t = S.page(f"{base}/directory/{slug}/")
        if st != 200:
            prob(f"/directory/{slug}/", "PAGE_BAD", f"status {st}")
        else:
            sources[f"/directory/{slug}/"] = t
    # probe each distinct internal link once
    known_parish_paths = {urlsplit(r["url"]).path: r for r in parishes}
    to_probe: dict[str, str] = {}
    link_src: dict[str, str] = {}
    for pg, t in sources.items():
        for h in sb.hrefs(t):
            h = sb.clean_link(h)
            if not h:
                continue
            u = sb.urljoin(base + pg, h)
            p = S.fx.path_of(u)
            if p is None:
                continue
            if p in known_parish_paths:
                continue
            to_probe.setdefault(p, u)
            link_src.setdefault((pg, p), u)
    print(f"probing {len(to_probe)} other internal links", flush=True)
    stat = dict(zip(to_probe, pmap(lambda p: S.probe(base + p), list(to_probe))))
    for (pg, p), u in link_src.items():
        if stat.get(p) != 200:
            prob(pg, "LINK_BROKEN", f"HTTP {stat.get(p)} for {p}", u)
    for pg, t in sources.items():  # links to parish pages: must exist and be 200
        for h in set(sb.hrefs(t)):
            u = sb.urljoin(base + pg, h)
            p = S.fx.path_of(u)
            if p in known_parish_paths and known_parish_paths[p]["status"] != 200:
                prob(pg, "LINK_BROKEN", f"parish page {p} -> HTTP {known_parish_paths[p]['status']}", u)

    # ---- christmas / events agree with the parish pages
    seen: set = set()
    ent_re = re.compile(r'href="(/parishes/[^"#?]+\.html)(?:\?find=[^"#]*)?(?:#(pp-source-\d+|panel-ocr))?"')
    for pg, t in sources.items():
        if not pg.startswith(("/christmas/", "/events/")) or pg.count("/") < 3:
            continue
        # each from-line belongs to the last plain parish link before it
        for m in re.finditer(r'<div class="from-line">(.*?)</div>', t, re.S):
            before = t[max(0, m.start() - 1500):m.start()]
            links = re.findall(r'<a href="(/parishes/[^"#?]+\.html)(?:#[^"]*)?">([^<]*)</a>', before)
            txt = html.unescape(re.sub(r"<[^>]+>", " ", m.group(1)))
            d = STAMP.search(txt)
            if not links:
                continue
            path, label = links[-1]
            r = known_parish_paths.get(path)
            kind = pg.split("/")[1]
            ident = (kind, pg, path, d.group(0) if d else "")
            if ident in seen:
                continue
            seen.add(ident)
            if r is None:
                if a.limit:
                    continue
                prob(pg, "XMAS_UNKNOWN_PARISH", f"names {html.unescape(label)} -> {path} (HTTP {S.probe(base + path)}), not a parish page listed on any diocese page", base + path)
                continue
            st_ = r.get("state")
            src = d.group(0) if d else None
            tag = "XMAS" if kind == "christmas" else "XMAS"
            if not src:
                prob(pg, "XMAS_NO_SOURCE_DATE", f"{r['name']}: no source issue date shown", base + path)
            elif st_ == "holding":
                prob(pg, "XMAS_HELD", f"{r['name']}: shown from newsletter dated {src}, but the parish page is a holding page", base + path)
            elif st_ in ("older", "older_no_banner") and r.get("bdate") and r.get("bdate") != src:
                prob(pg, "XMAS_DATE_DISAGREES", f"{r['name']}: shown from newsletter dated {src}; parish page shows older issue {r.get('bdate')} (a different week)", base + path)
            elif st_ in ("older", "older_no_banner"):
                prob(pg, "XMAS_OLD_ISSUE", f"{r['name']}: shown from newsletter dated {src}; parish page shows older issue {r.get('bdate')}", base + path)
            elif st_ == "this_week" and src != target_uk:
                prob(pg, "XMAS_DATE_DISAGREES", f"{r['name']}: shown from newsletter dated {src}; parish page is this week ({target_uk})", base + path)
            elif st_ == "older" and r.get("bdate") != src:
                prob(pg, "XMAS_DATE_DISAGREES", f"{r['name']}: source {src} vs parish page issue {r.get('bdate')}", base + path)
        for path, anchor in ent_re.findall(t):
            r = known_parish_paths.get(path)
            if r and anchor.startswith("pp-source-") and r["status"] == 200 and f'id="{anchor}"' not in r["html"]:
                key = ("anc", pg, path, anchor)
                if key not in seen:
                    seen.add(key)
                    prob(pg, "ANCHOR_MISSING", f"'Source text' link to {path}#{anchor} but that anchor is not on the parish page", base + path)
        for h in set(re.findall(r'href="(/parishes/[^"#?]+\.html)', t)):
            if h not in known_parish_paths and not a.limit and not re.search(r"-(?:ocr|pdf)\.html$", h):
                if ("unk", pg, h) not in seen:
                    seen.add(("unk", pg, h))
                    prob(pg, "XMAS_UNKNOWN_PARISH", f"links {h} (HTTP {S.probe(base + h)}), not a parish page listed on any diocese page", base + h)

    # ---- contacts directory: anchors exist, parish counts agree with diocese pages
    st, dt = S.page(base + "/directory/")
    for slug, n_dir in re.findall(r'href="/directory/([^"/]+)/"[^>]*><b>[^<]*</b><small>(\d+) parishes', dt):
        info = dio_info.get(slug)
        if info and int(n_dir) != info["total_declared"]:
            prob(f"/directory/{slug}/", "COUNT_MISMATCH", f"directory says {n_dir} parishes; diocese page declares {info['total_declared']}", f"{base}/directory/{slug}/")
    for pg, t in sources.items():
        if not pg.startswith("/directory/") or pg == "/directory/":
            continue
        ids = set(re.findall(r'\bid="?([^"\s>]+)"?', t))
        for anc in sorted(set(re.findall(r'href="#([^"]+)"', t))):
            if anc not in ids:
                prob(pg, "ANCHOR_MISSING", f"contents link #{anc} has no target", base + pg)
        slug = pg.split("/")[2]
        info = dio_info.get(slug)
        if info:
            dnames = {re.sub(r"\W+", "", n.lower()) for n in [x[0] for x in info["parishes"]]}
            toc = re.findall(r'<li><a href="#p-[^"]+"[^>]*>(.*?)</a></li>', t)
            miss = [html.unescape(re.sub(r"<[^>]+>", "", x)) for x in toc if re.sub(r"\W+", "", html.unescape(re.sub(r"<[^>]+>", "", x)).lower()) not in dnames]
            if miss:
                prob(pg, "XMAS_UNKNOWN_PARISH", f"{len(miss)} directory parish name(s) not matching any name on the diocese page, e.g. {'; '.join(miss[:6])}", f"{base}{pg}")

    # ---- write outputs
    cols = ["diocese", "parish_key", "parish_name", "page_url", "state", "pdf_url", "pdf_opens", "pages", "index_pages", "printed_date", "date_class", "identity_class", "doc_type", "text_ok", "problems", "evidence"]
    with open(out / "site-audit.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols)
        w.writeheader()
        w.writerows(rows)
    with open(out / "pages-audit.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["page", "problem", "evidence", "link"])
        w.writeheader()
        w.writerows(pages_rows)
    with open(out / "first-pages.jsonl", "w", encoding="utf-8") as f:
        for fp in first_pages:
            f.write(json.dumps(fp, ensure_ascii=False) + "\n")
    write_summary(out, rows, pages_rows, target_uk, notes, len(first_pages))
    print(f"parish rows {len(rows)}, page problems {len(pages_rows)}, first pages {len(first_pages)}", flush=True)
    return 0


def write_summary(out: Path, rows, pages_rows, target_uk, notes, n_first) -> None:
    per = defaultdict(Counter)
    items = []
    for r in rows:
        ev = r["evidence"].split(" | ")
        for c in [c for c in r["problems"].split(";") if c]:
            per[r["diocese"]][c] += 1
            items.append((sev(c), r["diocese"], r["parish_name"], c, r["page_url"], " | ".join(e for e in ev if e)[:260]))
    for p in pages_rows:
        d = (re.match(r"^/(?:dioceses|christmas|events|directory)/([^/]+)/", p["page"]) or [0, "site"])[1]
        per[d][p["problem"]] += 1
        items.append((sev(p["problem"]), d, p["page"], p["problem"], p["link"] or p["page"], p["evidence"][:260]))
    codes = sorted({c for v in per.values() for c in v}, key=lambda c: (-sev(c), c))
    states = Counter(r["state"] for r in rows)
    L = [f"# Parish Press live-site audit, target Sunday {target_uk}", "",
         f"Parish pages audited: {len(rows)}. States: " + ", ".join(f"{k} {v}" for k, v in states.most_common()) + f". Published parish PDFs that open (first-pages.jsonl lines): {n_first}.", ""]
    L += ["Classes used: identity OK / LIKELY_OK / SHARED / SUSPECT / NO_TEXT (harvester.parish_identity.judge, same rules as scripts/verify_parish_identity.py); "
          "date THIS_WEEK / OLD / AHEAD / UNDATED from scripts/verify_parish_identity.date_class, plus THIS_WEEK_WEAK = this audit's own fallback when the repo finds no dated issue line but page 1 names "
          "the Sunday ('13 December', 'Third Sunday of Advent', 'Gaudete'); a printed week range covering the Sunday (e.g. '13 - 19 December') counts as THIS_WEEK. "
          "Pages with no PDF (older issue shown as text only) are judged from their text version.", "",
          "Not checked: external links (parish websites, Drive links) and the external files a holding page calls 'last newsletter found'; "
          "image-only PDFs (ID_NO_TEXT) need the Haiku/vision second opinion from first-pages.jsonl; no OCR was run (tesseract absent).", ""]
    L += ["Notes:"] + [f"- {n}" for n in notes[:60]] + ["", "## Problems by diocese", "",
                                                       "| Diocese | " + " | ".join(codes) + " | total |", "|---|" + "---|" * (len(codes) + 1)]
    tot = Counter()
    for d in sorted(per):
        L.append(f"| {d} | " + " | ".join(str(per[d][c] or "") for c in codes) + f" | {sum(per[d].values())} |")
        tot.update(per[d])
    L.append("| **all** | " + " | ".join(str(tot[c]) for c in codes) + f" | {sum(tot.values())} |")
    L += ["", "Severity order (worst first): wrong parish > old/wrong week > missing or broken PDF/pages > not a newsletter > text/other.", "", "## Every problem, worst first", ""]
    for s, d, who, c, link, ev in sorted(items, key=lambda x: (-x[0], x[1], x[2])):
        L.append(f"- **{c}** [{d}] {who}: {ev} ({link})")
    (out / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
