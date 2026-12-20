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


def make_pdf(pages: int = 2, text: "str | list" = "", scan: bool = False) -> bytes:
    """scan=True makes a text-less PDF (only a drawn box), like a photographed bulletin."""
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    for n in range(pages):
        if scan:
            c.rect(50, 50, 400, 600, fill=1)
        else:
            if text and n == 0:
                for i, line in enumerate([text] if isinstance(text, str) else text):
                    c.setFont("Helvetica-Bold", 22) if i == 0 else c.setFont("Helvetica", 12)
                    c.drawString(60, 780 - 30 * i, line)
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
        return status, ctype, body[:max_bytes], final


FILLER = ("<p>Welcome to our parish. Mass times, confessions, baptisms, weddings, the parish office, contact details, "
          "the pastoral council, the school, the graveyard committee and many other notices are listed on these pages. "
          "Please check back every week for the latest news from the parish community.</p>")


def page(html: str):
    """A normal-looking parish page: real text plus the given links."""
    if "<html" in html.lower():
        return 200, HTML, html.encode()
    return 200, HTML, f"<html><head><title>Parish</title></head><body>{FILLER}{html}<a href='/contact/'>Contact</a></body></html>".encode()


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
    (repo / "parishes" / "parish_status.json").write_text(json.dumps({"target_date": "2026-12-20", "parishes": status}))
    (repo / "parishes" / "found_websites.json").write_text(json.dumps({"parishes": found}))
    (repo / "parishes" / "arrival_log.json").write_text(json.dumps(arrivals))
    (repo / "Bulletins" / "report.json").write_text(json.dumps({"target_date": "2026-12-20", "downloaded": [], "failed": failed, "skipped": [], "stale_rejected": []}))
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
    blob = make_pdf(25, scan=True)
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
    old = next(c for c in ev["candidates"] if "13-12-2026" in c["url"])
    assert old["proved"] is False and old["rejected_reason"] == "dated_outside_window"


def test_unproven_when_a_start_page_returns_403(tmp_path):
    site = "https://x.example/"
    web = FakeWeb({site: page(""), "https://x.example/old-page": (403, HTML, b"Forbidden")})
    spec = {"site": site, "status_url": "https://x.example/old-page"}
    ev, _ = run_one(tmp_path, "x", spec, web)
    assert ev["verdict"] == "UNPROVEN"
    assert any(f["error"] == "403" for f in ev["failing_steps"])


def test_unproven_when_playwright_unavailable(tmp_path):
    site = "https://y.example/"
    web = FakeWeb({site: page("")})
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
    web = FakeWeb({site: page('<a href="/b/Bulletin-20-12-2026.pdf">Bulletin 20/12/2026</a>'), site + "b/Bulletin-20-12-2026.pdf": pdf(make_pdf(2, "Parish Bulletin 20th December 2026"))})
    ev, _ = run_one(tmp_path, "z", {"site": site, "status": {"outcome": "ok", "bulletin_date": "2026-12-20"}}, web, render=None)
    assert ev["verdict"] == "PRESENT"
    assert ev["missed"] is False
    assert ev["found"]["date_source"] == "label"


def test_shared_sha_detected_and_not_rejected(tmp_path):
    blob = make_pdf(2, "Parish Bulletin 20th December 2026")
    sha = hashlib.sha256(blob).hexdigest()
    sites = {"a": "https://a.example/", "b": "https://b.example/"}
    pages = {}
    for k, s in sites.items():
        pages[s] = page('<a href="/n/Bulletin-20-12-2026.pdf">Bulletin 20/12/2026</a>')
        pages[s + "n/Bulletin-20-12-2026.pdf"] = pdf(blob)
    repo = make_repo(tmp_path, {"a": {"site": sites["a"]}, "b": {"site": sites["b"], "status": {"last_pdf_sha256": sha}}})
    ctx = pr.Context(repo, TARGET)
    web = FakeWeb(pages)
    summary = pr.run_all(["a", "b"], ctx, tmp_path / "out", web, render=render_from(web), workers=1, min_delay=0)
    ev_a = json.loads((tmp_path / "out" / "a" / "evidence.json").read_text())
    shared = ev_a["candidates"][0]["shared_with"]
    assert {s["key"] for s in shared} == {"b"}
    assert ev_a["verdict"] == "PRESENT" and ev_a["candidates"][0]["proved"] is True
    assert summary["counts"]["PRESENT"] == 2


def test_outputs_pages_resume_and_summary_text(tmp_path):
    good = "https://good.example/"
    bad = "https://bad.example/"
    web = FakeWeb({good: page('<a href="/n/Bulletin-20-12-2026.pdf">Bulletin 20/12/2026</a>'), good + "n/Bulletin-20-12-2026.pdf": pdf(make_pdf(2, "Parish Bulletin 20th December 2026")),
                   bad: (403, HTML, b"nope")})
    repo = make_repo(tmp_path, {"good": {"site": good, "arrivals": ["2026-11-22", "2026-11-29"]},
                                "bad": {"site": bad, "name": "Bad Parish", "arrivals": ["2026-11-22", "2026-11-29", "2026-12-06"]}})
    ctx = pr.Context(repo, TARGET)
    out = tmp_path / "out"
    pr.run_all(["good", "bad"], ctx, out, web, render=render_from(web), workers=2, min_delay=0)
    for key in ("good", "bad"):
        assert (out / key / "evidence.json").exists()
        assert (out / key / "why.md").exists()
    saved = list((out / "good" / "pages").glob("*.html.gz"))
    assert saved and any(b"Bulletin" in gzip.open(f).read() for f in saved)
    ev = json.loads((out / "good" / "evidence.json").read_text())
    for s in ev["steps"]:
        assert {"step_no", "method", "url", "http_status", "content_type", "bytes", "sha256", "final_url", "error", "title", "seconds"} <= set(s)
    md = (out / "summary.md").read_text()
    assert "ABSENT" not in md
    bad_line = next(l for l in md.splitlines() if l.startswith("| Bad Parish"))
    assert "COULD NOT PROVE" in bad_line and "NOT ON SITE" not in bad_line
    assert "REGULAR-NOW-MISSING" in md and "Bad Parish" in md.split("## MISSED")[0]
    assert "20/12/2026" in md
    # resume: a proved parish is reused, an UNPROVEN one is retried
    before = len(web.calls)
    pr.run_all(["good", "bad"], ctx, out, web, render=render_from(web), workers=2, min_delay=0)
    new_calls = web.calls[before:]
    assert new_calls and all("bad.example" in u for u in new_calls)


