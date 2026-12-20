"""Offline tests for scripts/proof_report.py (fake fetch, no network)."""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import proof_report as pr  # noqa: E402

TARGET = date(2026, 12, 20)
HTML = "text/html; charset=utf-8"


def make_pdf(pages: int = 2, text: str = "") -> bytes:
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    for n in range(pages):
        if text and n == 0:
            c.setFont("Helvetica-Bold", 22)
            c.drawString(60, 780, text)
        c.drawString(60, 700, f"page {n + 1} of the weekly parish notices")
        c.showPage()
    c.save()
    return buf.getvalue()


class FakeWeb:
    def __init__(self, pages: dict):
        self.pages = pages
        self.calls: list[str] = []

    def __call__(self, url: str, max_bytes: int = 2_000_000):
        self.calls.append(url)
        hit = self.pages.get(url)
        if isinstance(hit, Exception):
            raise hit
        if hit is None:
            return 404, HTML, b"<html><title>Not found</title></html>", url
        status, ctype, body = hit[:3]
        final = hit[3] if len(hit) > 3 else url
        return status, ctype, body, final


def page(html: str):
    return 200, HTML, html.encode()


def pdf(blob: bytes):
    return 200, "application/pdf", blob


def render_from(web: FakeWeb):
    def render(url):
        status, _c, body, final = web(url)
        return {"status": status, "html": body.decode("utf-8", "ignore"), "final_url": final, "error": None}
    return render


def make_repo(tmp_path: Path, parishes: dict) -> Path:
    """parishes: key -> {site, status (extra status fields), recipe (dict), arrivals}"""
    repo = tmp_path / "repo"
    (repo / "parishes" / "recipes" / "dio").mkdir(parents=True)
    (repo / "Bulletins").mkdir()
    (repo / "docs" / "discovery").mkdir(parents=True)
    status, found, arrivals, failed = {}, {}, {}, []
    for key, spec in parishes.items():
        status[key] = {"display_name": spec.get("name", key.title()), "outcome": "failed", "url": spec.get("status_url", spec["site"]),
                       **spec.get("status", {})}
        found[key] = {"website": spec["site"]}
        if "recipe" in spec:
            (repo / "parishes" / "recipes" / "dio" / f"{key}.json").write_text(json.dumps(spec["recipe"]))
        arrivals[key] = {d: "x" for d in spec.get("arrivals", [])}
        failed.append({"parish": key, "display_name": spec.get("name", key), "url": spec["site"], "error": spec.get("error", "Recipe replay failed")})
    (repo / "parishes" / "parish_status.json").write_text(json.dumps({"parishes": status}))
    (repo / "parishes" / "found_websites.json").write_text(json.dumps({"parishes": found}))
    (repo / "parishes" / "arrival_log.json").write_text(json.dumps(arrivals))
    (repo / "Bulletins" / "report.json").write_text(json.dumps({"downloaded": [], "failed": failed, "skipped": [], "stale_rejected": []}))
    (repo / "docs" / "discovery" / "batch-bulletin-probes.json").write_text(json.dumps({"target_date": "2026-12-20", "rows": []}))
    return repo


def run_one(tmp_path, key, spec, web, render="auto"):
    repo = make_repo(tmp_path, {key: spec})
    ctx = pr.Context(repo, TARGET)
    ev = pr.prove_parish(key, ctx, tmp_path / "out", web, render if render != "auto" else render_from(web))
    return ev, ctx


def test_present_and_missed_kingscourt_like(tmp_path):
    site = "https://kingscourt.example/"
    blob = make_pdf(2, "Parish Bulletin 20th December 2026 - Fourth Sunday of Advent")
    web = FakeWeb({
        site: page('<a href="/parish-bulletin-20th-december-2026/">Parish Bulletin for 20th December 2026</a>'),
        site + "parish-bulletin-20th-december-2026/": page('<a href="/files/kc-bulletin.pdf">Download</a>'),
        site + "files/kc-bulletin.pdf": pdf(blob),
    })
    ev, _ = run_one(tmp_path, "kingscourt", {"site": site}, web)
    assert ev["verdict"] == "PRESENT"
    assert ev["missed"] is True
    assert ev["found"]["sha256"] == hashlib.sha256(blob).hexdigest()
    assert ev["found"]["date"] == "2026-12-20"
    assert ev["found"]["date_source"] == "printed_heading"
    assert {"M3", "M4"} & set(ev["found"]["found_by"])  # the article page was followed one click from the homepage
    assert any(w["reason"] == "harvest_error" for w in ev["why_not_taken"])


