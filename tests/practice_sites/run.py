#!/usr/bin/env python3
"""Run the real harvest against the practice websites, with no network, and print a scoreboard.

    python tests/practice_sites/run.py                 all scenarios
    python tests/practice_sites/run.py pdf-link ...    some of them

Needs Linux and root (unshare): the run has only the loopback network, so it cannot reach a real website or reader.
Two ways in are tried for each site, as in main.py:
  recipe        the parish's trained instructions, then the last look if they bring nothing
  website only  no instructions: the last look alone, knowing only the parish's website
"""
from __future__ import annotations

import asyncio
import fcntl
import json
import os
import shutil
import socket
import ssl
import struct
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
MODES = ("recipe", "website only")


def go_offline(argv: list[str]) -> None:
    """Start again inside an empty network and a private /etc/hosts, without keys or proxies."""
    env = {k: v for k, v in os.environ.items() if not any(w in k.upper() for w in ("PROXY", "KEY", "TOKEN", "SECRET"))}
    env["PRACTICE_OFFLINE"] = "1"
    if not shutil.which("unshare") or os.geteuid() != 0:
        sys.exit("The practice run needs Linux root and 'unshare', so that it cannot reach the internet.")
    os.execvpe("unshare", ["unshare", "-n", "-m", sys.executable, str(HERE / "run.py"), *argv], env)


def host_of(site) -> str:
    return f"{site.name}.practice.test"


def set_up_network(sites, tmp: Path) -> None:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)  # bring loopback up: SIOCSIFFLAGS, IFF_UP|IFF_RUNNING
    fcntl.ioctl(sock, 0x8914, struct.pack("16sH14s", b"lo", 0x41, b""))
    sock.close()
    hosts = tmp / "hosts"
    hosts.write_text("127.0.0.1 localhost\n" + "".join(f"127.0.0.1 {host_of(s)} www.{host_of(s)}\n" for s in sites))
    subprocess.run(["mount", "--bind", str(hosts), "/etc/hosts"], check=True)


def find_browser() -> None:
    """If the installed Chromium is a different build from the one this Playwright wants, launch the installed one."""
    from playwright.async_api import BrowserType

    found = sorted(Path(os.environ.get("PLAYWRIGHT_BROWSERS_PATH") or Path.home() / ".cache/ms-playwright").glob("chromium-*/chrome-linux*/chrome"))
    launch = BrowserType.launch

    async def installed(self, *a, **kw):
        try:
            return await launch(self, *a, **kw)
        except Exception as exc:
            if "Executable doesn't exist" not in str(exc) or not found:
                raise
            return await launch(self, *a, **{**kw, "executable_path": str(found[-1])})

    BrowserType.launch = installed


def serve(sites, tmp: Path) -> list[tuple[str, str, str]]:
    by_host = {host_of(s): s for s in sites}
    log: list[tuple[str, str, str]] = []  # (host, path, user agent)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self, send=True):
            host = (self.headers.get("Host") or "").split(":")[0].removeprefix("www.")
            path = self.path.split("?")[0]
            site = by_host.get(host)
            log.append((host, self.path, self.headers.get("User-Agent", "")))
            route = site and (site.routes.get(path) or site.catch_all)
            status, kind, body, extra, delay = (*route, *({}, 0)[len(route) - 3:]) if route else (404, "text/html", "<h1>404</h1>", {}, 0)
            body = body.encode() if isinstance(body, str) else body
            time.sleep(delay)
            try:
                self.send_response(status)
                for key, value in {"Content-Type": kind, "Content-Length": str(len(body)), **extra}.items():
                    self.send_header(key, value)
                self.end_headers()
                if send:
                    self.wfile.write(body)
            except OSError:
                pass

        def do_HEAD(self):
            self.do_GET(send=False)

    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "2", "-subj", "/CN=wrong.example",
                    "-keyout", str(tmp / "key.pem"), "-out", str(tmp / "cert.pem")], check=True, capture_output=True)
    for port in (80, 443):
        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        server.handle_error = lambda *a: None
        server.daemon_threads = True
        if port == 443:
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.load_cert_chain(tmp / "cert.pem", tmp / "key.pem")
            server.socket = context.wrap_socket(server.socket, server_side=True, do_handshake_on_connect=False)
        threading.Thread(target=server.serve_forever, daemon=True).start()
    return log


