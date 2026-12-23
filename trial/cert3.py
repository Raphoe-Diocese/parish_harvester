"""TEST COPY ONLY (never merged): do the permanent links open with and without www? Reads only."""
import json, subprocess, sys
from pathlib import Path
OUT = Path("trial-out"); OUT.mkdir(exist_ok=True); res = {}
for u in ("https://www.parishpress.net/bulletin/raphoe/drumholm-parish", "https://parishpress.net/bulletin/raphoe/drumholm-parish",
          "https://www.parishpress.net/bulletin/raphoe/gort-a-choirce", "https://parishpress.net/bulletin/raphoe/gort-a-choirce"):
    r = subprocess.run(["curl", "-sSL", "-o", "/tmp/x", "--max-time", "60", "-w", "%{http_code} %{content_type} %{size_download} %{num_redirects} %{url_effective}", u], capture_output=True, text=True)
    res[u] = [r.stdout, r.stderr[:120], subprocess.run("head -c 5 /tmp/x; sha256sum /tmp/x | cut -c1-12", shell=True, capture_output=True, text=True).stdout]
    Path("/tmp/x").unlink(missing_ok=True)
(OUT / f"cert3-{sys.argv[1]}.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))
