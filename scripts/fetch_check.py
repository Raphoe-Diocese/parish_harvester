#!/usr/bin/env python3
"""Re-test sites the scanner called "unreachable" (Frank 02/12/2026: "the
scanner is wrong"). For each URL: the old single fetch (12 s, 1.25 MB, our
own user agent) against the tolerant fetch now in batch_bulletin_probe.

    python scripts/fetch_check.py .github/fetch-check.txt
"""
from __future__ import annotations

import concurrent.futures
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts import batch_bulletin_probe as probe  # noqa: E402


def check(url: str) -> str:
    started = time.time()
    old, _k, _f = probe._fetch_once(url, 1_250_000, 12, probe.USER_AGENT)
    old_reason = "ok" if old else (probe.last_fetch_error() or "other")
    new, _k, final = probe.fetch(url, probe.MAX_HTML)
    new_reason = "ok" if new else (probe.last_fetch_error() or "other")
    return (f"| {url} | {old_reason} | {new_reason} | {len(new):,} | {final if new else ''} | "
            f"{time.time() - started:.0f}s |")


_DOC_HREF = re.compile(r"""(?:href|src|data-src|source|data-source)=["']([^"'#]+)["']""", re.I)
_JSON_SOURCE = re.compile(r'"source"\s*:\s*"([^"]+)"', re.I)  # DearFlip option_df_*
_DOC_HINT = re.compile(r"(\.pdf|\.docx?|\.jpe?g|\.png|newsletter|bulletin|nuacht)", re.I)


def links(url: str) -> str:
    """'mode: links' — list the newsletter-looking links a page offers (04/12/2026)."""
    body, _k, final = probe.fetch(url, probe.MAX_HTML)
    if not body:
        return f"### {url}\n- could not open ({probe.last_fetch_error() or 'other'})\n"
    html = body.decode("utf-8", "replace") if isinstance(body, bytes) else str(body)
    seen: list[str] = []
    for href in _DOC_HREF.findall(html) + [m.replace("\\/", "/") for m in _JSON_SOURCE.findall(html)]:
        full = urljoin(final or url, href.strip())
        if _DOC_HINT.search(full) and "wp-includes" not in full and full not in seen:
            seen.append(full)
    keep = [u for u in seen if re.search(r"\.(pdf|docx?|jpe?g|png)(\?|$)", u, re.I)][:12]
    keep += [u for u in seen if u not in keep][: max(0, 18 - len(keep))]
    return f"### {url}\n" + "".join(f"- {u}\n" for u in keep) + ("- (no newsletter-looking links)\n" if not keep else "")


