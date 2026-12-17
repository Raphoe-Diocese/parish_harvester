from scripts import site_polish


def test_share_added_once_on_public_route_types():
    html = '<html><head></head><body><main><h1>Newsletter</h1></main></body></html>'
    for path in ('index.html', 'dioceses/raphoe/index.html', 'parishes/raphoe/sample-pdf.html',
                 'bulletins/sample-ocr.html', 'directory/raphoe/index.html', 'email/index.html',
                 'events/raphoe/broadcast/index.html', 'christmas/raphoe/index.html'):
        out = site_polish.apply(html, path)
        assert out.count('/assets/share.js?') == 1
        assert site_polish._SHARE_URL in out
        assert site_polish.apply(out, path) == out


def test_old_share_url_refreshed_and_nonreading_pages_skipped():
    html = '<html><head></head><body><script src="/assets/share.js?v=old" defer></script></body></html>'
    got = site_polish.add_public_share(html, 'events/index.html')
    assert got.count('/assets/share.js?') == 1
    assert 'v=old' not in got
    assert site_polish.add_public_share(html.replace('<head>', '<head><meta content="0;url=/" http-equiv="refresh">'), 'redirect.html').count('sitewide') == 0
    assert site_polish.add_public_share('<body></body>', '404.html') == '<body></body>'
