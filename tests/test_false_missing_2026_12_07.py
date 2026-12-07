"""07/12/2026: false "missing" bulletins (Raphoe first).

Glenfin and Kincasslagh were in the Sunday 06/12 Raphoe book, then a
Clonfert/Derry late pickup re-judged their rows without their PDFs on disk
and flipped them to "too old" / "next week".
"""
from datetime import date
from pathlib import Path

from harvester import bulletin_freshness as bf

TARGET = date(2026, 12, 6)
GLENFIN = ("https://d3gxiup807zlof.cloudfront.net/live/Uploads/164/NewsLetter/"
           "3b9031f1.pdf?bulletin_date=2026-11-29")


def _row(key, url, bulletin_date, week="2026-12-06"):
    return {"parish": key, "display_name": key, "url": url, "file": f"{key}.pdf",
            "bulletin_date": bulletin_date, "last_pdf_week": week, "last_pdf_sha256": "abc"}


def test_reclassify_keeps_row_proved_this_week_when_file_is_elsewhere(tmp_path, monkeypatch):
    current = tmp_path / "Bulletins" / "current"
    current.mkdir(parents=True)
    monkeypatch.setattr(bf, "_parish_status_row", lambda key, status_path=None: {})
    report = {"target_date": TARGET.isoformat(),
              "downloaded": [_row("glenfin-parish", GLENFIN, "2026-11-29")]}
    assert bf.reclassify_stale_downloaded_in_report(report, TARGET, current_dir=current) == []
    assert [r["parish"] for r in report["downloaded"]] == ["glenfin-parish"]


def test_reclassify_still_rejects_old_row_from_an_earlier_week(tmp_path, monkeypatch):
    current = tmp_path / "Bulletins" / "current"
    current.mkdir(parents=True)
    monkeypatch.setattr(bf, "_parish_status_row", lambda key, status_path=None: {})
    report = {"target_date": TARGET.isoformat(),
              "downloaded": [_row("glenfin-parish", GLENFIN, "2026-11-29", week="2026-11-29")]}
    rejected = bf.reclassify_stale_downloaded_in_report(report, TARGET, current_dir=current)
    assert [r["key"] for r in rejected] == ["glenfin-parish"]


def test_future_date_kept_when_proved_by_the_run_with_the_file(tmp_path):
    from harvester.report_quality import reject_future_dated_downloads
    report = {"target_date": TARGET.isoformat(), "stale_rejected": [], "summary": {},
              "downloaded": [_row("x", "https://x.ie/latest.pdf", "2026-12-10"),
                             _row("y", "https://y.ie/latest.pdf", "2026-12-10", week="2026-11-29")]}
    assert reject_future_dated_downloads(report, current_dir=Path(tmp_path)) == 1
    assert [r["parish"] for r in report["downloaded"]] == ["x"]


def test_book_keeps_last_sunday_paper_whose_mass_list_reaches_this_sunday(tmp_path):
    """Kilmacrenan: status said ok, the book left it out as 29/11."""
    import json
    from types import SimpleNamespace

    import fitz

    from harvester.stitcher import stitch_mega_pdf

    current = tmp_path / "current"
    current.mkdir()
    lines = {
        "kilmacrenan2": ["Kilmacrenan Parish Newsletter Sunday 29th November 2026",
                         "Saturday 28th November 6:00pm Vigil Mass",
                         "Sunday 6th December 11:00am Bride Boyce Anniversary Mass"],
        "oldparish": ["Old Parish Newsletter Sunday 29th November 2026",
                      "Sunday 29th November 11:00am Mass"],
    }
    results = []
    for key, text in lines.items():
        doc = fitz.open()
        page = doc.new_page()
        for i, line in enumerate(text):
            page.insert_text((72, 72 + 20 * i), line, fontsize=11)
        doc.save(current / f"{key}.pdf")
        results.append(SimpleNamespace(key=key, display_name=key.title(), url="https://x.ie/" + key,
                                       status="ok", file_path=current / f"{key}.pdf",
                                       is_stale=False, is_fallback=False))
    stitch_mega_pdf(results, current, tmp_path / "b", TARGET)
    index = json.loads((tmp_path / "b" / "all_bulletins_2026-12-06.pages.json").read_text())
    assert set(index["parishes"]) == {"kilmacrenan2"}


def test_first_seen_kept_for_same_file_and_reset_for_new_file():
    from harvester.parish_status import _first_seen_field
    prev = {"last_pdf_sha256": "a", "last_pdf_first_seen": "2026-12-04"}
    assert _first_seen_field({"last_pdf_sha256": "a"}, prev) == {"last_pdf_first_seen": "2026-12-04"}
    new = _first_seen_field({"last_pdf_sha256": "b"}, prev)["last_pdf_first_seen"]
    assert new != "2026-12-04" and len(new) == 10


def test_file_first_seen_friday_of_last_week_is_not_unchanged_leftover(tmp_path, monkeypatch):
    """Kilbarron: posted Fri 04/12, saved under week 29/11, refused 06/12."""
    import fitz
    from harvester.fetcher import FetchResult

    pdf = tmp_path / "kilbarron.pdf"
    doc = fitz.open()
    doc.new_page()  # image-only scan: no text, no date
    doc.save(pdf)
    digest = bf.pdf_sha256(pdf)
    row = {"last_pdf_week": "2026-11-29", "last_pdf_sha256": digest,
           "url": "https://kilbarronparish.ie/bulletin/raphoe/kilbarron"}
    result = FetchResult(key="kilbarron", display_name="Kilbarron", status="ok",
                         url="https://kilbarronparish.ie/bulletin/raphoe/kilbarron",
                         file_path=pdf, file_type="pdf")
    monkeypatch.setattr(bf, "_parish_status_row", lambda key, status_path=None: dict(row))
    assert bf.freshness_verdict_for_ok_result(result, TARGET).reason == "unchanged_pdf_from_prior_week"
    row["last_pdf_first_seen"] = "2026-12-04"
    assert bf.freshness_verdict_for_ok_result(result, TARGET).status != "stale"
    row["last_pdf_first_seen"] = "2026-11-30"  # Monday: last week's late post
    assert bf.freshness_verdict_for_ok_result(result, TARGET).status == "stale"
