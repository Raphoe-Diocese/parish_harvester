import hashlib
import json

from ocr import generate_bulletin_pages as gen


def test_receipt_records_exact_pdf_map_and_standalone(tmp_path, monkeypatch):
    monkeypatch.setattr(gen, "BULLETINS_DIR", tmp_path)
    monkeypatch.setenv("GITHUB_RUN_ID", "123")
    edition = "2026-12-06"
    pdf = tmp_path / "achonry_mega_bulletin.pdf"
    index = pdf.with_suffix(".pages.json")
    ocr = tmp_path / "raw.html"
    viewer = tmp_path / f"achonry-{edition}.html"
    text = tmp_path / f"achonry-{edition}-ocr.html"
    pdf.write_bytes(b"test PDF bytes")
    index.write_text(json.dumps({"date": edition, "pdf": pdf.name, "parishes": {"curry": {"start_page": 1, "end_page": 1}}}), encoding="utf-8")
    for path in (ocr, viewer, text):
        path.write_text(path.name, encoding="utf-8")
    gen._write_source_receipt("achonry", edition, pdf, ocr, viewer, text)
    receipt = json.loads(gen._receipt_path("achonry", edition).read_text(encoding="utf-8"))
    digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    assert receipt["schema_version"] == 1
    assert receipt["diocese"] == "achonry" and receipt["edition"] == edition
    assert receipt["pdf"] == {"name": pdf.name, "sha256": digest(pdf)}
    assert receipt["page_map"] == {"name": index.name, "sha256": digest(index)}
    assert receipt["ocr"] == {
        "input_sha256": digest(ocr), "run_id": "123",
        "viewer": {"name": viewer.name, "sha256": digest(viewer)},
        "text": {"name": text.name, "sha256": digest(text)},
    }


def test_wrong_or_missing_sibling_map_does_not_make_receipt(tmp_path, monkeypatch):
    monkeypatch.setattr(gen, "BULLETINS_DIR", tmp_path)
    edition = "2026-12-06"
    pdf = tmp_path / "achonry_mega_bulletin.pdf"
    index = pdf.with_suffix(".pages.json")
    gen._write_source_receipt("achonry", edition, pdf, pdf, pdf, pdf)
    assert not gen._receipt_path("achonry", edition).exists()
    index.write_text(json.dumps({"date": "2026-11-29", "pdf": pdf.name, "parishes": {"curry": {}}}), encoding="utf-8")
    gen._write_source_receipt("achonry", edition, pdf, pdf, pdf, pdf)
    assert not gen._receipt_path("achonry", edition).exists()


def _publication(tmp_path, monkeypatch):
    bulletins = tmp_path / "bulletins"
    mega = tmp_path / "mega_pdf"
    bulletins.mkdir()
    mega.mkdir()
    monkeypatch.setattr(gen, "BULLETINS_DIR", bulletins)
    edition = "2026-12-06"
    pdf = mega / "achonry_mega_bulletin.pdf"
    index = pdf.with_suffix(".pages.json")
    text = bulletins / f"achonry-{edition}-ocr.html"
    viewer = bulletins / f"achonry-{edition}.html"
    pdf.write_bytes(b"right PDF")
    index.write_text(json.dumps({"date": edition, "pdf": pdf.name, "parishes": {"curry": {"start_page": 1, "end_page": 1}}}))
    text.write_text("right OCR")
    viewer.write_text("right viewer")
    gen._write_source_receipt("achonry", edition, pdf, viewer, viewer, text)
    return bulletins, pdf, index, text, viewer


def test_publish_accepts_complete_coherent_set(tmp_path, monkeypatch):
    from scripts.verify_ocr_sources import apply, candidate_is_bound
    folder, pdf, index, text, viewer = _publication(tmp_path, monkeypatch)
    assert candidate_is_bound(pdf, folder)
    assert apply(tmp_path) == (1, 0, 0)
    assert text.read_text() == "right OCR"


def test_publish_hides_known_conflicting_ocr_not_pdf(tmp_path, monkeypatch):
    from scripts.verify_ocr_sources import apply, candidate_is_bound
    folder, pdf, index, text, viewer = _publication(tmp_path, monkeypatch)
    pdf.write_bytes(b"other same week PDF")
    assert not candidate_is_bound(pdf, folder)
    assert apply(tmp_path) == (0, 1, 0)
    assert "being checked" in text.read_text() and "being checked" in viewer.read_text()
    assert pdf.read_bytes() == b"other same week PDF"


def test_legacy_or_obsolete_receipt_does_not_remove_text(tmp_path, monkeypatch):
    from scripts.verify_ocr_sources import apply
    folder, pdf, index, text, viewer = _publication(tmp_path, monkeypatch)
    text.write_text("legacy OCR")
    viewer.write_text("legacy viewer")
    assert apply(tmp_path) == (0, 0, 1)
    assert text.read_text() == "legacy OCR"
    next(folder.glob("*.receipt.json")).unlink()
    assert apply(tmp_path) == (0, 0, 1)
    assert viewer.read_text() == "legacy viewer"


def test_preserve_verified_text_when_only_other_variant_changes(tmp_path, monkeypatch):
    from scripts.verify_ocr_sources import apply
    folder, pdf, index, text, viewer = _publication(tmp_path, monkeypatch)
    viewer.write_text("unverified replacement viewer")
    assert apply(tmp_path) == (0, 1, 0)
    assert text.read_text() == "right OCR"
    assert "being checked" in viewer.read_text()


