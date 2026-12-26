#!/usr/bin/env python3
"""Find the parish's own website for parishes we only know by their diocese
card (GAMEPLAN F1, Frank 02/12/2026: "I need many more parishes found").

About 500 parishes that are not found each week have no website of their own
on record: ``website`` in ``parishes/*contacts.json`` is the diocese's page
about the parish (ferns.ie/annacurra/, achonryelphin.ie/parish/ahamlish/,
tuamarchdiocese.org ... parishID=55) or is empty. Their recipe opens that card,
which never holds a newsletter, so they fail or are skipped every Sunday.

This script, run in GitHub Actions (it needs the open internet):

1. Opens every such parish's diocese card and keeps links to other sites.
   A site linked from three or more cards of the same diocese is page
   furniture (diocese shop, Trócaire, webcam company), not a parish site.
2. When the card has no parish site, asks DuckDuckGo's plain HTML search
   (free, no key) and keeps a result only when the site's address carries a
   word of the parish's name, so another parish's site is never taken.
3. Writes ``parishes/found_websites.json``. The batch scanner reads it and
   searches each site for this Sunday's newsletter; only a newsletter whose
   printed heading is this Sunday is ever used.

    python scripts/find_parish_websites.py [--limit 600] [--no-search]
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, quote_plus, urljoin, urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from harvester.discovery_identity import disproved_parish_origin, not_a_parish_site  # noqa: E402

OUTPUT = ROOT / "parishes" / "found_websites.json"
FACEBOOK = ROOT / "parishes" / "found_facebook.json"
STATUS = ROOT / "parishes" / "parish_status.json"
USER_AGENT = "Mozilla/5.0 (compatible; ParishPress-WebsiteFinder/1.0; +https://www.parishpress.ie/)"

# Never a parish's own site.
NOT_PARISH = re.compile(
    r"facebook|instagram|youtube|youtu\.be|twitter|x\.com|tiktok|linkedin|whatsapp|google|goo\.gl"
    r"|apple\.com|microsoft|bing\.|duckduckgo|wikipedia|wikimedia|tripadvisor|yelp|booking\.com"
    r"|catholicbishops\.ie|vatican|trocaire|accord\.ie|cura|safeguarding|tusla|gov\.ie|gov\.uk"
    r"|mcn\.live|churchservices\.tv|churchtv|churchcamlive|parishcam|ewtn|wordonfire|magnificat"
    r"|veritas|irishcatholic|independent\.ie|irishtimes|rte\.ie|thejournal|bbc\.|amazon|paypal"
    r"|stripe|givealittle|idonate|donorbox|eventbrite|mailchimp|wix\.com$|wordpress\.org|w3\.org"
    r"|schema\.org|gravatar|cloudflare|jquery|fonts\.|cdn\.|maps\.|openstreetmap|eircode|logainm"
    r"|findachurch|masstimes|catholicireland|churchesireland|irishchurches|ourparish\.ie$",
    re.I,
)
STOP_WORDS = {
    "parish", "parishes", "and", "the", "of", "st", "saint", "church", "cathedral", "with",
    "union", "family", "grouping", "group", "pastoral", "area", "community", "our", "lady",
    "holy", "sacred", "heart", "mary", "marys", "patricks", "patrick", "josephs", "joseph",
    "johns", "john", "michaels", "michael", "upper", "lower", "north", "south", "east", "west",
}


def host(url: str) -> str:
    return urlparse(url or "").netloc.lower().removeprefix("www.")


def name_words(name: str) -> list[str]:
    """Distinctive words of a parish name, accents and apostrophes removed."""
    text = name.lower()
    for a, b in (("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u"), ("’", ""), ("'", "")):
        text = text.replace(a, b)
    words = re.findall(r"[a-z]+", text)
    return [w for w in words if len(w) >= 4 and w not in STOP_WORDS]


def host_matches_name(url: str, name: str) -> bool:
    flat = re.sub(r"[^a-z]", "", host(url))
    return any(word in flat for word in name_words(name))


class _Links(HTMLParser):
    def __init__(self, base: str) -> None:
        super().__init__(convert_charrefs=True)
        self.base = base
        self.links: list[tuple[str, str]] = []
        self._href: str | None = None
        self._text: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href") or ""
            self._href = urljoin(self.base, href.strip()) if href.strip() else None
            self._text = []

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            self.links.append((self._href, re.sub(r"\s+", " ", "".join(self._text)).strip()))
            self._href = None


def page_links(page_html: str, base: str) -> list[tuple[str, str]]:
    parser = _Links(base)
    try:
        parser.feed(page_html)
    except Exception:  # broken markup: keep what was read
        pass
    return parser.links


def site_root(url: str) -> str:
    parsed = urlparse(url)
    return f"{parsed.scheme}://{parsed.netloc}/"


def outside_links(page_html: str, card_url: str) -> list[tuple[str, str]]:
    """(site address, link text) for every link to another website."""
    own = host(card_url)
    out = []
    for href, text in page_links(page_html, card_url):
        if not href.startswith(("http://", "https://")):
            continue
        name = host(href)
        if not name or name == own or name.endswith("." + own) or NOT_PARISH.search(name) or not_a_parish_site(href):
            continue
        if re.search(r"\.(pdf|jpe?g|png|docx?)(?:$|[?#])", href, re.I):
            continue
        out.append((href, text))
    return out


def facebook_links(page_html: str, card_url: str) -> list[str]:
    """Addresses of Facebook pages a diocese card links to (not share buttons or single posts)."""
    out = []
    for href, _text in page_links(page_html, card_url):
        parsed = urlparse(href)
        name = host(href).removeprefix("m.").removeprefix("web.")
        first = parsed.path.strip("/").split("/")[0].lower()
        if name != "facebook.com" or first in ("", "sharer", "sharer.php", "share", "share.php", "dialog", "plugins", "tr", "login", "watch", "events"):
            continue
        if re.search(r"diocese|catholicbishops", href, re.I) or "/posts/" in parsed.path or "/videos/" in parsed.path:
            continue
        if href not in out:
            out.append(href)
    return out


def pick_card_facebook(links: list[str], name: str, furniture: set[str], diocese: str = "") -> str:
    """The parish's Facebook page on its card: only one whose address carries the parish's name, and only when there is no doubt."""
    def path(url: str) -> str:
        return re.sub(r"[^a-z]", "", urlparse(url).path.lower())

    def words(text: str) -> list[str]:
        return [w for w in re.findall(r"[a-z]+", text.lower().replace("'", "").replace("’", "")) if len(w) >= 4 and w not in ("parish", "saint")]

    theirs = words(diocese.replace("_", " "))  # facebook.com/CashelAndEmly is the diocese's, not Cashel parish's
    # Every word of the name must be there: "Clonmel South" must not take Clonmel's page.
    every = words(name)
    found = {u.rstrip("/").lower(): u for u in links
             if u.rstrip("/").lower() not in furniture and name_words(name) and all(w in path(u) for w in every)
             and not (theirs and all(w in path(u) for w in theirs) and not set(theirs) <= set(every))}
    return next(iter(found.values())) if len(found) == 1 else ""


def pick_card_site(links: list[tuple[str, str]], name: str, furniture: set[str], shared: bool = False) -> str:
    """The parish's own site among a card's outside links, or "".

    A *shared* card is a diocese list of every parish: there only a site
    whose address carries the parish's name counts.
    """
    best, best_score = "", 0
    for href, text in links:
        if host(href) in furniture or (shared and not host_matches_name(href, name)):
            continue
        score = 1
        if re.search(r"website|web site|www\.|visit|parish site|homepage|home page", text, re.I):
            score += 3
        if host_matches_name(href, name):
            score += 2
        if re.search(r"parish|church|catholic", host(href)):
            score += 1
        if score > best_score:
            best, best_score = href, score
    if not best:
        return ""
    # A camera company's front page is nobody's: keep the parish's own page on it.
    return best if not_a_parish_site(site_root(best)) else site_root(best)


def search_result_links(page_html: str) -> list[str]:
    """Result addresses from DuckDuckGo's HTML page (links go via /l/?uddg=)."""
    out = []
    for href, _text in page_links(page_html, "https://html.duckduckgo.com/"):
        target = href
        if "duckduckgo.com/l/" in href:
            target = (parse_qs(urlparse(href).query).get("uddg") or [""])[0]
        if target.startswith(("http://", "https://")) and "duckduckgo.com" not in target:
            out.append(target)
    return out


