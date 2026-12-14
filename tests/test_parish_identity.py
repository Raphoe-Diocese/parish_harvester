from datetime import date
from types import SimpleNamespace

from harvester import bulletin_freshness as bf
from harvester import parish_identity as pid

TARGET = date(2026, 12, 6)


def test_normalize_variants():
    assert pid.normalize("Saint Mary’s & St. John") == "st marys and st john"
    assert pid.normalize("Gaoth Dobhair") == pid.normalize("Gweedore")
    assert pid.normalize("Dún na nGall") == "donegal"


def test_find_term_embedded_and_fuzzy():
    hay = pid.normalize("Email kiltubridparish@gmail.com  Ballyhale parish newsletter")
    assert pid.find_term(hay, {"kiltubrid"})[1] == "embedded"
    assert pid.find_term(pid.normalize("Ballyhal parish"), {"ballyhale"})[1].startswith("fuzzy")
    assert pid.find_term(hay, {"drumshanbo"}) is None


def _terms(*own):
    return {"name": set(own), "alias": set(), "recipe": set(), "evidence": set(), "domain": set(), "partner": set()}


def test_guard_refuses_other_parish_masthead_without_own_name():
    page = "Milltown Parish Newsletter 6 December 2026 Fr X milltown@dioceseofkerry.ie " + "mass times " * 20
    verdict, ev = pid.verdict_for_guard(page, page, _terms("brosna"), {"milltown": {"milltownkerry"}})
    assert verdict == "refuse" and ev["other_in_masthead"]["term"] == "milltown"


def test_guard_passes_when_own_name_present_even_with_neighbour():
    page = "Brosna and Milltown Parish Newsletter 6 December 2026 " + "mass times " * 20
    assert pid.verdict_for_guard(page, page, _terms("brosna"), {"milltown": {"m"}})[0] == "ok"


def test_guard_only_warns_when_no_other_parish_is_named():
    page = "Parish newsletter second Sunday of Advent " + "mass times " * 20
    assert pid.verdict_for_guard(page, page, _terms("brosna"), {"milltown": {"m"}})[0] == "warn"


def test_guard_ignores_diocese_name_in_masthead():
    page = "Diocese of Raphoe Brosna Parish newsletter " + "x " * 40
    verdict, _ = pid.verdict_for_guard(page, page, _terms("brosna"), {"raphoe": {"r"}})
    assert verdict == "ok"


def test_old_issue_letterspaced_week_beginning():
    page = "Ve r y R e v. Aodha n Ca nnon P P 074 95 41135\nFirst S unday of Adv e nt – We e k be ginning: 29th Nov e mbe r 2026\nWeekend Mass Times"
    assert bf.old_issue_from_pages([page], TARGET) == date(2026, 11, 29)


def test_old_issue_not_old_when_header_names_the_sunday():
    page = "Newsletter 29th November 2026 - 6th December 2026\nMass times"
    assert bf.old_issue_from_pages([page], TARGET) is None


def test_old_issue_body_notice_does_not_rescue_an_old_paper():
    page = "Sunday 29th November 2026 First Sunday of Advent " + "x " * 400 + "Tine De launch on Sunday 6th December at 4.00pm"
    assert bf.old_issue_from_pages([page], TARGET) == date(2026, 11, 29)


def test_old_issue_current_undated_and_implausible_are_kept():
    assert bf.old_issue_from_pages(["Sunday 6th December 2026 Second Sunday of Advent"], TARGET) is None
    assert bf.old_issue_from_pages(["Parish news with no printed date"], TARGET) is None
    assert bf.old_issue_from_pages(["Parish news"], TARGET, date(2012, 10, 7)) is None
    assert bf.old_issue_from_pages(["Parish news"], TARGET, date(2026, 11, 29)) == date(2026, 11, 29)


def test_guard_results_refuses_in_report(tmp_path, monkeypatch):
    import fitz

    pdf = tmp_path / "brosna.pdf"
    doc = fitz.open()
    doc.new_page().insert_text((50, 80), "Milltown Parish Newsletter 6 December 2026 milltown@dioceseofkerry.ie Mass times and notices for the week")
    doc.save(pdf)
    r = SimpleNamespace(key="brosna", display_name="Brosna", status="ok", file_path=pdf, url="")
    refusals, warnings = pid.guard_results([r], TARGET)
    assert "brosna" in refusals and "milltown" in refusals["brosna"]


def test_stitch_keeps_old_newsletter_out_of_collated_pdf_even_if_schedule_mentions_target(tmp_path):
    """Ardara 08/12/2026: a 29/11 paper whose body mentions Sunday 6th December stayed in the book."""
    from reportlab.pdfgen import canvas

    from harvester.bulletin_freshness import build_mega_stitch_results

    current = tmp_path / "current"
    current.mkdir()
    pdf = current / "ardara.pdf"
    c = canvas.Canvas(str(pdf))
    y = 760
    for line in ["Church of the Holy Family Newsletter", "First Sunday of Advent - Week beginning: 29th November 2026",
                 "Weekend Mass Times Sunday 11.00am"] + [f"Notice number {i} about the parish" for i in range(30)] + \
                ["Tine De CD launch on Sunday 6th December at 4.00pm in the club house"]:
        c.drawString(40, y, line)
        y -= 16
    c.save()
    report = {"target_date": "2026-12-06", "stale_rejected": [], "downloaded": [
        {"parish": "ardara", "display_name": "Ardara", "url": "https://ardara.ie/notices/newsletter-sun-6th-december/",
         "file": "ardara.pdf", "bulletin_date": "2026-12-06"}]}
    stubs = build_mega_stitch_results(report, current, TARGET)
    assert stubs == []
    assert report["stale_rejected"][0]["parish"] == "ardara"
    assert report["stale_rejected"][0]["bulletin_date_uk"] == "29/11/2026"


def test_split_church_heading_needs_town_and_still_requires_review():
    others = {"antrim": {"antrim"}}
    terms = _terms("st macnissi randalstown")
    page = "Church of St. MacNissi\nPenitential Service for Advent at St Joseph’s Antrim"
    assert pid.verdict_for_guard(page, page, terms, others)[0] == "refuse"
    page += "\nTuesday 15th Randalstown 7.00pm"
    assert pid.verdict_for_guard(page, page, terms, others)[0] == "warn"
    wrong = "Antrim Parish Newsletter\n" + page
    assert pid.verdict_for_guard(wrong, wrong, terms, others)[0] == "refuse"