def test_present_but_page_limit_would_reject_borris_like(tmp_path):
    site = "https://borris.example/"
    blob = make_pdf(25)
    web = FakeWeb({
        site: page('<a href="/uploads/2026/12/Newsletter-20-12-2026.pdf">Newsletter 20/12/2026</a>'),
        site + "uploads/2026/12/Newsletter-20-12-2026.pdf": pdf(blob),
    })
    spec = {"site": site, "recipe": {"start_url": site, "max_bulletin_pages": 20, "steps": [{"action": "goto", "url": site}]},
            "error": "Too many pages: 25 pages (max 20)"}
    ev, _ = run_one(tmp_path, "borris", spec, web)
    assert ev["verdict"] == "PRESENT" and ev["missed"] is True
    cand = ev["candidates"][0]
    assert cand["pages"] == 25
    assert cand["page_limit"]["limit"] == 20
    assert cand["page_limit"]["would_reject"] is True
    assert any(w["reason"] == "page_limit" and "page limit 20" in w["plain"] for w in ev["why_not_taken"])


def test_absent_when_only_last_weeks_file_and_all_clean(tmp_path):
    site = "https://howth.example/"
    web = FakeWeb({site: page('<a href="/u/Newsletter-13-12-2026.pdf">Newsletter 13/12/2026</a>'),
                   site + "u/Newsletter-13-12-2026.pdf": pdf(make_pdf(2))})
    ev, _ = run_one(tmp_path, "howth", {"site": site}, web)
    assert ev["verdict"] == "ABSENT", ev.get("failing_steps")
    assert ev["newest_date_seen"] == "2026-12-13"
    assert ev["links_examined"] >= 1
    assert any(s["method"] == "M5_wordpress_media" and s["error"] is None and s.get("applicable") is False for s in ev["steps"])
    assert any(n["reason"].startswith("dated") or "outside" in n["reason"] for n in ev["not_downloaded"])


def test_unproven_when_a_start_page_returns_403(tmp_path):
    site = "https://x.example/"
    web = FakeWeb({site: page("<html>nothing</html>"), "https://x.example/old-page": (403, HTML, b"Forbidden")})
    spec = {"site": site, "status_url": "https://x.example/old-page"}
    ev, _ = run_one(tmp_path, "x", spec, web)
    assert ev["verdict"] == "UNPROVEN"
    assert any(f["error"] == "403" for f in ev["failing_steps"])


def test_unproven_when_playwright_unavailable(tmp_path):
    site = "https://y.example/"
    web = FakeWeb({site: page("<html>nothing</html>")})
    ev, _ = run_one(tmp_path, "y", {"site": site}, web, render=None)
    assert ev["verdict"] == "UNPROVEN"
    assert any(s["method"] == "unavailable" and s["error"] == "unavailable" for s in ev["steps"])
    # ...but with a browser the same site is proved absent
    ev2, _ = run_one(tmp_path / "b", "y", {"site": site}, web)
    assert ev2["verdict"] == "ABSENT"


def test_timeout_is_unproven_not_absent(tmp_path):
    site = "https://slow.example/"
    web = FakeWeb({site: TimeoutError("timed out")})
    ev, _ = run_one(tmp_path, "slow", {"site": site}, web)
    assert ev["verdict"] == "UNPROVEN"
    assert any(f["error"] == "timeout" for f in ev["failing_steps"])


def test_present_proved_even_without_browser(tmp_path):
    site = "https://z.example/"
    web = FakeWeb({site: page('<a href="/b/Bulletin-20-12-2026.pdf">Bulletin 20/12/2026</a>'), site + "b/Bulletin-20-12-2026.pdf": pdf(make_pdf(2))})
    ev, _ = run_one(tmp_path, "z", {"site": site, "status": {"outcome": "ok", "bulletin_date": "2026-12-20"}}, web, render=None)
    assert ev["verdict"] == "PRESENT"
    assert ev["missed"] is False
    assert ev["found"]["date_source"] == "label"


