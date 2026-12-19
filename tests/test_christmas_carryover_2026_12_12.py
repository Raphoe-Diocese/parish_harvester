"""Checked Christmas times from an earlier issue stay (labelled) when a newer newsletter arrives (12/12/2026)."""
import importlib.util
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


es = _load("enrich_site")
NEWER = date(2026, 12, 14)
OCR_NEW = "<p>Christmas Masses 2026</p><p>Times to be announced.</p>"  # newer bulletin without Mass times
OCR_NEW_EVE = "<p>Christmas Masses 2026</p><p>Christmas Eve: St Mary's Church, 7pm Mass</p>"
OCR_NEW_BOTH = OCR_NEW_EVE + "<p>Christmas Day: St Mary's Church, 10am Mass</p>"


def _svc(**kw):
    base = {"day": "Christmas Eve", "date": "2026-12-24", "time": "6pm", "time_24": "18:00",
            "church": "St Mary's Church", "kind": "Vigil Mass", "note": "",
            "source": "Christmas Eve: St Mary's Church 6pm Vigil Mass"}
    return {**base, **kw}


def _review(**kw):
    base = {"newsletter_date": "2026-12-06", "status": "partial", "services": [_svc()],
            "confessions": [_svc(day="other", date="2026-12-19", time="11am", time_24="11:00",
                                 kind="Confession", source="Confessions Saturday 19 Dec 11am")],
            "held": [{"reason": "x", "source": "held item"}]}
    base.update(kw)
    return base


def _setup(tmp_path, review, with_issue_pdf=False, ocr=None):
    site = tmp_path / "docs"
    d = site / "parishes" / "achonry"
    d.mkdir(parents=True)
    (d / "ballyroan-ocr.html").write_text(OCR_NEW_EVE if ocr is None else ocr)
    (d / "ballyroan.html").write_text("<html><head></head><body></body></html>")
    if with_issue_pdf:
        (d / "ballyroan-issue-2026-12-06.pdf").write_bytes(b"%PDF-1.4")
    cur = tmp_path / "cur"
    cur.mkdir()
    (cur / "achonry.json").write_text(json.dumps(
        {"diocese": "achonry", "edition": "2026-12-06", "parishes": {"ballyroan": review}}))
    return site, cur


def _status(date_uk="13/12/2026", **kw):
    return {"parishes": {"ballyroan": {"outcome": "ok", "display_name": "Ballyroan", "diocese": "Achonry Diocese",
                                       "bulletin_date_uk": date_uk, **kw}}}


def _entries(site, cur, status):
    return es.christmas_entries(site, status, NEWER, link=False, curated_dir=cur)


def test_checked_times_stay_with_issue_label_and_note(tmp_path):
    site, cur = _setup(tmp_path, _review(), with_issue_pdf=True, ocr=OCR_NEW)
    data = _entries(site, cur, _status())
    e = data["by_diocese"]["Achonry"][0]
    assert e["curated"] and e["newer_note"]
    assert e["times"]["eve"][0].endswith("(from the 06/12/2026 newsletter)")
    assert e["time_urls"]["eve"] == ["/parishes/achonry/ballyroan-issue-2026-12-06.pdf"]
    assert e["date_uk"] == "06/12/2026"
    assert not data["review"]
    line = es._from_line(e)
    assert "06/12/2026" in line and "This week&#x27;s newsletter may have changes" in line.replace("'", "&#x27;")
    assert 'href="/parishes/achonry/ballyroan.html"' in line
    assert any("(from the 06/12/2026 newsletter)" in x[1] for x in e["items"])


def test_no_dead_link_when_issue_pdf_not_on_site(tmp_path):
    site, cur = _setup(tmp_path, _review(), with_issue_pdf=False, ocr=OCR_NEW)
    e = _entries(site, cur, _status())["by_diocese"]["Achonry"][0]
    assert e["time_urls"]["eve"] == ["/parishes/achonry/ballyroan.html"]
    assert e["times"]["eve"][0].endswith("(from the 06/12/2026 newsletter)")


def test_held_items_stay_hidden(tmp_path):
    r = _review()
    r["confessions"] = []
    site, cur = _setup(tmp_path, r)
    e = _entries(site, cur, _status())["by_diocese"]["Achonry"][0]
    assert not e["items"] and "held item" not in json.dumps(e)


def test_current_review_has_no_note(tmp_path):
    site, cur = _setup(tmp_path, _review())
    e = es.christmas_entries(site, _status("06/12/2026"), date(2026, 12, 8), link=False,
                             curated_dir=cur)["by_diocese"]["Achonry"][0]
    assert e["curated"] and "newer_note" not in e
    assert "may have changes" not in es._from_line(e)


