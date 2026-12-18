"""Preserve dates, clocks and venues printed on consecutive OCR lines."""
from datetime import date

from scripts import enrich_site as es


def test_recover_killimer_concert_start_and_venue():
    # 13 December 2026 Killimer & Knockerra original, page 2.
    # https://www.parishpress.ie/parishes/killaloe/killimer.pdf#page=2
    day = date(2026, 12, 18)
    line = "Concert 2026 takes place on December 18th"
    next_line = "8pm, Ennis Cathedral - guest soloists"
    source = f"<p>Cantare Choir & Festival Orchestra Christmas</p><p>{line}</p><p>{next_line}</p>"
    assert es.event_items(source, day) == [(day, f"{line} {next_line}")]
    for before, after in (
        (line, "8pm Mass, Ennis Cathedral"),
        (line, "December 20th 8pm, Ennis Cathedral"),
        ("Saturday 19th December", next_line),
        (line, "8pm, Christmas Concert at Ennis Cathedral"),
        (line + " at 6pm", next_line),
    ):
        assert es._event_lines([before, after]) == [before, after]


def test_pdf_clock_recovery_requires_unique_same_day_printed_evidence():
    raw = "8.30 10.30 a.m. & 12 noon"
    title = "CHRISTMAS DAY - Masses"
    printed = "8.30 a.m., 10.30 a.m. & 12 noon"
    good = f"{title}\n{printed}"
    recover = es._printed_day_clock_recovery
    assert recover([good], "day", raw, 2026) == (1, printed)
    for pages in (
        [good, good],
        [good.replace("Masses", "Confessions")],
        [good.replace("CHRISTMAS DAY", "CHRISTMAS EVE")],
        [good.replace(printed, "       " + printed)],
        [good.replace("10.30 a.m.", "10.30 p.m.")],
        [good.replace("8.30", "8.45")],
        [good.replace(printed, "Other notices\n" + printed)],
        [good.replace(printed, "Sacred Heart Church: " + printed)],
    ):
        assert recover(pages, "day", raw, 2026) is None


def test_recovery_requires_original_digest_and_no_other_held_row(tmp_path, monkeypatch):
    import hashlib
    from types import SimpleNamespace

    pdf = tmp_path / "source.pdf"
    pdf.write_bytes(b"%PDF-1.7 fixture")
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    printed = "8.30 a.m., 10.30 a.m. & 12 noon"
    calls = []

    def extract(*args, **kwargs):
        calls.append(kwargs["input"])
        return SimpleNamespace(stdout=f"CHRISTMAS DAY - Masses\n{printed}\f".encode())

    monkeypatch.setattr(es.subprocess, "run", extract)
    row = {"outcome": "ok", "last_pdf_sha256": digest}
    times = {"eve": ["Vigil Mass 7pm"], "day": []}
    h = {"day": "day", "line": "8.30 10.30 a.m. & 12 noon", "reason": "time without a clear am/pm"}
    assert es._recover_held_mass_clocks(pdf, dict(row, last_pdf_sha256="a"*64), times, [h], 2026) == {}
    assert es._recover_held_mass_clocks(pdf, row, times, [h, dict(h, line="9pm")], 2026) == {}
    assert not calls
    assert es._recover_held_mass_clocks(pdf, row, times, [h], 2026) == {"day": (1, printed)}
    assert len(calls) == 1


def test_long_bulletin_concert_keeps_complete_dated_clause_not_unrelated_prose():
    day = date(2026, 12, 18)
    prefix = "Cantare Choir &amp; Festival Orchestra Christmas"
    date_line = "Concert 2026 takes place on December 18th"
    time_place = "8pm, Ennis Cathedral"
    prose = " - guest soloists " + 20 * "include separate words about the performances "
    source = f"<p>{prefix} {date_line}</p><p>{time_place}{prose}.</p>"
    rows = es.complete_event_items(es.event_items(source, day), source)
    assert len(rows) == 1
    assert rows[0][:2] == (day, "Cantare Choir & Festival Orchestra Christmas " + date_line + " " + time_place + ".")
    assert rows[0][2].startswith("Cantare Choir & Festival Orchestra Christmas")
    stopped = source.replace(".</p>", " concert is cancelled.</p>")
    assert not es.complete_event_items(es.event_items(stopped, day), stopped)
