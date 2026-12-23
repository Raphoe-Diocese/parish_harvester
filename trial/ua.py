"""TEST COPY ONLY: does a plain honest name get more newsletters than pretending to be Chrome? Every address where a newsletter of 20/12 stood, asked once each way."""
import collections, concurrent.futures as cf, json, random, sys, time, urllib.request, urllib.error
from urllib.parse import quote, urlparse
S = json.load(open("parishes/parish_status.json"))["parishes"]
urls = {k: v["url"].split("?bulletin_date=")[0].split("&bulletin_date=")[0] for k, v in S.items() if v.get("outcome") == "ok" and str(v.get("url", "")).startswith("http")}
WAYS = {"honest": "ParishPress/1.0 (+https://www.parishpress.ie/; newsletters of Irish parishes)",
        "chrome": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"}


def ask(url, way):
    t = time.time()
    try:
        with urllib.request.urlopen(urllib.request.Request(quote(url, safe=":/?&=#%+~,;@!$'()*[]"), headers={"User-Agent": WAYS[way]}), timeout=25) as r:
            b = r.read(3_000_000); kind = "file" if b[:5] == b"%PDF-" or b[:2] in (b"PK", b"\xff\xd8", b"\x89P", b"\xd0\xcf") or b[:5] == b"{\\rtf" or b[:4] == b"RIFF" else "page" if b"<" in b[:400] else "?"
            if kind == "page" and any(w in b[:6000].lower() for w in (b"captcha", b"just a moment", b"verify you are human")): kind = "door"
            return f"{r.status} {kind}", round(time.time() - t, 1)
    except urllib.error.HTTPError as e: return f"{e.code}", round(time.time() - t, 1)
    except Exception as e: return f"{type(e).__name__} {str(e)[:60]}", round(time.time() - t, 1)


def host(group):
    out = {}
    for k in group:
        ways = list(WAYS); random.shuffle(ways)
        for w in ways:
            out.setdefault(k, {})[w] = ask(urls[k], w); time.sleep(1)
    return out


groups = collections.defaultdict(list)
for k, u in urls.items(): groups[urlparse(u).netloc].append(k)
with cf.ThreadPoolExecutor(40) as pool:
    R = {k: v for part in pool.map(host, groups.values()) for k, v in part.items()}
c = collections.Counter((r["honest"][0].split(" ")[0] + " " + r["honest"][0].split(" ")[-1][:4], r["chrome"][0].split(" ")[0] + " " + r["chrome"][0].split(" ")[-1][:4]) for r in R.values())
print("SUM honest | chrome")
for (a, b), n in c.most_common(): print("SUM", a, "|", b, n)
for k, r in R.items():
    if r["honest"][0] != r["chrome"][0]: print("DIFF", k, "| honest", *r["honest"], "| chrome", *r["chrome"], "|", urls[k][:110])
