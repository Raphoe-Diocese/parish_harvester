"""Old Word .doc newsletters convert automatically (Frank, 07/12/2026).

Uploads, email-in and the upload page accept Word 97–2003 .doc files; the
harvest converts them with the same LibreOffice path that already handles
OLE .doc links (Charleville).
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest

from harvester import parish_uploads
from harvester.parish_uploads import OLE_MAGIC, ParishUpload, copy_upload_as_pdf, parse_upload_name

REPO = Path(__file__).resolve().parent.parent
WHEN = datetime(2026, 12, 7, 10, 0, 0, tzinfo=timezone.utc)


def test_doc_upload_name_is_accepted():
    key, when = parse_upload_name("2026-12-07 10-00-00 charleville.doc")
    assert key == "charleville"
    assert when == WHEN


def test_doc_upload_is_converted(tmp_path, monkeypatch):
    src = tmp_path / "2026-12-07 10-00-00 charleville.doc"
    src.write_bytes(OLE_MAGIC + b"\0" * 512)
    seen: list[bytes] = []

    async def fake_convert(data: bytes) -> bytes:
        seen.append(data)
        return b"%PDF-1.4 converted"

    monkeypatch.setattr("harvester.replay._convert_docx_to_pdf_bytes", fake_convert)
    dest, kind = copy_upload_as_pdf(ParishUpload("charleville", WHEN, src), tmp_path / "raw")
    assert kind == "docx_to_pdf"
    assert seen and seen[0].startswith(OLE_MAGIC)
    assert dest.read_bytes().startswith(b"%PDF-")


def test_doc_upload_that_is_not_word_is_refused(tmp_path):
    src = tmp_path / "2026-12-07 10-00-00 charleville.doc"
    src.write_bytes(b"<html>not a word file</html>")
    with pytest.raises(ValueError):
        copy_upload_as_pdf(ParishUpload("charleville", WHEN, src), tmp_path / "raw")
    assert parish_uploads._looks_like_old_word(src) is False


def test_every_door_lets_doc_in():
    assert "docx,doc}" in (REPO / "scripts/fetch_parish_uploads.sh").read_text()
    code = (REPO / "uploader/apps_script/Code.gs").read_text()
    assert "doc: 'application/msword'" in code
    assert "if (ext === 'doc')" in code
    email = (REPO / "uploader/apps_script/EmailIn.gs").read_text()
    assert "ext: 'doc'" in email
    page = (REPO / "docs/upload/index.html").read_text()
    assert ".doc,application/msword" in page
    js = (REPO / "docs/assets/uploader.js").read_text()
    assert 'return "doc"' in js
