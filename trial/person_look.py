"""TEST COPY ONLY (never merged): look at a parish's website the way a person does: its newsletter page, photos and typed pages too. Reads only.

python trial/person_look.py SHARD SHARDS LIST.json
"""
import base64, hashlib, io, json, re, subprocess, sys, time
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

sys.path.insert(0, str(Path.cwd()))
from harvester import human_check
from harvester.browser_launch import _LAUNCH_ARGS
from harvester.config import OUR_NAME
from harvester.keep_this_week import _days_with_their_weekday
from harvester.last_look import _NEWS, _NOT_NEWS, day_named
from PIL import Image
from playwright.sync_api import sync_playwright

import pymupdf

OUT = Path("trial-out"); (OUT / "pics").mkdir(parents=True, exist_ok=True)
FIRST, LAST = date(2026, 12, 19), date(2027, 1, 4)
CALLED = re.compile(r"news\W{0,3}letter|bulletin|nuacht|notice|weekly|this[\W_]*week|current|latest|parish[\W_]*news|sunday|\bnotes\b|mass[\W_]*(?:times|schedule)|\bnews\b", re.I)
BEST = re.compile(r"news\W{0,3}letter|bulletin|nuachtlitir", re.I)
FILE = re.compile(r"\.(?:pdf|docx?|rtf)(?:$|[?#])|drive\.google\.com/(?:file/d/|open\?id=|uc\?)|docs\.google\.com/document/d/", re.I)
MASS = re.compile(r"\bmass(?:es)?\b|\baif(?:reann|rinn|reannta)\b", re.I)
MONTHS = "january february march april may june july august september october november december".split()


def days(text):
    """The days of the fortnight that a text gives with their weekday, and whether it prints a date of 20 or 27 December."""
    text = re.sub(r"\s+", " ", text)
    got = {d for d in _days_with_their_weekday(text, FIRST)[0] if FIRST <= d <= LAST}
    for m in re.finditer(r"(?<!\d)(\d{1,2})\s*(?:st|nd|rd|th)?\s*(?:of\s+)?(dec|jan)[a-z]*\.?(?:\s*,?\s*(20\d\d))?|\b(dec|jan)[a-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?(?:\s*,?\s*(20\d\d))?", text, re.I):
        day, month, year = int(m[1] or m[5]), (m[2] or m[4]).lower(), m[3] or m[6]
        try:
            d = date(2026 if month == "dec" else 2027, 12 if month == "dec" else 1, day)
        except ValueError:
            continue
        if (not year or int(year) == d.year) and FIRST <= d <= LAST:
            got.add(d)
    for m in re.finditer(r"(?<!\d)(\d{1,2})[./-](12|0?1)[./-](20)?(26|27)(?!\d)", text):
        try:
            d = date(2000 + int(m[4]), int(m[2]), int(m[1]))
        except ValueError:
            continue
        if FIRST <= d <= LAST:
            got.add(d)
    return sorted(d.isoformat() for d in got)


def read_picture(blob):
    try:
        im = Image.open(io.BytesIO(blob)); im = im.convert("L")
    except Exception:
        return None, ""
    size = im.size
    big = max(size)
    if big < 2200:
        k = min(3.0, 2200 / big); im = im.resize((round(size[0] * k), round(size[1] * k)), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, "PNG")
    try:
        out = subprocess.run(["tesseract", "stdin", "stdout", "-l", "eng", "--psm", "3"], input=buf.getvalue(), capture_output=True, timeout=90)
        return size, out.stdout.decode("utf-8", "ignore")
    except Exception:
        return size, ""


def read_file(blob):
    if blob[:5] != b"%PDF-":
        if blob[:2] == b"PK" or blob[:4] == b"\xd0\xcf\x11\xe0":
            from harvester.site_discovery import _docx_to_pdf
            blob = _docx_to_pdf(blob) or b""
        if blob[:5] != b"%PDF-":
            return "", 0, "not a pdf"
    try:
        doc = pymupdf.open(stream=blob, filetype="pdf")
    except Exception as exc:
        return "", 0, str(exc)[:60]
    n = doc.page_count
    text = "\n".join(doc[i].get_text() for i in range(min(n, 8)))
    how = "typed"
    if len(text.split()) < 60 and n:
        how = "scan"
        text = "\n".join(read_picture(doc[i].get_pixmap(dpi=170).tobytes("png"))[1] for i in range(min(n, 2)))
    return text, n, how


