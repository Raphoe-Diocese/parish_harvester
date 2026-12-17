"""Public OCR layout reproductions corresponding to original Raphoe PDFs."""
from datetime import date
from html import escape

from scripts.enrich_site import complete_event_items, event_items


def events(*lines):
    source = '<div id="ocr-text">' + ''.join(f'<p>{escape(line)}</p>' for line in lines) + '</div>'
    return complete_event_items(event_items(source, date(2026, 12, 17), 2026), source)


def test_date_wrap_after_clock_keeps_cathedral_carols():
    r = events('ST. EUNAN’S CATHEDRAL CAROL SERVICE',
               'We warmly invite you to our Cathedral Carol Service at 7.30 pm next Sunday',
               'Evening, 20th December. We thank all Choirs, Soloists, Musicians. Children',
               'and Schools for giving of their time and talents.',
               'DONATION OF POINSETTIAS TO THE CATHEDRAL')
    assert len(r) == 1
    assert r[0][0] == date(2026, 12, 20)
    assert 'Cathedral Carol Service at 7.30 pm' in r[0][1]
    assert 'POINSETTIAS' not in r[0][1]


def test_following_section_heading_cannot_hide_complete_carol_notice():
    r = events('The Children of Dunkineely National School presents An Evening of Carol Singing In the Church of',
               'St Joseph and St Conal, on Monday December 21st at 6:30pm Light refreshments afterwards in Bruckless',
               'Community Centre as we bid a fond farewell to Mrs Gallagher on her retirement Everyone Welcome',
               'BRUCKLESS NATIONAL SCHOOL: ENROLMENT IS NOW OPEN. Please drop into the school for an',
               'enrolment form or contact us on 0749737366 or brucklessnationalschool@gmail.com')
    assert len(r) == 1
    assert r[0][0] == date(2026, 12, 21)
    assert 'St Joseph and St Conal' in r[0][1] and '6:30pm' in r[0][1]
    assert 'ENROLMENT' not in r[0][1]


def test_duplicate_cathedral_carols_keep_two_sources_not_two_listings():
    from scripts.enrich_site import _merge_published_notices
    date_ = date(2026, 12, 20)
    def row(text, name, key):
        return {'date': date_, 'text': text, 'parishes': [
            {'name': name, 'key': key, 'href': f'/{key}', 'url': f'/{key}-ocr.html#pp-source-1'}]}
    a = row('Diocesan Christmas Carol Service: St Mary’s Cathedral on Sunday, 20th December at 7.30pm',
            "St John's", 'stjohns')
    b = row('Christmas Carol Service Annual Carol Service will take place on Sunday 20th December here in the Cathedral starting at 7.30pm featuring Tanya Sewell, Soloist, St Mary’s Cathedral Choir, Kilkenny Youth Orchestra and The Unity Singers.',
            "St Mary's Cathedral", 'stmaryscathedralossory')
    c = row('Christmas Carol Service: St Eunan’s Cathedral on Sunday, 20th December at 7.30pm',
            "St Eunan’s Cathedral", 'steunanscathedral')
    moved = row('Christmas Carol Service normally at St Mary’s Cathedral will take place instead in St Patrick’s Church on Sunday 20th December at 7.30pm.',
                "St Joseph's", 'moved')
    result = _merge_published_notices([a, b, c, moved])
    assert len(result) == 3
    assert a["text"] in {ev["text"] for ev in result}
    assert {frozenset(p['key'] for p in ev['parishes']) for ev in result} == {
        frozenset({'stjohns','stmaryscathedralossory'}), frozenset({'steunanscathedral'}), frozenset({'moved'})}


def test_month_abbreviation_does_not_cut_off_event_clock_on_next_line():
    r = events('A Service of Reconciliation will also take place',
               'in St. Mary’s Killymard on Sunday 20th Dec.',
               'at 7:00pm',
               'Church Envelopes 2027')
    assert len(r) == 1
    assert 'Killymard' in r[0][1] and '7:00pm' in r[0][1]
    assert 'Envelopes' not in r[0][1]