def words_of(path: Path) -> str:
    import pymupdf
    import pytesseract
    from PIL import Image

    out = []
    with pymupdf.open(path) as doc:
        for page in doc:
            text = page.get_text()
            if page.get_images() or len(text.split()) < 20:
                pix = page.get_pixmap(dpi=150)
                text += pytesseract.image_to_string(Image.frombytes("RGB", (pix.width, pix.height), pix.samples))
            out.append(text)
    return "\n".join(out)


def harvest(site, mode: str, tmp: Path) -> tuple[object, str]:
    """main.py's order: the recipes, refuse_other_documents, last_look, the freshness gate."""
    from harvester import config, fetcher, keep_this_week, last_look, site_discovery
    from harvester.bulletin_freshness import safety_net_verdict

    work = tmp / f"{site.name}-{mode.split()[0]}"
    parishes, raw = work / "parishes", work / "raw"
    (parishes / "recipes" / "practice").mkdir(parents=True)
    raw.mkdir()
    base = f"{'https' if site.https else 'http'}://{host_of(site)}"
    start = base + site.start
    key = site.name.replace("-", "") + mode.split()[0]
    entry = fetcher.ParishEntry(key=key, display_name=site.parish, pattern="html_link" if site.steps[0]["action"] == "print_to_pdf" else "F",
                                content_type="html_link" if site.steps[0]["action"] == "print_to_pdf" else "pdf", example_url=start, bulletin_page=start)
    if mode == "recipe":
        steps = [{k: (start if v == "{start}" else v) for k, v in step.items()} for step in site.steps]
        recipe = {"parish_key": key, "display_name": site.parish, "diocese": "practice", "start_url": start, "steps": steps, "version": 1}
        (parishes / "recipes" / "practice" / f"{key}.json").write_text(json.dumps(recipe))

    for module in (config, fetcher):
        module.PARISHES_DIR = parishes
    last_look.trails = lambda *a: {}
    site_discovery.found_website_for = lambda k, *a: base + "/"
    keep_this_week.PUBLISHED_PARISH_PDFS = work / "published"
    status = work / "status.json"
    status.write_text('{"parishes": []}')

    if mode == "recipe":
        results = asyncio.run(fetcher.fetch_all([entry], raw, site.target))
        keep_this_week.refuse_other_documents(results, site.target)
    else:
        results = [fetcher.FetchResult(key=key, display_name=site.parish, status="error", url=start, error="no instructions")]
    first = results[0]
    how = first.status + (f" ({first.error[:110]})" if first.error and mode == "recipe" else "")

    def print_pages(jobs):
        return asyncio.run(fetcher.print_newsletter_pages(jobs, site.target))

    took = last_look.last_look(results, [entry], site.target, raw, print_pages=print_pages, minutes=8,
                               published_root=work / "published", status_path=status)
    result = results[0]
    if took:
        how = f"last look: {took[key][:110]}"
    verdict = result.status == "ok" and safety_net_verdict(result, site.target)
    if verdict and verdict.status == "stale":
        return None, f"held back as old; {how}"
    if result.status != "ok" or result.is_stale or not result.file_path or not Path(result.file_path).is_file():
        return None, how
    return result, how


