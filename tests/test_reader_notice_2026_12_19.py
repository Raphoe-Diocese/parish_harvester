"""The shared 'picked out automatically, check the bulletin' notice (Frank, 19/12/2026).

Readers must never be led to think the Mass, confession or event lists are complete, or that a
missing time means there is no Mass.
"""
import importlib.util
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from harvester.reader_notice import MARK, NONE_SHOWN, NOTICE, add_notice  # noqa: E402
from scripts.mass_times_page import CARE_MORE, CARE_TEXT  # noqa: E402


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


es = _load("enrich_site")
TODAY = date(2026, 12, 8)
GOOD = ("<p>Christmas Masses 2026</p><p>Christmas Eve: St Mary's Church 6pm &amp; 9pm</p>"
        "<p>Christmas Day: St Mary's Church 10am</p>"
        "<p>Christmas Fair in the Parish Hall on Sunday 13th December at 2pm. Everyone welcome.</p>")
BAD_PHRASES = re.compile(
    r"\bno mass(?:es)?\b|there (?:is|are) no mass|complete list|every (?:mass|time|event|parish)|"
    r"all (?:the )?(?:mass )?times|all parishes|nothing (?:is )?missing", re.I)

PAGE = ('<html><head></head><body><div class="page"><header class="header has-hero"><h1>{h}</h1></header>'
        '<div class="ocr-body">text</div></body></html>')


def _site(tmp_path):
    folder = tmp_path / "parishes" / "achonry"
    folder.mkdir(parents=True)
    (folder / "ballyroan-ocr.html").write_text('<html><body><div class="ocr-body">' + GOOD + "</div></body></html>")
    (folder / "ballyroan.html").write_text(PAGE.format(h="Ballyroan Parish Bulletin"))
    (folder / "ballyroan-pdf.html").write_text("<html><body><iframe></iframe></body></html>")
    (folder / "old.html").write_text('<html><head><meta http-equiv="refresh" content="0; url=/x"></head><body></body></html>')
    (tmp_path / "dioceses" / "achonry").mkdir(parents=True)
    (tmp_path / "dioceses" / "achonry" / "index.html").write_text(PAGE.format(h="Achonry parish newsletters"))
    (tmp_path / "index.html").write_text(
        '<html><head></head><body><section><h1>slide</h1></section><main class="content">'
        '<div class="intro pp-welcome"><h1>Home</h1></div></main></body></html>')
    status = {"parishes": {"ballyroan": {"outcome": "ok", "display_name": "Ballyroan", "diocese": "Achonry Diocese",
                                         "bulletin_date_uk": "06/12/2026"}}}
    return tmp_path, status


def _built(tmp_path):
    site, status = _site(tmp_path)
    es.build_christmas(site, status, TODAY)
    es.build_events(site, status, TODAY)
    es.add_reader_notices(site)
    return site


def _paths(site):
    return {
        "christmas index": site / "christmas" / "index.html",
        "christmas diocese": site / "christmas" / "achonry" / "index.html",
        "christmas broadcast": site / "christmas" / "achonry" / "broadcast" / "index.html",
        "events index": site / "events" / "index.html",
        "events diocese": site / "events" / "achonry" / "index.html",
        "events broadcast": site / "events" / "achonry" / "broadcast" / "index.html",
        "parish reader": site / "parishes" / "achonry" / "ballyroan.html",
        "parish text": site / "parishes" / "achonry" / "ballyroan-ocr.html",
        "diocese": site / "dioceses" / "achonry" / "index.html",
        "home": site / "index.html",
    }


def test_notice_wording_is_plain_and_short():
    assert len(re.findall(r"[.!?](?:\s|$)", NOTICE)) <= 2
    assert "automatically" in NOTICE and "do not catch everything" in NOTICE and "bulletin" in NOTICE
    assert not BAD_PHRASES.search(NOTICE)


def test_notice_on_every_page_type(tmp_path):
    site = _built(tmp_path)
    for label, path in _paths(site).items():
        page = path.read_text()
        assert path.exists(), label
        assert page.count(f'{MARK}="1"') == 1, label
        assert 'role="note"' in page and "display:none" not in page.split(MARK)[1][:400], label
    # the notice is a real paragraph, close to the top (before the lists / bulletin text)
    reader = _paths(site)["parish reader"].read_text()
    assert reader.index(MARK) < reader.index('<div class="ocr-body"')
    text = _paths(site)["parish text"].read_text()
    assert text.index(MARK) < text.index('class="ocr-body"')
    home = _paths(site)["home"].read_text()
    assert home.index('<main') < home.index(MARK) < home.index("pp-welcome")


