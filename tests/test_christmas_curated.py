"""Curated Christmas data: validator, pipeline preference over regex, and a repo-wide check."""
import hashlib
import importlib.util
import json
import shutil
import sys
from datetime import date
from pathlib import Path

import pytest
from tests.mass_page import seen  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


es = _load("enrich_site")
cc = _load("check_christmas_curated")
TODAY = date(2026, 12, 8)
OCR = ("<p>Parish news</p><p>Christmas Eve: St Mary's Church 6pm Vigil Mass, Cill Chartha 9pm</p>"
       "<p>Christmas Day: Saint Brigid's Church 10.30am Mass</p><p>Confessions Saturday 19 Dec in Éirí Church 11am</p>")


def _svc(**kw):
    base = {"day": "Christmas Eve", "date": "2026-12-24", "time": "6pm", "time_24": "18:00", "church": "St Mary's Church",
            "kind": "Vigil Mass", "note": "", "source": "Christmas Eve: St Mary's Church 6pm Vigil Mass"}
    return {**base, **kw}


def _setup(tmp_path, parish, ocr=OCR, folder="achonry", key="ballyroan"):
    site = tmp_path / "docs"
    d = site / "parishes" / folder
    d.mkdir(parents=True)
    (d / f"{key}-ocr.html").write_text(ocr)
    (d / f"{key}.html").write_text("<html><head></head><body></body></html>")
    (site / "index.html").write_text("<html><head></head><body></body></html>")
    cur = tmp_path / "cur"
    cur.mkdir()
    (cur / f"{folder}.json").write_text(json.dumps(
        {"diocese": folder, "edition": "2026-12-06", "parishes": {key: parish}}))
    return site, cur


def _good():
    return {"newsletter_date": "2026-12-06", "status": "partial",
            "services": [_svc(), _svc(time="9pm", time_24="21:00", church="Cill Chartha", kind="Mass",
                                      source="Cill Chartha 9pm"),
                         _svc(day="Christmas Day", date="2026-12-25", time="10.30am", time_24="10:30",
                              church="Saint Brigid's Church", kind="Mass",
                              source="Christmas Day: Saint Brigid's Church 10.30am Mass")],
            "confessions": [_svc(day="other", date="2026-12-19", time="11am", time_24="11:00", church="Éirí Church",
                                 kind="Confession", source="Confessions Saturday 19 Dec in Eiri Church 11am")],
            "held": []}


def _run(tmp_path, parish, **kw):
    site, cur = _setup(tmp_path, parish, **kw)
    return cc.check_all(cur, site, TODAY)[0]["achonry"], site, cur


def test_good_file_passes(tmp_path):
    errs, _, _ = _run(tmp_path, _good())
    assert errs == []


@pytest.mark.parametrize("mut,frag", [
    (lambda p: p["services"][0].update(source="Christmas Eve: St Mary's Church 7pm Vigil Mass"), "not found"),
    (lambda p: p["services"][0].update(time="8pm"), "time '8pm'"),
    (lambda p: p["services"][0].update(church="St Peter's Church"), "church"),
    (lambda p: p.update(newsletter_date="2026-11-01"), "older than"),
    (lambda p: p["services"].append(_svc()), "duplicate"),
    (lambda p: p["services"][0].update(kind="Party"), "bad kind"),
    (lambda p: p["services"][0].update(date="2026-12-25"), "does not match"),
    (lambda p: p.update(status="maybe"), "status"),
    (lambda p: p["services"][0].pop("source"), "source"),
])
def test_validator_errors(tmp_path, mut, frag):
    p = _good()
    mut(p)
    errs, _, _ = _run(tmp_path, p)
    assert any(frag in e for e in errs), errs


def test_unknown_parish_key_is_an_error(tmp_path):
    site, cur = _setup(tmp_path, _good())
    data = json.loads((cur / "achonry.json").read_text())
    data["parishes"]["nowhere"] = data["parishes"].pop("ballyroan")
    (cur / "achonry.json").write_text(json.dumps(data))
    assert any("no published newsletter text" in e for e in cc.check_all(cur, site, TODAY)[0]["achonry"])


