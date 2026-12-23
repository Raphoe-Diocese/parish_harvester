"""TEST COPY ONLY (never merged): does every server behind Frank's own addresses have a good certificate? Reads only."""
import json, re, socket, subprocess, sys
from pathlib import Path
OUT = Path("trial-out"); OUT.mkdir(exist_ok=True); res = {}
sh = lambda c: subprocess.run(c, shell=True, capture_output=True, text=True).stdout.strip()
for host in ("www.parishpress.net", "parishpress.net", "www.parishpress.ie", "parishpress.ie", "kilbarronparish.ie", "newtownkilleaparish.ie", "templecroneparish.ie", "parishofraphoe.ie"):
    ips = set()
    for r in ("8.8.8.8", "1.1.1.1", "9.9.9.9", "208.67.222.222"):
        for kind in ("A", "AAAA"):
            ips |= {x for x in sh(f"dig +short {kind} {host} @{r}").split() if re.match(r"^[\d.]+$|^[0-9a-f:]+$", x)}
    row = {"ips": sorted(ips), "each": {}}
    for ip in sorted(ips):
        at = f"[{ip}]:443" if ":" in ip else f"{ip}:443"
        seen = set()
        for _ in range(4):
            seen.add(sh(f"echo | timeout 15 openssl s_client -connect {at} -servername {host} 2>/dev/null | openssl x509 -noout -serial -subject -enddate 2>/dev/null").replace("\n", " | "))
        row["each"][ip] = sorted(seen)
    row["curl"] = [sh(f"curl -sS -o /dev/null --max-time 20 -w '%{{http_code}} %{{ssl_verify_result}} %{{remote_ip}}' https://{host}/ 2>&1")[:160] for _ in range(6)]
    row["ns"] = sh(f"dig +short NS {re.sub('^www.', '', host)}").split()
    res[host] = row
(OUT / f"cert2-{sys.argv[1]}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1)); print(json.dumps(res)[:3000])
