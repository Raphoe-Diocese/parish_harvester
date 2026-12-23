#!/usr/bin/env python3
"""Find every parish's basic contacts on official pages (Frank 12/12/2026).

Frank: "I need a way for you to differentiate between parishes that have no
data; however you can always at least find the parish office, St Vincent de
Paul or other basic parish contacts, maybe the parish Facebook page."

Many parishes print no contacts we can read (no newsletter found, or an image
newsletter), so the contacts directory showed "No phone numbers or emails found
in its newsletters yet." But the diocese's page about the parish (the
"diocese card") and the parish's own website nearly always give the parish
office phone and email, and often its Facebook page.

This script, run in GitHub Actions (it needs the open internet), reads:

1. the parish's diocese card (``diocese_card`` in ``parishes/*contacts.json``,
   or ``website`` when that is a page on the diocese's site), and
2. the parish's own website (``website``): its home page and up to two of its
   "contact" pages,

and keeps every phone number, email address and Facebook page printed there,
with the words printed beside it ("Parish Office", "Fr John Smith PP").

Safeguards, so another parish's or the diocese's details are never filed
under a parish:

* a card used by more than one parish (a diocese list page) is not read;
* cards are read without their site header, menu and footer (diocese office);
* a number, email or Facebook page found for three or more parishes on the
  diocese's cards, or on three or more different websites, is page furniture
  (diocese office, safeguarding office, webcam company) and is dropped;
* an email or link on another parish's own website domain is dropped;
* school, fax and hotel numbers are dropped.

Writes ``parishes/parish_office_contacts.json``. ``scripts/contact_directory.py``
shows these as each parish's "Basic contacts", with the page they came from and
the date checked. A parish whose pages could not be read this run keeps its
last result.

    python scripts/find_parish_office_contacts.py [--minutes 40] [--diocese raphoe] [--limit N]
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import contact_directory as cd  # noqa: E402
from harvester.discovery_identity import not_a_parish_site  # noqa: E402

OUTPUT = ROOT / "parishes" / "parish_office_contacts.json"
USER_AGENT = "Mozilla/5.0 (compatible; ParishPress-ContactFinder/1.0; +https://www.parishpress.ie/)"

BLOCK_TAGS = {"p", "div", "li", "tr", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6", "br", "section",
              "article", "dd", "dt", "address", "table", "ul", "ol", "aside", "main", "form", "label"}
SKIP_TAGS = {"script", "style", "noscript", "svg", "template", "select", "option"}
FURNITURE_TAGS = {"header", "nav", "footer"}
NOT_OFFICE = re.compile(r"principal|cookie|privacy|\btusla\b|gdpr|\bschool\b|\bn\.?\s?s\.?\b|national school|\bscoil\b|col[aá]iste|college|secondary|"
                        r"\bfax\b|hotel|creche|pre-?school|montessori|garda|hospital|surgery|pharmacy|"
                        r"undertaker|funeral director|webcam|web design|designed by|powered by", re.I)
FB_RE = re.compile(r"^https?://(?:www\.|m\.|web\.)?(?:facebook\.com|fb\.com)/([^?#]+)", re.I)
FB_SKIP = re.compile(r"^(?:sharer|share|dialog|plugins|tr|events|photo|photos|watch|story|hashtag|login|"
                     r"help|policies|privacy|groups/?$|pages/?$)", re.I)


def host(url: str) -> str:
    return urlparse(url or "").netloc.lower().removeprefix("www.")


class _Text(HTMLParser):
    """Lines of text (block elements end a line) plus tel:/mailto:/Facebook links per line."""

    def __init__(self, base: str, skip_furniture: bool) -> None:
        super().__init__(convert_charrefs=True)
        self.base = base
        self.skip_furniture = skip_furniture
        self.lines: list[str] = []
        self.links: list[tuple[int, str, str]] = []     # (line index, href, link text)
        self.anchors: list[tuple[str, str]] = []        # every (href, text) for contact-page discovery
        self._buf: list[str] = []
        self._skip = 0
        self._href: str | None = None
        self._atext: list[str] = []

    def _flush(self) -> None:
        text = re.sub(r"\s+", " ", "".join(self._buf)).strip()
        if text:
            self.lines.append(text)
        self._buf = []

    def handle_starttag(self, tag, attrs):
        if tag in SKIP_TAGS or (self.skip_furniture and tag in FURNITURE_TAGS):
            self._skip += 1
            return
        if self._skip:
            return
        if tag in BLOCK_TAGS:
            self._flush()
        if tag == "a":
            href = (dict(attrs).get("href") or "").strip()
            self._href = urljoin(self.base, href) if href else None
            self._atext = []

    def handle_endtag(self, tag):
        if tag in SKIP_TAGS or (self.skip_furniture and tag in FURNITURE_TAGS):
            self._skip = max(0, self._skip - 1)
            return
        if self._skip:
            return
        if tag == "a" and self._href is not None:
            text = re.sub(r"\s+", " ", "".join(self._atext)).strip()
            self.links.append((len(self.lines), self._href, text))
            self.anchors.append((self._href, text))
            self._href = None
        if tag in BLOCK_TAGS:
            self._flush()

    def handle_data(self, data):
        if self._skip:
            return
        self._buf.append(data)
        if self._href is not None:
            self._atext.append(data)

    def close(self):
        super().close()
        self._flush()


def read_page(page_html: str, base: str, skip_furniture: bool) -> _Text:
    parser = _Text(base, skip_furniture)
    try:
        parser.feed(page_html)
        parser.close()
    except Exception:  # broken markup: keep what was read
        parser._flush()
    return parser


def _label(lines: list[str], i: int, start: int) -> str:
    """Words printed just before a number: on its own line, else the short line above."""
    prefix = lines[i][:start]
    last_end = 0                                   # only the words after the previous number or address
    for rx in (cd.PHONE_RE, cd.EMAIL_RE):
        for m in rx.finditer(prefix):
            last_end = max(last_end, m.end())
    prefix = prefix[last_end:]
    prefix = re.split(r"(?:\s[|•·]\s|\s{2,}|[;])", prefix)[-1]
    lab = cd._clean_label(prefix)
    if len(re.sub(r"[^A-Za-zÀ-ÿ]", "", lab)) >= 3 and not cd.GENERIC_LABEL.match(lab):
        return lab[-60:].lstrip("… ")
    for back in (1, 2):
        if i - back < 0:
            break
        above = lines[i - back]
        if len(above) <= 60 and not cd.PHONE_RE.search(above) and not cd.EMAIL_RE.search(above):
            lab = cd._clean_label(above)
            if len(re.sub(r"[^A-Za-zÀ-ÿ]", "", lab)) >= 3 and not cd.GENERIC_LABEL.match(lab):
                return lab
    return ""


def facebook_page(href: str) -> str:
    m = FB_RE.match(href or "")
    if not m:
        return ""
    path = m.group(1).strip("/")
    if not path or FB_SKIP.match(path) or path.count("/") > 2 or re.search(r"/(?:posts|photos|videos|events)\b", path):
        return ""
    if path.startswith("profile.php"):
        q = re.search(r"[?&]id=(\d+)", href)
        return f"https://www.facebook.com/profile.php?id={q.group(1)}" if q else ""
    if path.startswith("people/"):
        return "https://www.facebook.com/" + path
    return "https://www.facebook.com/" + path.split("/")[0]


def contacts_on_page(page_html: str, url: str, skip_furniture: bool) -> dict:
    """{'contacts': [...], 'facebook': [...], 'anchors': [...]} for one page."""
    doc = read_page(page_html, url, skip_furniture)
    lines = doc.lines
    found: dict[str, dict] = {}

    def add(kind, key, value, href, label, line):
        if NOT_OFFICE.search(label or "") or NOT_OFFICE.search(line[:120]) and not label:
            return
        if key in found:
            if label and not found[key]["label"]:
                found[key]["label"] = label
            return
        found[key] = {"kind": kind, "key": key, "value": value, "href": href, "label": label,
                      "context": line[:160], "source": url}

    for i, line in enumerate(lines):
        if NOT_OFFICE.search(line) and len(line) < 90:
            continue                                     # "Scoil Mhuire NS 074 …", "Fax: …"
        for m in cd.EMAIL_RE.finditer(line):
            addr = m.group(0)
            if cd.email_ok(addr):
                add("email", addr.lower(), addr, "mailto:" + addr, _label(lines, i, m.start()), line)
        for m in cd.PHONE_RE.finditer(line):
            before = line[max(0, m.start() - 14):m.start()].lower()
            if re.search(r"fax|chy|charity|reg(?:istered)?\.?\s*(?:no)?|iban|bic|eircode|cro", before):
                continue
            key = cd.phone_key(m.group(0))
            if key:
                value = re.sub(r"\s+", " ", m.group(0)).strip().strip("()")
                add("phone", key, value, cd.tel_href(key), _label(lines, i, m.start()), line)
    facebook = []
    for i, href, text in doc.links:
        line = lines[i] if i < len(lines) else (lines[-1] if lines else "")
        low = href.lower()
        if low.startswith("tel:"):
            key = cd.phone_key(re.sub(r"[^\d+]", "", href[4:]))
            if key and key not in found:
                add("phone", key, text if cd.PHONE_RE.fullmatch(text or "") else href[4:].strip(),
                    cd.tel_href(key), _label(lines, min(i, len(lines) - 1), len(line)) if lines else "", line)
        elif low.startswith("mailto:"):
            addr = href[7:].split("?")[0].strip()
            if cd.EMAIL_RE.fullmatch(addr) and cd.email_ok(addr) and addr.lower() not in found:
                add("email", addr.lower(), addr, "mailto:" + addr, "", line)
        else:
            fb = facebook_page(href)
            if fb and fb not in facebook:
                facebook.append(fb)
    return {"contacts": list(found.values()), "facebook": facebook, "anchors": doc.anchors}


# The parish's own lines on its page on a diocese's website: "Parish of Naas ... Contact T: +353 45 879730 Email Us" (Kildare &
# Leighlin, Killaloe, Clonfert, Galway, Achonry & Elphin), "Parish Office Telephone: 021 4346711" (Cork & Ross).
_OWN_LINES = (re.compile(r'class="parish-box".*?<h6[^>]*>\s*Contact\s*</h6>(.*?)</ul>', re.S | re.I),
              re.compile(r'<h2[^>]*>\s*Parish Office\s*</h2>(.*?)<h\d[^>]*>\s*Address', re.S | re.I))


def own_lines(page_html: str, url: str) -> list[dict]:
    """The parish office's phone and email where a diocese's page about the parish has them in a place of their own.

    Until 23/12/2026 they were cut off: the principals of the parish's schools stand further down the same page with their
    names beside their numbers, and the first six numbers with a name were kept."""
    block = next((m[1] for rx in _OWN_LINES if (m := rx.search(page_html))), "")
    said = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", block)).split())
    out: dict[str, dict] = {}
    for m in cd.PHONE_RE.finditer(said):
        key = cd.phone_key(m.group(0))
        if key and not re.search(r"(?i)fax\W*$", said[:m.start()]):
            out.setdefault(key, {"kind": "phone", "key": key, "value": " ".join(m.group(0).split()).strip("()"), "href": cd.tel_href(key)})
    for address in re.findall(r'(?i)href="mailto:\s*([^"?]+)', block):
        address = html.unescape(address).strip()
        if cd.EMAIL_RE.fullmatch(address) and cd.email_ok(address):
            out.setdefault(address.lower(), {"kind": "email", "key": address.lower(), "value": address, "href": "mailto:" + address})
    return [{**c, "label": "Parish office", "context": "Parish office", "source": url, "own": True} for c in out.values()]


def contact_pages(anchors: list[tuple[str, str]], root: str, limit: int = 2) -> list[str]:
    own = host(root)
    out = []
    for href, text in anchors:
        if host(href) != own or href.rstrip("/") == root.rstrip("/"):
            continue
        if re.search(r"contact|get-in-touch|parish-office|about-us|clergy|our-priests", href, re.I) or \
                re.search(r"\bcontact|get in touch|parish office\b", text or "", re.I):
            clean = href.split("#")[0]
            if clean not in out and not re.search(r"\.(pdf|jpe?g|png|docx?)$", clean, re.I):
                out.append(clean)
        if len(out) >= limit:
            break
    return out


_HOST_SLOTS: dict[str, threading.Semaphore] = defaultdict(lambda: threading.Semaphore(2))
_HOST_LOCK = threading.Lock()


def fetch(url: str, timeout: int = 15) -> str:
    """One page; at most two requests at a time to any one site (a diocese site serves dozens of cards)."""
    with _HOST_LOCK:
        slot = _HOST_SLOTS[host(url)]
    with slot:
        page = _fetch(url, timeout)
        time.sleep(0.5)
    return page


def _fetch(url: str, timeout: int = 15) -> str:
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,*/*",
                                    "Accept-Language": "en-IE,en;q=0.8"})
    with urlopen(request, timeout=timeout) as response:
        ctype = response.headers.get("Content-Type", "")
        if "html" not in ctype and "text" not in ctype and ctype:
            return ""
        return response.read(1_500_000).decode("utf-8", errors="replace")


# ---------------------------------------------------------------- which pages to read
def contacts_files() -> list[tuple[str, Path]]:
    out = []
    for dio in cd.DIOCESES:
        name = cd.CONTACT_FILES.get(dio, f"{dio}_diocese_contacts.json")
        path = ROOT / "parishes" / name
        if path.exists():
            out.append((dio, path))
    return out


def plan(rows_by_dio: dict[str, dict]) -> list[dict]:
    """One job per parish: its own card and/or its own website."""
    jobs = []
    for dio, rows in rows_by_dio.items():
        card_uses = Counter(str(r.get("diocese_card") or "") for r in rows.values() if isinstance(r, dict))
        web_hosts = Counter(host(str(r.get("website") or "")) for r in rows.values() if isinstance(r, dict))
        web_uses = Counter(str(r.get("website") or "") for r in rows.values() if isinstance(r, dict))
        for key, row in rows.items():
            if not isinstance(row, dict):
                continue
            card = str(row.get("diocese_card") or "")
            website = str(row.get("website") or "")
            cards, sites = [], []
            if card.startswith("http") and card_uses[card] == 1 and not re.search(r"[?&][a-z]+ID$", card):
                cards.append(card)
            if website.startswith("http") and not not_a_parish_site(website) and not cd.SKIP_HOSTS.search(host(website)) and \
                    not re.search(r"drive\.google|docs\.google|mcn\.live|churchservices|facebook\.com", website):
                shared_host = web_hosts[host(website)] >= 3 or "diocese" in host(website)
                if shared_host:
                    if web_uses[website] == 1 and website not in cards and urlparse(website).path.strip("/"):
                        cards.append(website)            # the diocese's page about this parish
                else:
                    sites.append(website)
            fb = str(row.get("facebook") or "")
            if cards or sites:
                jobs.append({"diocese": dio, "key": key, "name": str(row.get("display_name") or key),
                             "cards": cards, "sites": sites, "known_facebook": fb})
    return jobs


def run_job(job: dict, timeout: int = 15) -> dict:
    pages, errors = [], []
    for url in job["cards"]:
        try:
            page = fetch(url, timeout)
            got = contacts_on_page(page, url, skip_furniture=True)
            own = own_lines(page, url)
            have = {c["key"] for c in own}
            pages.append(("card", url, {**got, "contacts": own + [c for c in got["contacts"] if c["key"] not in have]}))
        except Exception as exc:  # noqa: BLE001 - a dead page is a normal outcome
            errors.append(f"{url}: {type(exc).__name__}")
    for website in job["sites"]:
        parsed = urlparse(website)
        root = f"{parsed.scheme}://{parsed.netloc}/"
        seen = set()
        for url in [website, root]:
            if url in seen:
                continue
            seen.add(url)
            try:
                got = contacts_on_page(fetch(url, timeout), url, skip_furniture=False)
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{url}: {type(exc).__name__}")
                continue
            pages.append(("site", url, got))
            for extra in contact_pages(got["anchors"], root):
                if extra in seen:
                    continue
                seen.add(extra)
                try:
                    pages.append(("site", extra, contacts_on_page(fetch(extra, timeout), extra, skip_furniture=False)))
                except Exception as exc:  # noqa: BLE001
                    errors.append(f"{extra}: {type(exc).__name__}")
            break                                        # the first page that opens is enough to start from
    return {"job": job, "pages": pages, "errors": errors}


def own_site_hosts(rows_by_dio: dict[str, dict]) -> dict[str, set]:
    """website host -> parish keys (all dioceses). Hosts used by 3+ parishes are left out."""
    owners: dict[str, set] = defaultdict(set)
    for dio, rows in rows_by_dio.items():
        for key, row in rows.items():
            if isinstance(row, dict):
                for field in ("website", "website_alt"):
                    h = host(str(row.get(field) or ""))
                    if h and not cd.SKIP_HOSTS.search(h):
                        owners[h].add((dio, key))
    return {h: ks for h, ks in owners.items() if len(ks) <= 2 and "diocese" not in h}


def combine(results: list[dict], rows_by_dio: dict[str, dict], checked: str) -> dict[str, dict]:
    """Drop furniture and other parishes' details; one entry per parish."""
    on_cards: dict[tuple[str, str], set] = defaultdict(set)    # (diocese, contact key) -> parishes
    on_hosts: dict[str, set] = defaultdict(set)                 # contact key -> website hosts
    for res in results:
        job = res["job"]
        for kind, url, got in res["pages"]:
            keys = [c["key"] for c in got["contacts"]] + got["facebook"]
            for k in keys:
                if kind == "card":
                    on_cards[(job["diocese"], k)].add(job["key"])
                on_hosts[k].add(host(url))
    owners = own_site_hosts(rows_by_dio)
    out: dict[str, dict] = defaultdict(dict)
    for res in results:
        job = res["job"]
        dio, key = job["diocese"], job["key"]
        mine = {host(u) for u in job["sites"]}
        contacts: dict[str, dict] = {}
        facebook: list[str] = []
        sources = []
        for kind, url, got in res["pages"]:
            sources.append(url)
            for c in got["contacts"]:
                k = c["key"]
                if c.get("own"):
                    contacts[k] = c                            # one office can serve several parishes
                    continue
                if len(on_cards[(dio, k)]) >= 3 or len(on_hosts[k]) >= 3:
                    continue                                   # diocese office / page furniture
                if c["kind"] == "email":
                    dom = k.rsplit("@", 1)[-1]
                    dom = dom.removeprefix("www.")
                    if dom in owners and dom not in mine and (dio, key) not in owners[dom]:
                        continue                               # another parish's address
                if k not in contacts:
                    contacts[k] = c
                elif c["label"] and not contacts[k]["label"]:
                    contacts[k] = c
            for fb in got["facebook"]:
                if len(on_cards[(dio, fb)]) >= 3 or len(on_hosts[fb]) >= 3:
                    continue
                if fb not in facebook:
                    facebook.append(fb)
        if not res["pages"]:
            continue                                           # nothing opened: keep last run's result
        rows = sorted(contacts.values(), key=lambda c: (("phone", "email").index(c["kind"]), not c.get("own"), not c["label"]))
        phones = [c for c in rows if c["kind"] == "phone"][:6]
        emails = [c for c in rows if c["kind"] == "email"][:4]
        out[dio][key] = {"name": job["name"], "checked": checked, "sources": sources,
                         "contacts": phones + emails, "facebook": facebook[:2]}
    return out


