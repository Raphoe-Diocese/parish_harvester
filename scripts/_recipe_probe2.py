import subprocess, sys, tempfile, urllib.request
sys.path.insert(0, ".")
import fitz
from harvester import replay
url = replay.quote_http_url("https://www.mooncoinparish.ie/grapevine/Grapevine December 13th 2026.pdf")
body, hdr = replay._fetch_bytes_with_retries(url, max_attempts=60, per_attempt_timeout_s=5.0, total_budget_s=45.0)
d = fitz.open(stream=body, filetype="pdf")
print("PAGES", d.page_count, flush=True)
for i in range(min(2, d.page_count)):
    pix = d[i].get_pixmap(dpi=170)
    f = tempfile.mktemp(suffix=".png"); pix.save(f)
    out = subprocess.run(["tesseract", f, "-", "--psm", "3"], capture_output=True, text=True).stdout
    print(f"OCR page {i+1}:", " | ".join(l.strip() for l in out.splitlines() if l.strip())[:700], flush=True)