def bing_result_links(page_html: str) -> list[str]:
    """Result addresses from Bing's page (links may go via /ck/a?u=a1<base64>)."""
    import base64
    out = []
    for href, _text in page_links(page_html, "https://www.bing.com/"):
        target = href
        if "bing.com/ck/a" in href:
            u = (parse_qs(urlparse(href).query).get("u") or [""])[0]
            if u.startswith("a1"):
                raw = u[2:] + "=" * (-len(u[2:]) % 4)
                try:
                    target = base64.urlsafe_b64decode(raw).decode("utf-8", "replace")
                except Exception:
                    continue
        if target.startswith(("http://", "https://")) and not re.search(r"bing\.com|microsoft|msn\.com", target):
            out.append(target)
    return out


def mojeek_result_links(page_html: str) -> list[str]:
    """Result addresses from Mojeek's page (plain links)."""
    out = []
    for href, _text in page_links(page_html, "https://www.mojeek.com/"):
        if href.startswith(("http://", "https://")) and "mojeek." not in href:
            out.append(href)
    return out


SEARCH_ENGINES = [
    ("mojeek", "https://www.mojeek.com/search?q=", mojeek_result_links),
    ("bing", "https://www.bing.com/search?setlang=en-IE&cc=IE&q=", bing_result_links),
    ("duckduckgo", "https://html.duckduckgo.com/html/?q=", search_result_links),
]


