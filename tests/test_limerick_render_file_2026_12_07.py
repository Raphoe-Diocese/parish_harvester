from datetime import date

from harvester.replay import _score_http_scrape_pdf_hrefs

CUR = "https://www.limerickcathedral.com/index.cfm/_api/render/file/?method=inline&fileID=F47CF16E-033E-4D0D-93EBAC137A024B28"
OLD = "https://www.limerickcathedral.com/index.cfm/_api/render/file/?fileID=C8F7451D-9C14-4020-93CD0EE130411ADD&method=inline"


def test_render_file_link_is_kept():
    scored = _score_http_scrape_pdf_hrefs([CUR], date(2026, 12, 6), previous_url=OLD)
    assert [h for _, h in scored] == [CUR]