def compare(url: str) -> str:
    """'mode: compare' — probe fetch vs the harvester's fetch (04/12/2026)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from harvester.replay import _fetch_bytes_with_retries

    body, kind, _f = probe.fetch(url, probe.MAX_HTML * 20)
    got = _fetch_bytes_with_retries(url, max_attempts=2, per_attempt_timeout_s=20.0, total_budget_s=45.0)
    hb, hh = (got or (b"", {}))
    head = lambda b: (b[:90] if isinstance(b, bytes) else str(b)[:90].encode()).decode("latin-1").replace("\n", " ")
    from urllib.request import Request
    from harvester.replay import _urlopen_ipv4, _insecure_ssl_context
    diag = []
    for label, ctx in (("verified", None), ("unverified", _insecure_ssl_context())):
        for ua in ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36", "ParishPress/1.0"):
            try:
                with _urlopen_ipv4(Request(url, headers={"User-Agent": ua}), timeout=20, context=ctx) as r:
                    diag.append(f"{label}/{ua[:10]}: {getattr(r, 'status', '?')} {len(r.read(200000))}b")
            except Exception as exc:
                diag.append(f"{label}/{ua[:10]}: {type(exc).__name__} {str(exc)[:110]}")
    return (f"### {url}\n" + "".join(f"- {d}\n" for d in diag) + f"- probe:     {len(body or b'')} bytes {kind!r} {head(body or b'')!r}\n"
            f"- harvester: {len(hb)} bytes {hh.get('content-type','')!r} {head(hb)!r}\n")


def scrape_trace(line: str) -> str:
    """'mode: scrape' — LISTING | href,patterns | slug,patterns: show each scraper step."""
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from datetime import date as _d
    from harvester.newsletter_brain import same_sunday_urls
    from harvester.replay import (_extract_matching_href_texts, _fetch_bytes_with_retries,
                                  _newest_dated_post_url_from_listing, _score_http_scrape_pdf_hrefs)
    parts = [p.strip() for p in line.split("|")]
    url, pats, slugs = parts[0], [p for p in parts[1].split(",") if p], [p for p in parts[2].split(",") if p]
    target = _d.fromisoformat(parts[3]) if len(parts) > 3 else _d(2026, 11, 29)
    out = [f"### {url} target {target}"]
    got = _fetch_bytes_with_retries(url, max_attempts=2, per_attempt_timeout_s=20.0, total_budget_s=45.0)
    html = got[0].decode("utf-8", "ignore") if got else ""
    pairs = _extract_matching_href_texts(html, url, pats)
    scored = _score_http_scrape_pdf_hrefs([h for h, _ in pairs], target)
    out.append(f"- listing {len(html)} chars; {len(pairs)} matching hrefs: {[h for h, _ in pairs][:8]}")
    out.append(f"- scored: {[(str(d), u) for d, u in scored][:6]}")
    out.append(f"- same Sunday: {same_sunday_urls(scored, target)}")
    post = _newest_dated_post_url_from_listing(html, url, slugs, target)
    out.append(f"- newest post: {post}")
    if post:
        g2 = _fetch_bytes_with_retries(post, max_attempts=2, per_attempt_timeout_s=20.0, total_budget_s=45.0)
        ph = g2[0].decode("utf-8", "ignore") if g2 else ""
        pp = _extract_matching_href_texts(ph, post, pats)
        ps = _score_http_scrape_pdf_hrefs([h for h, _ in pp], target)
        out.append(f"- post {len(ph)} chars; hrefs {[h for h, _ in pp][:8]}")
        out.append(f"- post scored {[(str(d), u) for d, u in ps][:6]}; same Sunday {same_sunday_urls(ps, target)}")
    import asyncio, tempfile
    from harvester.replay import _try_http_scrape_newest_pdf
    with tempfile.TemporaryDirectory() as td:
        dest = Path(td) / "out.pdf"
        found = asyncio.run(_try_http_scrape_newest_pdf(
            url, dest, href_patterns=[p.lower() for p in pats], target_date=target,
            post_slug_patterns=[p.lower() for p in slugs] or None))
        size = dest.stat().st_size if dest.exists() else 0
        out.append(f"- REAL scraper returned {found}; wrote {size:,} bytes; starts {dest.read_bytes()[:12] if size else b''!r}")
    return "\n".join(out) + "\n"


def _describe_saved_file(path: Path, target, url: str) -> list[str]:
    """Front-page text + the harvester's own date readings for one saved file."""
    import hashlib
    from harvester.bulletin_freshness import (
        _issue_schedule_covers_target_sunday, extract_bulletin_date,
        read_pdf_page_texts, saved_bulletin_issue_date)
    raw = path.read_bytes() if path.exists() else b""
    out = [f"- {len(raw):,} bytes sha256 {hashlib.sha256(raw).hexdigest()[:16]} starts {raw[:8]!r}"]
    if not raw.startswith(b"%PDF"):
        return out
    pages = read_pdf_page_texts(path, max_pages=4)
    out.append(f"- pages read {len(pages)}; url date {extract_bulletin_date(url)}")
    from harvester.bulletin_freshness import freshness_verdict_for_ok_result, pdf_date_before_harvest_week
    try:
        from harvester.fetcher import FetchResult
        verdict = freshness_verdict_for_ok_result(
            FetchResult(key="x", display_name="x", status="ok", url=url, file_path=path, file_type="pdf"), target)
        out.append(f"- harvest freshness verdict: {verdict}")
    except Exception as exc:  # proof helper only
        out.append(f"- harvest freshness verdict: EXC {type(exc).__name__}: {str(exc)[:200]}")
    out.append(f"- book check (pdf_date_before_harvest_week): {pdf_date_before_harvest_week(path, target)}")
    printed, way = saved_bulletin_issue_date(path, target=target, url=url)
    out.append(f"- printed issue date {printed} ({way or 'none'}); covers target Sunday: "
               f"{_issue_schedule_covers_target_sunday(path, target, printed or target)}")
    for i, page in enumerate(pages[:2]):
        out.append(f"- p{i + 1}: {' '.join(page.split())[:3000]}")
    return out


