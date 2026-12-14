"""Offline tests for scripts/site_scoreboard.py (tiny fake site in tmp dirs)."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import site_scoreboard as sb  # noqa: E402


def make_site(root: Path, *, extra_parish=True, mega_last_page=2):
    (root / "dioceses/raphoe").mkdir(parents=True)
    (root / "parishes/raphoe").mkdir(parents=True)
    (root / "mega_pdf").mkdir()
    (root / "index.html").write_text('<a href="/dioceses/raphoe/">Raphoe</a>')
    items = '<li class="parish-item"><a class="parish-link" href="../../parishes/raphoe/ardara.html">Ardara</a></li>'
    if extra_parish:
        items += '<li class="parish-item"><a class="parish-link" href="../../parishes/raphoe/old.html">Old</a></li>'
        items += '<li class="parish-item"><a class="parish-link" href="../../parishes/raphoe/hold.html">Hold</a></li>'
    (root / "dioceses/raphoe/index.html").write_text(
        '<p class="intro-count">1 of 3 parishes have a newsletter here this week.</p>'
        '<div class="intro-stale"><ul><li>Old</li></ul></div>'
        '<a href="../../mega_pdf/raphoe_mega_bulletin.pdf">book</a>'
        '<button class="az-letter" data-az-names="Ardara|Old">A</button>'
        f"<ul>{items}</ul><a href=\"/missing/\">x</a>")
    pdf = '<a href="ardara.pdf">pdf</a>'
    (root / "parishes/raphoe/ardara.html").write_text(f"<title>Ardara Bulletin — 13/12/2026</title>{pdf}")
    (root / "parishes/raphoe/ardara.pdf").write_bytes(b"%PDF-1.4 x")
    (root / "parishes/raphoe/old.html").write_text('<title>Old Bulletin — 06/12/2026</title><a href="old.pdf">p</a>')
    (root / "parishes/raphoe/hold.html").write_text('<meta name="pp-holding-page"><title>Hold</title>')
    (root / "mega_pdf/raphoe_mega_bulletin.pdf").write_bytes(b"%PDF-1.4 not a real pdf")
    (root / "mega_pdf/raphoe_mega_bulletin.pages.json").write_text(json.dumps(
        {"parishes": {"a": {"start_page": 1, "end_page": 1}, "b": {"start_page": 2, "end_page": mega_last_page}}}))
    (root / "manifest.json").write_text(json.dumps({"target_date": "2026-12-13"}))
    (root / "christmas/raphoe").mkdir(parents=True)
    (root / "christmas/index.html").write_text('<ul><li><a href="/christmas/raphoe/">Raphoe</a></li></ul>')
    (root / "christmas/raphoe/index.html").write_text(
        '<table class="times"><thead><tr><th>P</th></tr></thead><tbody><tr><td>x</td></tr></tbody></table>'
        '<div class="parish"><h3>A</h3></div><div class="parish"><h3>B</h3></div>')
    (root / "events/raphoe").mkdir(parents=True)
    (root / "events/index.html").write_text('<a href="/events/raphoe/">R</a>')
    (root / "events/raphoe/index.html").write_text('<div class="from-line">a</div><div class="from-line">b</div>')


def test_measure_tiny_site(tmp_path):
    make_site(tmp_path)
    r = sb.measure(sb.Fetcher(site_dir=tmp_path), download_mega=False, log=lambda *_: None)
    d = r["dioceses"]["raphoe"]
    assert r["target_date"] == "2026-12-13"
    assert (d["parishes_listed"], d["reader_this_week"], d["reader_older"], d["reader_holding"]) == (3, 1, 1, 1)
    assert d["newsletters_this_week_declared"] == 1 and d["parishes_declared"] == 3
    assert d["not_posted_yet_listed"] == 1 and d["az_entries"] == 2
    assert d["pdf_links"] == 2 and d["pdf_links_ok"] == 1 and d["pdf_links_failed"] == 1
    assert r["details"]["pdf_failures"][0]["url"].endswith("/old.pdf")
    assert d["mega_http_ok"] == 1 and d["mega_index_last_page"] == 2
    assert d["christmas_parishes"] == 2 and d["christmas_with_times"] == 1 and d["events_entries"] == 2
    assert r["totals"]["internal_links_broken"] >= 1  # /missing/
    assert any(b["url"] == "/missing/" for b in r["details"]["broken_internal_links"])
    out = tmp_path / "o" / "s.json"
    sb.write_outputs(r, out)
    assert out.exists() and out.with_suffix(".md").read_text().startswith("# Parish Press scoreboard")


def snap(**kw):
    c = {"parishes_listed": 10, "reader_this_week": 5, "internal_links_broken": 1}
    c.update(kw)
    return {"totals": dict(c), "dioceses": {"raphoe": dict(c)}}


def test_compare_detects_drops_and_rises():
    bad, ok = sb.compare(snap(), snap(parishes_listed=9, internal_links_broken=2), {})
    assert len(bad) == 4 and not ok
    assert any("dioceses.raphoe.parishes_listed: 10 -> 9" in b for b in bad)
    assert any(b.startswith("UP") for b in bad)
    assert sb.compare(snap(), snap(parishes_listed=12), {}) == ([], [])


def test_compare_missing_diocese_counts_as_drop():
    new = snap()
    new["dioceses"] = {}
    bad, _ = sb.compare(snap(), new, {})
    assert any("missing in new" in b for b in bad)


def test_compare_allow_list_and_exit_codes(tmp_path):
    old, new = tmp_path / "o.json", tmp_path / "n.json"
    old.write_text(json.dumps(snap()))
    new.write_text(json.dumps(snap(parishes_listed=9)))
    assert sb.main(["compare", str(old), str(new)]) == 1
    allow = tmp_path / "a.json"
    allow.write_text(json.dumps({"parishes_listed": "Parish merged into neighbour"}))
    assert sb.main(["compare", str(old), str(new), "--allow", str(allow)]) == 0
    allow.write_text(json.dumps({"totals.parishes_listed": "only the total"}))
    assert sb.main(["compare", str(old), str(new), "--allow", str(allow)]) == 1
    allow.write_text(json.dumps({"parishes_listed": " "}))
    assert sb.main(["compare", str(old), str(new), "--allow", str(allow)]) == 2
    assert sb.main(["compare", str(old), str(old)]) == 0


def test_measure_cli_writes_files(tmp_path):
    make_site(tmp_path / "site")
    out = tmp_path / "x.json"
    assert sb.main(["measure", "--site-dir", str(tmp_path / "site"), "--out", str(out), "--no-mega-download"]) == 0
    assert json.loads(out.read_text())["dioceses"]["raphoe"]["parishes_listed"] == 3


FORM = '<div id="pp-feedback"><form></form></div>'
ENDPOINT = "https://script.google.com/macros/s/AKfycbZ-_09/exec"


def make_feedback_site(root: Path, *, parish_pages: dict[str, str], diocese_html: str) -> None:
    """Tiny site: one diocese page with its own HTML, and one reader page per entry in parish_pages."""
    (root / "dioceses/raphoe").mkdir(parents=True)
    (root / "parishes/raphoe").mkdir(parents=True)
    (root / "index.html").write_text('<a href="/dioceses/raphoe/">Raphoe</a>')
    items = "".join(
        f'<li><a class="parish-link" href="../../parishes/raphoe/{name}.html">{name}</a></li>'
        for name in parish_pages)
    (root / "dioceses/raphoe/index.html").write_text(diocese_html + f"<ul>{items}</ul>")
    for name, body in parish_pages.items():
        (root / f"parishes/raphoe/{name}.html").write_text(f"<title>{name} — 13/12/2026</title>{body}")
    (root / "manifest.json").write_text(json.dumps({"target_date": "2026-12-13"}))


def test_feedback_forms_counted_per_page(tmp_path):
    make_feedback_site(
        tmp_path,
        parish_pages={"ardara": FORM, "old": "<p>no form</p>", "hold": FORM},
        diocese_html=FORM,
    )
    r = sb.measure(sb.Fetcher(site_dir=tmp_path), download_mega=False, log=lambda *_: None)
    d = r["dioceses"]["raphoe"]
    assert (d["feedback_parish_pages_total"], d["feedback_parish_pages_with_form"]) == (3, 2)
    assert (d["feedback_diocese_pages_total"], d["feedback_diocese_pages_with_form"]) == (1, 1)
    assert d["feedback_pages_duplicate_form"] == 0
    t = r["totals"]
    assert (t["feedback_parish_pages_total"], t["feedback_parish_pages_with_form"]) == (3, 2)
    assert (t["feedback_diocese_pages_total"], t["feedback_diocese_pages_with_form"]) == (1, 1)
    assert t["feedback_endpoint_ok"] == 0  # no endpoint file in this site
    assert "Reader feedback form: parish pages 2 of 3" in sb.render_md(r)


def test_duplicate_feedback_form_is_counted_separately(tmp_path):
    make_feedback_site(
        tmp_path,
        parish_pages={"ardara": FORM + FORM, "old": FORM},
        diocese_html=FORM + FORM,
    )
    r = sb.measure(sb.Fetcher(site_dir=tmp_path), download_mega=False, log=lambda *_: None)
    d = r["dioceses"]["raphoe"]
    assert d["feedback_pages_duplicate_form"] == 2  # ardara and the diocese page
    assert d["feedback_parish_pages_with_form"] == 1  # only "old" has exactly one
    assert d["feedback_diocese_pages_with_form"] == 0
    assert r["totals"]["feedback_pages_duplicate_form"] == 2


def test_feedback_endpoint_file_checks(tmp_path):
    fx = sb.Fetcher(site_dir=tmp_path)
    assert sb.feedback_endpoint_ok(fx) == 0  # missing
    (tmp_path / "assets").mkdir()
    f = tmp_path / "assets/feedback-endpoint.txt"
    f.write_text(ENDPOINT + "\n")
    assert sb.feedback_endpoint_ok(fx) == 1  # good, with trailing newline
    f.write_text("https://example.com/macros/s/AKfycb/exec\n")
    assert sb.feedback_endpoint_ok(fx) == 0  # wrong host
    f.write_text(ENDPOINT + "\nhttps://script.google.com/macros/s/other/exec\n")
    assert sb.feedback_endpoint_ok(fx) == 0  # more than one line
    f.write_text("https://script.google.com/macros/s/AKfycb/dev\n")
    assert sb.feedback_endpoint_ok(fx) == 0  # not an exec URL


def test_compare_flags_rise_in_duplicate_forms():
    def with_dups(n):
        c = {"parishes_listed": 10, "feedback_pages_duplicate_form": n}
        return {"totals": dict(c), "dioceses": {"raphoe": dict(c)}}

    bad, _ = sb.compare(with_dups(0), with_dups(1), {})
    assert any(b.startswith("UP") and "feedback_pages_duplicate_form" in b for b in bad)
    assert sb.compare(with_dups(1), with_dups(0), {}) == ([], [])  # fewer duplicates is fine