def judge(site, result) -> str:
    from scenarios import GOOD, MENU, OLD, OTHER

    if not result:
        return "nothing"
    text = words_of(Path(result.file_path)).lower()
    names = [name for mark, name in ((GOOD, "right paper"), (OLD, "LAST WEEK'S paper"), (OTHER, "WRONG document")) if mark.lower() in text]
    got = " + ".join(names) or "something else (not a newsletter of ours)"
    if MENU.lower() in text:
        got += " WITH the side menus"
    if any(word.lower() not in text for word in site.must):
        got += ", page 2 MISSING"
    return got


def one(name: str, mode: str, tmp: Path) -> None:
    """One scenario, one way in, in its own process so that nothing remembered from one site reaches another."""
    sys.path[:0] = [str(HERE), str(REPO)]
    from scenarios import build

    site = next(s for s in build() if s.name == name)
    find_browser()
    try:
        result, how = harvest(site, mode, tmp)
        got = judge(site, result)
    except Exception as exc:  # noqa: BLE001 - one broken scenario is a result, not the end of the run
        got, how = f"CRASH {type(exc).__name__}: {exc}"[:200], ""
    (tmp / f"{name}.{mode[0]}.json").write_text(json.dumps({"got": got, "how": how}))


def run_all(names: list[str]) -> int:
    sys.path[:0] = [str(HERE), str(REPO)]
    from scenarios import build

    sites = [s for s in build() if not names or s.name in names]
    tmp = Path(tempfile.mkdtemp(prefix="practice-"))
    set_up_network(sites, tmp)
    log = serve(sites, tmp)

    def run(job):
        site, mode = job
        began = time.monotonic()
        # The two ways in share a website, so they run one after the other; different websites run side by side.
        with open(tmp / f"{site.name}.{mode[0]}.log", "w") as out:
            before = len(log)
            try:
                subprocess.run([sys.executable, str(HERE / "run.py"), "--one", site.name, mode, str(tmp)], stdout=out, stderr=out, timeout=1500)
            except subprocess.TimeoutExpired:
                pass
        asked = [r for r in log[before:] if r[0] == host_of(site) and r[1] != "/favicon.ico"]
        saved = tmp / f"{site.name}.{mode[0]}.json"
        answer = json.loads(saved.read_text()) if saved.exists() else {"got": "gave no answer in 25 minutes", "how": ""}
        got, passed = answer["got"], answer["got"] == ("right paper" if site.want == "paper" else "nothing")
        if site.catch_all and site.want == "nothing":
            got += f"; website asked {len(asked)}x"
            passed = passed and len(asked) <= 1
        row = {"scenario": site.name, "way": mode, "what": site.what, "expected": "right paper" if site.want == "paper" else "nothing",
               "got": got, "pass": passed, "how": answer["how"], "seconds": round(time.monotonic() - began), "requests": len(asked),
               "asked": [r[1][:90] for r in asked][:20], "agents": sorted({r[2][:60] for r in asked})}
        rescued = " (only thanks to the last look)" if mode == "recipe" and passed and row["how"].startswith("last look") else ""
        print(f"{'PASS' if passed else 'FAIL'}  {site.name:26} {mode:13} expected {row['expected']:11}  got {got}{rescued}  [{row['seconds']}s]", flush=True)
        return row

    with ThreadPoolExecutor(8) as pool:
        rows = [row for pair in pool.map(lambda site: [run((site, mode)) for mode in MODES], sites) for row in pair]
    out = Path(os.environ.get("PRACTICE_RESULTS") or tmp / "results.json")
    out.write_text(json.dumps(rows, indent=1))
    print(f"\n{sum(r['pass'] for r in rows)} of {len(rows)} passed. Details: {out}  Logs: {tmp}")
    return 0 if all(r["pass"] for r in rows) else 1


if __name__ == "__main__":
    if os.environ.get("PRACTICE_OFFLINE") != "1":
        go_offline(sys.argv[1:])
    if sys.argv[1:2] == ["--one"]:
        one(sys.argv[2], sys.argv[3], Path(sys.argv[4]))
    else:
        sys.exit(run_all(sys.argv[1:]))
