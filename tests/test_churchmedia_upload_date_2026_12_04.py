"""ChurchMedia newsletter dated by its ?cb= upload timestamp (04/12/2026)."""
from datetime import date

from harvester.utils import churchmedia_newsletter_upload_sunday, churchmedia_newsletter_url_from_about


def _p(url):
    return {"status": "Success", "data": {"newsletter_url": url}}


def test_balally_2024_upload():
    u = "https://churchmedia.tv/newsletter/ycpviz.church-of-the-ascension-of-the-lord-balally-parish.pdf?cb=1730806726"
    assert churchmedia_newsletter_upload_sunday(_p(u)) == date(2024, 11, 3)  # Tue 05/11/2024 -> Sunday before


def test_milltown_thursday_upload_is_coming_sunday():
    u = "https://churchmedia.tv/newsletter/mbl4ua.church-of-the-sacred-heart.pdf?cb=1796310902"
    assert churchmedia_newsletter_upload_sunday(_p(u)) == date(2026, 12, 6)


def test_no_cb():
    assert churchmedia_newsletter_upload_sunday(_p("https://churchmedia.tv/newsletter/x.y.pdf")) is None


def test_url_still_stripped():
    u = "https://churchmedia.tv/newsletter/mbl4ua.church-of-the-sacred-heart.pdf?cb=1796310902"
    assert churchmedia_newsletter_url_from_about(_p(u)) == "https://churchmedia.tv/newsletter/mbl4ua.church-of-the-sacred-heart.pdf"


def test_fetch_stamps_upload_sunday(monkeypatch):
    import io
    import json as _json
    from harvester import replay
    from harvester.bulletin_freshness import extract_bulletin_date

    body = _json.dumps(_p("https://churchmedia.tv/newsletter/ycpviz.balally.pdf?cb=1730806726")).encode()

    class _R(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(replay, "urlopen", lambda req, timeout=20: _R(body))
    url = replay._churchmedia_fetch_newsletter_url("https://churchmedia.tv/x", "balally")
    assert extract_bulletin_date(url) == date(2024, 11, 3)
