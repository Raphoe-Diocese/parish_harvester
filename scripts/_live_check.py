"""Temporary live check (15/12/2026): read parishpress.ie pages and print evidence. Not product code."""
import re, urllib.request, urllib.error, html

BASE = "https://www.parishpress.ie"
UA = {"User-Agent": "ParishPress-live-check/1.0 (+https://www.parishpress.ie)"}


def get(path, limit=None):
    req = urllib.request.Request(BASE + path, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read(limit) if limit else r.read()
            return r.status, r.headers.get("Content-Type", ""), body
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type", ""), b""


def text(body):
    t = body.replace(b"\x00", b"").decode("utf-8", "replace")
    t = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", t)
    t = re.sub(r"(?s)<[^>]+>", " | ", t)
    t = html.unescape(t)
    return re.sub(r"(\s*\|\s*)+", " | ", re.sub(r"[ \t\r\n]+", " ", t))


def around(t, word, width=420):
    out = []
    for m in re.finditer(re.escape(word), t, re.I):
        out.append(t[max(0, m.start() - 60): m.start() + width])
        if len(out) >= 2:
            break
    return out


for path, words in [
    ("/christmas/derry/", ["Iskaheen"]),
    ("/christmas/ossory/", ["Ballyhale", "Thomastown", "Mooncoin"]),
    ("/christmas/dublin/", ["Sutton"]),
    ("/christmas/meath/", ["Killina"]),
]:
    st, ct, body = get(path)
    t = text(body)
    print(f"PAGE {path} HTTP {st} {len(body)} bytes")
    for w in words:
        hits = around(t, w)
        print(f"  [{w}] {len(hits)} hit(s)")
        for h in hits:
            print("    ...", h.strip()[:480])

for d, key in [("ossory", "ballyhale"), ("ossory", "thomastown"), ("ossory", "mooncoin")]:
    st, ct, body = get(f"/parishes/{d}/{key}.html")
    t = text(body)
    hold = "Help us find this newsletter" in t
    pdfs = sorted(set(re.findall(r'href="([^"]+\.pdf[^"]*)"', body.decode("utf-8", "replace"))))
    print(f"PARISH {d}/{key}.html HTTP {st} holding_text={hold} pdf_links={pdfs[:4]}")
    print("    ...", t[:300].strip())
    st2, ct2, b2 = get(f"/parishes/{d}/{key}.pdf", limit=8)
    print(f"  PDF {d}/{key}.pdf HTTP {st2} {ct2} magic={b2[:5]!r}")