def web_search(query: str, dead: Counter) -> list[str]:
    """Try each free search page in turn; an engine that fails 3 times is skipped."""
    last: Exception | None = None
    for name, base, parse in SEARCH_ENGINES:
        if dead[name] >= 3:
            continue
        try:
            page = fetch(base + quote_plus(query), agent=SEARCH_AGENT)
            links = parse(page)
        except Exception as exc:  # noqa: BLE001
            dead[name] += 1
            last = exc
            continue
        dead["_shown"] += 1
        if dead["_shown"] <= 4:  # a few samples in the log show what the engine sends back
            title = re.search(r"<title>(.*?)</title>", page, re.S | re.I)
            print(f"  search sample ({name}): {len(page)} bytes, title {title.group(1).strip()[:60] if title else '-'!r}, "
                  f"{len(links)} links, first {links[:3]}")
        dead[name] = 0
        if links:
            return links
    if last is not None and all(dead[n] >= 3 for n, _, _ in SEARCH_ENGINES):
        raise last
    return []


def pick_search_site(results: list[str], name: str) -> str:
    for url in results[:8]:
        if NOT_PARISH.search(host(url)) or "diocese" in host(url) or not_a_parish_site(url):
            continue
        if host_matches_name(url, name):
            return site_root(url)
    return ""


SEARCH_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")


def fetch(url: str, timeout: int = 15, agent: str = "") -> str:  # noqa: D401
    request = Request(url, headers={"User-Agent": agent or USER_AGENT, "Accept": "text/html,*/*",
                                    "Accept-Language": "en-IE,en;q=0.8"})
    with urlopen(request, timeout=timeout) as response:
        return response.read(1_500_000).decode("utf-8", errors="replace")