def merge_runs(old: dict, new: dict[str, dict], rows_by_dio: dict[str, dict], checked: str) -> dict:
    """This run's results over the last file. A parish whose pages opened but showed nothing this
    time (busy site, cookie wall) keeps its last good result; a parish no longer listed is dropped."""
    merged = {"note": "Parish office phone, email and Facebook from each parish's diocese page and own website. "
                      "Built by scripts/find_parish_office_contacts.py; shown in /directory/ as Basic contacts.",
              "updated": checked, "dioceses": {}}
    for dio in cd.DIOCESES:
        prev = (old.get("dioceses") or {}).get(dio) or {}
        cur = dict(prev)
        for key, row in new.get(dio, {}).items():
            last = prev.get(key) or {}
            if not row["contacts"] and not row["facebook"] and (last.get("contacts") or last.get("facebook")):
                continue      # page opened but showed nothing (busy site, cookie wall): keep the last good result
            cur[key] = row
        keys = set(rows_by_dio.get(dio, {}))
        cur = {k: v for k, v in cur.items() if k in keys}     # parish removed from the list: drop it
        if cur:
            merged["dioceses"][dio] = dict(sorted(cur.items()))
    return merged


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--minutes", type=float, default=40.0, help="stop starting new parishes after this long")
    ap.add_argument("--diocese", action="append", default=[], help="only these dioceses (data key)")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--output", type=Path, default=OUTPUT)
    args = ap.parse_args(argv)

    rows_by_dio = {}
    for dio, path in contacts_files():
        try:
            rows_by_dio[dio] = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
    jobs = [j for j in plan(rows_by_dio) if not args.diocese or j["diocese"] in args.diocese]
    if args.limit:
        jobs = jobs[: args.limit]
    try:
        old = json.loads(args.output.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        old = {}
    checked = datetime.now(timezone.utc).date().isoformat()
    deadline = time.monotonic() + args.minutes * 60
    results = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = []
        for job in jobs:
            futures.append(pool.submit(lambda j=job: run_job(j) if time.monotonic() < deadline else
                                       {"job": j, "pages": [], "errors": ["out of time"]}))
        for n, fut in enumerate(as_completed(futures), 1):
            res = fut.result()
            results.append(res)
            if n % 50 == 0:
                print(f"  {n}/{len(jobs)} parishes read", flush=True)
    new = combine(results, rows_by_dio, checked)
    merged = merge_runs(old, new, rows_by_dio, checked)
    args.output.write_text(json.dumps(merged, ensure_ascii=False, indent=1, sort_keys=False) + "\n", encoding="utf-8")
    opened = sum(1 for r in results if r["pages"])
    with_any = sum(1 for d in new.values() for v in d.values() if v["contacts"] or v["facebook"])
    errors = sum(len(r["errors"]) for r in results)
    print(f"Parish office contacts: {len(jobs)} parishes, {opened} opened, {with_any} with a phone/email/Facebook, "
          f"{errors} page errors. Saved {args.output}.")
    for dio in sorted(new):
        n = sum(1 for v in new[dio].values() if v["contacts"])
        print(f"  {dio}: {n}/{len(new[dio])} with a phone or email")
    return 0


if __name__ == "__main__":
    sys.exit(main())