def test_hash_mismatch_stays_rejected(tmp_path):
    site, cur = _setup(tmp_path, _review(source_pdf_sha256="a" * 64))
    data = _entries(site, cur, _status(last_pdf_sha256="b" * 64))
    e = data["by_diocese"]["Achonry"][0]
    assert not e.get("curated") and "6pm" not in str(e["times"])
    assert data["review"]


def test_other_year_stays_rejected(tmp_path):
    site, cur = _setup(tmp_path, _review(newsletter_date="2025-12-07"))
    data = _entries(site, cur, _status())
    assert not data["by_diocese"]["Achonry"][0].get("curated")
    assert "for Christmas 2025, not 2026" in data["review"][0]["whole"]


def test_review_not_older_than_published_is_not_carried(tmp_path):
    site, cur = _setup(tmp_path, _review(newsletter_date="2026-12-13"))
    data = _entries(site, cur, _status("06/12/2026"))
    assert not data["by_diocese"]["Achonry"][0].get("curated")


def test_none_printed_review_is_not_carried(tmp_path):
    site, cur = _setup(tmp_path, _review(status="none-printed", services=[], confessions=[]))
    e = _entries(site, cur, _status())["by_diocese"]["Achonry"][0]
    assert not e.get("curated")


def test_parish_without_review_keeps_automatic_reading(tmp_path):
    site, cur = _setup(tmp_path, _review())
    (cur / "achonry.json").write_text(json.dumps({"diocese": "achonry", "edition": "2026-12-06", "parishes": {}}))
    e = _entries(site, cur, _status())["by_diocese"]["Achonry"][0]
    assert not e.get("curated") and "7pm" in e["times"]["eve"][0]


def test_plain_broadcast_text_carries_the_note(tmp_path):
    site, cur = _setup(tmp_path, _review())
    e = _entries(site, cur, _status())["by_diocese"]["Achonry"][0]
    txt = es._christmas_plain("H", [e])
    assert "newsletter dated 06/12/2026" in txt and "may have changes" in txt


def test_missing_issue_pdf_links_to_the_parish_drive_archive(tmp_path, monkeypatch):
    drive = tmp_path / "drive.json"
    drive.write_text(json.dumps({"achonry": {"public": True, "folder_id": "D", "parishes": {
        "ballyroan": {"folder_id": "PARISHFOLDER", "name": "Ballyroan"}}}}))
    monkeypatch.setattr(es, "_DRIVE_FOLDERS_PATH", drive)
    site, cur = _setup(tmp_path, _review(), with_issue_pdf=False, ocr=OCR_NEW)
    e = _entries(site, cur, _status())["by_diocese"]["Achonry"][0]
    url = "https://drive.google.com/drive/folders/PARISHFOLDER"
    assert e["time_urls"]["eve"] == [url]
    assert url in e["item_urls"]
    assert "Original newsletter (archive)" in es._from_line(e)
    # a non-public diocese folder is never linked
    drive.write_text(json.dumps({"achonry": {"public": False, "folder_id": "D", "parishes": {
        "ballyroan": {"folder_id": "PARISHFOLDER"}}}}))
    e = _entries(site, cur, _status())["by_diocese"]["Achonry"][0]
    assert e["time_urls"]["eve"] == ["/parishes/achonry/ballyroan.html"]
    # the saved issue PDF still wins when it is on the site
    site2, cur2 = _setup(tmp_path / "b", _review(), with_issue_pdf=True, ocr=OCR_NEW)
    drive.write_text(json.dumps({"achonry": {"public": True, "parishes": {"ballyroan": {"folder_id": "X"}}, "folder_id": "D"}}))
    e = _entries(site2, cur2, _status())["by_diocese"]["Achonry"][0]
    assert e["time_urls"]["eve"] == ["/parishes/achonry/ballyroan-issue-2026-12-06.pdf"]


def test_deploy_check_validates_carried_items_against_the_older_issue_text(tmp_path):
    cc = _load("check_christmas_curated")
    site, cur = _setup(tmp_path, _review())
    status = _status()
    pub = status["parishes"]

    def run(issue_text):
        f = site / "parishes" / "achonry" / "ballyroan-issue-2026-12-06-ocr.txt"
        if issue_text is None:
            f.unlink(missing_ok=True)
        else:
            f.write_text(issue_text)
        errs, stats = cc.check_all(cur, site, NEWER, public_status=pub)
        return errs["achonry"], stats["achonry"]["warnings"]

    good = "Christmas Eve: St Mary's Church 6pm Vigil Mass. Confessions Saturday 19 Dec 11am"
    errs, _ = run(good)
    assert errs == []
    errs, _ = run("Christmas Eve: St Mary's Church 7pm Vigil Mass. Confessions Saturday 19 Dec 11am")
    assert any("not found" in e for e in errs)  # the quote must be in the OLD issue's text
    errs, warns = run(None)  # nothing saved for the old issue: warn, do not fail or silently pass
    assert errs == [] and any("carried-over issue 2026-12-06" in w for w in warns)