def test_cli_exit_codes(tmp_path):
    site, cur = _setup(tmp_path, _good())
    args = ["--dir", str(cur), "--site", str(site), "--today", "2026-12-08"]
    assert cc.main(args) == 0
    p = _good(); p["services"][0]["time"] = "8pm"
    (cur / "achonry.json").write_text(json.dumps({"diocese": "achonry", "edition": "2026-12-06", "parishes": {"ballyroan": p}}))
    assert cc.main(args) == 1


def _status():
    return {"parishes": {"ballyroan": {"outcome": "ok", "display_name": "Ballyroan", "diocese": "Achonry Diocese",
                                       "bulletin_date_uk": "06/12/2026"}}}


def test_curated_replaces_regex_and_is_sorted(tmp_path):
    site, cur = _setup(tmp_path, _good())
    es.build_christmas(site, _status(), TODAY) if False else None
    data = es.christmas_entries(site, _status(), TODAY, link=False, curated_dir=cur)
    e = data["by_diocese"]["Achonry"][0]
    assert e["curated"] and e["times"]["eve"] == ["St Mary's Church: Vigil Mass, 6pm", "Cill Chartha: Mass, 9pm"]
    assert e["times"]["day"] == ["Saint Brigid's Church: Mass, 10.30am"]
    assert any(k == "cconf" for k, _ in e["items"])


def test_none_printed_shows_nothing_and_fallback_works(tmp_path):
    p = _good(); p.update(status="none-printed", services=[], confessions=[])
    site, cur = _setup(tmp_path, p)
    assert not es.christmas_entries(site, _status(), TODAY, link=False, curated_dir=cur)["by_diocese"]
    empty = tmp_path / "empty"; empty.mkdir()   # not curated: regex fallback finds the Eve/Day lines
    assert es.christmas_entries(site, _status(), TODAY, link=False, curated_dir=empty)["by_diocese"]


def test_pages_render_curated(tmp_path, monkeypatch):
    site, cur = _setup(tmp_path, _good())
    monkeypatch.setattr(es, "CURATED_DIR", cur)
    es.build_christmas(site, _status(), TODAY)
    for f in ("index.html", "achonry/index.html"):
        times = seen((site / "christmas" / f).read_text())
        assert any("Cill Chartha" in line for line in times), (f, times)
    assert "Cill Chartha" in (site / "christmas" / "achonry" / "broadcast" / "index.html").read_text()
    assert "Confessions" in (site / "christmas" / "achonry" / "broadcast" / "index.html").read_text()
    assert "?find=" in (site / "christmas" / "achonry" / "index.html").read_text()


