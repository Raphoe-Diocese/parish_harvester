"""TEST COPY ONLY (never merged): why some addresses fail, and the Kilmore diocese's own list of parishes. Reads only."""
import json, re, subprocess, sys, html
from pathlib import Path
if sys.argv[1] != "1": Path("trial-out").mkdir(exist_ok=True); sys.exit()
OUT = Path("trial-out"); OUT.mkdir(exist_ok=True); res = {}
for u in ["https://mucknoparish.ie/", "https://stjamesparish.ie", "https://www.stcanicesfinglas.com", "https://ballymoreeustaceandhollywoodparish.com", "https://www.kilmacudparish.com", "https://www.newman.nd.edu", "https://www.rosenallis.org/",
          "https://www.parishpress.net/", "https://parishpress.net/", "https://www.stmarysbelfast.org/", "https://www.stpatrickschurchringsend.com"]:
    host = re.sub(r"^https://|/$", "", u)
    e = subprocess.run(["curl", "-sS", "-o", "/dev/null", "--max-time", "30", u], capture_output=True, text=True).stderr[:300]
    c = subprocess.run(f"echo | timeout 20 openssl s_client -connect {host}:443 -servername {host} 2>/dev/null | openssl x509 -noout -subject -issuer -dates -ext subjectAltName 2>/dev/null", shell=True, capture_output=True, text=True).stdout
    v = subprocess.run(f"echo | timeout 20 openssl s_client -connect {host}:443 -servername {host} 2>/dev/null | grep -E 'Verify return|depth|s:|i:' | head -12", shell=True, capture_output=True, text=True).stdout
    h = subprocess.run(["curl", "-sSL", "-o", "/dev/null", "--max-time", "30", "-w", "%{http_code} %{url_effective}", "http://" + host + "/"], capture_output=True, text=True).stdout
    res[u] = {"curl": e, "cert": c[:900], "chain": v[:900], "http": h}
for u in ["https://www.kilmorediocese.ie/", "https://www.kilmorediocese.ie/parishes/", "https://www.kilmorediocese.ie/parish/", "https://cloynediocese.ie/parishes", "https://cloynediocese.ie/parishes/churchtown-liscarroll"]:
    r = subprocess.run(["curl", "-sSL", "--max-time", "40", "-w", "\n@@%{http_code} %{url_effective}", u], capture_output=True).stdout.decode("utf-8", "replace")
    body, _, tail = r.rpartition("\n@@")
    res[u] = {"tail": tail, "links": sorted({(html.unescape(m[1]), re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", m[2])).strip()[:60]) for m in re.finditer(r'(?is)<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', body)})[:400]}
(OUT / "certs.json").write_text(json.dumps(res, ensure_ascii=False)); print(len(res))
