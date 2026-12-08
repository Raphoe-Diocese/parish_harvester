import json
from datetime import date

from harvester.fetcher import FetchResult
from harvester.keep_this_week import keep_this_weeks_good

PDF = b"%PDF-1.4\n" + b"x" * 4000


def _setup(tmp_path, week="2026-11-29", outcome="ok"):
    tmp_path.mkdir(parents=True, exist_ok=True)
    status = tmp_path / "parish_status.json"
    status.write_text(json.dumps({"parishes": {
        "mooncoin": {"outcome": outcome, "last_pdf_week": week, "url": "https://www.mooncoinparish.ie/n.pdf"},
    }}))
    pub = tmp_path / "docs" / "ossory"
    pub.mkdir(parents=True)
    (pub / "mooncoin.pdf").write_bytes(PDF)
    return status, tmp_path / "docs"


def test_failed_rerun_keeps_this_weeks_published_pdf(tmp_path):
    status, pub = _setup(tmp_path)
    results = [FetchResult(key="mooncoin", display_name="Mooncoin", status="error", error="Total timeout exceeded")]
    kept = keep_this_weeks_good(results, date(2026, 11, 29), tmp_path / "raw", status, pub)
    assert kept == ["mooncoin"]
    r = results[0]
    assert r.status == "ok" and r.file_path.read_bytes() == PDF
    assert r.url == "https://www.mooncoinparish.ie/n.pdf"
    assert r.diagnosis["source"] == "kept_this_week"


def test_never_reuses_last_weeks_file_or_a_disabled_parish(tmp_path):
    for week, outcome in (("2026-11-22", "ok"), ("2026-11-29", "disabled")):
        status, pub = _setup(tmp_path / f"{week}{outcome}", week=week, outcome=outcome)
        results = [FetchResult(key="mooncoin", display_name="Mooncoin", status="error")]
        assert keep_this_weeks_good(results, date(2026, 11, 29), tmp_path / "raw", status, pub) == []
        assert results[0].status == "error"


def test_ok_results_and_missing_files_are_left_alone(tmp_path):
    status, pub = _setup(tmp_path)
    (pub / "ossory" / "mooncoin.pdf").unlink()
    results = [FetchResult(key="mooncoin", display_name="Mooncoin", status="error")]
    assert keep_this_weeks_good(results, date(2026, 11, 29), tmp_path / "raw", status, pub) == []
    fresh = [FetchResult(key="mooncoin", display_name="Mooncoin", status="ok", url="new")]
    assert keep_this_weeks_good(fresh, date(2026, 11, 29), tmp_path / "raw", status, pub) == []
    assert fresh[0].url == "new"


def test_parish_marked_failed_by_an_earlier_rerun_is_restored(tmp_path):
    status, pub = _setup(tmp_path, outcome="failed")
    results = [FetchResult(key="mooncoin", display_name="Mooncoin", status="error")]
    assert keep_this_weeks_good(results, date(2026, 11, 29), tmp_path / "raw", status, pub) == ["mooncoin"]


def test_never_keeps_a_printed_archive_landing_page(tmp_path):
    """08/12/2026 Glencolmcille: the dropdown of dated issues was 'kept' as the newsletter."""
    import fitz

    status, pub = _setup(tmp_path)
    doc = fitz.open()
    doc.new_page().insert_text((40, 60), "St Columba's Church Newsletter 2026\n5 / 6 December 2026\n"
                               "28 / 29 November 2026\n21 / 22 November 2026\n31 Oct / 1 Nov 2026\nCookie notice", fontsize=11)
    doc.save(str(pub / "ossory" / "mooncoin.pdf"))
    results = [FetchResult(key="mooncoin", display_name="Mooncoin", status="error")]
    assert keep_this_weeks_good(results, date(2026, 11, 29), tmp_path / "raw", status, pub) == []
    assert results[0].status == "error"
