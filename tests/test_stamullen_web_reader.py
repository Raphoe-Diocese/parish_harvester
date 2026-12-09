from scripts.stamullen_reader import NOTES, SOURCE
from scripts.withhold_misfiled_kerry import INCIDENTS, apply_incident


def _fixture(root, text):
    directory = root / "parishes" / "meath"
    directory.mkdir(parents=True)
    for suffix in (".html", "-ocr.html", "-pdf.html"):
        (directory / ("stamullen" + suffix)).write_text(text, encoding="utf-8")
    (directory / "stamullen.pdf").write_bytes(b"placeholder")
    status = {"parishes": {"stamullen": {"outcome": "failed", "last_pdf_sha256": "other"}}}
    incident = next(row for row in INCIDENTS if row.kind == "stamullen_web")
    return directory, status, incident


def test_verified_directory_capture_replaced_with_native_source(tmp_path):
    bogus = "Vision Statement: renewed personal encounter with Jesus Christ. /map of parishes"
    folder, status, incident = _fixture(tmp_path, bogus)
    assert apply_incident(tmp_path, status, incident) == {"stamullen"}
    page = (folder / "stamullen.html").read_text(encoding="utf-8")
    assert bogus not in page
    assert '<section id="pp-native-bulletin-source" data-issue="2026-12-06">' in page
    assert f'href="{SOURCE}"' in page
    assert "No publisher PDF is available here" in page
    assert not (folder / "stamullen.pdf").exists()
    for i, note in enumerate(NOTES, 1):
        assert f'<p id="pp-source-{i}">{note}</p>' in page
    for suffix in ("-ocr.html", "-pdf.html"):
        alias = (folder / f"stamullen{suffix}").read_text(encoding="utf-8")
        assert bogus not in alias and 'href="stamullen.html"' in alias
    assert status["parishes"]["stamullen"]["outcome"] != "ok"


def test_does_not_override_a_new_genuine_reader(tmp_path):
    good = "Stamullen & Julianstown parish newsletter 13 December 2026, Mass times."
    folder, status, incident = _fixture(tmp_path, good)
    status["parishes"]["stamullen"]["last_pdf_sha256"] = incident.digest
    (folder / "stamullen-ocr.html").write_text(
        "Vision Statement: renewed personal encounter with Jesus Christ. /map of parishes",
        encoding="utf-8",
    )
    assert apply_incident(tmp_path, status, incident) == set()
    assert (folder / "stamullen.html").read_text(encoding="utf-8") == good
    assert (folder / "stamullen.pdf").is_file()
