"""TEST COPY ONLY (never merged): which server answers for parishpress.net, with which certificate, and what does it say? Reads only."""
import json, subprocess, sys
from pathlib import Path
OUT = Path("trial-out"); OUT.mkdir(exist_ok=True); res = {}
sh = lambda c: subprocess.run(c, shell=True, capture_output=True, text=True, errors="replace").stdout
res["ip"] = sh("dig +short www.parishpress.net; dig +short parishpress.net; dig +short AAAA www.parishpress.net; dig +short NS parishpress.net")
for host in ("www.parishpress.net", "parishpress.net"):
    for n in range(3):
        res[f"cert {host} {n}"] = sh(f"echo | openssl s_client -connect {host}:443 -servername {host} 2>/dev/null | openssl x509 -noout -subject -enddate -serial")
    u = f"https://{host}/bulletin/raphoe/drumholm-parish"
    res[f"read {host}"] = sh(f"curl -ksSL -D /tmp/h -o /tmp/b --max-time 60 -w '%{{http_code}} %{{remote_ip}} %{{content_type}} %{{size_download}} %{{url_effective}}' '{u}'") + "\n" + sh("cat /tmp/h | head -40")
    b = Path("/tmp/b").read_bytes() if Path("/tmp/b").exists() else b""
    res[f"body {host}"] = b[:12000].decode("utf-8", "replace") if not b.startswith(b"%PDF") else "PDF"
(OUT / f"cert4-{sys.argv[1]}.json").write_text(json.dumps(res, indent=1)); print("ok")
