"""Killina's one-page Advent prayer picture is held and its published Christmas times are kept (Frank 14/12/2026)."""
import hashlib
import importlib.util
import json
import shutil
import sys
from dataclasses import replace
from datetime import date
from pathlib import Path

import fitz

from scripts.withhold_misfiled_kerry import REVIEWED, apply_incident

ROOT = Path(__file__).resolve().parents[1]
PICTURE_SHA = "c336dd49d221518c32d01211d109ad284419a307c5a77ab227d3c353fd50c36c"
OLDER_SHA = "43acf02bac22ec4cffa143ff1a28adbac69a238f71d4cd66d7486d7b523f96aa"
ISSUE_SHA = "33c410ae7db7a1ffd7585fc5e371c0209ebb8776b33384bcd8fc610dea63a4ea"
TODAY = date(2026, 12, 15)


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


es = _load("enrich_site")
cc = _load("check_christmas_curated")


def _rule(digest):
    (rule,) = [r for r in REVIEWED if "killina" in r.names and r.digest == digest]
    return rule


def _make_pdf(path, label):
    with fitz.open() as pdf:
        pdf.new_page().insert_text((50, 50), label)
        pdf.save(path)


def test_rule_for_the_prayer_picture_and_the_older_rule_are_both_there():
    rule = _rule(PICTURE_SHA)
    assert (rule.diocese, rule.kind, rule.issue) == ("meath", "reviewed", "2026-12-13")
    assert rule.sources == {"killina": "https://rahanparish.ie/current-newsletter/"}
    assert _rule(OLDER_SHA).kind == "reviewed"  # the earlier Killina rule is untouched
    assert REVIEWED[-1].kind == "previous"       # tests/test_reviewed_public_copies.py relies on this


def _killina_site(tmp_path, pdf_label):
    folder = tmp_path / "parishes" / "meath"
    folder.mkdir(parents=True)
    single = folder / "killina.pdf"
    _make_pdf(single, pdf_label)
    for suffix in ("", "-ocr", "-pdf"):
        (folder / f"killina{suffix}.html").write_text('<h1>Killina</h1><span class="title-line">Killina</span>')
    book = tmp_path / "mega_pdf" / "meath_mega_bulletin.pdf"
    book.parent.mkdir()
    _make_pdf(book, pdf_label)
    book.with_suffix(".pages.json").write_text(json.dumps(
        {"date": "2026-12-13", "parishes": {"killina": {"start_page": 1, "end_page": 1}}}))
    return single


def test_exact_file_is_held_and_any_other_file_is_not(tmp_path):
    for label, held in (("prayer picture", True), ("a real newsletter", False)):
        site = tmp_path / ("a" if held else "b")
        single = _killina_site(site, label)
        # The rule matches by exact bytes: point it at the test file's digest, or leave the real digest.
        rule = _rule(PICTURE_SHA)
        if held:
            rule = replace(rule, digest=hashlib.sha256(single.read_bytes()).hexdigest())
        row = {"outcome": "ok"}
        status = {"target_date": "2026-12-13", "parishes": {"killina": row}}
        apply_incident(site, status, rule)
        assert single.exists() != held
        assert (row["outcome"] == "failed") == held


def _kept_entry():
    """The entry as it stood until Killina's own newsletter of 20/12/2026 was put in (23/12/2026)."""
    held = json.loads((ROOT / "tests/fixtures/christmas_entries_replaced_2026_12_23.json").read_text(encoding="utf-8"))
    return held["meath/killina"]


def _kept_file(folder):
    path = folder / "meath.json"
    path.write_text(json.dumps({"diocese": "meath", "parishes": {"killina": _kept_entry()}}), encoding="utf-8")
    return path


def test_christmas_times_from_the_06_12_issue_are_kept_while_the_picture_is_held(tmp_path):
    cur = _kept_entry()
    assert cur["keep_until_newer"] is True and cur["newsletter_date"] == "2026-12-06"
    assert cur["evidence"]["source_pdf_sha256"] == ISSUE_SHA
    assert cc.retained_evidence_errors(cur, ROOT / "docs", "meath", "killina", "killina") == []
    src = ROOT / "docs" / "parishes" / "meath"
    text = (src / "killina-issue-2026-12-06-ocr.txt").read_text(encoding="utf-8")
    assert "Second Sunday of Advent 6th December 2026" in text and "Killina" in text
    kept = es.kept_times_entry(cur, TODAY, 2026)
    assert {(s["church"], s["time"]) for s in kept["services"]} >= {
        ("Mucklagh", "4pm"), ("Killina", "5.15pm"), ("The Island", "6.30pm"), ("Mucklagh", "8pm"),
        ("Mucklagh", "9am"), ("Killina", "10.30am"), ("Mucklagh", "12pm")}
    # The reader page is the holding page: no newsletter, outcome failed. The times still show, labelled.
    site = tmp_path / "docs"
    out = site / "parishes" / "meath"
    out.mkdir(parents=True)
    for name in ("killina-issue-2026-12-06.pdf", "killina-issue-2026-12-06-ocr.txt"):
        shutil.copy(src / name, out / name)
    (out / "killina.html").write_text("<html><head></head><body>Help us find this newsletter</body></html>")
    (out / "killina-ocr.html").write_text('<div data-no-bulletin="1">Help us find this newsletter</div>')
    curdir = tmp_path / "cur"
    curdir.mkdir()
    _kept_file(curdir)
    row = {"outcome": "failed", "display_name": "Killina", "diocese": "Meath Diocese", "bulletin_date_uk": None}
    data = es.christmas_entries(site, {"parishes": {"killina": row}}, TODAY, link=False, curated_dir=curdir)
    (e,) = [x for x in data["by_diocese"]["Meath"] if x["key"] == "killina"]
    assert e["kept"] and e["date_uk"] == "06/12/2026"
    lines = e["times"]["eve"] + e["times"]["day"]
    assert any("5.15pm" in x for x in lines) and any("10.30am" in x for x in lines)
    assert all("(from the 06/12/2026 newsletter)" in x for x in lines)


def test_deploy_check_skips_a_kept_parish_the_renderer_would_not_select(tmp_path):
    """With the staged public status, a kept entry is only checked when the page would be published
    (es._add_kept_times needs a status row in the same diocese and the parish page)."""
    site = tmp_path / "site"
    (site / "parishes" / "meath").mkdir(parents=True)
    path = _kept_file(tmp_path)
    row = {"outcome": "failed", "diocese": "Meath Diocese"}
    only = {"killina": {"diocese": "Meath Diocese"}}
    kw = dict(public_status={"stamullen": row})
    errors, stats = cc.check_file(path, site, TODAY, **kw)
    assert not [e for e in errors if "killina" in e]            # no status row: not published, not checked
    (site / "parishes" / "meath" / "killina.html").write_text("<html></html>")
    errors, _ = cc.check_file(path, site, TODAY, public_status=only)
    assert any("killina" in e and "evidence file" in e for e in errors)  # published: evidence is required
    errors, _ = cc.check_file(path, site, TODAY, public_status={"killina": {"diocese": "Ossory Diocese"}})
    assert not [e for e in errors if "killina" in e]            # filed under another diocese: not selected