def pdftext_mode(text: str) -> int:
    """'mode: pdftext' — what is in this week's file (07/12/2026).

    Lines: a document URL, a recipe path (replayed over plain HTTP, no
    browser), or ``mcn:<church id>``. Prints size, hash, Last-Modified, the
    printed issue date the harvester reads and the first page's text.
    """
    import asyncio, tempfile
    from datetime import date as _d, timedelta as _td
    from harvester import replay as _rp
    m_t = re.search(r"^target:\s*(\d{4}-\d{2}-\d{2})\s*$", text, re.M)
    today = _d.today()
    target = _d.fromisoformat(m_t.group(1)) if m_t else today - _td(days=(today.weekday() + 1) % 7)
    print(f"pdftext target {target}")
    for line in [ln.strip() for ln in text.splitlines()]:
        if not (line.startswith(("http", "parishes/recipes/", "mcn:"))):
            continue
        print(f"### {line}")
        try:
            with tempfile.TemporaryDirectory() as td:
                dest = Path(td) / "out.pdf"
                url = line
                if line.startswith("mcn:"):
                    got = _rp._mcn_fetch_newsletter_url("https://mcn.live/Camera/x", int(line[4:]))
                    print(f"- MCN newsletter: {got}")
                    if not got:
                        continue
                    url = got[0]
                if line.startswith("parishes/recipes/"):
                    res = asyncio.run(_rp.replay_recipe(recipe_path=Path(line), dest=dest, browser=None,
                                                        target_url=None, target_date=target))
                    print(f"- replay -> {res[1]} {res[2]}")
                    url = str(res[1])
                    path = Path(res[0])
                else:
                    hit = _rp._fetch_bytes_with_retries(url, max_attempts=3, per_attempt_timeout_s=25.0,
                                                        total_budget_s=60.0)
                    if not hit:
                        print("- fetch failed")
                        continue
                    body, headers = hit
                    print(f"- type {headers.get('content-type')} last-modified {headers.get('last-modified')}")
                    dest.write_bytes(body)
                    path = dest
                print("\n".join(_describe_saved_file(path, target, url)))
        except Exception as exc:
            print(f"- EXC {type(exc).__name__}: {str(exc)[:300]}")
    return 0