def test_fuzzy_parish_lookup(tmp_path):
    repo = make_repo(tmp_path, {"dunfanaghy": {"site": "https://d.example/", "name": "Dunfanaghy"}, "dungloe": {"site": "https://g.example/", "name": "Dungloe"}})
    ctx = pr.Context(repo, TARGET)
    assert pr.find_parish("Dun Fanahy", ctx)[0][1] == "dunfanaghy"
    assert pr.find_parish("dunfanaghy", ctx)[0][0] == 1.0


def test_tool_writes_only_into_out_dir(tmp_path):
    site = "https://q.example/"
    web = FakeWeb({site: page("")})
    repo = make_repo(tmp_path, {"q": {"site": site}})
    before = {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()}
    pr.run_all(["q"], pr.Context(repo, TARGET), tmp_path / "out", web, render=None, workers=1, min_delay=0)
    after = {p: p.read_bytes() for p in repo.rglob("*") if p.is_file()}
    assert before == after


# ---------------------------------------------------------------------------
# Review fixes: A (false ABSENT), B (wrong-week PRESENT), C (scale), D (safety)
# ---------------------------------------------------------------------------

def failing_errors(ev):
    return {f["error"] for f in ev.get("failing_steps", [])}


def clean_site(site, extra=""):
    return FakeWeb({site: page(extra)})


def test_A1_js_shell_cookie_wall_and_block_pages_are_unproven(tmp_path):
    for n, html in enumerate([
        '<html><head><title>Parish</title></head><body><div id="root"></div><script src="/app.js"></script></body></html>',
        "<html><body><h1>Access Denied</h1><p>You have been blocked from this site.</p></body></html>",
        "<html><body><p>Please enable JavaScript and cookies to continue</p></body></html>",
    ]):
        site = f"https://shell{n}.example/"
        web = FakeWeb({site: (200, HTML, html.encode())})
        ev, _ = run_one(tmp_path / str(n), "shell", {"site": site}, web)
        assert ev["verdict"] == "UNPROVEN"
        assert failing_errors(ev) & {"js_shell", "challenge"}, html


def test_A1_rendered_page_that_is_still_a_shell_is_unproven(tmp_path):
    site = "https://r.example/"
    web = FakeWeb({site: page("")})
    shell = lambda url: {"status": 200, "html": '<html><body><div id="root"></div></body></html>', "final_url": url, "error": None}  # noqa: E731
    ev, _ = run_one(tmp_path, "r", {"site": site}, web, render=shell)
    assert ev["verdict"] == "UNPROVEN"
    assert any(s["method"] == "M7_playwright" and s["error"] == "js_shell" for s in ev["steps"])


def test_A2_odd_2xx_and_unfollowed_3xx_block(tmp_path):
    for n, status in enumerate((202, 206, 301)):
        site = f"https://odd{n}.example/"
        web = FakeWeb({site: (status, HTML, page("")[2])})
        ev, _ = run_one(tmp_path / str(n), "odd", {"site": site}, web)
        assert ev["verdict"] == "UNPROVEN"
        assert failing_errors(ev) & {f"http_{status}", "redirect_unfollowed"}


def test_A3_redirect_to_other_host_blocks_unless_known_host(tmp_path):
    site = "https://old.example/"
    web = FakeWeb({site: (200, HTML, page("")[2], "https://parked-domains.example/for-sale")})
    ev, _ = run_one(tmp_path, "old", {"site": site}, web)
    assert ev["verdict"] == "UNPROVEN" and "redirect_other_host" in failing_errors(ev)
    step = next(s for s in ev["steps"] if s["error"] == "redirect_other_host")
    assert step["redirected_to_other_host"] is True
    # www / https upgrade on the same site is fine
    web2 = FakeWeb({site: (200, HTML, page("")[2], "https://www.old.example/")})
    ev2, _ = run_one(tmp_path / "b", "old", {"site": site}, web2)
    assert "redirect_other_host" not in failing_errors(ev2)


def test_A4_truncated_wordpress_json_and_sitemap_block(tmp_path):
    site = "https://wp.example/"
    big_json = b"[" + b'{"source_url": "https://wp.example/a.pdf", "title": {"rendered": "x"}},' * 8000
    huge_xml = b"<urlset>" + b"<loc>https://wp.example/some-page/</loc>" * 60000
    web = FakeWeb({site: page(""),
                   sd_media(site, "newsletter"): (200, "application/json", big_json),
                   site + "sitemap.xml": (200, "application/xml", huge_xml)})
    ev, _ = run_one(tmp_path, "wp", {"site": site}, web)
    assert ev["verdict"] == "UNPROVEN"
    methods = {f["method"] for f in ev["failing_steps"] if f["error"] == "truncated"}
    assert {"M5_wordpress_media", "M6_sitemap_feed"} <= methods


def sd_media(site, word):
    return pr.sd.wordpress_media_url(site, word)


def test_A4_sitemap_index_followed_and_capped(tmp_path):
    site = "https://idx.example/"
    subs = [f"{site}wp-sitemap-posts-post-{i}.xml" for i in range(1, 8)] + [f"{site}wp-sitemap-taxonomies-category-1.xml"]
    index = "<sitemapindex>" + "".join(f"<sitemap><loc>{u}</loc></sitemap>" for u in subs) + "</sitemapindex>"
    pages = {site: page(""), site + "wp-sitemap.xml": (200, "application/xml", index.encode())}
    for u in subs:
        pages[u] = (200, "application/xml", f"<urlset><url><loc>{site}old-post/</loc></url></urlset>".encode())
    web = FakeWeb(pages)
    ev, _ = run_one(tmp_path, "idx", {"site": site}, web)
    followed = [s for s in ev["steps"] if s["method"] == "M6_sitemap_feed" and "posts-post" in (s["url"] or "")]
    assert len(followed) == pr.MAX_SUBSITEMAPS
    assert not any("taxonomies" in (s["url"] or "") for s in ev["steps"])
    assert ev["verdict"] == "UNPROVEN"
    assert any(f["method"] == "cap_reached" and "2 of 7" in f["note"] for f in ev["failing_steps"])


