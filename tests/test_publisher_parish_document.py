import asyncio
from datetime import date
import json
from pathlib import Path

import pytest

from harvester import replay


SOURCE = "https://www.carryduffsaintfield.co.uk/parishes/mary-mother-of-the-church-saintfield/"
DATE = date(2026, 12, 6)
KEY = "mary-mother-of-the-church-saintfield"
CARRYDUFF = "immaculate-heart-of-mary-carryduff"
SAINTFIELD_FILE = "/app/uploads/2026/12/2026-No-49-6th-December-2026.pdf"


def widget(entries):
    return "<html><script>\n  window.LATEST_BULLETINS = " + json.dumps(entries) + ";\n</script></html>"


def document(url=SAINTFIELD_FILE, label="6 December 2026"):
    return {"file": url, "date": label}


def test_church_picker_selects_exact_key_not_first_document():
    page = widget({CARRYDUFF: document("/carryduff.pdf"), KEY: document()})
    assert replay._publisher_parish_document(page, SOURCE, KEY, DATE) == (
        "https://www.carryduffsaintfield.co.uk" + SAINTFIELD_FILE
    )


@pytest.mark.parametrize("entry", [
    None,
    document(label="29 November 2026"),
    document(url="/newsletter-29-11-2026.pdf"),
    document(url="https://another-parish.example/bulletin.pdf"),
    document(url="/screenshot.jpeg"),
])
def test_wrong_stale_or_missing_church_record_never_tries_neighbor(entry):
    page = widget({CARRYDUFF: document("/carryduff.pdf"), KEY: entry})
    assert replay._publisher_parish_document(page, SOURCE, KEY, DATE) is None


def test_unstructured_link_is_not_a_parish_record():
    assert replay._publisher_parish_document('<a href="/bulletin.pdf">Download</a>', SOURCE, KEY, DATE) is None


def test_success_reads_listing_and_one_document(monkeypatch, tmp_path: Path):
    calls = []
    pdf = b"%PDF-1.4\n%test payload"

    def fetch(url, **kwargs):
        calls.append(url)
        if url == SOURCE:
            entries = {CARRYDUFF: document("/carryduff.pdf"), KEY: document()}
            return widget(entries).encode(), {"content-type": "text/html"}
        return pdf, {"content-type": "application/pdf"}

    monkeypatch.setattr(replay, "_fetch_bytes_with_retries", fetch)
    dest = tmp_path / "bulletin.pdf"
    expected = "https://www.carryduffsaintfield.co.uk" + SAINTFIELD_FILE
    assert asyncio.run(replay._try_publisher_parish_document(
        SOURCE, dest, parish_key=KEY, target_date=DATE,
    )) == (expected, "pdf")
    assert calls == [SOURCE, expected]
    assert dest.read_bytes() == pdf
