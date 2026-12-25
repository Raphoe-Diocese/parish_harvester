"""TEST COPY ONLY (never merged): one plain, honest request to each website. What does it answer, and is 27/12 there? Reads only."""
import json, re, sys, html, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import ssl
sys.path.insert(0, str(Path.cwd()))
from harvester import human_check
from harvester.config import OUR_NAME
from harvester.last_look import links_on
WANT = json.loads(Path("_trial/trial/doors.json").read_text())
OUT = Path("trial-out"); OUT.mkdir(exist_ok=True)


def one(item):
    key, url = item
    row = {"key": key, "url": url}
    t = time.time()
    for context in (None, ssl._create_unverified_context()):
        try:
            with urlopen(Request(url, headers={"User-Agent": OUR_NAME, "Accept": "*/*"}), timeout=40, context=context) as r:
                body, row["status"], row["final"], heads = r.read(3_000_000), r.status, r.geturl(), dict(r.headers)
        except HTTPError as e:
            body, row["status"], row["final"], heads = e.read(200_000), e.code, e.geturl(), dict(e.headers)
        except Exception as e:  # noqa: BLE001
            row["error"] = f"{type(e).__name__}: {e}"[:200]
            if "CERTIFICATE" in str(e).upper() and context is None:
                continue
            row["seconds"] = round(time.time() - t, 1)
            return row
        break
    row["seconds"] = round(time.time() - t, 1)
    row["heads"] = {k: v[:90] for k, v in heads.items() if k.lower() in ("server", "sg-captcha", "x-proxy-cache", "cf-mitigated", "cf-ray", "location", "content-type", "retry-after", "x-robots-tag", "sg-f-cache", "set-cookie", "x-powered-by")}
    row["size"] = len(body)
    row["door"] = bool(human_check.shown(body))
    text = body.decode("utf-8", "replace")
    title = re.search(r"(?is)<title[^>]*>(.*?)</title>", text)
    row["title"] = html.unescape(title[1]).strip()[:120] if title else ""
    row["start"] = re.sub(r"\s+", " ", html.unescape(re.sub(r"(?s)<[^>]+>", " ", re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", text))))[:260]
    links = links_on(text, row["final"]) if not row["door"] else []
    row["links"] = [(a[:220], w[:90]) for a, w in links if re.search(r"(?i)\.pdf|newsletter|bulletin|notices|holy.?family|christmas|2712|27.?1?2?.?dec|dec.{0,6}27|202612|2026/12|\.jpe?g", a + " " + w)][:45]
    if row["door"]:
        row["raw"] = text[:900]
    return row


with ThreadPoolExecutor(8) as pool:
    rows = list(pool.map(one, WANT.items()))
(OUT / "doors.json").write_text(json.dumps(rows, indent=0))
for r in rows:
    print(r["key"], r.get("status"), r.get("error", ""), "DOOR" if r.get("door") else "", r.get("size"), r.get("title"), r.get("heads"))