JS_PAGE = """() => {
  const seen = new Set(), pics = [], links = [], frames = [];
  const add = (src, w, h, r, alt) => { if (src && !seen.has(src)) { seen.add(src); pics.push({src, w, h, dw: Math.round(r.width), dh: Math.round(r.height), top: Math.round(r.top + scrollY), alt: alt || ''}); } };
  for (const i of document.querySelectorAll('img')) add(i.currentSrc || i.src, i.naturalWidth, i.naturalHeight, i.getBoundingClientRect(), i.alt);
  for (const e of document.querySelectorAll('div,section,figure,a')) { const b = getComputedStyle(e).backgroundImage; const m = b && b.match(/url\\("?([^")]+)"?\\)/); if (m) { const r = e.getBoundingClientRect(); if (r.width > 300 && r.height > 400) add(m[1], 0, 0, r, ''); } }
  for (const a of document.querySelectorAll('a[href]')) links.push([a.href, (a.innerText || a.title || a.getAttribute('aria-label') || (a.querySelector('img') || {}).alt || '').trim().slice(0, 140)]);
  for (const f of document.querySelectorAll('iframe,embed,object')) { const s = f.src || f.data || f.getAttribute('data-src'); if (s) frames.push(s); }
  return {pics, links, frames, text: document.body ? document.body.innerText : ''};
}"""


def get(context, url):
    r = context.request.get(url, timeout=40000, max_redirects=8)
    return r.status, r.body(), r.headers.get("content-type", "")


def drive(url):
    if m := re.search(r"(?:/d/|id=)([\w-]{20,})", url):
        if "document/d/" in url:
            return f"https://docs.google.com/document/d/{m[1]}/export?format=pdf"
        return f"https://drive.google.com/uc?export=download&id={m[1]}"
    return url


def look(context, folder, key, starts):
    row = {"parish": f"{folder}/{key}", "asked": [], "found": [], "embeds": [], "seconds": 0}
    began, shut, seen, tried, queue = time.monotonic(), set(), set(), set(), []
    left = lambda: 200 - (time.monotonic() - began)
    host = lambda u: (urlparse(u).hostname or "").lower().removeprefix("www.")
    own = {host(u) for u in starts}
    for u in starts:
        queue.append((0, u, ""))
    for u in starts[:2]:
        root = f"{urlparse(u).scheme}://{urlparse(u).netloc}/"
        if not re.search(r"mayo\.ie|churchmedia|churchservices|mcn\.live|churchtv|dioces|facebook", root):
            queue.append((2, root, ""))

    def keep(kind, url, page_url, text, blob=None, size=None, extra=""):
        got = days(text)
        words = len(re.findall(r"[A-Za-zÀ-ÿ]{3,}", text))
        item = {"kind": kind, "url": url[:400], "page": page_url[:300], "days": got, "words": words, "mass": len(MASS.findall(text)), "size": size, "extra": extra, "head": re.sub(r"\s+", " ", text)[:300]}
        if len(got) >= 2 and words >= 40 and blob:
            name = f"{folder}-{key}-{len(row['found'])}.jpg"
            try:
                im = Image.open(io.BytesIO(blob)).convert("RGB"); im.thumbnail((1000, 1500)); im.save(OUT / "pics" / name, quality=55); item["pic"] = name
            except Exception:
                pass
        row["found"].append(item)
        return got

    page = context.new_page()
    opened = 0
    while queue and opened < 8 and left() > 20:
        queue.sort(key=lambda q: q[0])
        _, url, led = queue.pop(0)
        if url in seen or host(url) in shut:
            continue
        seen.add(url)
        try:
            answer = page.goto(url, wait_until="domcontentloaded", timeout=35000)
        except Exception as exc:
            said = str(exc)
            row["asked"].append(f"{'download' if 'ownload' in said else type(exc).__name__} {url}"[:200])
            if "ownload" in said and url not in tried:
                queue_files = [(url, "")]
                read_files(context, row, queue_files, tried, url, keep, left)
            continue
        opened += 1
        status = answer.status if answer else 0
        row["asked"].append(f"{status} {url}"[:200])
        if status in (401, 403, 429) or human_check.shown(page.content().encode()):
            shut.add(host(url)); row["shut"] = True
            continue
        try:
            page.wait_for_timeout(1800)
            for _ in range(14):
                page.mouse.wheel(0, 1400); page.wait_for_timeout(260)
            page.wait_for_timeout(900)
            got = page.evaluate(JS_PAGE)
        except Exception as exc:
            row["asked"].append(f"{type(exc).__name__} on the page {url}"[:200]); continue
        text = got["text"]
        for frame in page.frames[1:]:
            try:
                if frame.url and not re.search(r"facebook|youtube|google\.com/maps|recaptcha|twitter", frame.url):
                    text += "\n" + (frame.evaluate("document.body ? document.body.innerText : ''") or "")
            except Exception:
                pass
        there = days(text)
        if len(there) >= 2 and MASS.search(text):
            try:
                shot = page.screenshot(full_page=True, type="jpeg", quality=40, timeout=20000)
            except Exception:
                shot = None
            keep("page", url, url, text, shot)
        called = bool(BEST.search(url) or BEST.search(page.title() or "") or BEST.search(led))
        # files
        files = [(u, w) for u, w in got["links"] if FILE.search(u)] + [(u, "embedded") for u in got["frames"] if FILE.search(u)]
        row["embeds"] += [u[:160] for u in got["frames"] if not re.search(r"facebook|youtube|recaptcha|maps", u)][:5]
        wanted = []
        for u, w in files:
            name = unquote(urlparse(u).path).rsplit("/", 1)[-1]
            d = day_named(f"{w} {name}", date(2026, 12, 20), u)
            if d and not (date(2026, 12, 12) <= d <= date(2027, 1, 10)):
                continue
            if _NOT_NEWS.search(f"{w} {name}") and not _NEWS.search(f"{w} {name}"):
                continue
            wanted.append((0 if d and d >= FIRST else 1 if BEST.search(f"{w} {name}") or w == "embedded" else 2 if called else 3, len(wanted), u, w))
        read_files(context, row, [(u, w) for rank, _, u, w in sorted(wanted) if rank < 3][:5], tried, url, keep, left)
        # pictures
        n = 0
        for pic in got["pics"]:
            if n >= 9 or left() < 15:
                break
            w, h = pic["w"], pic["h"]
            if pic["src"].startswith("data:") or pic["src"] in tried or (w and (max(w, h) < 550 or min(w, h) < 380)) or pic["dw"] < 180:
                continue
            tried.add(pic["src"])
            try:
                if pic["src"].startswith("blob:"):
                    blob = base64.b64decode(page.evaluate("u => fetch(u).then(r => r.arrayBuffer()).then(b => { let s = ''; const a = new Uint8Array(b); for (let i = 0; i < a.length; i += 8192) s += String.fromCharCode(...a.subarray(i, i + 8192)); return btoa(s); })", pic["src"]))
                else:
                    st, blob, _ = get(context, pic["src"])
                    if st != 200:
                        continue
            except Exception:
                continue
            n += 1
            size, said = read_picture(blob)
            if size and len(re.findall(r"[A-Za-z]{3,}", said)) >= 40:
                keep("picture", pic["src"], url, said, blob, size, pic["alt"][:80])
        # where to go on
        for u, w in got["links"]:
            u = u.split("#")[0]
            if host(u) not in own or u in seen or FILE.search(u) or re.search(r"\.(?:jpe?g|png|gif|zip|mp3)$", u, re.I):
                continue
            said = f"{w} {unquote(urlparse(u).path)}"
            if not CALLED.search(said) or (_NOT_NEWS.search(w) and not BEST.search(w)):
                continue
            d = day_named(w, date(2026, 12, 20), u) if w else None
            if d and not (date(2026, 12, 12) <= d <= date(2027, 1, 10)):
                continue
            queue.append((0 if d and d >= FIRST else 1 if BEST.search(said) else 3 if re.search(r"notice|this|current|latest|weekly", said, re.I) else 4, u, w))
    page.close()
    row["seconds"] = round(time.monotonic() - began)
    return row


