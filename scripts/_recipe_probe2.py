import re, sys
sys.path.insert(0, ".")
from harvester import replay
from urllib.parse import urljoin, urlparse
def get(u):
    r = replay._fetch_bytes_with_retries(u, max_attempts=2, per_attempt_timeout_s=25, total_budget_s=50)
    return r
base = "https://www.mooncoinparish.ie/"
r = get(base)
html = r[0].decode("utf-8", "ignore")
print("HOME", len(html), r[1].get("content-type"))
print(html[:3000].replace("\n", " "))
hrefs = []
for m in re.finditer(r"""(?:href|src|data-[a-z-]+)=["']([^"']+)["']""", html, re.I):
    h = urljoin(base, replay.unescape(m.group(1)))
    if h not in hrefs: hrefs.append(h)
for h in hrefs: print("ATTR", h)
pages = [h for h in hrefs if urlparse(h).netloc.endswith("mooncoinparish.ie") and not re.search(r"\.(css|js|png|jpe?g|gif|svg|ico|woff2?)(\?|$)", h, re.I)]
for p in pages[:25]:
    rr = get(p)
    if not rr: print("PAGE FAIL", p); continue
    ct = rr[1].get("content-type", "")
    print("PAGE", p, ct, len(rr[0]))
    if "html" in ct:
        t = rr[0].decode("utf-8", "ignore")
        for a, inner in replay._A_HREF_WITH_TEXT_RE.findall(t):
            if re.search(r"pdf|grapevine|newsletter|cms-images", a, re.I):
                print("   LINK", urljoin(p, replay.unescape(a)), "|", replay._anchor_inner_text(inner)[:70])
for g in ["https://www.mooncoinparish.ie/grapevine/", "https://www.mooncoinparish.ie/grapevine/Grapevine%20December%2013th%202026.pdf"]:
    rr = get(g); print("GET", g, None if not rr else (rr[1].get("content-type"), len(rr[0]), rr[0][:8]))
