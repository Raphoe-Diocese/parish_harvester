"""TEST COPY ONLY (never merged): fetch named files and pages. Reads only."""
import asyncio, json, re, sys
from pathlib import Path
from playwright.async_api import async_playwright
part, parts = int(sys.argv[1]), int(sys.argv[2])
WANT = list(json.loads(Path("trial/grab.json").read_text()).items())[part - 1::parts]
OUT = Path("trial-out/files"); OUT.mkdir(parents=True, exist_ok=True); log = {}


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 1200, "height": 1600}, user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
        for name, url in WANT:
            try:  # a plain, honest request first: some parish sites serve that and refuse a browser from here
                import subprocess
                import time
                for wait in (0, 20, 40, 60):  # "202, come back later": ask again after a pause
                    time.sleep(wait)
                    r0 = subprocess.run(["curl", "-sSL", "--max-time", "60", "-w", "\n@@%{http_code}", url], capture_output=True).stdout
                    body, _, code = r0.rpartition(b"\n@@")
                    if code != b"202": break
                if body[:4] == b"%PDF":
                    (OUT / f"{name}.pdf").write_bytes(body); log[name] = [url, "plain", "pdf", len(body)]; continue
                if body[:3] == b"\xff\xd8\xff" or body[:4] == b"\x89PNG":
                    (OUT / f"{name}.img").write_bytes(body); log[name] = [url, "plain", "picture", len(body)]; continue
                if body[:2] == b"PK":
                    (OUT / f"{name}.docx").write_bytes(body); log[name] = [url, "plain", "docx", len(body)]; continue
                if body[:200].lstrip().lower().startswith((b"<!doctype", b"<html")):
                    (OUT / f"{name}.html").write_bytes(body[:3_000_000])
            except Exception as exc:
                log[name] = [url, "plain error", str(exc)[:120]]
            try:
                r = await ctx.request.get(url, timeout=45000); body = await r.body(); kind = r.headers.get("content-type", "")
                log[name] = [url, r.status, kind, len(body), r.url]
                if body[:4] == b"%PDF":
                    (OUT / f"{name}.pdf").write_bytes(body); continue
                if body[:3] == b"\xff\xd8\xff" or body[:4] == b"\x89PNG" or body[8:12] == b"WEBP":
                    (OUT / f"{name}.img").write_bytes(body[:9_000_000]); continue
                if body[:2] == b"PK":
                    (OUT / f"{name}.docx").write_bytes(body); continue
            except Exception as exc:
                log[name] = [url, "error", str(exc)[:200]]
            try:
                page = await ctx.new_page(); await page.goto(url, wait_until="commit" if "mohill" in name else "domcontentloaded", timeout=90000); await page.wait_for_timeout(3000)
                for _ in range(4):
                    await page.mouse.wheel(0, 3000); await page.wait_for_timeout(250)
                d = await page.evaluate("""() => ({t: document.title, x: document.body ? document.body.innerText : '', a: [...document.querySelectorAll('a[href]')].map(a => [a.href, (a.innerText||'').trim().slice(0,90)]), i: [...document.querySelectorAll('img')].map(i => [i.currentSrc||i.src, i.naturalWidth, i.naturalHeight])})""")
                (OUT / f"{name}.json").write_text(json.dumps({"url": page.url, **d})); log[name].append(["page", page.url, len(d["x"])])
                if name.endswith("@pdf"):
                    await page.pdf(path=str(OUT / f"{name[:-4]}-page.pdf"), format="A4", print_background=True, margin={"top": "12mm", "bottom": "12mm", "left": "10mm", "right": "10mm"})
                await page.screenshot(path=str(OUT / f"{name}.jpg"), full_page=False, type="jpeg", quality=60); await page.close()
            except Exception as exc:
                log.setdefault(name, [url]).append(["page error", str(exc)[:200]])
        await b.close()
    Path(f"trial-out/grab-{part}.json").write_text(json.dumps(log)); print(len(log))
asyncio.run(main())
