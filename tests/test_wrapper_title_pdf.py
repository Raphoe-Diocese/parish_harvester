"""St Mary's on the Hill (Wix): the label is the wrapper div's title attribute, not the link's."""
import asyncio
from pathlib import Path
from unittest import mock

from harvester import replay

HTML = (
    '<div id="comp-a" class="x" title="Mass times.jpg"><a data-testid="linkElement" '
    'href="https://www.stmarysonthehill.online/_files/ugd/e92d66_aaaa.pdf" target="_blank"><img src="a.jpg"/></a></div>'
    '<div id="comp-lli29y7h" class="W4V2qg wixui-image" title="Bulletin Website.jpg"><a data-testid="linkElement" '
    'href="https://www.stmarysonthehill.online/_files/ugd/e92d66_c140100fba7f4ea1b01fa11294f72ce3.pdf" target="_blank">'
    '<img/></a></div>'
    '<div title="Recently Deceased.jpg"><a href="/_files/ugd/e92d66_bbbb.pdf"><img/></a></div>'
)


def test_wrapper_title_links_reads_the_div_title():
    links = replay.wrapper_title_links(HTML, "https://www.stmarysonthehill.online/")
    assert ("https://www.stmarysonthehill.online/_files/ugd/e92d66_c140100fba7f4ea1b01fa11294f72ce3.pdf",
            "Bulletin Website.jpg") in links
    assert len(links) == 3


def test_picks_only_the_bulletin_tile(tmp_path: Path):
    fetched = []

    def fake_fetch(url, **kw):
        fetched.append(url)
        if url.endswith("/"):
            return HTML.encode(), {"content-type": "text/html"}
        return b"%PDF-1.4 fake", {"content-type": "application/pdf"}

    with mock.patch.object(replay, "_fetch_bytes_with_retries", fake_fetch):
        dest = tmp_path / "o.pdf"
        got = asyncio.run(replay._try_http_wrapper_title_pdf(
            "https://www.stmarysonthehill.online/", dest, title_patterns=["Bulletin"],
            href_patterns=["/_files/ugd/e92d66_"], title_skip_patterns=["Mass times", "Recently Deceased"]))
    assert got and got[0].endswith("e92d66_c140100fba7f4ea1b01fa11294f72ce3.pdf") and got[1] == "pdf"
    assert dest.read_bytes().startswith(b"%PDF")
    assert not any("aaaa" in u or "bbbb" in u for u in fetched)