def read_files(context, row, files, tried, page_url, keep, left):
    for u, w in files:
        u = drive(u)
        if u in tried or left() < 15:
            continue
        tried.add(u)
        try:
            st, blob, kind = get(context, u)
        except Exception as exc:
            row["asked"].append(f"{type(exc).__name__} file {u}"[:200]); continue
        row["asked"].append(f"{st} file {u}"[:200])
        if st != 200 or len(blob) > 30_000_000:
            continue
        text, n, how = read_file(blob)
        shot = None
        if blob[:5] == b"%PDF-" and n:
            try:
                shot = pymupdf.open(stream=blob, filetype="pdf")[0].get_pixmap(dpi=90).tobytes("png")
            except Exception:
                pass
        keep("file", u, page_url, text, shot, [n, how], w[:80])


def main():
    shard, shards, listing = int(sys.argv[1]), int(sys.argv[2]), json.loads(Path(sys.argv[3]).read_text())
    mine = listing[shard::shards]
    out = OUT / f"look-{shard:02d}.json"; rows = []
    with sync_playwright() as p:
        browser = p.chromium.launch(args=list(_LAUNCH_ARGS))
        for folder, key, starts in mine:
            context = browser.new_context(user_agent=OUR_NAME, ignore_https_errors=True, viewport={"width": 1280, "height": 1000}, accept_downloads=False)
            context.set_default_timeout(20000)
            try:
                row = look(context, folder, key, starts)
            except Exception as exc:
                row = {"parish": f"{folder}/{key}", "asked": [f"{type(exc).__name__}: {exc}"[:300]], "found": []}
            context.close()
            rows.append(row); out.write_text(json.dumps(rows, indent=0))
            best = max(row["found"], key=lambda f: len(f["days"]), default=None)
            print(row["parish"], row.get("seconds"), "s", len(row["asked"]), "asked;", f"{best['kind']} {len(best['days'])} days {best['words']} words {best['url'][:110]}" if best else "nothing", flush=True)
        browser.close()


if __name__ == "__main__":
    main()