def test_shared_sha_detected_and_not_rejected(tmp_path):
    blob = make_pdf(2)
    sha = hashlib.sha256(blob).hexdigest()
    sites = {"a": "https://a.example/", "b": "https://b.example/"}
    pages = {}
    for k, s in sites.items():
        pages[s] = page('<a href="/n/Bulletin-20-12-2026.pdf">Bulletin 20/12/2026</a>')
        pages[s + "n/Bulletin-20-12-2026.pdf"] = pdf(blob)
    repo = make_repo(tmp_path, {"a": {"site": sites["a"]}, "b": {"site": sites["b"], "status": {"last_pdf_sha256": sha}}})
    ctx = pr.Context(repo, TARGET)
    web = FakeWeb(pages)
    summary = pr.run_all(["a", "b"], ctx, tmp_path / "out", web, render=render_from(web), workers=1)
    ev_a = json.loads((tmp_path / "out" / "a" / "evidence.json").read_text())
    shared = ev_a["candidates"][0]["shared_with"]
    assert {s["key"] for s in shared} == {"b"}
    assert ev_a["verdict"] == "PRESENT" and ev_a["candidates"][0]["proved"] is True
    assert summary["counts"]["PRESENT"] == 2


def test_outputs_pages_resume_and_summary_text(tmp_path):
    good = "https://good.example/"
    bad = "https://bad.example/"
    web = FakeWeb({good: page('<a href="/n/Bulletin-20-12-2026.pdf">Bulletin 20/12/2026</a>'), good + "n/Bulletin-20-12-2026.pdf": pdf(make_pdf(2)),
                   bad: (403, HTML, b"nope")})
    repo = make_repo(tmp_path, {"good": {"site": good, "arrivals": ["2026-11-22", "2026-11-29"]},
                                "bad": {"site": bad, "name": "Bad Parish", "arrivals": ["2026-11-22", "2026-11-29", "2026-12-06"]}})
    ctx = pr.Context(repo, TARGET)
    out = tmp_path / "out"
    pr.run_all(["good", "bad"], ctx, out, web, render=render_from(web), workers=2)
    for key in ("good", "bad"):
        assert (out / key / "evidence.json").exists()
        assert (out / key / "why.md").exists()
    saved = list((out / "good" / "pages").glob("*.html.gz"))
    assert saved and b"Bulletin" in gzip.open(saved[0]).read()
    ev = json.loads((out / "good" / "evidence.json").read_text())
    for s in ev["steps"]:
        assert {"step_no", "method", "url", "http_status", "content_type", "bytes", "sha256", "final_url", "error", "title", "seconds"} <= set(s)
    md = (out / "summary.md").read_text()
    assert "ABSENT" not in md
    bad_line = next(l for l in md.splitlines() if l.startswith("| Bad Parish"))
    assert "COULD NOT PROVE" in bad_line and "NOT ON SITE" not in bad_line
    assert "REGULAR-NOW-MISSING" in md and "Bad Parish" in md.split("## MISSED")[0]
    assert "20/12/2026" in md
    # resume: nothing is fetched again
    before = len(web.calls)
    pr.run_all(["good", "bad"], ctx, out, web, render=render_from(web), workers=2)
    assert len(web.calls) == before


def test_fuzzy_parish_lookup(tmp_path):
    repo = make_repo(tmp_path, {"dunfanaghy": {"site": "https://d.example/", "name": "Dunfanaghy"}, "dungloe": {"site": "https://g.example/", "name": "Dungloe"}})
    ctx = pr.Context(repo, TARGET)
    assert pr.find_parish("Dun Fanahy", ctx)[0][1] == "dunfanaghy"
    assert pr.find_parish("dunfanaghy", ctx)[0][0] == 1.0


def test_tool_writes_only_into_out_dir(tmp_path):
    site = "https://q.example/"
    web = FakeWeb({site: page("<html></html>")})
    repo = make_repo(tmp_path, {"q": {"site": site}})
    before = {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()}
    pr.run_all(["q"], pr.Context(repo, TARGET), tmp_path / "out", web, render=None, workers=1)
    after = {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()}
    assert before == after