def test_carried_focus_must_be_unique_in_its_own_issue(tmp_path):
    cc = _load("check_christmas_curated")
    item = _svc(source_focus="6pm Vigil Mass")
    site, cur = _setup(tmp_path, _review(services=[item], confessions=[]))
    archive = site / "parishes/achonry/ballyroan-issue-2026-12-06-ocr.txt"
    archive.write_text(item["source"])
    rows = _status()["parishes"]
    assert not cc.check_all(cur, site, NEWER, public_status=rows)[0]["achonry"]
    archive.write_text((item["source"] + "\n") * 2)
    errors = cc.check_all(cur, site, NEWER, public_status=rows)[0]["achonry"]
    assert any("no unique reviewed source line in the archived newsletter" in e for e in errors)


def test_newer_bulletin_with_own_eve_times_replaces_only_the_eve_lines(tmp_path):
    # Frank: an older review's lines go ONLY when the newer bulletin has its own read times for the SAME day.
    review = _review(services=[_svc(), _svc(day="Christmas Day", date="2026-12-25", time="11am", time_24="11:00",
                                            source="Christmas Day: St Mary's Church 11am Vigil Mass")])
    site, cur = _setup(tmp_path, review, ocr=OCR_NEW_EVE)
    entries = _entries(site, cur, _status())["by_diocese"]["Achonry"]
    old = next(e for e in entries if e["date_uk"] == "06/12/2026")
    new = next(e for e in entries if e["date_uk"] != "06/12/2026")
    assert old["times"]["eve"] == [] and old["times"]["day"][0].endswith("(from the 06/12/2026 newsletter)")
    assert new["times"]["eve"] and not new["times"]["day"]


def test_newer_bulletin_with_own_times_for_both_days_replaces_the_old_lines(tmp_path):
    site, cur = _setup(tmp_path, _review(), ocr=OCR_NEW_BOTH)
    entries = _entries(site, cur, _status())["by_diocese"]["Achonry"]
    assert not any("06/12/2026" in str(e["times"]) for e in entries)
    assert any(e["times"]["eve"] and e["times"]["day"] for e in entries)


import pytest


@pytest.mark.parametrize("junk", ["Carol Service Christmas Eve 7pm", "Carol Service - Christmas Eve - 7pm",
                                  "Children's Liturgy Christmas Eve 6pm", "Children's Carol Service Christmas Eve 6pm"])
def test_junk_line_in_newer_bulletin_does_not_wipe_carried_lines(tmp_path, junk):
    site, cur = _setup(tmp_path, _review(), ocr=f"<p>{junk}</p>")
    entries = _entries(site, cur, _status())["by_diocese"].get("Achonry", [])
    carried = [e for e in entries if e["date_uk"] == "06/12/2026"]
    assert carried and carried[0]["times"]["eve"][0].endswith("(from the 06/12/2026 newsletter)")
    assert not any(junk.split()[0] in str(e["times"]) and e["date_uk"] != "06/12/2026" for e in entries)


@pytest.mark.parametrize("real", ["Christmas Eve Vigil Mass: 7pm", "Christmas Eve: St Mary's Church, 7pm Mass"])
def test_real_mass_line_in_newer_bulletin_replaces_carried_eve_lines(tmp_path, real):
    site, cur = _setup(tmp_path, _review(), ocr=f"<p>{real}</p>")
    entries = _entries(site, cur, _status())["by_diocese"]["Achonry"]
    assert not any("06/12/2026" in str(e["times"]) for e in entries)
    assert any(e["times"]["eve"] for e in entries)


@pytest.mark.parametrize("line", ["No Mass on Christmas Eve", "Children's Liturgy Christmas Eve 6pm"])
def test_negated_or_liturgy_line_keeps_carried_lines(tmp_path, line):
    site, cur = _setup(tmp_path, _review(), ocr=f"<p>{line}</p>")
    entries = _entries(site, cur, _status())["by_diocese"]["Achonry"]
    assert any(e["date_uk"] == "06/12/2026" and e["times"]["eve"] for e in entries)


def test_mass_with_carol_add_on_replaces_carried_eve_lines(tmp_path):
    site, cur = _setup(tmp_path, _review(), ocr="<p>Christmas Eve: St Mary's Church, 4pm Mass - carol singing from 3.30</p>")
    entries = _entries(site, cur, _status())["by_diocese"]["Achonry"]
    assert not any("06/12/2026" in str(e["times"]) for e in entries)
