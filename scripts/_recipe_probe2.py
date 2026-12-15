import sys, time, urllib.request
from datetime import date
sys.path.insert(0, ".")
from harvester import replay
u = "https://www.mooncoinparish.ie/"
for c in replay._mdocs_listing_url_candidates(u):
    t = time.time(); r = replay._fetch_bytes_with_retries(c, max_attempts=60, per_attempt_timeout_s=5.0, total_budget_s=45.0)
    print("LISTING", c, None if not r else (len(r[0]), r[1].get("content-type")), round(time.time()-t, 1), flush=True)
    if r: break
html = r[0].decode("utf-8", "ignore")
pairs = replay._extract_matching_href_texts(html, c, ["grapevine"])
print("PAIRS", pairs, flush=True)
scored = replay._score_http_scrape_pdf_hrefs([h for h, _ in pairs], date(2026, 12, 13), labels={h: t for h, t in pairs})
print("SCORED", scored, flush=True)
f = replay.quote_http_url(pairs[0][0])
print("QUOTED", f, flush=True)
for i in range(3):
    t = time.time(); r = replay._fetch_bytes_with_retries(f, max_attempts=60, per_attempt_timeout_s=5.0, total_budget_s=45.0)
    print("FILE engine", None if not r else (len(r[0]), r[1]), round(time.time()-t, 1), flush=True)
t = time.time()
try:
    with urllib.request.urlopen(urllib.request.Request(f, headers={"User-Agent": "Mozilla/5.0"}), timeout=5) as resp:
        n = 0
        while True:
            b = resp.read(65536)
            if not b: break
            n += len(b); print("chunk", n, round(time.time()-t, 1), flush=True)
except Exception as e:
    print("RAW 5s FAIL", repr(e), round(time.time()-t, 1))
