"""Reviewed schedule publication does not drop surrounding notices or reuse stale proof."""
from datetime import date

from scripts import enrich_site as es


def test_same_issue_pdf_masses_override_only_times(tmp_path, monkeypatch):
    folder, key = 'meath', 'dunboyne'
    parish = tmp_path / 'parishes' / folder
    parish.mkdir(parents=True)
    (parish / f'{key}-ocr.html').write_text('<p>Current bulletin</p>')
    pdf = parish / f'{key}.pdf'
    pdf.write_bytes(b'%PDF-fixture')
    issue = '2026-12-13'
    hv = '1' * 64
    status = {'parishes': {key: {'outcome': 'ok', 'last_pdf_week': issue, 'last_pdf_sha256': hv,
                                'display_name': 'Dunboyne & Kilbride', 'diocese': 'Meath Diocese'}}}
    review = {folder: {key: {
        'newsletter_date': issue, 'source_pdf_sha256': hv, 'status': 'complete',
        'reviewed_mass_schedule_only': True,
        'services': [{'day': 'Christmas Eve', 'date': '2026-12-24', 'time': '7pm', 'time_24': '19:00',
                      'church': 'Kilbride Church', 'kind': 'Mass', 'pdf_verified': True,
                      'pdf_page': 1, 'pdf_quote': 'Kilbride Church. Christmas Eve 7.00pm'}]
    }}}
    monkeypatch.setattr(es, 'load_curated', lambda *args: review)
    monkeypatch.setattr(es, 'duplicate_groups', lambda *args: {})
    monkeypatch.setattr(es, 'christmas_items', lambda *args: [('cconf', 'Christmas Confessions at 5pm')])
    monkeypatch.setattr(es, 'christmas_notice_ok', lambda *args: '')
    monkeypatch.setattr(es, 'vet_times', lambda *args: ({'eve': ['automatic time'], 'day': []}, [], {}))
    monkeypatch.setattr(es, '_citation_source', lambda *args: ('', lambda *a, **k: '/source'))
    def result():
        result = es.christmas_entries(tmp_path, status, date(2026, 12, 17))
        return result['by_diocese']['Meath'][0]
    entry = result()
    assert entry["pdf_reviewed_times"]
    assert entry['times']['eve'] == ['Kilbride Church: Mass, 7pm']
    assert entry['time_urls']['eve'] == ['/parishes/meath/dunboyne.pdf#page=1']
    assert entry['items'] == [('cconf', 'Christmas Confessions at 5pm')]
    pdf.unlink()
    assert result()['times']['eve'] == ['automatic time']
    pdf.write_bytes(b'%PDF-fixture')
    status['parishes'][key]['last_pdf_sha256'] = '2' * 64
    assert result()['times']['eve'] == ['automatic time']



def test_audit_checks_reviewed_pdf_time_and_page_without_requiring_ocr_punctuation():
    from scripts.audit_christmas_events import audit_christmas
    entry = {
        "pdf_reviewed_times": True, "name": "Keash", "key": "keash", "folder": "achonry",
        "date_uk": "13/12/2026", "times": {"eve": ["Keash: Mass, 6:30pm"], "day": []},
        "time_sources": {"eve": ["Christmas Eve, Thursday 24th 6.30pm Keash."], "day": []},
        "time_urls": {"eve": ["/parishes/achonry/keash.pdf#page=2"], "day": []},
    }
    data = {"by_diocese": {"Achonry": [entry]}, "slug_for": {"Achonry": "achonry"}}
    def flags():
        return audit_christmas(data, date(2026, 12, 17))[0]["achonry"][0]["flags"]
    assert not flags()
    entry["time_urls"]["eve"][0] = "/parishes/achonry/some-other-parish.pdf#page=2"
    assert flags() == ["reviewed Mass is missing its exact original PDF page link"]
    entry["time_sources"]["eve"][0] = "Keash: Mass, 7:30pm"
    assert len(flags()) == 2
