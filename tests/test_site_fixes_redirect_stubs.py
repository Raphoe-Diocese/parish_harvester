"""Item 8: redirect stubs refresh at 0 seconds and carry viewport, favicon and a visible link."""
import importlib.util
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


sp = _load("site_polish")
sl = _load("build_short_links")

OLD = ('<html><head><meta charset="utf-8"><title>Moved</title>'
       '<meta http-equiv="refresh" content="3;url=/dioceses/kerry/"></head><body><p>wait</p></body></html>')


def test_generator_keeps_counter_wait_with_three_second_fallback():
    page = sl.page("kerry", "Kerry", ["kerry"])
    assert 'http-equiv="refresh" content="3;url=/dioceses/kerry/"' in page
    assert "window.goatcounter" in page and "50)" in page and 'location.replace("/dioceses/kerry/")' in page
    assert 'name="viewport"' in page and 'rel="icon"' in page
    assert '<a href="/dioceses/kerry/">' in page


def test_counting_stub_keeps_its_delay_but_gains_viewport_icon_link():
    out = sp.fix_redirect_stub(OLD.replace("<p>wait</p>", "<script>location.replace('/dioceses/kerry/')</script>"))
    assert 'content="3;url=/dioceses/kerry/"' in out
    assert 'name="viewport"' in out and 'rel="icon"' in out and '<a href="/dioceses/kerry/">' in out


def test_deploy_script_fixes_old_stub():
    out = sp.apply(OLD, "kerry/index.html")
    assert re.search(r'content="0;url=/dioceses/kerry/"', out)
    assert 'name="viewport"' in out and 'rel="icon"' in out
    assert '<a href="/dioceses/kerry/">' in out
    assert sp.apply(out, "kerry/index.html") == out


def test_stub_that_is_already_right_is_unchanged_and_normal_pages_ignored():
    good = sl.page("kerry", "Kerry", ["kerry"])
    assert sp.fix_redirect_stub(good) == good  # counting stub: delay untouched
    normal = "<html><head></head><body><a href='/x/'>x</a></body></html>"
    assert sp.fix_redirect_stub(normal) == normal


def test_committed_counting_stubs_keep_three_second_fallback():
    for p in (REPO / "docs").glob("*/index.html"):
        text = p.read_text(encoding="utf-8")
        m = re.search(r'http-equiv="refresh" content="(\d+)', text)
        if m and p.parent.name in sl.COUNTIES:
            assert m.group(1) == "3", p


def test_headless_stamullen_stub_gets_viewport_and_icon():
    stamullen = _load("stamullen_reader").reader_alias()
    assert 'name="viewport"' in stamullen and 'rel="icon"' in stamullen and 'content="0; url=stamullen.html"' in stamullen
    old = ('<!doctype html><html lang="en"><meta charset="utf-8"><title>S</title>'
           '<meta http-equiv="refresh" content="0; url=stamullen.html">'
           '<p><a href="stamullen.html">Open</a>.</p></html>')
    out = sp.fix_redirect_stub(old)
    assert 'name="viewport"' in out and 'rel="icon"' in out and out.count('<a href="stamullen.html">') == 1
    assert sp.fix_redirect_stub(out) == out
