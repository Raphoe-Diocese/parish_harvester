"""TEST COPY ONLY (never merged): fetch the named files, one question a second per website, saying who we are. Reads only."""
import json, sys, time
from pathlib import Path
from urllib.parse import urlparse
sys.path.insert(0, ".")
from harvester import human_check
from harvester.last_look import plain_get
want = json.loads(Path("_trial/trial/want.json").read_text())
out = Path("trial-out"); out.mkdir(exist_ok=True)
log, shut = {}, set()
for key, url in want.items():
    host = urlparse(url).netloc
    if host in shut or human_check.left_alone(url):
        log[key] = [url, "left alone"]; continue
    try:
        status, kind, body, final = plain_get(url, 25_000_000)
    except Exception as exc:
        log[key] = [url, f"{type(exc).__name__}"]; continue
    if status in (401, 403, 429) or human_check.shown(body):
        shut.add(host); log[key] = [url, f"refused {status}"]; continue
    name = key.replace("/", "__").replace("#", "_")
    (out / name).write_bytes(body)
    log[key] = [url, status, kind, len(body), final, name]
    time.sleep(1)
(out / "log.json").write_text(json.dumps(log, indent=1))
print(sum(1 for v in log.values() if v[1] == 200), "of", len(want))