def test_A5_silent_caps_are_recorded_and_block(tmp_path):
    site = "https://many.example/"
    links = "".join(f'<a href="/newsletter-archive-{i}/">Newsletter archive {i}</a>' for i in range(pr.MAX_BULLETIN_PAGES_FOLLOWED + 2))
    pages = {site: page(links)}
    for i in range(pr.MAX_BULLETIN_PAGES_FOLLOWED + 2):
        pages[f"{site}newsletter-archive-{i}/"] = page("")
    ev, _ = run_one(tmp_path, "many", {"site": site}, FakeWeb(pages))
    assert ev["verdict"] == "UNPROVEN"
    cap = next(f for f in ev["failing_steps"] if f["method"] == "cap_reached")
    assert "2 of 14" in cap["note"] and "M3_bulletin_page" in cap["note"]


def test_A6_404_on_followed_bulletin_page_blocks(tmp_path):
    site = "https://gone.example/"
    web = FakeWeb({site: page('<a href="/newsletter/">Parish Newsletter</a>')})   # /newsletter/ is not defined => 404
    ev, _ = run_one(tmp_path, "gone", {"site": site}, web)
    assert ev["verdict"] == "UNPROVEN"
    assert any(f["method"] == "M3_bulletin_page" and f["error"] == "404" for f in ev["failing_steps"])


def test_A7_undated_unreadable_pdf_and_undated_docx_block(tmp_path):
    site = "https://undated.example/"
    web = FakeWeb({site: page('<a href="/files/parish-newsletter.pdf">This week</a><a href="/files/news.docx">Parish newsletter</a>'),
                   site + "files/parish-newsletter.pdf": pdf(make_pdf(2, scan=True)),
                   site + "files/news.docx": (200, "application/vnd.openxmlformats-officedocument.wordprocessingml.document", b"PK\x03\x04docx")})
    ev, _ = run_one(tmp_path, "undated", {"site": site}, web)
    assert ev["verdict"] == "UNPROVEN"
    assert any("image-only PDF" in (c["problem"] or "") for c in ev["candidates"])
    assert "could_not_date" in failing_errors(ev)
    assert any("image-only" in f for f in ev["problem_flags"])


def one_pdf_site(tmp_path, label, name, blob, status_extra=None, key="p"):
    site = f"https://{key}.example/"
    web = FakeWeb({site: page(f'<a href="/f/{name}">{label}</a>'), site + f"f/{name}": pdf(blob)})
    spec = {"site": site}
    if status_extra:
        spec["status"] = status_extra
    return run_one(tmp_path, key, spec, web)[0]


def test_B1_label_in_window_but_heading_says_last_week_is_unproven(tmp_path):
    ev = one_pdf_site(tmp_path, "Bulletin 20/12/2026", "Bulletin-20-12-2026.pdf", make_pdf(2, "Parish Bulletin 13th December 2026"))
    assert ev["verdict"] == "UNPROVEN"
    cand = ev["candidates"][0]
    assert cand["rejected_reason"] == "label_and_printed_date_disagree" and cand["proved"] is False
    assert "20/12/2026" in cand["problem"] and "13/12/2026" in cand["problem"]
    assert any("label_and_printed_date_disagree" in f for f in ev["problem_flags"])


def test_B1_last_weeks_label_on_a_current_file_is_not_a_simple_typo(tmp_path):
    ev = one_pdf_site(tmp_path, "Bulletin 13/12/2026", "Bulletin-13-12-2026.pdf", make_pdf(2, "Parish Bulletin 20th December 2026"))
    assert ev["verdict"] == "UNPROVEN"
    cand = ev["candidates"][0]
    assert cand["rejected_reason"] == "date_typo_unconfirmed" and "do not share a day" in cand["problem"]


def test_B1_wrong_month_typo_sharing_the_day_is_present_with_flag(tmp_path):
    ev = one_pdf_site(tmp_path, "Bulletin 20/11/2026", "Bulletin-20-11-2026.pdf", make_pdf(2, "Parish Bulletin 20th December 2026"))
    assert ev["verdict"] == "PRESENT"
    assert ev["found"]["date_typo_on_label"] is True and ev["found"]["date"] == "2026-12-20" and ev["found"]["label_date"] == "2026-11-20"
    why = pr.render_why(ev)
    assert "date_typo_on_label" in why and "20/11/2026" in why and "20/12/2026" in why


def test_B2_label_only_on_a_file_with_readable_text_is_not_present(tmp_path):
    ev = one_pdf_site(tmp_path, "Bulletin 20/12/2026", "Bulletin-20-12-2026.pdf", make_pdf(2))   # text, but no heading date
    assert ev["verdict"] == "UNPROVEN"
    assert ev["candidates"][0]["rejected_reason"] == "date_on_label_only"
    assert "label only" in ev["explanation"] or "label only" in " ".join(ev["problem_flags"])


def test_B2_text_less_scan_with_agreeing_label_and_url_is_present_but_flagged(tmp_path):
    ev = one_pdf_site(tmp_path, "Bulletin 20/12/2026", "Bulletin-20-12-2026.pdf", make_pdf(2, scan=True))
    assert ev["verdict"] == "PRESENT" and ev["confirmation"] == "label_only"
    from proof_report import render_why, render_summary, summary_row
    assert "label_only" in render_why(ev)
    assert "label_only" in render_summary({"target": "2026-12-20", "notes": [], "counts": {"parishes": 1, "missed": 0, "regular_now_missing": 0, "UNPROVEN": 0, "ABSENT": 0, "PRESENT": 1},
                                           "parishes": [summary_row(ev)]})
    # label and url disagree on the date => not good enough
    ev2 = one_pdf_site(tmp_path / "2", "Bulletin 20/12/2026", "Bulletin-13-12-2026.pdf", make_pdf(2, scan=True), key="q")
    assert ev2["verdict"] != "PRESENT"