def card_url(row: dict) -> str:
    """The diocese's page about this parish, if that is all we have."""
    website = str(row.get("website") or "")
    card = str(row.get("diocese_card") or "")
    if website and (host(website) == host(card) or "diocese" in host(website)):
        return website
    if website:
        return ""  # the parish already has its own site on record
    return card


def targets(contacts_files: list[Path], status: dict, missing_path: Path | None = None) -> list[dict]:
    out = []
    for path in sorted(contacts_files):
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        diocese = path.name.split("_contacts")[0].replace("_diocese", "")
        for key, row in data.items():
            if not isinstance(row, dict):
                continue
            state = status.get(key) or {}
            if state.get("outcome") in ("ok", "disabled"):
                continue
            card = card_url(row)
            if not card:
                continue
            out.append({
                "key": key, "name": str(row.get("display_name") or state.get("display_name") or key),
                "diocese": diocese, "card": card,
            })
    # Parishes not on any list yet (parishes/missing_parishes.json): web search only.
    try:
        missing = json.loads(Path(missing_path or ROOT / "parishes" / "missing_parishes.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        missing = {}
    for row in missing.get("parishes") or []:
        if row.get("key") and row["key"] not in status:
            out.append({"key": row["key"], "name": row.get("name") or row["key"],
                        "diocese": row.get("diocese") or "", "card": ""})
    uses = Counter(item["card"] for item in out if item["card"])
    for item in out:
        item["shared"] = bool(item["card"]) and uses[item["card"]] > 1
    return out


FRANKS_LIST = ROOT / "parishes" / "cloud_sites_2026-10-29.json"
SHARED_HOSTS = {"onefaith.ie", "bantryfamilyofparishes.ie", "corkcathedralfop.ie", "parishestogether.ie",
                "churchtv.ie", "dioceseofkerry.ie", "sma.ie"}


def franks_list_sites(status: dict, path: Path | None = None) -> dict[str, dict]:
    """Sites Frank pasted on 29/10/2026 (396 parishes) for parishes not found
    this week, on the parish's own host. Family-of-parishes sites shared by
    several parishes are left to their recipes."""
    try:
        rows = json.loads(Path(path or FRANKS_LIST).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    out = {}
    for row in rows if isinstance(rows, list) else []:
        key, url = str(row.get("key") or ""), str(row.get("url") or "")
        state = (status.get(key) or {}).get("outcome")
        if not key or not url.startswith("http") or state in ("ok", "disabled"):
            continue
        if host(url) in SHARED_HOSTS or NOT_PARISH.search(host(url)) or "diocese" in host(url) \
                or not_a_parish_site(url) or disproved_parish_origin(key, url):
            continue
        out[key] = {"website": url, "how": "Frank's list (29/10/2026)", "display_name": row.get("name") or key}
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--limit", type=int, default=600)
    parser.add_argument("--no-search", action="store_true")
    parser.add_argument("--search-pause", type=float, default=3.0)
    parser.add_argument("--search-minutes", type=float, default=35.0)
    args = parser.parse_args(argv)

    try:
        status = json.loads(STATUS.read_text(encoding="utf-8")).get("parishes", {})
    except (OSError, ValueError):
        status = {}
    todo = targets(list((ROOT / "parishes").glob("*contacts.json")), status)[: args.limit]
    try:
        found = json.loads(OUTPUT.read_text(encoding="utf-8")).get("parishes", {})
    except (OSError, ValueError):
        found = {}
    print(f"{len(todo)} parishes have no website of their own on record.")
    today = datetime.now(timezone.utc).date().isoformat()
    franks = franks_list_sites(status)
    for key, row in franks.items():
        if (found.get(key) or {}).get("how") in (None, "", row["how"]):
            found[key] = {**row, "checked": today}
    print(f"{len(franks)} parishes from Frank's website list are not found this week; all go to the scanner.")

    # 1. Read every card first (in parallel), so links shared by many cards can be dropped.
    import concurrent.futures

    facebooks: dict[str, list[str]] = {}

    def read_card(card: str) -> tuple[str, list[tuple[str, str]] | None]:
        try:
            body = fetch(card, timeout=12)
            facebooks[card] = facebook_links(body, card)  # the same visit: no extra request
            return card, outside_links(body, card)
        except Exception as exc:
            print(f"  card unreadable: {card} ({type(exc).__name__})", flush=True)
            return card, None

    pages: dict[str, list[tuple[str, str]]] = {}
    cards = sorted({item["card"] for item in todo if item["card"]})
    with concurrent.futures.ThreadPoolExecutor(12) as pool:
        for card, links in pool.map(read_card, cards):
            if links is not None:
                pages[card] = links
    card_links = {item["key"]: pages[item["card"]] for item in todo if item["card"] in pages}
    print(f"Read {len(pages)} of {len(cards)} diocese cards.", flush=True)
    per_diocese: dict[str, Counter] = {}
    for item in todo:
        if item["shared"]:
            continue
        hosts = {host(h) for h, _ in card_links.get(item["key"], [])}
        per_diocese.setdefault(item["diocese"], Counter()).update(hosts)

    def save() -> None:
        OUTPUT.write_text(json.dumps({
            "about": "Parish websites found from diocese cards and web search (scripts/find_parish_websites.py). "
                     "The batch scanner looks for this Sunday's newsletter on each.",
            "updated": today, "parishes": dict(sorted(found.items())),
        }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    shown: dict[str, Counter] = {}
    for item in todo:
        if not item["shared"]:
            shown.setdefault(item["diocese"], Counter()).update({u.rstrip("/").lower() for u in facebooks.get(item["card"], [])})
    try:
        pages_of = json.loads(FACEBOOK.read_text(encoding="utf-8")).get("parishes", {})
    except (OSError, ValueError):
        pages_of = {}
    for item in todo:
        furniture = {u for u, n in shown.get(item["diocese"], Counter()).items() if n >= 3}
        if item["card"] not in facebooks:
            continue  # not read this time: keep what we had
        if page := pick_card_facebook(facebooks[item["card"]], item["name"], furniture, item["diocese"]):
            pages_of[item["key"]] = {"facebook": page, "card": item["card"], "checked": today}
        else:
            pages_of.pop(item["key"], None)
    FACEBOOK.write_text(json.dumps({"about": "Facebook pages linked from diocese cards (scripts/find_parish_websites.py).",
                                    "updated": today, "parishes": dict(sorted(pages_of.items()))}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(pages_of)} Facebook pages on record from diocese cards.", flush=True)

    deadline = time.time() + args.search_minutes * 60
    from_card = from_search = 0
    dead_engines: Counter = Counter()
    for item in todo:
        key, name = item["key"], item["name"]
        if str((found.get(key) or {}).get("how") or "").startswith("hand"):
            continue  # checked by hand (web search + page opened); never replace
        furniture = {h for h, n in per_diocese.get(item["diocese"], Counter()).items() if n >= 3}
        site = pick_card_site(card_links.get(key, []), name, furniture, item["shared"])
        how = "diocese card"
        if not site and not args.no_search and time.time() < deadline:
            query = f'{name} parish {item["diocese"].replace("_", " ")} Ireland'
            try:
                site = pick_search_site(web_search(query, dead_engines), name)
                how = "web search"
            except Exception as exc:
                print(f"  search failed: {key} ({type(exc).__name__})")
            time.sleep(args.search_pause)
        if not site:
            continue
        if how == "diocese card":
            from_card += 1
        else:
            from_search += 1
        found[key] = {"website": site, "how": how, "card": item["card"], "display_name": name,
                      "diocese": item["diocese"], "checked": today}
        print(f"  {key}: {site} ({how})", flush=True)
        if (from_card + from_search) % 20 == 0:
            save()

    save()
    print(f"Found {from_card} from diocese cards and {from_search} from web search; {len(found)} on record.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
