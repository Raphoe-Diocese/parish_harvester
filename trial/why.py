"""TEST COPY ONLY: what each website gives a plain, honest visitor, for the parishes whose known newsletter the harvest missed."""
import concurrent.futures as cf, glob, html, json, re, sys, time, urllib.request, urllib.error, ssl
from urllib.parse import urljoin, urlparse, unquote, quote
UA = "ParishPress/1.0 (+https://www.parishpress.ie/; newsletters of Irish parishes)"
ask = json.load(open("_trial/trial/why.json"))
found = json.load(open("parishes/found_websites.json"))["parishes"]
recipes = {f.split("/")[-1][:-5]: json.load(open(f, encoding="utf-8-sig")) for f in glob.glob("parishes/recipes/*/*.json")}


def get(url, cap=1_500_000):
    t = time.time()
    try:
        u = quote(url, safe=":/?&=#%+~,;@!$'()*[]")
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA, "Accept": "*/*"}), timeout=30) as r:
            return r.status, r.headers.get("Content-Type", ""), r.read(cap), r.geturl(), round(time.time() - t, 1)
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type", ""), e.read(3000), url, round(time.time() - t, 1)
    except Exception as e:
        return 0, f"{type(e).__name__}: {e}"[:120], b"", url, round(time.time() - t, 1)


def links(body, base):
    out = []
    for m in re.finditer(r"<a\b[^>]*?href\s*=\s*[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", body, re.I | re.S):
        out.append((urljoin(base, html.unescape(m[1])), re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", m[2]))).strip()[:80]))
    for m in re.finditer(r"https?:(?:\\?/){2}[^\s\"'<>\\]+(?:\\?/[^\s\"'<>\\]+)*?\.(?:pdf|docx?|rtf)\b", body, re.I):
        out.append((m[0].replace("\\/", "/"), "(in the page's code)"))
    for m in re.finditer(r"<(?:iframe|embed|object|img)\b[^>]*?(?:src|data|data-src)\s*=\s*[\"']([^\"']+)[\"']", body, re.I):
        out.append((urljoin(base, html.unescape(m[1])), "(frame or picture)"))
    return out


def look(key):
    row = ask[key]; r = recipes.get(key, {}); known = unquote(row["known"]); name = known.split("?")[0].rstrip("/").split("/")[-1]
    starts = [u for u in dict.fromkeys([r.get("start_url") or "", (found.get(key) or {}).get("website") or "", row["known"], *row["trail"][:2], f"{urlparse(row['known']).scheme}://{urlparse(row['known']).netloc}/"]) if u]
    out = {"known": row["known"], "pages": []}
    todo, done, depth = list(starts), set(), {}
    while todo and len(done) < 14:
        u = todo.pop(0).split("#")[0]
        if u in done: continue
        done.add(u); s, ct, b, final, sec = get(u); page = {"url": u, "status": s, "type": ct[:40], "kb": len(b) // 1000, "sec": sec}
        out["pages"].append(page)
        if final != u: page["final"] = final
        if s == 200 and ("html" in ct or "json" in ct):
            text = b.decode("utf-8", "ignore"); page["names_it"] = name.lower() in unquote(text).lower().replace("\\/", "/")
            got = links(text, final)
            good = [x for x in got if re.search(r"\.(pdf|docx?|rtf)\b|newsletter|bulletin|nuacht|20(?:th)?[-_ .]*(?:dec|12)|27(?:th)?[-_ .]*(?:dec|12)|advent|christmas|nollai", " ".join(x), re.I)]
            page["links"] = [f"{t} -> {h}"[:210] for h, t in dict((h, (h, t)) for h, t in good).values()][:16]
            if depth.get(u, 0) < 1 and "html" in ct:
                for h, t in good:
                    if urlparse(h).netloc == urlparse(final).netloc and not re.search(r"\.(pdf|docx?|rtf|jpe?g|png|webp|gif)\b", h, re.I) and h.split("#")[0] not in done and len(todo) < 14:
                        if re.search(r"newsletter|bulletin|nuacht|notices", h + t, re.I): todo.append(h); depth[h.split("#")[0]] = 1
    root = f"{urlparse(row['known']).scheme}://{urlparse(row['known']).netloc}"
    for q in ("media?per_page=30&orderby=date&order=desc&_fields=source_url,date", "posts?per_page=10&_fields=link,date"):
        s, ct, b, final, sec = get(f"{root}/wp-json/wp/v2/{q}")
        page = {"url": f"wp {q[:5]}", "status": s, "type": ct[:40], "sec": sec}
        if s == 200 and "json" in ct:
            try: page["links"] = [f"{i.get('date','')[:10]} {i.get('source_url') or i.get('link')}"[:190] for i in json.loads(b)][:12]
            except Exception as e: page["type"] = str(e)[:60]
        out["pages"].append(page)
    return key, out


with cf.ThreadPoolExecutor(12) as pool:
    res = dict(pool.map(look, ask))
import os; os.makedirs("trial-out", exist_ok=True)
json.dump(res, open("trial-out/why.json", "w"), indent=0, ensure_ascii=False)
print(len(res), "looked at")