def test_notice_text_matches_shared_constant(tmp_path):
    import html
    site = _built(tmp_path)
    for label, path in _paths(site).items():
        page = path.read_text()
        if label in ("christmas index", "christmas diocese"):  # the same warning in one calm line, above the times
            said = " ".join(html.unescape(re.sub(r"<[^>]+>", "", care)) for care in re.findall(r'<p class="care[^>]*>(.*?)</p>', page, re.S)
                            if "no times" not in care.lower() and "That does not mean" not in care)
            assert said == f"{CARE_TEXT} {CARE_MORE}"
            assert page.index(CARE_TEXT) < page.index('<article class="px"')
            assert "before you travel" in said and "we can miss some" in said and "Times change" in said
        else:
            assert html.escape(NOTICE) in page, label
    plain = _paths(site)["christmas broadcast"].read_text()
    assert plain.count(html.escape(NOTICE)) >= 2  # the visible box and the copy-as-plain-text block


def test_no_notice_on_redirects_or_pdf_frames_and_idempotent(tmp_path):
    site = _built(tmp_path)
    assert MARK not in (site / "parishes" / "achonry" / "old.html").read_text()
    assert MARK not in (site / "parishes" / "achonry" / "ballyroan-pdf.html").read_text()
    before = _paths(site)["parish reader"].read_text()
    assert es.add_reader_notices(site) == 0
    assert _paths(site)["parish reader"].read_text() == before
    assert add_notice(before) == before


def test_no_completeness_claims_or_no_mass_wording(tmp_path):
    site = _built(tmp_path)
    for label, path in _paths(site).items():
        page = re.sub(r"<(script|style)\b.*?</\1>", "", path.read_text(), flags=re.S)
        visible = re.sub(r"<[^>]+>", " ", page)
        assert not BAD_PHRASES.search(visible), (label, BAD_PHRASES.search(visible).group(0))


def test_parish_with_no_times_says_not_confirmed(tmp_path):
    site, status = _site(tmp_path)
    (site / "parishes" / "achonry" / "other-ocr.html").write_text(GOOD)
    status["parishes"]["other"] = dict(status["parishes"]["ballyroan"], display_name="Other")
    (site / "parishes" / "achonry" / "ballyroan-ocr.html").write_text("<p>Christmas Fair in the hall, Sunday 13th December 2pm.</p>")
    es.build_christmas(site, status, TODAY)
    page = (site / "christmas" / "achonry" / "index.html").read_text()
    assert "No times found yet for these parishes" in page
    assert "That does not mean there are none." in page and "Open the parish to see its newsletter or how to reach it." in page
    assert "not printed yet" not in page
    assert "none shown here" in NONE_SHOWN and "not confirmed" in NONE_SHOWN
    assert not BAD_PHRASES.search(page)


def test_empty_week_events_wording(tmp_path):
    site, status = _site(tmp_path)
    es.build_events(site, status, date(2026, 12, 20))
    for path in (site / "events").rglob("*.html"):
        assert "No events listed" not in path.read_text()


def test_reader_wording_makes_no_completeness_or_proof_of_absence_claims():
    """Wording fixes from the 19/12 review: no 'all 26 dioceses', no 'every Sunday' promise, no 'prints no'."""
    old = ["from all 26 dioceses, gathered every Sunday", "appear here every Sunday", "appear on this page every Sunday",
           "Every week's newsletters for", "Mass times, notices and parish news from {n}.",
           "all this week's parish newsletters", "This week's parish newsletters from the Diocese of"]
    for rel in ["scripts/site_header.py", "harvester/site_builder.py", "scripts/site_polish.py",
                "scripts/add_holding_pages.py", "scripts/inject_page_heroes.py", "scripts/inject_signup_box.py",
                "scripts/enrich_site.py"]:
        text = (ROOT / rel).read_text(encoding="utf-8")
        for phrase in old:
            assert phrase not in text, (rel, phrase)
    assert "Where to find {n}'s newsletter, Mass times and notices." in (ROOT / "scripts/add_holding_pages.py").read_text()
    for path in sorted((ROOT / "parishes" / "christmas_2026").glob("*.json")):
        assert "newsletter prints no Christmas times" not in path.read_text(encoding="utf-8"), path.name