def main() -> int:
    text = Path(sys.argv[1]).read_text()
    m_grep = re.search(r"^mode:\s*grep\s+(.+)$", text, re.M)
    if m_grep:
        pat = re.compile(m_grep.group(1).strip(), re.I)
        for url in [u.strip() for u in text.splitlines() if u.strip().startswith("http")]:
            body, _k, _f = probe.fetch(url, probe.MAX_HTML * 40)
            raw = (body or b"").decode("utf-8", "replace").replace("\\/", "/")
            hits = []
            for m in pat.finditer(raw):
                frag = re.sub(r"<[^>]+>", " ", raw[max(0, m.start() - 160): m.end() + 160])
                hits.append(re.sub(r"\s+", " ", frag).strip())
            print(f"### {url} — {len(hits)} matches")
            for h in hits[:400]:
                print(f"- {h}")
        return 0
    m_hgrep = re.search(r"^mode:\s*hgrep\s+(.+)$", text, re.M)
    if m_hgrep:
        # Like 'grep' but fetched with the harvester's own tolerant GET
        # (replay._fetch_bytes_with_retries) -- for sites probe.fetch gets 403 from.
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        from harvester import replay as _rp
        pat = re.compile(m_hgrep.group(1).strip(), re.I)
        for url in [u.strip() for u in text.splitlines() if u.strip().startswith("http")]:
            got = _rp._fetch_bytes_with_retries(url, max_attempts=3, per_attempt_timeout_s=25.0, total_budget_s=60.0)
            raw = (got[0] if got else b"").decode("utf-8", "replace").replace("\\/", "/")
            hits = []
            for m in pat.finditer(raw):
                frag = re.sub(r"<[^>]+>", " ", raw[max(0, m.start() - 160): m.end() + 160])
                hits.append(re.sub(r"\s+", " ", frag).strip())
            print(f"### {url} - {len(raw)} chars, {len(hits)} matches")
            for h in hits[:300]:
                print(f"- {h}")
        return 0
    m_hraw = re.search(r"^mode:\s*hraw\s+(.+)$", text, re.M)
    if m_hraw:
        # Like 'raw' (tags kept, prints the whole match) but fetched with the harvester's tolerant GET,
        # for sites probe.fetch cannot open (carrickonline.net, 08/12/2026).
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        from harvester import replay as _rp
        pat = re.compile(m_hraw.group(1).strip(), re.I | re.S)
        for url in [u.strip() for u in text.splitlines() if u.strip().startswith("http")]:
            got = _rp._fetch_bytes_with_retries(url, max_attempts=3, per_attempt_timeout_s=25.0, total_budget_s=60.0)
            raw = (got[0] if got else b"").decode("utf-8", "replace")
            hits = list(pat.finditer(raw))
            print(f"### {url} - {len(raw)} chars, {len(hits)} matches")
            for m in hits[:400]:
                print(f"---- @{m.start()}\n" + m.group(0)[:30000])
        return 0
    m_raw = re.search(r"^mode:\s*raw\s+(.+)$", text, re.M)
    if m_raw:
        # Raw HTML (tags kept) around each match — for working out a page's
        # markup, e.g. which element holds an accordion panel (07/12/2026).
        pat = re.compile(m_raw.group(1).strip(), re.I)
        for url in [u.strip() for u in text.splitlines() if u.strip().startswith("http")]:
            body, _k, _f = probe.fetch(url, probe.MAX_HTML * 40)
            raw = (body or b"").decode("utf-8", "replace")
            hits = list(pat.finditer(raw))
            print(f"### {url} — {len(raw)} chars, {len(hits)} matches")
            for m in hits[:12]:
                print("----\n" + raw[max(0, m.start() - 700): m.end() + 900])
        return 0
    if re.search(r"^mode:\s*json\s*$", text, re.M):
        for url in [u.strip() for u in text.splitlines() if u.strip().startswith("http")]:
            body, kind, _f = probe.fetch(url, probe.MAX_HTML * 10)
            print(f"### {url}\n- {(body or b'').decode('utf-8', 'replace')[:2500]}")
        return 0
    if re.search(r"^mode:\s*harvester-fetch\s*$", text, re.M):
        # The harvester's own plain-HTTP GET (replay._fetch_bytes_with_retries)
        # — shows why it fails where probe.fetch works (05/12/2026, Cong).
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        import urllib.request as _ur
        from harvester import replay as _rp
        for url in [u.strip() for u in text.splitlines() if u.strip().startswith("http")]:
            got = _rp._fetch_bytes_with_retries(url, max_attempts=3, per_attempt_timeout_s=15.0, total_budget_s=40.0)
            print(f"### {url}\n- harvester GET: {'%d bytes %s' % (len(got[0]), got[1].get('content-type')) if got else 'None'}")
            for ua in ("Mozilla/5.0", "curl/8.5.0", "ParishPress-BatchDiscovery/1.0 (+https://www.parishpress.ie/)",
                       "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"):
                try:
                    with _ur.urlopen(_ur.Request(url, headers={"User-Agent": ua}), timeout=15) as r:
                        b = r.read()
                        tail = repr(b[:300]) if r.status != 200 else ""
                        print(f"- urllib UA {ua[:25]}: {r.status} {len(b)} bytes {tail}")
                except Exception as exc:
                    print(f"- urllib UA {ua[:25]}: {type(exc).__name__} {str(exc)[:160]}")
        return 0
    if re.search(r"^mode:\s*wp-media\s*$", text, re.M):
        import json as _json
        for url in [u.strip() for u in text.splitlines() if u.strip().startswith("http")]:
            body, _k, _f = probe.fetch(url, probe.MAX_HTML * 40)
            try:
                items = _json.loads(body.decode("utf-8", "replace")) if body else []
            except ValueError:
                print(f"### {url}\n- not JSON ({len(body or b'')} bytes)")
                continue
            print(f"### {url} — {len(items)} items")
            for it in items if isinstance(items, list) else []:
                print(f"- {str(it.get('date',''))[:10]} {it.get('source_url','')}")
        return 0
    if re.search(r"^mode:\s*churchmedia-sweep\s*$", text, re.M):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import churchmedia_sweep
        return churchmedia_sweep.main()
    m_ids = re.search(r"^mode:\s*mcn-ids\s+([\d ]+)$", text, re.M)
    if m_ids:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import mcn_sweep
        sys.argv = ["mcn_sweep", "--ids", m_ids.group(1), "--out", "mcn-ids.json"]
        return mcn_sweep.main()
    m = re.search(r"^mode:\s*mcn-sweep\s+(\d+)\s+(\d+)\s*$", text, re.M)
    if m:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import mcn_sweep
        sys.argv = ["mcn_sweep", "--first", m.group(1), "--last", m.group(2), "--out", "mcn-sweep.json"]
        return mcn_sweep.main()
    if re.search(r"^mode:\s*docxtext\s*$", text, re.M):
        # What is inside a Word file: text of body, headers and text boxes, plus parish-name counts (08/12/2026).
        import io, zipfile
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        from harvester import replay as _rp
        for url in [u.strip() for u in text.splitlines() if u.strip().startswith("http")]:
            got = _rp._fetch_bytes_with_retries(url, max_attempts=3, per_attempt_timeout_s=25.0, total_budget_s=60.0)
            print(f"### {url}")
            if not got:
                print("- fetch failed")
                continue
            z = zipfile.ZipFile(io.BytesIO(got[0]))
            for name in sorted(n for n in z.namelist() if re.match(r"word/(document|header\d*|footer\d*)\.xml$", n)):
                xml = z.read(name).decode("utf-8", "replace")
                plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"</w:p>", " | ", xml))).strip()
                low = plain.lower()
                print(f"- {name}: {len(plain)} chars; milltown {low.count('milltown')}, listowel {low.count('listowel')}, listry {low.count('listry')}")
                print(f"  {plain[:1400]}")
        return 0
    if re.search(r"^mode:\s*pdftext\s*$", text, re.M):
        return pdftext_mode(text)
    if re.search(r"^mode:\s*replay\s*$", text, re.M):
        import asyncio, tempfile
        from datetime import date as _d
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        from harvester.replay import replay_recipe
        from harvester.fetcher import _is_real_pdf
        m_t = re.search(r"^target:\s*(\d{4}-\d{2}-\d{2})\s*$", text, re.M)
        today = _d.today()
        sunday = today - __import__("datetime").timedelta(days=(today.weekday() + 1) % 7)
        target = _d.fromisoformat(m_t.group(1)) if m_t else sunday  # default: this week's Sunday
        print(f"replay target {target}")
        for rel in [ln.strip() for ln in text.splitlines() if ln.strip().startswith("parishes/recipes/")]:
            with tempfile.TemporaryDirectory() as td:
                dest = Path(td) / "out.pdf"
                try:
                    got = asyncio.run(replay_recipe(recipe_path=Path(rel), dest=dest, browser=None,
                                                    target_url=None, target_date=target))
                    rp = Path(got[0])
                    size = rp.stat().st_size if rp.exists() else 0
                    print(f"### {rel}\n- replay -> {got[1]} {got[2]} {size:,} bytes (dest {dest.stat().st_size if dest.exists() else 0:,})")
                    print(f"- _is_real_pdf: {_is_real_pdf(rp, 'x')}; after check {rp.stat().st_size if rp.exists() else 0:,} bytes")
                except Exception as exc:
                    print(f"### {rel}\n- EXC {type(exc).__name__}: {str(exc)[:300]}")
        return 0
    if re.search(r"^mode:\s*scrape\s*$", text, re.M):
        lines = [u.strip() for u in text.splitlines() if u.strip().startswith("http")]
        print("\n".join(scrape_trace(u) for u in lines))
        return 0
    if re.search(r"^mode:\s*compare\s*$", text, re.M):
        urls = [u.strip() for u in text.splitlines() if u.strip().startswith("http")]
        print("\n".join(compare(u) for u in urls))
        return 0
    urls = [u.strip() for u in text.splitlines() if u.strip().startswith("http")]
    if re.search(r"^mode:\s*api-endpoints\s*$", text, re.M):
        for url in urls:
            body, _k, final = probe.fetch(url, probe.MAX_HTML * 10)
            html = body.decode("utf-8", "replace") if body else ""
            scripts = [urljoin(final or url, s_) for s_ in re.findall(r"""<script[^>]+src=["']([^"']+)""", html)]
            eps = set(re.findall(r"""/api/[A-Za-z0-9_/]+""", html))
            for js in scripts[:12]:
                jb, _k2, _f2 = probe.fetch(js, probe.MAX_HTML * 200)
                jt = jb.decode("utf-8", "replace") if jb else ""
                eps |= set(re.findall(r"""/api/[A-Za-z0-9_/]+""", jt))
                eps |= {"name:" + m for m in re.findall(r"""["'`/](get[A-Z][A-Za-z]{3,40}|search[A-Z][A-Za-z]{2,40}|list[A-Z][A-Za-z]{2,40})["'`?]""", jt)}
                eps |= {"host:" + m for m in re.findall(r"""https?://[a-z0-9.-]*churchmedia[a-z0-9.-]*""", jt)}
            print(f"### {url} — scripts {len(scripts)}")
            for e in sorted(eps):
                print(f"- {e}")
        return 0
    if re.search(r"^mode:\s*pages\s*$", text, re.M):
        for url in urls:
            body, _k, final = probe.fetch(url, probe.MAX_HTML * 40)
            html = body.decode("utf-8", "replace") if body else ""
            from urllib.parse import urlparse as _up
            host = _up(final or url).netloc
            found = sorted({urljoin(final or url, h) for h in re.findall(r"""(?:href|<loc>)=?["']?([^"'<> ]+)""", html)
                            if _up(urljoin(final or url, h)).netloc == host})
            print(f"### {url} — {len(html)} chars, {len(found)} same-site links")
            for u in found[:600]:
                print(f"- {u}")
        return 0
    if re.search(r"^mode:\s*links\s*$", text, re.M):
        with concurrent.futures.ThreadPoolExecutor(12) as pool:
            print("\n".join(pool.map(links, urls)))
        return 0
    print("| URL | old fetch | new fetch | bytes | final URL | time |\n|---|---|---|---|---|---|")
    with concurrent.futures.ThreadPoolExecutor(12) as pool:
        rows = list(pool.map(check, urls))
    print("\n".join(rows))
    print(f"\nOld fetch ok: {sum(r.split(' | ')[1] == 'ok' for r in rows)} of {len(rows)}; "
          f"new fetch ok: {sum(r.split(' | ')[2] == 'ok' for r in rows)} of {len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
