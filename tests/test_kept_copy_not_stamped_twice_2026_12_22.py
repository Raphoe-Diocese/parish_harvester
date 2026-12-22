"""22/12/2026 trial re-run: 415 kept papers got the header strip a second time.

The fixtures are three published newsletters (docs/parishes): text, scanned
and rotated. Each already carries its header.
"""

import hashlib
import json
import shutil
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pymupdf
import pytest

from harvester.fetcher import FetchResult
from harvester.keep_this_week import keep_this_weeks_good
from harvester.parish_status import build_parish_status
from harvester.report import generate_report
from harvester.stitcher import stitch_mega_pdf

T = date(2026, 12, 20)
FIXTURES = Path(__file__).parent / "fixtures"
URL = "https://example.ie/bulletin.pdf"


def _stitch(tmp_path, source):
    cur = tmp_path / "current"
    cur.mkdir(exist_ok=True)
    pdf = shutil.copyfile(source, cur / "p.pdf")
    res = SimpleNamespace(key="p", display_name="Second Name", url=URL, status="ok",
                          file_path=Path(pdf), is_stale=False, is_fallback=False)
    out = tmp_path / "mega.pdf"
    stitch_mega_pdf([res], cur, tmp_path / "b", T, output_path=out)
    with pymupdf.open(out) as doc:
        return doc[0].get_text(), len(doc)


@pytest.mark.parametrize("name", ["stamped_text", "stamped_picture", "stamped_rotated"])
def test_published_copy_is_not_stamped_or_tidied_again(tmp_path, name):
    source = FIXTURES / f"{name}.pdf"
    with pymupdf.open(source) as doc:
        before, pages, size = doc[0].get_text(), len(doc), doc[0].rect
    text, count = _stitch(tmp_path, source)
    assert "Second Name" not in text
    assert text.count("http") == before.count("http") and count == pages
    with pymupdf.open(tmp_path / "mega.pdf") as doc:
        assert doc[0].rect == size


def test_a_fresh_download_is_still_stamped(tmp_path):
    doc = pymupdf.open()
    doc.new_page().insert_text((30, 80), "Parish Newsletter Sunday 20th December 2026 with Mass times")
    doc.save(tmp_path / "fresh.pdf")
    assert "Second Name" in _stitch(tmp_path, tmp_path / "fresh.pdf")[0]


def _pdf(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open()
    doc.new_page().insert_text((30, 80), text)
    path.write_bytes(doc.tobytes())
    return path


def _rerun(tmp_path, new_url, new_text, *, same_bytes=False):
    published = tmp_path / "docs" / "d" / "p.pdf"
    published.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(FIXTURES / "stamped_picture.pdf", published)  # prints no date
    new = _pdf(tmp_path / "new.pdf", new_text)
    row = {
        "outcome": "ok", "url": URL + "?bulletin_date=2026-12-13", "full_run_week": "2026-12-20",
        "last_pdf_week": "2026-12-20", "last_pdf_first_seen": "2026-12-17",
        "last_pdf_sha256": hashlib.sha256(new.read_bytes()).hexdigest() if same_bytes else "a" * 64,
    }
    status = {"target_date": "2026-12-20", "parishes": {"p": row}}
    path = tmp_path / "parish_status.json"
    path.write_text(json.dumps(status))
    results = [FetchResult(key="p", display_name="P", status="ok", url=new_url, file_path=new, file_type="pdf")]
    keep_this_weeks_good(results, T, tmp_path / "raw", path, tmp_path / "docs")
    return results, status, new


@pytest.mark.parametrize("url, same_bytes", [
    (URL + "?bulletin_date=2026-12-20", False),
    ("https://example.ie/moved.pdf", True),
])
def test_the_same_paper_again_uses_the_fresh_download(tmp_path, url, same_bytes):
    results, _, new = _rerun(tmp_path, url, "Mass Times", same_bytes=same_bytes)
    assert results[0].file_path == new


def test_same_address_now_holding_another_week_is_not_taken(tmp_path):
    results, _, new = _rerun(tmp_path, URL, "Parish Newsletter\nSunday 27th December 2026")
    assert results[0].file_path != new


def test_a_kept_copy_keeps_its_fingerprint_and_first_seen(tmp_path):
    results, status, new = _rerun(tmp_path, "https://example.ie/old.pdf", "Mass Times")
    assert results[0].file_path != new
    report = tmp_path / "report.json"
    generate_report(results, raw_dir=tmp_path / "raw", current_dir=tmp_path / "cur",
                    report_json=report, report_txt=tmp_path / "report.txt", target=T)
    row = build_parish_status(json.loads(report.read_text()), parishes_dir=tmp_path / "parishes",
                              consecutive_failures={"x": 0}, disabled_keys=set(),
                              previous_status=status)["parishes"]["p"]
    assert row["last_pdf_sha256"] == "a" * 64
    assert row["last_pdf_first_seen"] == "2026-12-17"
    assert "last_pdf_text_sha256" not in row