def test_diocese_page_does_not_republish_same_confirmed_conflicting_ocr(tmp_path, monkeypatch):
    from scripts.verify_ocr_sources import apply

    folder, pdf, index, text, viewer = _publication(tmp_path, monkeypatch)
    wrong = "<section><p>Wrong source text</p></section>"
    html = (
        '<a href="/mega_pdf/achonry_mega_bulletin.pdf">Open PDF</a>'
        f'<div id="ocr-panel">{wrong}</div><div class="note-box">Please check PDF</div>'
    )
    viewer.write_text(html)
    text.write_text(f'<div class="ocr-body">{wrong}</div><p class="note-box">Check PDF</p>')
    embedded = tmp_path / "dioceses" / "achonry" / "index.html"
    embedded.parent.mkdir(parents=True)
    embedded.write_text(html)
    gen._write_source_receipt("achonry", "2026-12-06", pdf, viewer, viewer, text)
    pdf.write_bytes(b"Different PDF now deployed")

    assert apply(tmp_path) == (0, 1, 0)
    result = embedded.read_text()
    assert "Wrong source text" not in result
    assert "Searchable text is being checked" in result
    assert 'href="/mega_pdf/achonry_mega_bulletin.pdf"' in result
    assert "being checked" in viewer.read_text() and "being checked" in text.read_text()


def test_different_embedded_ocr_is_not_withheld_without_proof(tmp_path, monkeypatch):
    from scripts.verify_ocr_sources import apply

    folder, pdf, index, text, viewer = _publication(tmp_path, monkeypatch)
    viewer.write_text('<div id="ocr-panel"><p>Old</p></div><div class="note-box">Check PDF</div>')
    embedded = tmp_path / "dioceses" / "achonry" / "index.html"
    embedded.parent.mkdir(parents=True)
    other = '<div id="ocr-panel"><p>Independently generated</p></div><div class="note-box">Check PDF</div>'
    embedded.write_text(other)
    gen._write_source_receipt("achonry", "2026-12-06", pdf, viewer, viewer, text)
    pdf.write_bytes(b"Different PDF now deployed")

    assert apply(tmp_path) == (0, 1, 0)
    assert embedded.read_text() == other


def _current_page(tmp_path, body, edition="2026-12-06"):
    page = tmp_path / "dioceses" / "achonry" / "index.html"
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text(
        f'<iframe data-pdf-url="/mega_pdf/achonry_mega_bulletin.pdf?d={edition}&amp;h=20261208T2023"></iframe>'
        f'<div id="ocr-panel">{body}</div><div class="note-box">Original PDF above</div>',
        encoding="utf-8",
    )
    return page


def test_holds_reformatted_current_text_when_current_pdf_or_map_changed(tmp_path, monkeypatch):
    from scripts.verify_ocr_sources import apply

    _, pdf, index, text, viewer = _publication(tmp_path, monkeypatch)
    viewer.write_text('<div id="ocr-panel"><p>Old wrong parish</p></div><div class="note-box">Check PDF</div>')
    gen._write_source_receipt("achonry", "2026-12-06", pdf, viewer, viewer, text)
    current = _current_page(tmp_path, "<header>New template</header><p>Old wrong parish</p>")
    parish = tmp_path / "parishes" / "achonry" / "valid.html"
    parish.parent.mkdir(parents=True)
    parish.write_text("Current independent parish reader")
    # Model the final deploy selection or post-staging quarantine changing the
    # page map without regenerating its diocesan OCR.
    index.write_text(index.read_text() + "\n")

    assert apply(tmp_path) == (0, 1, 0)
    assert "Old wrong parish" not in current.read_text()
    assert "Searchable text is being checked" in current.read_text()
    assert 'data-pdf-url="/mega_pdf/achonry_mega_bulletin.pdf' in current.read_text()
    assert parish.read_text() == "Current independent parish reader"


def test_proved_conflict_does_not_overwrite_explicitly_other_edition(tmp_path, monkeypatch):
    from scripts.verify_ocr_sources import apply

    _, pdf, _, text, viewer = _publication(tmp_path, monkeypatch)
    old = "<p>This is another edition</p>"
    viewer.write_text(f'<div id="ocr-panel">{old}</div><div class="note-box">Check PDF</div>')
    gen._write_source_receipt("achonry", "2026-12-06", pdf, viewer, viewer, text)
    current = _current_page(tmp_path, old, edition="2026-12-13")
    pdf.write_bytes(b"Other PDF")

    assert apply(tmp_path) == (0, 1, 0)
    assert old in current.read_text()


def test_coherent_rebuild_restores_embedded_text_from_verified_dated_viewer(tmp_path, monkeypatch):
    from scripts.verify_ocr_sources import apply

    _, pdf, _, text, viewer = _publication(tmp_path, monkeypatch)
    right = '<h2 id="ocr-parish-curry">Correct parish from final PDF</h2>'
    viewer.write_text(f'<div id="ocr-panel">{right}</div><div class="note-box">Check PDF</div>')
    gen._write_source_receipt("achonry", "2026-12-06", pdf, viewer, viewer, text)
    current = _current_page(tmp_path, "<p>Searchable text is being checked, or an older copy</p>")

    assert apply(tmp_path) == (1, 0, 0)
    assert right in current.read_text()
    assert "being checked" not in current.read_text()


def test_previously_held_dated_artifacts_cannot_allow_stale_current_text(tmp_path, monkeypatch):
    from scripts.verify_ocr_sources import apply

    _, pdf, _, _, _ = _publication(tmp_path, monkeypatch)
    pdf.write_bytes(b"Different PDF now deployed")
    assert apply(tmp_path) == (0, 1, 0)
    current = _current_page(tmp_path, "<p>Stale panel restored by a snapshot</p>")

    assert apply(tmp_path) == (0, 1, 0)
    assert "Stale panel" not in current.read_text()
    assert "Searchable text is being checked" in current.read_text()
