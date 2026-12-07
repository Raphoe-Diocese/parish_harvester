from datetime import date

from harvester.replay import _score_http_scrape_pdf_hrefs

CUR = "https://www.limerickcathedral.com/index.cfm/_api/render/file/?method=inline&fileID=F47CF16E-033E-4D0D-93EBAC137A024B28"
OLD = "https://www.limerickcathedral.com/index.cfm/_api/render/file/?fileID=C8F7451D-9C14-4020-93CD0EE130411ADD&method=inline"


def test_render_file_link_is_kept():
    scored = _score_http_scrape_pdf_hrefs([CUR], date(2026, 12, 6), previous_url=OLD)
    assert [h for _, h in scored] == [CUR]


OLDER = "https://www.limerickcathedral.com/index.cfm/_api/render/file/?method=inline&fileID=875CE113-1D31-49B2-86651C4C238B53FA"


def test_current_newsletter_label_dates_undated_link_without_history():
    labels = {CUR: "Current Newsletter", OLDER: "Newsletter"}
    scored = _score_http_scrape_pdf_hrefs([CUR, OLDER], date(2026, 12, 6), labels=labels)
    assert [h for _, h in scored] == [CUR]


def test_current_issue_label_is_strict():
    from harvester.replay import _is_current_issue_label as f
    assert f("Current Newsletter") and f("This week's bulletin") and f("Latest Parish Newsletter")
    assert not f("Newsletter") and not f("Current Newsletter archive 2019")


def test_current_weekly_bulletin_label_carrick():
    from harvester.replay import _is_current_issue_label as f
    assert f("Current Weekly Bulletin") and not f("Mass Times")


def test_wix_flipbook_file_title_dates_hashed_pdf():
    from harvester.replay import _extract_matching_href_texts
    html = ('<pdf-flipbook widget-data="{&quot;fileUrl&quot;:&quot;https://x.usrfiles.com/ugd/a46a59_2ba8.pdf&quot;,'
            '&quot;fileTitle&quot;:&quot;PDF Bulletin Sunday 6th December 2026.pdf&quot;,&quot;displayTemplate&quot;:1}">')
    pairs = _extract_matching_href_texts(html, "https://www.holyrosaryparishbelfast.net/weekly-bulletin", ["ugd", "usrfiles"])
    assert pairs and pairs[0][0].endswith("a46a59_2ba8.pdf") and "6th December 2026" in pairs[0][1]
    scored = _score_http_scrape_pdf_hrefs([pairs[0][0]], date(2026, 12, 6), labels=dict(pairs))
    assert scored and scored[0][0] == date(2026, 12, 6)
