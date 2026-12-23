"""Raphoe's right paper put in by hand; Killimor, Limavady and Maghera taken down (Frank yes, 22/12/2026)."""
import json
from datetime import date
from pathlib import Path

import pytest
from reportlab.pdfgen import canvas

from scripts import put_in_parish_paper as tool
from scripts import withhold_misfiled_kerry as withhold


def _pdf(path: Path, *pages: str) -> Path:
    c = canvas.Canvas(str(path), pagesize=(595, 842))
    for text in pages:
        for i, line in enumerate(text.split("\n")):
            c.drawString(60, 700 - 20 * i, line)
        c.showPage()
    c.save()
    return path


def test_only_the_one_parish_moves(tmp_path):
    import pypdf

    book = _pdf(tmp_path / "x_mega_bulletin.pdf", "Alpha paper", "Sorry, no posts found", "Gamma one", "Gamma two")
    paper = _pdf(tmp_path / "new.pdf", "Beta page one", "Beta page two")
    layout = {"parishes": {"a": {"display_name": "Alpha", "start_page": 1, "end_page": 1},
                           "b": {"display_name": "Beta", "start_page": 2, "end_page": 2},
                           "g": {"display_name": "Gamma", "start_page": 3, "end_page": 4}}}
    assert tool.swap_pages(book, layout, "b", paper, "https://b.ie/") == (2, 2, 1)
    words = [p.extract_text() for p in pypdf.PdfReader(book).pages]
    assert [w.split("\n")[0] for w in (words[0], words[3], words[4])] == ["Alpha paper", "Gamma one", "Gamma two"]
    assert "Beta page one" in words[1] and "Beta page two" in words[2] and "no posts" not in " ".join(words)
    assert [(r["start_page"], r["end_page"]) for r in layout["parishes"].values()] == [(1, 1), (2, 3), (4, 5)]


def test_text_section_swapped_and_later_pages_renumbered():
    head = '<header class="ocr-parish-masthead" data-parish-name="{0}"><h2>{0}</h2></header>\n<p class="page-label">Page {1}</p>'
    text = "".join(head.format(n, p) + f"<p>{n} words</p>\n<hr>\n" for n, p in (("A", 1), ("B", 2), ("C", 3)))
    out = tool.swap_text(text, "B", '<p class="page-label">Page 2</p><p>new</p>', 2, 1)
    assert "B words" not in out and "<p>new</p>" in out and "A words" in out and "C words" in out
    assert [m[2] for m in tool.LABEL.finditer(out)] == ["1", "2", "4"]


@pytest.mark.parametrize("front", ["Raphoe\nSorry, no posts found", "Newsletter\nSunday 13 December 2026"])
def test_a_paper_not_dated_this_week_is_refused(tmp_path, front):
    status = tmp_path / "s.json"
    status.write_text(json.dumps({"target_date": "2026-12-20", "parishes": {"b": {}}}))
    with pytest.raises(ValueError, match="not put in"):
        tool.put_in("raphoe", "b", _pdf(tmp_path / "p.pdf", front), "u", "w", tmp_path, status)


def test_the_wrong_papers_are_named_by_exact_file():
    rules = {k: i for i in withhold.REVIEWED if i.issue == "2026-12-20" for k in i.names}
    assert set(rules) == {"killimor", "limavadyparish", "parishofmaghera",  # 22/12/2026
                          "dromore", "greystones", "kilquade", "fairview", "movilleparish", "stgerardsparish"}  # 23/12/2026
    assert all(i.kind == "reviewed" and len(i.digest) == 64 for i in rules.values())


def test_raphoe_christmas_times():
    entry = json.loads(Path("parishes/christmas_2026/raphoe.json").read_text())["parishes"]["drive-1jmslbrliw"]
    got = {(s["date"], s["church"], s["time_24"]) for s in entry["services"]}
    assert got == {
        ("2026-12-24", "Raphoe", "16:00"), ("2026-12-24", "Convoy", "18:00"), ("2026-12-24", "Drumkeen", "20:00"),
        ("2026-12-25", "Convoy", "09:30"), ("2026-12-25", "Raphoe", "11:00"), ("2026-12-25", "Drumkeen", "13:30"),
        ("2026-12-26", "Convoy", "18:00"), ("2026-12-26", "Drumkeen", "19:30"),
    }
    assert date.fromisoformat(entry["newsletter_date"]) == date(2026, 12, 20)


def test_the_run_report_gets_the_same_paper(tmp_path):
    """22/12/2026: only the status was changed, and the next tidy-up put Raphoe's broken address back."""
    import json

    from scripts.put_in_parish_paper import write_report_row

    report = tmp_path / "report.json"
    old = {"downloaded": [{"parish": "a", "display_name": "An Spid\u00e9al", "url": "https://a.ie/x.pdf"},
                          {"parish": "raphoe", "display_name": "Raphoe", "url": "https://r.ie/broken", "file_type": "html_render"}]}
    report.write_text(json.dumps(old, indent=2), encoding="utf-8")
    write_report_row(report, "raphoe", {"url": "https://r.ie/bulletin.pdf", "bulletin_date": "2026-12-20", "last_pdf_sha256": "f" * 64})
    raw = report.read_text(encoding="utf-8")
    first, second = json.loads(raw)["downloaded"]
    assert first == old["downloaded"][0] and raw.isascii()
    assert (second["url"], second["bulletin_date"], second["file_type"]) == ("https://r.ie/bulletin.pdf", "2026-12-20", "pdf")


def test_a_parish_missing_from_the_report_stops_it_before_anything_is_written(tmp_path, monkeypatch):
    import json

    status, report = tmp_path / "status.json", tmp_path / "report.json"
    status.write_text(json.dumps({"target_date": "2026-12-20", "parishes": {"b": {}}}), encoding="utf-8")
    report.write_text('{"downloaded": []}', encoding="utf-8")
    monkeypatch.setattr(tool, "saved_bulletin_issue_date", lambda *a, **k: (date(2026, 12, 20), "front_page"))
    monkeypatch.setattr(tool, "_pdf_error_page_reason", lambda *a: None)
    before = status.read_bytes()
    with pytest.raises(ValueError, match="not among the downloaded"):
        tool.put_in("raphoe", "b", _pdf(tmp_path / "p.pdf", "x"), "u", "w", tmp_path, status, report)
    assert status.read_bytes() == before