def test_B3_article_page_without_a_file_is_unproven_page_date_only(tmp_path):
    site = "https://art.example/"
    web = FakeWeb({site: page('<a href="/parish-bulletin-20th-december-2026/">Parish Bulletin for 20th December 2026</a>'),
                   site + "parish-bulletin-20th-december-2026/": page("<p>Our bulletin this week is printed in the church porch.</p>")})
    ev, _ = run_one(tmp_path, "art", {"site": site}, web)
    assert ev["verdict"] == "UNPROVEN"
    assert any("page_date_only_file_not_found" in f for f in ev["problem_flags"])
    assert ev["article_page_only"]["date"] == "2026-12-20"


def test_B4_same_file_as_last_week_is_not_current(tmp_path):
    blob = make_pdf(2, "Parish Bulletin 20th December 2026")
    sha = hashlib.sha256(blob).hexdigest()
    ev = one_pdf_site(tmp_path, "Bulletin 20/12/2026", "Bulletin-20-12-2026.pdf", blob,
                      {"last_pdf_sha256": sha, "last_pdf_week": "2026-12-13"})
    cand = ev["candidates"][0]
    assert cand["same_file_as_last_week"] is True and cand["proved"] is False
    assert ev["verdict"] != "PRESENT"
    assert any(w["reason"] == "same_file_as_last_week" for w in ev["why_not_taken"])
    # the same sha already taken for THIS week is fine
    ev2 = one_pdf_site(tmp_path / "2", "Bulletin 20/12/2026", "Bulletin-20-12-2026.pdf", blob,
                       {"last_pdf_sha256": sha, "last_pdf_week": "2026-12-20"}, key="q")
    assert ev2["verdict"] == "PRESENT"


def test_C1_summary_is_written_during_the_run(tmp_path):
    sites = {f"k{i}": f"https://k{i}.example/" for i in range(3)}
    web = FakeWeb({u: page("") for u in sites.values()})
    repo = make_repo(tmp_path, {k: {"site": u} for k, u in sites.items()})
    out = tmp_path / "out"
    seen = []
    pr.run_all(sorted(sites), pr.Context(repo, TARGET), out, web, render=None, workers=1, min_delay=0, save_every=1,
               log=lambda m: seen.append((m, (out / "summary.md").exists())))
    assert any("summary saved" in m and exists for m, exists in seen)
    assert (out / "summary.json").exists()


