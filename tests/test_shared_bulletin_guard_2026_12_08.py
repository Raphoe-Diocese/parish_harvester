"""Wrong copies (Kerry/Milltown) are held back; genuine joint bulletins stay; Source text links."""
import json
from datetime import date
from pathlib import Path
from types import SimpleNamespace

from harvester import shared_bulletins as sb


def _res(tmp, key, name, body, url):
    f = tmp / f"{key}.pdf"
    f.write_bytes(body)
    return SimpleNamespace(key=key, display_name=name, status="ok", file_path=f, url=url)


def _patch(monkeypatch, shas):
    import harvester.bulletin_freshness as bf
    monkeypatch.setattr(bf, "pdf_sha256", lambda p: shas[Path(p).stem])
    monkeypatch.setattr(bf, "pdf_text_sha256", lambda p: None)
    monkeypatch.setattr(sb, "_pdf_text", lambda p: "")


def test_identical_files_rejected_unless_declared(tmp_path, monkeypatch):
    monkeypatch.setattr(sb, "load_partners", lambda d=None: {"b1": {"b2"}, "b2": {"b1"}})
    _patch(monkeypatch, {"a1": "x", "a2": "x", "b1": "y", "b2": "y", "c1": "z"})
    res = [_res(tmp_path, k, k, b"%PDF", "https://e/" + k) for k in ("a1", "a2", "b1", "b2", "c1")]
    bad = sb.reject_wrong_copies(res, date(2026, 12, 6))
    assert set(bad) == {"a1", "a2"}


def test_clash_with_saved_status_of_other_diocese(tmp_path, monkeypatch):
    monkeypatch.setattr(sb, "load_partners", lambda d=None: {})
    _patch(monkeypatch, {"d1": "x"})
    res = [_res(tmp_path, "d1", "d1", b"%PDF", "https://e/d1")]
    rows = {"o1": {"outcome": "ok", "last_pdf_sha256": "x", "last_pdf_week": "2026-12-06"}}
    assert "d1" in sb.reject_wrong_copies(res, date(2026, 12, 6), rows)
    rows["o1"]["last_pdf_week"] = "2026-11-29"
    assert not sb.reject_wrong_copies(res, date(2026, 12, 6), rows)


def test_declarations_in_repo():
    assert sb.is_declared_shared("brayholyredeemer", "brayqueenofpeace")
    assert sb.is_declared_shared("ahascragh", "dromahair") is False
    assert sb.is_declared_shared("skibbereen", "raththeislands")


def test_bray_not_flagged_as_duplicates():
    import sys
    sys.path.insert(0, "scripts")
    import enrich_site as E
    page = "<body><p>" + ("Mass times Bray newsletter text. " * 30) + "</p></body>"
    pages = {}
    status = {"parishes": {}}
    d = Path(__import__("tempfile").mkdtemp())
    for k in ("brayholyredeemer", "brayqueenofpeace", "kerryfake1", "kerryfake2"):
        body = page if k.startswith("bray") else page.replace("Bray", "Other")
        (d / f"{k}.html").write_text(body, encoding="utf-8")
        pages[k] = d / f"{k}.html"
        status["parishes"][k] = {"outcome": "ok", "display_name": k}
    dupes = E.duplicate_groups(status, pages)
    assert "brayholyredeemer" not in dupes and "kerryfake1" in dupes


def test_source_text_link_on_christmas_and_events_not_in_plain_copy():
    import sys
    sys.path.insert(0, "scripts")
    import enrich_site as E
    entry = {"name": "Bray", "date_uk": "06/12/2026", "href": "/p/bray/", "ocr_href": "/p/bray-ocr/",
             "item_urls": ["/p/bray/?find=Mass#panel-ocr"], "time_urls": {}}
    assert ">Source text</a>" in E._from_line(entry)
    ev = {"parishes": [{"name": "Bray", "date_uk": "06/12/2026", "href": "/p/bray/", "url": "/p/bray/?find=x#panel-ocr"}]}
    assert ">Source text</a>" in E._event_sources(ev)
    plain = E._christmas_plain("H", [{"name": "Bray", "date_uk": "06/12/2026", "times": {"eve": ["6pm"], "day": []}, "time_urls": {"eve": ["/p/bray/?find=6pm"], "day": []}}])
    assert "Source text" not in plain


def test_deploy_pages_monday_schedule_keeps_triggers():
    import yaml
    wf = yaml.safe_load((Path(__file__).resolve().parent.parent / ".github/workflows/deploy-pages.yml").read_text())
    on = wf.get("on") or wf.get(True)
    assert {"workflow_run", "push", "workflow_dispatch", "schedule"} <= set(on)
    assert all(c["cron"].endswith("* * 1") for c in on["schedule"])


def test_url_path_case_is_kept_so_different_kerry_files_are_not_one_source():
    """Allihies and Ballinskelligs (Kerry, 13/12/2026) have two different PDFs whose names differ only by case."""
    a = sb.normalized_source_url("https://www.dioceseofkerry.ie/wp-content/uploads/2026/12/Newsletter-13th-Dec-2026.pdf")
    b = sb.normalized_source_url("https://WWW.dioceseofkerry.ie/wp-content/uploads/2026/12/newsletter-13th-Dec-2026.pdf")
    assert a != b
    same = sb.normalized_source_url("https://WWW.example.ie/x/File.pdf?bulletin_date=2026-12-13")
    assert same == sb.normalized_source_url("https://www.example.ie/x/File.pdf")


def test_kerry_allihies_ballinskelligs_different_files_both_kept(tmp_path, monkeypatch):
    monkeypatch.setattr(sb, "load_partners", lambda d=None: {})
    _patch(monkeypatch, {"allihies": "x", "ballinskelligs": "y"})
    res = [
        _res(tmp_path, "allihies", "Allihies", b"%PDF", "https://www.dioceseofkerry.ie/wp-content/uploads/2026/12/Newsletter-13th-Dec-2026.pdf"),
        _res(tmp_path, "ballinskelligs", "Ballinskelligs/Prior", b"%PDF", "https://www.dioceseofkerry.ie/wp-content/uploads/2026/12/newsletter-13th-Dec-2026.pdf"),
    ]
    assert sb.reject_wrong_copies(res, date(2026, 12, 13)) == {}
    # The same exact file under two undeclared parishes is still held back.
    res[1].url = res[0].url
    assert set(sb.reject_wrong_copies(res, date(2026, 12, 13))) == {"allihies", "ballinskelligs"}