def _review_digest(row):
    return hashlib.sha256(json.dumps(row, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def test_new_or_changed_christmas_reviews_have_source_evidence(tmp_path):
    # The strict validator ran against the matching archives listed in the receipt.
    # Require the full check again for every changed row, even held notes
    # and inactive parishes which are deliberately outside the public gate.
    #
    # These rows were reviewed on the 06/12 and 13/12 issues.  The live docs/parishes/ files are replaced by
    # every Sunday harvest (a PDF can even be dropped), so each row is checked against the frozen text/PDF of
    # that week (tests/fixtures/issue_2026_12_13, taken before the 20/12 harvest; emails redacted, PDFs keep
    # only their page text) and the date of that harvest.  Committed "-issue-" evidence files of kept rows are
    # permanent, so those still come from docs/.
    archive = json.loads((ROOT / "tests/fixtures/christmas_review_receipts.json").read_text())
    target = date(2026, 12, 13)
    frozen = ROOT / "tests/fixtures/issue_2026_12_13/parishes"
    for path in sorted((ROOT / "parishes/christmas_2026").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for key, row in data["parishes"].items():
            if archive["rows"].get(f"{path.stem}/{key}") == _review_digest(row):
                continue
            site = tmp_path / f"{path.stem}-{key}" / "site"
            folder = site / "parishes" / path.stem
            folder.mkdir(parents=True)
            # A row read from the 20/12 paper is checked against that week's frozen text.
            week = target
            source = frozen
            if row.get("newsletter_date") == "2026-12-20":
                week = date(2026, 12, 20)
                source = ROOT / "tests/fixtures/issue_2026_12_20/parishes"
            for src in (source / path.stem).glob(f"{key}.*"):
                shutil.copy(src, folder / src.name)
            for src in (source / path.stem).glob(f"{key}-ocr.html"):
                shutil.copy(src, folder / src.name)
            for src in (ROOT / "docs/parishes" / path.stem).glob(f"{key}-issue-*"):
                shutil.copy(src, folder / src.name)
            assert (folder / f"{key}-ocr.html").is_file(), (path.stem, key, "no frozen text")
            changed = tmp_path / path.name
            changed.write_text(json.dumps({**data, "parishes": {key: row}}), encoding="utf-8")
            errors, _ = cc.check_file(changed, site, week)
            assert not errors, errors


def test_all_curated_files_in_repo_validate():
    # Current readers rotate every week. Check the same rows the renderer
    # will select at this harvest, including its carried-issue handling.
    status = json.loads((ROOT / "parishes/parish_status.json").read_text(encoding="utf-8"))
    target = date.fromisoformat(status["target_date"])
    assert status["parishes"] and target.weekday() == 6
    curated = ROOT / "parishes/christmas_2026"
    errors, stats = cc.check_all(curated, ROOT / "docs", target, public_status=status["parishes"])
    assert stats and set(stats) == {path.stem for path in curated.glob("*.json")}
    assert not any(errors.values()), cc.report(errors, stats)


def test_no_bulletin_marker_overrides_success_for_both_lists(tmp_path):
    text = '<header data-no-bulletin="1">No bulletin</header>' + OCR
    site, cur = _setup(tmp_path, _good(), ocr=text)
    status = _status()
    assert not es.christmas_entries(site, status, TODAY, link=False, curated_dir=cur)["by_diocese"]
    assert not es.event_entries(site, status, TODAY, link=False)["by_slug"]
    errors, stats = cc.check_file(cur / "achonry.json", site, TODAY, public_status=status["parishes"])
    assert not errors and stats["services"] == 0


def _pdf(site, pages=2, text="Christmas Eve Cill Chartha Church 7.30pm Mass " * 3):
    import fitz
    doc = fitz.open()
    for _ in range(pages):
        doc.new_page().insert_text((72, 72), text)
    doc.save(site / "parishes" / "achonry" / "ballyroan.pdf")


def _pdf_item(**kw):
    return _svc(source="", pdf_verified=True, pdf_page=2, church="Cill Chartha Church", time="7.30pm",
                time_24="19:30", kind="Mass", pdf_quote="Cill Chartha Church 7.30pm Mass", **kw)


def test_pdf_verified_item_ok_and_links_to_pdf(tmp_path):
    p = _good(); p["services"].append(_pdf_item())
    site, cur = _setup(tmp_path, p)
    _pdf(site)
    errs, stats = cc.check_file(cur / "achonry.json", site, TODAY)
    assert errs == [], errs
    data = es.christmas_entries(site, _status(), TODAY, link=True, curated_dir=cur)
    e = data["by_diocese"]["Achonry"][0]
    assert "/parishes/achonry/ballyroan.pdf#page=2" in e["time_urls"]["eve"]
    assert all("-ocr.html" not in u for u in e["time_urls"]["eve"] + e["time_urls"]["day"] + e["item_urls"])


@pytest.mark.parametrize("mut,frag", [
    (lambda i: i.update(pdf_page=9), "beyond"),
    (lambda i: i.update(pdf_quote="Cill Chartha Church Mass"), "time"),
    (lambda i: i.update(pdf_quote="Church 7.30pm Mass"), "church"),
])
def test_pdf_verified_errors(tmp_path, mut, frag):
    it = _pdf_item(); mut(it)
    p = _good(); p["services"].append(it)
    site, cur = _setup(tmp_path, p)
    _pdf(site)
    errs, _ = cc.check_file(cur / "achonry.json", site, TODAY)
    assert any(frag in e for e in errs), errs


def test_last_years_weekday_fails_unless_held(tmp_path):
    ocr = "<p>Christmas Eve Wednesday 24th St Mary's Church 6pm Vigil Mass</p>"
    p = {"newsletter_date": "2026-12-06", "status": "partial", "services": [_svc(source="Christmas Eve Wednesday 24th St Mary's Church 6pm Vigil Mass")], "confessions": [], "held": []}
    errs, _, _ = _run(tmp_path, p, ocr=ocr)
    assert any("weekday does not match 2026" in e for e in errs)
    p["held"] = [{"reason": "weekday", "source": p["services"][0]["source"]}]; p["services"] = []
    errs, _, _ = _run(tmp_path / "b", p, ocr=ocr)
    assert errs == []


ISSUE_TXT = "Christmas Masses: St Mary's Church Christmas Eve Thursday 24th 8pm Vigil Mass. Christmas Day 10am Mass."


def _issue_setup(tmp_path, issue="2026-11-29", with_txt=True, ocr="<p>Parish news only</p>"):
    parish = {"newsletter_date": "2026-12-06", "status": "partial", "from_issue": issue,
              "services": [_svc(time="8pm", time_24="20:00", source="St Mary's Church Christmas Eve Thursday 24th 8pm Vigil Mass")],
              "confessions": [], "held": []}
    site, cur = _setup(tmp_path, parish, ocr=ocr)
    if with_txt:
        (site / "parishes" / "achonry" / f"ballyroan-issue-{issue}-ocr.txt").write_text(ISSUE_TXT)
    return site, cur, parish


def test_from_issue_ok_renders_note_and_issue_pdf_link(tmp_path):
    site, cur, _ = _issue_setup(tmp_path)
    assert cc.check_file(cur / "achonry.json", site, TODAY)[0] == []
    e = es.christmas_entries(site, _status(), TODAY, link=True, curated_dir=cur)["by_diocese"]["Achonry"][0]
    assert e["times"]["eve"][0].endswith("(from the 29/11/2026 newsletter)")
    assert e["time_urls"]["eve"] == ["/parishes/achonry/ballyroan-issue-2026-11-29.pdf"]


def test_from_issue_pdf_page_link(tmp_path):
    site, cur, p = _issue_setup(tmp_path)
    p["services"][0].update(pdf_page=3)
    (cur / "achonry.json").write_text(json.dumps({"diocese": "achonry", "edition": "2026-12-06", "parishes": {"ballyroan": p}}))
    e = es.christmas_entries(site, _status(), TODAY, link=False, curated_dir=cur)["by_diocese"]["Achonry"][0]
    assert e["time_urls"]["eve"] == ["/parishes/achonry/ballyroan-issue-2026-11-29.pdf#page=3"]


def test_from_issue_too_old_missing_files_and_bad_quote(tmp_path):
    site, cur, _ = _issue_setup(tmp_path / "a", issue="2026-11-15")
    assert any("older than" in e for e in cc.check_file(cur / "achonry.json", site, TODAY)[0])
    site, cur, _ = _issue_setup(tmp_path / "b", with_txt=False)
    assert any("neither" in e for e in cc.check_file(cur / "achonry.json", site, TODAY)[0])
    site, cur, p = _issue_setup(tmp_path / "c")
    p["services"][0]["source"] = "St Mary's Church Christmas Eve 9pm Vigil Mass"
    (cur / "achonry.json").write_text(json.dumps({"diocese": "achonry", "edition": "2026-12-06", "parishes": {"ballyroan": p}}))
    assert any("not found" in e for e in cc.check_file(cur / "achonry.json", site, TODAY)[0])


def test_from_issue_conflicting_with_current_item_fails(tmp_path):
    site, cur, p = _issue_setup(tmp_path, ocr="<p>Christmas Eve: St Mary's Church 6pm Vigil Mass</p>")
    del p["from_issue"]
    p["services"][0]["from_issue"] = "2026-11-29"
    p["services"].append(_svc())  # current issue: 6pm, same church and day
    (cur / "achonry.json").write_text(json.dumps({"diocese": "achonry", "edition": "2026-12-06", "parishes": {"ballyroan": p}}))
    assert any("current issue wins" in e for e in cc.check_file(cur / "achonry.json", site, TODAY)[0])


@pytest.mark.parametrize("review_status", ["none-printed"])
def test_older_curated_decision_none_printed_cannot_override_new_issue(tmp_path, review_status):
    parish = _good()
    parish["status"] = review_status
    ocr = "<p>Christmas Masses 2026</p><p>Christmas Eve: St Mary's Church, 7pm Mass</p>"
    site, cur = _setup(tmp_path, parish, ocr=ocr)
    status = _status()
    status["parishes"]["ballyroan"]["bulletin_date_uk"] = "13/12/2026"
    data = es.christmas_entries(site, status, date(2026, 12, 14), link=False, curated_dir=cur)
    row = data["by_diocese"]["Achonry"][0]
    assert not row.get("curated")
    assert "7pm" in row["times"]["eve"][0] and "6pm" not in str(row["times"])
    assert "review was for 06/12/2026" in data["review"][0]["whole"]


def test_previous_christmas_review_cannot_reappear_next_year(tmp_path):
    parish = _good()
    site, cur = _setup(tmp_path, parish, ocr="<p>No Christmas times in this edition</p>")
    status = _status()
    status["parishes"]["ballyroan"]["bulletin_date_uk"] = "05/12/2027"
    data = es.christmas_entries(site, status, date(2027, 12, 6), link=False, curated_dir=cur)
    assert not data["by_diocese"]
    assert "for Christmas 2026, not 2027" in data["review"][0]["whole"]


def test_old_issue_link_displays_the_cited_date(tmp_path):
    site, cur, _ = _issue_setup(tmp_path)
    row = es.christmas_entries(site, _status(), TODAY, link=True, curated_dir=cur)["by_diocese"]["Achonry"][0]
    assert "29/11/2026" in es._from_line(row)
    assert "06/12/2026" not in es._from_line(row)


def test_milford_ignores_the_wrong_name_in_existing_status(tmp_path):
    key = "milfordrathmullanparishes"
    site, cur = _setup(tmp_path, _good(), folder="raphoe", key=key)
    status = {"parishes": {key: {"outcome": "ok", "display_name": "Milford Kilkeel",
                                "diocese": "Raphoe Diocese", "bulletin_date_uk": "06/12/2026"}}}
    data = es.christmas_entries(site, status, TODAY, link=False, curated_dir=cur)
    assert data["by_diocese"]["Raphoe"][0]["name"] == "Milford, Rathmullan & Kerrykeel"


def test_review_can_pin_the_exact_pdf_when_printed_and_metadata_dates_differ(tmp_path):
    item = _good()
    item["source_pdf_sha256"] = "a" * 64
    site, cur = _setup(tmp_path, item)
    status = _status()
    meta = status["parishes"]["ballyroan"]
    meta.update(bulletin_date_uk="04/12/2026", last_pdf_sha256="a" * 64, last_pdf_week="2026-12-06")
    row = es.christmas_entries(site, status, TODAY, link=False, curated_dir=cur)["by_diocese"]["Achonry"][0]
    assert row["curated"] and row["date_uk"] == "06/12/2026"
    meta["last_pdf_sha256"] = "b" * 64
    row = es.christmas_entries(site, status, TODAY, link=False, curated_dir=cur)["by_diocese"]["Achonry"][0]
    assert not row.get("curated")


def test_public_gate_checks_active_services_not_held_notes(tmp_path):
    parish = _good()
    parish["services"][0]["source"] = "Wrong source passage at 6pm"
    parish["held"] = [{"reason": "withheld", "source": "prior notice, not in this issue"}]
    site, cur = _setup(tmp_path, parish)
    rows = _status()["parishes"]
    path = cur / "achonry.json"
    errors, _ = cc.check_file(path, site, TODAY, public_status=rows)
    assert any("services[0]: source quote not found" in e for e in errors)
    assert not any("held" in e for e in errors)
    rows["ballyroan"]["outcome"] = "failed"
    assert cc.check_file(path, site, TODAY, public_status=rows)[0] == []


def test_a_kept_paper_that_reads_a_letter_differently_does_not_stop_the_site(tmp_path, monkeypatch):
    """Played through on 23/12/2026: "Saturday 26th December" in Borris's kept newsletter came back as "Saturday 26'4", and with that
    one error nothing at all would have gone live on Sunday 27/12/2026."""
    parish = _good()
    site, cur = _setup(tmp_path, parish, ocr=OCR.replace("Christmas Eve: St Mary's Church 6pm", "Christmas Evc: St Mary's Church 6pm"))
    rows = _status()["parishes"]
    rows["ballyroan"].update(last_pdf_sha256="a" * 64, last_pdf_week="2026-12-27")
    listed = tmp_path / "later.json"
    listed.write_text(json.dumps({"2026-12-27": {"ballyroan": {"sha256": "a" * 64, "printed": "2026-12-20"}}}))
    real = cc.the_paper_that_was_read
    monkeypatch.setattr(cc, "the_paper_that_was_read", lambda key, row: real(key, row, listed))
    path = cur / "achonry.json"
    assert cc.check_file(path, site, TODAY, public_status=rows)[0] == []
    for change in ({"last_pdf_sha256": "b" * 64}, {"last_pdf_sha256": ""}, {"last_pdf_week": "2026-12-20"}):   # another paper, or not kept
        other = {"ballyroan": {**rows["ballyroan"], **change}}
        assert any("not found in the newsletter text" in e for e in cc.check_file(path, site, TODAY, public_status=other)[0]), change


def test_stamullen_native_web_source_christmas_reader_and_broadcast(tmp_path, monkeypatch):
    from scripts.stamullen_reader import SOURCE, reader_page

    # Its newsletter of 20/12/2026 took over on 23/12/2026; the rule is tested with the entry of 06/12/2026 it was made for.
    entry = json.loads((Path(__file__).parent / "fixtures" / "christmas_entries_replaced_2026_12_23.json").read_text(encoding="utf-8"))["meath/stamullen"]
    curated = tmp_path / "curated"
    curated.mkdir()
    (curated / "meath.json").write_text(json.dumps({"diocese": "meath", "edition": "2026-12-20", "parishes": {"stamullen": entry}}), encoding="utf-8")
    monkeypatch.setattr(es, "CURATED_DIR", curated)
    site = tmp_path / "site"
    folder = site / "parishes" / "meath"
    folder.mkdir(parents=True)
    main = folder / "stamullen.html"
    main.write_text(reader_page(), encoding="utf-8")
    status = {"parishes": {"stamullen": {"outcome": "failed", "diocese": "Meath Diocese"}}}
    parts = es.christmas_entries(site, status, TODAY)
    row = parts["by_diocese"]["Meath"][0]
    assert row["name"] == "Stamullen & Julianstown"
    assert row["date_uk"] == "06/12/2026"
    assert row["times"]["eve"] == [
        "St Mary’s, Julianstown: Family Mass, 5pm",
        "St Patrick’s, Stamullen: Family Mass, 6:30pm",
        "St Mary’s, Julianstown: Vigil Mass, 8pm",
        "St Patrick’s, Stamullen: Vigil Mass, 9pm",
    ]
    assert row["times"]["day"] == [
        "St Patrick’s, Stamullen: Mass, 10am",
        "St Mary’s, Julianstown: Mass, 11:30am",
    ]
    assert row["extra"][0][1] == "Confessions, 19–20 December: after all Masses."
    cites = row["time_urls"]["eve"] + row["time_urls"]["day"] + row["item_urls"]
    assert len(set(cites)) == 7
    assert SOURCE in main.read_text(encoding="utf-8")
    for i, url in enumerate(cites, 1):
        assert url.startswith("/parishes/meath/stamullen.html?find=")
        assert url.endswith(f"#pp-source-{i}")
    assert es.build_christmas(site, status, TODAY) == 1
    for dest in ("christmas/meath/index.html", "christmas/meath/broadcast/index.html"):
        rendered = (site / dest).read_text(encoding="utf-8")
        assert "Confessions, 19–20 December: after all Masses." in rendered
        for i in range(1, 8):
            assert f"#pp-source-{i}" in rendered
        assert "stamullen-ocr.html" not in rendered and "Original bulletin PDF" not in rendered
    errors, stats = cc.check_file(es.CURATED_DIR / "meath.json", site, TODAY, public_status=status["parishes"])
    assert not errors and stats["services"] == 6 and stats["confessions"] == 1
    for wrong in (reader_page().replace('id="pp-source-6"', 'id="wrong"'),
                  reader_page().replace("Vigil Mass, St Mary’s", "Mass, St Mary’s"),
                  reader_page().replace(SOURCE, "https://example.org/")):
        main.write_text(wrong, encoding="utf-8")
        invalid = es.christmas_entries(site, status, TODAY)
        assert not invalid["by_diocese"]
        assert "did not pass verification" in invalid["review"][0]["whole"]
    main.write_text(reader_page(), encoding="utf-8")
    assert es.christmas_entries(site, status, date(2026, 12, 19))["by_diocese"]["Meath"]
    expired = es.christmas_entries(site, status, date(2026, 12, 20))
    assert not expired["by_diocese"]
    assert expired["review"][0]["date_uk"] == "06/12/2026"
    assert "older than the last two Sundays" in expired["review"][0]["whole"]