def test_C2_one_request_per_host_with_a_pause(tmp_path):
    import threading
    import time
    stamps, active, peak = [], [0], [0]
    lock = threading.Lock()

    def fetch(url, max_bytes):
        with lock:
            active[0] += 1
            peak[0] = max(peak[0], active[0])
            stamps.append(time.monotonic())
        time.sleep(0.01)
        with lock:
            active[0] -= 1
        return 200, HTML, b"x", url

    polite = pr.PoliteFetch(fetch, pr.HostLimiter(0.05))
    threads = [threading.Thread(target=lambda: [polite("https://same.example/a", 10) for _ in range(3)]) for _ in range(4)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert peak[0] == 1
    gaps = [b - a for a, b in zip(stamps, stamps[1:])]
    assert min(gaps) >= 0.045


def test_C2_keys_are_interleaved_so_a_host_is_not_hit_back_to_back(tmp_path):
    spec = {k: {"site": f"https://host-{k[0]}.example/"} for k in ("s1", "s2", "t1", "t2", "u1", "u2")}
    ctx = pr.Context(make_repo(tmp_path, spec), TARGET)
    order = pr.interleave_by_host(sorted(spec), ctx)
    assert sorted(order) == sorted(spec)
    assert not any(order[i][0] == order[i + 1][0] for i in range(len(order) - 1))


def test_C3_browser_used_on_start_page_plus_at_most_two_bulletin_pages(tmp_path):
    site = "https://br.example/"
    links = "".join(f'<a href="/newsletter-{i}/">Newsletter {i}</a>' for i in range(5))
    pages = {site: page(links)}
    for i in range(5):
        pages[f"{site}newsletter-{i}/"] = page("")
    web = FakeWeb(pages)
    calls = []

    def render(url):
        calls.append(url)
        return render_from(web)(url)
    run_one(tmp_path, "br", {"site": site}, web, render=render)
    assert 1 < len(calls) <= 3


def test_C4_chunk_and_D_safety_checks(tmp_path, monkeypatch):
    repo = make_repo(tmp_path, {k: {"site": f"https://{k}.example/"} for k in ("a", "b", "c", "d")})
    seen = {}
    monkeypatch.setattr(pr, "run_all", lambda keys, *a, **kw: seen.update(keys=keys, note=kw.get("note")) or
                        {"counts": {"parishes": len(keys)}})
    base = ["--target", "2026-12-20", "--repo", str(repo), "--out", str(tmp_path / "o")]
    assert pr.main(base + ["--chunk", "1/2", "--", "all"]) == 0
    assert seen["keys"] == ["a", "c"] and "shard 1 of 2" in seen["note"]
    pr.main(base + ["--chunk", "2/2", "--", "all"])
    assert seen["keys"] == ["b", "d"]
    with pytest.raises(SystemExit):
        pr.main(base + ["--chunk", "9/2", "--", "all"])
    # D: keys starting with '-' , unknown keys
    with pytest.raises(SystemExit):
        pr.main(base + ["--keys", "a", "--force-evil"])
    with pytest.raises(SystemExit):
        pr.main(base + ["--keys", "-rf"])
    with pytest.raises(SystemExit):
        pr.main(base + ["--", "-x"])
    with pytest.raises(SystemExit):
        pr.main(base + ["--", "nosuchparish"])


def test_D_target_must_be_a_sunday_and_out_must_not_be_inside_the_repo(tmp_path, capsys):
    repo = make_repo(tmp_path, {"a": {"site": "https://a.example/"}})
    with pytest.raises(SystemExit):
        pr.main(["--target", "2026-12-19", "--repo", str(repo), "--out", str(tmp_path / "o"), "--", "a"])
    assert "Saturday" in capsys.readouterr().err
    for d in ("Bulletins", "parishes", "docs", "harvester"):
        with pytest.raises(SystemExit):
            pr.main(["--target", "2026-12-20", "--repo", str(repo), "--out", str(repo / d / "proof"), "--", "a"])
        assert "read-only" in capsys.readouterr().err


def test_D_report_for_another_week_is_ignored_and_said_so(tmp_path):
    site = "https://wk.example/"
    web = FakeWeb({site: page('<a href="/f/Bulletin-20-12-2026.pdf">Bulletin 20/12/2026</a>'),
                   site + "f/Bulletin-20-12-2026.pdf": pdf(make_pdf(2, "Parish Bulletin 20th December 2026"))})
    repo = make_repo(tmp_path, {"wk": {"site": site}})
    rp = repo / "Bulletins" / "report.json"
    data = json.loads(rp.read_text())
    data["target_date"] = "2026-12-13"
    rp.write_text(json.dumps(data))
    sp = repo / "parishes" / "parish_status.json"
    st = json.loads(sp.read_text())
    st["target_date"] = "2026-12-13"
    sp.write_text(json.dumps(st))
    ctx = pr.Context(repo, TARGET)
    assert not ctx.report_ok and not ctx.status_ok and any("report.json" in n for n in ctx.notes)
    summary = pr.run_all(["wk"], ctx, tmp_path / "out", web, render=None, workers=1, min_delay=0)
    ev = json.loads((tmp_path / "out" / "wk" / "evidence.json").read_text())
    assert ev["verdict"] == "PRESENT" and ev["missed"] is None
    assert "Recipe replay failed" not in (ev["harvest_said_text"] or "")
    assert any("report.json" in n for n in summary["notes"])
    assert "report.json" in (tmp_path / "out" / "summary.md").read_text()


def test_D_merge_shards(tmp_path):
    sites = {"a": "https://a.example/", "b": "https://b.example/"}
    web = FakeWeb({u: page("") for u in sites.values()})
    repo = make_repo(tmp_path, {k: {"site": u} for k, u in sites.items()})
    ctx = pr.Context(repo, TARGET)
    for n, k in enumerate(sorted(sites), 1):
        pr.run_all([k], ctx, tmp_path / f"shard{n}", web, render=render_from(web), workers=1, min_delay=0)
    merged = pr.merge_shards([tmp_path / "shard1", tmp_path / "shard2"], ctx, tmp_path / "merged")
    assert merged["counts"]["parishes"] == 2
    assert (tmp_path / "merged" / "a" / "why.md").exists() and (tmp_path / "merged" / "summary.md").exists()


# ---------------------------------------------------------------------------
# Second review round
# ---------------------------------------------------------------------------

def rich_home(extra=""):
    links = "".join(f'<a href="/section-{i}/">Section {i}</a>' for i in range(6))
    return page(links + extra)


def test_R1_soft_404_must_look_like_the_real_page(tmp_path):
    site = "https://soft.example/"
    long_wall = ("<html><head><title>Cookies</title></head><body>" + "<p>You must accept cookies to continue to this website. " * 150
                 + "</body></html>")
    restricted = ("<html><head><title>Notice</title></head><body><p>Access to this resource is restricted for your region.</p>"
                  + FILLER * 3 + "</body></html>")
    checking = ("<html><head><title>Site</title></head><body><p>Checking your browser before accessing the site.</p>"
                + "<p>" + "Please wait while we verify your connection. " * 900 + "</p></body></html>")
    assert len(checking) > 38000
    for n, wall in enumerate((long_wall, restricted, checking)):
        web = FakeWeb({site: rich_home(), sd_media(site, "newsletter"): (200, HTML, wall.encode()),
                       sd_media(site, "bulletin"): (200, HTML, wall.encode())})
        ev, _ = run_one(tmp_path / str(n), "soft", {"site": site}, web)
        assert ev["verdict"] == "UNPROVEN", n
        assert any(f["method"] == "M5_wordpress_media" and f["error"] in ("challenge", "unreadable") for f in ev["failing_steps"]), n


def test_R1_a_real_homepage_served_for_unknown_paths_is_a_believable_soft_404(tmp_path):
    site = "https://softok.example/"
    home = rich_home()
    pages = {site: home}
    for u in (sd_media(site, "newsletter"), sd_media(site, "bulletin"), site + "sitemap.xml", site + "wp-sitemap.xml", site + "feed/"):
        pages[u] = home
    ev, _ = run_one(tmp_path, "softok", {"site": site}, FakeWeb(pages))
    assert ev["verdict"] == "ABSENT", ev.get("failing_steps")


def test_R1_a_normal_busy_page_mentioning_a_phrase_is_not_a_block_page():
    html = ("<html><head><title>Parish</title></head><body>" + FILLER * 4
            + "<p>Access denied to the old car park.</p>" + "".join(f'<a href="/p{i}/">Page {i}</a>' for i in range(40))
            + "</body></html>").encode()
    assert pr.classify_html(html, page=True) is None


def test_R2_redirect_into_another_church_on_a_shared_host_blocks(tmp_path):
    site = "https://own.example/church/abc"
    web = FakeWeb({site: (200, HTML, page("")[2], "https://mcn.live/church/other-parish")})
    ev, _ = run_one(tmp_path, "own", {"site": site}, web)
    assert ev["verdict"] == "UNPROVEN" and "redirect_other_host" in failing_errors(ev)
    assert pr.redirect_allowed("https://own.example/church/abc", "https://mcn.live/church/abc") is True
    assert pr.redirect_allowed("https://own.example/church/abc", "https://mcn.live/church/other-parish") is False
    assert pr.redirect_allowed("https://own.example/x", "https://drive.google.com/file/d/123/view") is True
    assert pr.redirect_allowed("https://own.example/x", "https://dl.dropboxusercontent.com/s/abc") is True
    assert pr.redirect_allowed("https://own.example/x", "https://elsewhere.example/x") is False
    # only the WHOLE path (or the church id) may match, not just the last segment
    assert pr.redirect_allowed("https://own.example/a/x/abc", "https://mcn.live/b/y/abc") is False


def test_R3_archive_site_with_old_files_can_still_be_absent(tmp_path):
    site = "https://archive.example/"
    stamps = [("13", "12", "13th December"), ("06", "12", "6th December"), ("29", "11", "29th November"), ("22", "11", "22nd November")]
    links, pages = "", {}
    for d, m, words in stamps:
        name = f"Bulletin-{d}-{m}-2026.pdf"
        links += f'<a href="/f/{name}">Bulletin {d}/{m}/2026</a>'
        pages[site + f"f/{name}"] = pdf(make_pdf(2, f"Parish Bulletin {words} 2026"))
    pages[site] = rich_home(links)
    ev, _ = run_one(tmp_path, "archive", {"site": site}, FakeWeb(pages))
    assert ev["verdict"] == "ABSENT", (ev.get("failing_steps"), ev.get("problem_flags"))
    assert len([c for c in ev["candidates"] if c["rejected_reason"] == "dated_outside_window"]) == 4   # all four headings were read


def test_R4_cancelled_run_still_writes_summary_lists_not_run_and_reraises(tmp_path):
    import time
    sites = {f"k{i}": f"https://k{i}.example/" for i in range(6)}

    def slow(url, max_bytes=2_000_000):
        time.sleep(0.05)
        return page("")[0], HTML, page("")[2], url
    repo = make_repo(tmp_path, {k: {"site": u} for k, u in sites.items()})
    out = tmp_path / "out"

    def stop_after_first(msg):
        if "summary saved" in msg:
            raise SystemExit(143)
    with pytest.raises(SystemExit) as info:
        pr.run_all(sorted(sites), pr.Context(repo, TARGET), out, slow, render=None, workers=1, min_delay=0,
                   save_every=1, log=stop_after_first)
    assert info.value.code == 143                      # not swallowed: a cancelled run must not look like success
    md = (out / "summary.md").read_text()
    data = json.loads((out / "summary.json").read_text())
    assert "NOT RUN" in md and data["counts"]["not_run"] >= 1
    assert set(data["not_run"]) <= set(sites) and data["counts"]["expected"] == 6
    assert "expected 6" in md


def test_R5_merge_with_a_missing_shard_reports_not_run(tmp_path):
    sites = {f"m{i}": f"https://m{i}.example/" for i in range(4)}
    web = FakeWeb({u: page("") for u in sites.values()})
    repo = make_repo(tmp_path, {k: {"site": u} for k, u in sites.items()})
    ctx = pr.Context(repo, TARGET)
    keys = sorted(sites)
    pr.run_all(keys[:2], ctx, tmp_path / "shard1", web, render=render_from(web), workers=1, min_delay=0)
    expect = tmp_path / "keys.txt"
    expect.write_text("\n".join(keys) + "\n")
    merged = pr.merge_shards([tmp_path / "shard1", tmp_path / "shard2-never-uploaded"], ctx, tmp_path / "merged",
                             expected=[l for l in expect.read_text().split()])
    assert merged["counts"]["expected"] == 4 and merged["counts"]["parishes"] == 2 and merged["counts"]["not_run"] == 2
    assert merged["not_run"] == keys[2:]
    md = (tmp_path / "merged" / "summary.md").read_text()
    assert "Parishes expected 4, checked 2, not run 2" in md
    assert all(k in md for k in keys[2:])
    # a bare count works too
    counted = pr.merge_shards([tmp_path / "shard1"], ctx, tmp_path / "merged2", expected_count=4)
    assert counted["counts"]["not_run"] == 2


def test_R6_out_folder_rules_and_worker_default(tmp_path):
    import inspect
    repo = tmp_path / "repo"
    for d in ("Bulletins", "parishes", "docs", "harvester", "scripts"):
        (repo / d).mkdir(parents=True)
    ok = [repo / "proof-out", repo / "proof-out-3" / "x", tmp_path / "elsewhere"]
    bad = [repo, tmp_path, repo / "scripts", repo / "docs" / "x", repo / "parishes", Path("/")]
    for o in ok:
        assert pr.out_problem(o.resolve(), repo.resolve()) is None, o
    for o in bad:
        assert pr.out_problem(o.resolve(), repo.resolve()), o
    assert inspect.signature(pr.run_all).parameters["workers"].default == 4
    wf = (Path(__file__).resolve().parent.parent / ".github" / "workflows" / "proof-report.yml").read_text()
    import yaml
    doc = yaml.safe_load(wf)
    assert list(doc[True]) == ["workflow_dispatch"] and doc["permissions"] == {"contents": "read"}
    assert doc["jobs"]["proof"]["timeout-minutes"] == 230 and "--workers 4" in wf


def test_R7_same_file_as_last_week_blocks_when_it_claims_this_week(tmp_path):
    blob = make_pdf(2, "Parish Bulletin 20th December 2026")
    sha = hashlib.sha256(blob).hexdigest()
    ev = one_pdf_site(tmp_path, "Bulletin 20/12/2026", "Bulletin-20-12-2026.pdf", blob,
                      {"last_pdf_sha256": sha, "last_pdf_week": "2026-12-13"})
    assert ev["verdict"] == "UNPROVEN"
    cand = ev["candidates"][0]
    assert cand["same_file_as_last_week"] and cand["blocking"] and not cand["proved"]
    assert "needs a person" in cand["problem"] and "heading says this week" in cand["problem"]
    assert any("same_file_as_last_week" in f for f in ev["problem_flags"])


def test_R7_same_file_as_last_week_with_old_heading_is_simply_not_current(tmp_path):
    blob = make_pdf(2, "Parish Bulletin 13th December 2026")
    sha = hashlib.sha256(blob).hexdigest()
    ev = one_pdf_site(tmp_path, "Bulletin 13/12/2026", "Bulletin-13-12-2026.pdf", blob,
                      {"last_pdf_sha256": sha, "last_pdf_week": "2026-12-13"})
    cand = ev["candidates"][0]
    assert cand["same_file_as_last_week"] and not cand["blocking"] and not cand["proved"]
    assert ev["verdict"] == "ABSENT"


# ---------------------------------------------------------------------------
# Final review round
# ---------------------------------------------------------------------------

def test_FA_workflow_out_folders_pass_our_own_guard_and_merge_upload_always_runs():
    import re
    import yaml
    repo = Path(__file__).resolve().parent.parent
    doc = yaml.safe_load((repo / ".github" / "workflows" / "proof-report.yml").read_text())
    outs, uploads = set(), []
    for job in doc["jobs"].values():
        for step in job["steps"]:
            outs.update(re.findall(r"--out\s+(\S+)", step.get("run", "")))
            if "upload-artifact" in str(step.get("uses", "")):
                uploads.append((job, step))
    assert {"proof-out", "proof-out-keys", "proof-out-merged"} <= outs
    for o in outs:
        assert pr.out_problem((repo / o).resolve(), repo.resolve()) is None, o
    merge_upload = next(step for job, step in uploads if step["with"]["name"] == "proof-report")
    assert merge_upload["if"] == "always()" and merge_upload["with"]["path"] in outs
    for job, step in uploads:                       # everything uploaded is a folder the tool writes (or the key list)
        assert step["with"]["path"] in outs | {"expect"}
    # the word 'merged' alone (the old broken value) would be refused
    assert pr.out_problem((repo / "merged").resolve(), repo.resolve())


def typo_site(tmp_path, label, href, key="t", heading="Parish Bulletin 20th December 2026", scan=False):
    site = f"https://{key}.example/"
    blob = make_pdf(2, heading, scan=scan)
    web = FakeWeb({site: rich_home(f'<a href="{href}">{label}</a>'), site + href.lstrip("/"): pdf(blob)})
    return run_one(tmp_path, key, {"site": site}, web)[0]


def test_FB_wrong_year_typo_and_after_window_labels_with_a_current_heading_are_never_absent(tmp_path):
    cases = [("Bulletin 20/12/2025", "/f/bulletin-a.pdf"), ("Bulletin 20 December 2024", "/f/bulletin-b.pdf"),
             ("Bulletin 27 December", "/f/Bulletin-27-12-2026.pdf")]
    for n, (label, href) in enumerate(cases):
        ev = typo_site(tmp_path / str(n), label, href, key=f"t{n}")
        assert ev["verdict"] == "PRESENT", (label, ev["explanation"])
        assert ev["found"]["date_typo_on_label"] is True and ev["found"]["date"] == "2026-12-20"
        assert ev["found"]["label_date"] is not None and ev["found"]["label_date"] != "2026-12-20"


def test_FB_unreadable_heading_behind_a_typo_prone_label_is_unproven(tmp_path):
    ev = typo_site(tmp_path, "Bulletin 20/12/2025", "/f/scan.pdf", scan=True)
    assert ev["verdict"] == "UNPROVEN"
    assert "could_not_confirm_label_date" in " ".join(ev["problem_flags"])


def test_FB_archive_with_seven_old_correctly_dated_labels_still_reaches_absent(tmp_path):
    site = "https://seven.example/"
    stamps = [("13", "12", "13th December"), ("06", "12", "6th December"), ("29", "11", "29th November"), ("22", "11", "22nd November"),
              ("15", "11", "15th November"), ("08", "11", "8th November"), ("01", "11", "1st November")]
    links, pages = "", {}
    for d, m, words in stamps:
        name = f"Bulletin-{d}-{m}-2026.pdf"
        links += f'<a href="/f/{name}">Bulletin {d}/{m}/2026</a>'
        pages[site + f"f/{name}"] = pdf(make_pdf(2, f"Parish Bulletin {words} 2026"))
    pages[site] = rich_home(links)
    ev, _ = run_one(tmp_path, "seven", {"site": site}, FakeWeb(pages))
    assert ev["verdict"] == "ABSENT", (ev.get("failing_steps"), ev.get("problem_flags"))
    assert len(ev["candidates"]) == pr.MAX_OUTSIDE_WINDOW_DOWNLOADS == 5
    stale = [n for n in ev["not_downloaded"] if n.get("clearly_stale_by_label")]
    assert sorted(n["date"] for n in stale) == ["2026-11-01", "2026-11-08"]
    assert "01/11/2026" in pr.render_why(ev)


def test_FB_more_suspicious_labels_than_the_cap_is_a_blocking_cap_reached(tmp_path):
    site = "https://suspect.example/"
    links, pages = "", {}
    for day in range(18, 25):
        name = f"b-{day}.pdf"
        links += f'<a href="/f/{name}">Bulletin {day}/12/2025</a>'
        pages[site + f"f/{name}"] = pdf(make_pdf(2, "Parish Bulletin 14th December 2025"))
    pages[site] = rich_home(links)
    ev, _ = run_one(tmp_path, "suspect", {"site": site}, FakeWeb(pages))
    assert ev["verdict"] == "UNPROVEN"
    cap = next(f for f in ev["failing_steps"] if f["method"] == "cap_reached")
    assert "2 files with suspicious label dates" in cap["note"]


# ---------------------------------------------------------------------------
# Heading readers must agree (masthead vs a stray in-window date)
# ---------------------------------------------------------------------------

def test_FC_stray_in_window_date_under_last_weeks_masthead_is_never_present(tmp_path):
    lines = {
        "next-week": ["Parish Bulletin 13th December 2026", "Third Sunday of Advent", "next week 20 December 2026"],
        "next-week-colon": ["Parish Bulletin 13th December 2026", "Next week: 20 December 2026"],
        "christmas": ["Parish Bulletin 13th December 2026", "Christmas Mass times from 20 December 2026"],
    }
    for n, (name, text) in enumerate(lines.items()):
        for label, href in (("This week's bulletin", "/f/this-week.pdf"), ("Bulletin 20/12/2026", "/f/Bulletin-20-12-2026.pdf"),
                            ("Bulletin 20/12/2025", "/f/old-label.pdf")):
            ev = typo_site(tmp_path / f"{n}{abs(hash(label)) % 1000}", label, href, key=f"c{n}", heading=text)
            assert ev["verdict"] == "UNPROVEN", (name, label, ev["explanation"])
            cand = ev["candidates"][0]
            assert cand["proved"] is False and cand["rejected_reason"] == "masthead_conflict"
            assert "masthead says 13/12/2026" in cand["problem"] and "another line mentions 20/12/2026" in cand["problem"]
            assert "needs a person" in cand["problem"]
            assert cand["heading_plain"] == "2026-12-13" and cand["heading_target"] == "2026-12-20"
            assert any("masthead_conflict" in f for f in ev["problem_flags"])


def test_FC_combined_double_issue_heading_stays_present_and_is_flagged(tmp_path):
    ev = typo_site(tmp_path, "Bulletin 20/12/2026", "/f/Bulletin-20-12-2026.pdf", key="dbl",
                   heading="Parish Bulletin 13th & 20th December 2026")
    assert ev["verdict"] == "PRESENT"
    assert ev["found"]["double_issue"] and "13 & 20" in ev["found"]["double_issue"]
    assert ev["found"]["heading_target"] == "2026-12-20" and ev["found"]["heading_plain"] == "2026-12-20"
    assert "double_issue" in pr.render_why(ev) and "double_issue" in ev["explanation"]


def test_FC_genuine_masthead_records_what_each_reader_said(tmp_path):
    ev = typo_site(tmp_path, "Bulletin 20/12/2026", "/f/Bulletin-20-12-2026.pdf", key="ok")
    cand = ev["candidates"][0]
    assert ev["verdict"] == "PRESENT" and not cand["heading_conflict"] and not cand["double_issue"]
    assert cand["heading_target"] == cand["heading_plain"] == "2026-12-20"
    assert "plain masthead reader 20/12/2026" in pr.render_why(ev)


# ---------------------------------------------------------------------------
# Single-reader dates must sit in the heading
# ---------------------------------------------------------------------------

def plain_reader_silent(monkeypatch):
    real = pr.heading_date_in_pdf_bytes
    monkeypatch.setattr(pr, "heading_date_in_pdf_bytes", lambda data, **kw: real(data, **kw) if kw.get("target") else None)


def test_FD_single_reader_date_on_a_non_heading_line_is_never_present(tmp_path):
    cases = {"xmas": ["Weekly notices for our community", "Christmas Mass times from 20 December 2026"],
             "confessions": ["Welcome", "Confessions Sunday 20 December 2026 after Mass"]}
    for n, (name, text) in enumerate(cases.items()):
        blob = make_pdf(1, text)
        assert pr.heading_date_in_pdf_bytes(blob, target=TARGET) == TARGET and pr.heading_date_in_pdf_bytes(blob) is None  # really one reader
        for label, href in (("This week's bulletin", "/f/this-week.pdf"), ("Bulletin 20/12/2026", "/f/Bulletin-20-12-2026.pdf")):
            ev = typo_site(tmp_path / f"{n}{len(label)}", label, href, key=f"sr{n}", heading=text)
            assert ev["verdict"] == "UNPROVEN", (name, label)
            cand = ev["candidates"][0]
            assert cand["proved"] is False and cand["rejected_reason"] == "heading_unconfirmed"
            assert "only one reader found a date, and it was not in the heading" in cand["problem"]
            assert text[1] in cand["problem"] and "needs a person" in cand["problem"]


def test_FD_genuine_single_reader_heading_is_present_and_listed_for_checking_by_eye(tmp_path, monkeypatch):
    # (a) real layout where only the target-aware reader sees the date, and the date line is a bare heading
    blob = make_pdf(1, ["Weekly notices for our community", "20 December 2026"])
    assert pr.heading_date_in_pdf_bytes(blob, target=TARGET) == TARGET and pr.heading_date_in_pdf_bytes(blob) is None
    ev = typo_site(tmp_path / "a", "This week's bulletin", "/f/this-week.pdf", key="gh", heading=["Weekly notices for our community", "20 December 2026"])
    assert ev["verdict"] == "PRESENT" and ev["confirmation"] == "single_reader_heading"
    # (b) the liturgical-name heading with the plain reader silent
    plain_reader_silent(monkeypatch)
    ev2 = typo_site(tmp_path / "b", "This week's bulletin", "/f/this-week.pdf", key="gl", heading=["Welcome", "4th Sunday of Advent 20 December 2026"])
    assert ev2["verdict"] == "PRESENT" and ev2["confirmation"] == "single_reader_heading"
    assert ev2["found"]["heading_plain"] is None and ev2["found"]["heading_target"] == "2026-12-20"
    why = pr.render_why(ev2)
    assert "single_reader_heading" in why
    rows = [pr.summary_row(ev2)]
    md = pr.render_summary({"target": "2026-12-20", "notes": [], "not_run": [],
                            "counts": {"parishes": 1, "expected": 1, "not_run": 0, "missed": 0, "regular_now_missing": 0, "UNPROVEN": 0, "ABSENT": 0, "PRESENT": 1},
                            "parishes": rows})
    assert "PRESENT - only one reader confirmed the date (check by eye) (1)" in md
    assert "FOUND and published (0)" in md


def test_FD_two_reader_agreement_is_unchanged(tmp_path):
    ev = typo_site(tmp_path, "Bulletin 20/12/2026", "/f/Bulletin-20-12-2026.pdf", key="two")
    assert ev["verdict"] == "PRESENT" and ev["confirmation"] == "heading_confirmed"
    assert ev["candidates"][0]["single_reader"] is False
