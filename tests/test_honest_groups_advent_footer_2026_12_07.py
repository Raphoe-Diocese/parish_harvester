import json
from pathlib import Path

from harvester.diocese_intro import refresh_published_diocese_intros
from scripts import advent_candles as ac
from scripts import tidy_footer as tf

OLD = ('<section class="diocese-intro"><div class="intro-never"><h3>Parishes that share news on Facebook '
       'or their website</h3><p>We just have no downloadable PDF to stitch this week.</p></div></section>')


def test_older_week_diocese_is_still_refreshed(tmp_path: Path):
    (tmp_path / "dioceses" / "armagh").mkdir(parents=True)
    (tmp_path / "dioceses" / "armagh" / "index.html").write_text("<html>" + OLD + "</html>")
    (tmp_path / "mega_pdf").mkdir()
    (tmp_path / "manifest.json").write_text(json.dumps({"target_date": "2026-12-06", "dioceses": {}}))
    (tmp_path / "mega_pdf" / "armagh_mega_bulletin.pages.json").write_text(
        json.dumps({"date": "2026-11-29", "parishes": {}}))
    refresh_published_diocese_intros(tmp_path)
    out = (tmp_path / "dioceses" / "armagh" / "index.html").read_text()
    assert "stitch" not in out and "Parishes that share news" not in out


def test_footer_has_no_github_or_donate_and_small_credits():
    page = ('<head></head><body><footer><div class="footer-inner"><span>(c)</span><div style="display:flex;gap:14px;flex-wrap:wrap;">'
            '<a href="https://github.com/Frankytyrone/parish_harvester">GitHub</a>'
            '<a href="https://buymeacoffee.com/frankytyrone">Donate</a></div></div></footer></body>')
    out = tf.tidy(page, is_home=False)
    assert "GitHub" not in out and "Donate" not in out
    home = '<head></head><footer class="footer"><p class="photo-credit">Cathedral photos: X</p></footer>'
    out = tf.tidy(home, is_home=True)
    assert "Cathedral photos" not in out and out.count('href="/credits/"') == 1
    assert tf.tidy(out, is_home=True) == out


def test_advent_wreath_idempotent_and_one_line_text():
    page = ('<head></head><body><div id="christmas-banner" class="pp-home-xmas"><a href="/christmas/">'
            'Christmas 2026: Mass times &amp; events from 312 parishes →</a></div></body>')
    out = ac.tidy(page)
    assert out.count('class="pp-advent"') == 1 and "pp-short" in out
    assert out.count(ac.CSS_ID) == 1 and "prefers-reduced-motion" in out
    assert ac.tidy(out) == out
    assert "4th" not in out and out.count('data-n="3"') == 1 and "#e58fb6" in out
