import json

from pypdf import PdfWriter

from scripts.stage_mega_pdf_pair import stage_pair


def _pair(root, week, marker, *, map_name=None):
    root.mkdir(exist_ok=True)
    pdf = root / "kerry_mega_bulletin.pdf"
    writer = PdfWriter()
    for _ in range(3):
        writer.add_blank_page(150, 150)
    writer.add_metadata({"/Title": marker.decode()})
    writer.write(pdf)
    pdf.with_suffix(".pages.json").write_text(json.dumps({
        "date": week, "pdf": map_name or pdf.name,
        "parishes": {"milltown": {"start_page": 2, "end_page": 3}},
    }))
    return pdf


def test_manual_or_ocr_publish_never_overwrites_known_pair(tmp_path):
    current = _pair(tmp_path / "live", "2026-12-06", b"right")
    later = _pair(tmp_path / "artifact", "2026-12-06", b"unrelated same-week copy")
    assert not stage_pair(later, current, replacement="never")
    assert b"(right)" in current.read_bytes()


def test_missing_invalid_or_older_map_never_replaces_pair(tmp_path):
    current = _pair(tmp_path / "live", "2026-12-06", b"right")
    old = _pair(tmp_path / "artifact", "2026-11-29", b"old")
    assert not stage_pair(old, current, replacement="no-older")
    bad = _pair(tmp_path / "bad", "2026-12-13", b"wrong index", map_name="raphoe.pdf")
    assert not stage_pair(bad, current, replacement="no-older")
    bad.with_suffix(".pages.json").unlink()
    assert not stage_pair(bad, current, replacement="no-older")
    assert b"(right)" in current.read_bytes()


def test_new_harvest_or_missing_committed_pair_stages_both_files(tmp_path):
    target = tmp_path / "live" / "kerry_mega_bulletin.pdf"
    old = _pair(tmp_path / "old", "2026-12-06", b"seed")
    fresh = _pair(tmp_path / "fresh", "2026-12-13", b"current issue")
    assert stage_pair(old, target, replacement="never")
    assert stage_pair(fresh, target, replacement="no-older")
    assert target.read_bytes() == fresh.read_bytes()
    assert target.with_suffix(".pages.json").read_bytes() == fresh.with_suffix(".pages.json").read_bytes()

def test_map_cannot_reference_pages_outside_the_pdf(tmp_path):
    source = _pair(tmp_path / "artifact", "2026-12-06", b"three pages")
    index = source.with_suffix(".pages.json")
    data = json.loads(index.read_text())
    data["parishes"]["milltown"]["end_page"] = 4
    index.write_text(json.dumps(data))
    assert not stage_pair(source, tmp_path / "live" / source.name, replacement="no-older")


def test_invalid_public_map_is_withheld_without_removing_pdf(tmp_path):
    from scripts.stage_mega_pdf_pair import drop_invalid_maps

    pdf = _pair(tmp_path, "2026-12-06", b"download still works")
    index = pdf.with_suffix(".pages.json")
    index.write_text('{"pdf": "wrong.pdf"}')
    assert drop_invalid_maps(tmp_path) == 1
    assert not index.exists() and pdf.exists()
