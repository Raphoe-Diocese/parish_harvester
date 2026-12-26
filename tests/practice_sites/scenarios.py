"""The practice websites. Each has a known right answer: which paper a reader should get, or none at all."""
from __future__ import annotations

import base64
from dataclasses import dataclass, field
from datetime import date, timedelta

from papers import day, docx, page, pdf, picture, typed, lines

SUNDAY = date(2026, 12, 13)
LAST = SUNDAY - timedelta(7)
GOOD, OLD, OTHER, MENU = "Kingfisher", "Heron", "Cormorant", "Puffin"  # which paper (or side menu) got published
PDF, HTML = "application/pdf", "text/html; charset=utf-8"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@dataclass
class Site:
    name: str
    parish: str
    what: str
    routes: dict  # {path: (status, type, body[, extra headers, delay seconds])}
    steps: list  # what a trainer would record
    want: str = "paper"  # "paper" or "nothing"
    target: date = SUNDAY
    start: str = "/newsletter"
    https: bool = False
    catch_all: tuple | None = None  # answer for every address not listed
    must: list = field(default_factory=list)  # further words that must be in what is published


def get_pdf(pattern="*.pdf"):
    return [{"action": "goto", "url": "{start}"}, {"action": "download", "url_pattern": pattern}]


def printed():
    return [{"action": "print_to_pdf", "url": "{start}"}]


def click(*texts):
    return [{"action": "goto", "url": "{start}"}, *({"action": "click", "selector": f"text={t}"} for t in texts),
            {"action": "download", "url_pattern": "*.pdf"}]


def ok(body, kind=HTML, *extra):
    return (200, kind, page(body) if kind == HTML and isinstance(body, str) else body, *extra)


def link(href, words):
    return f"<p><a href='{href}'>{words}</a></p>"


def build() -> list[Site]:
    out = []

    def add(name, parish, what, routes, steps, **kw):
        out.append(Site(name, parish, what, routes, steps, **kw))

    def good(parish, sunday=SUNDAY, **kw):
        return lines(parish, sunday, GOOD, **kw)

    def old(parish):
        return lines(parish, LAST, OLD)

    name_of = f"newsletter-{SUNDAY:%d-%m-%Y}.pdf"
    old_name = f"newsletter-{LAST:%d-%m-%Y}.pdf"

    p = "Ardnavilla"
    add("pdf-link", p, "A plain PDF link (the control)", {"/newsletter": ok(link("/files/" + name_of, f"Newsletter {day(SUNDAY)}")),
        "/files/" + name_of: ok(pdf(good(p)), PDF)}, get_pdf())

    p = "Brockagh"
    add("typed-on-page", p, "Newsletter typed straight onto the web page", {"/newsletter": ok(typed(good(p)))}, printed())

    p = "Carnmore"
    add("scanned-photo", p, "A photo of the printed page, camera file name", {"/newsletter": ok("<h1>This week's newsletter</h1><img src='/uploads/IMG_4471.jpg' width='800' alt='newsletter'>"),
        "/uploads/IMG_4471.jpg": ok(picture(good(p)), "image/jpeg")}, [{"action": "goto", "url": "{start}"}, {"action": "image_stack", "count": 1}])

    p = "Drumsallagh"
    add("word-document", p, "Only a Word file", {"/newsletter": ok(link(f"/files/newsletter-{SUNDAY:%d-%m-%Y}.docx", f"Newsletter {day(SUNDAY)}")),
        f"/files/newsletter-{SUNDAY:%d-%m-%Y}.docx": ok(docx(good(p)), DOCX)}, get_pdf("*.docx"))

    p = "Edenmore"
    add("click-through", p, "Front page, then Newsletter, then the week, then the file",
        {"/": ok("<nav><a href='/parish-news'>Newsletter</a> <a href='/about'>About</a></nav><h1>Welcome</h1>"),
         "/parish-news": ok(link("/issue/50", f"Newsletter {day(SUNDAY)}") + link("/issue/49", f"Newsletter {day(LAST)}")),
         "/issue/50": ok(link("/get/" + name_of, "Download")), "/issue/49": ok(link("/get/" + old_name, "Download")),
         "/get/" + name_of: ok(pdf(good(p)), PDF), "/get/" + old_name: ok(pdf(old(p)), PDF)},
        click("Newsletter", f"Newsletter {day(SUNDAY)}"), start="/")

    p = "Fallaghmore"
    add("nested-iframes", p, "Frame inside a frame, the PDF inside the second one",
        {"/newsletter": ok("<h1>Newsletter</h1><iframe src='/frame-one' width='800' height='900'></iframe>"),
         "/frame-one": ok("<iframe src='/frame-two' width='780' height='880'></iframe>"),
         "/frame-two": ok(f"<iframe src='/files/{name_of}' width='760' height='860'></iframe>"),
         "/files/" + name_of: ok(pdf(good(p)), PDF)}, get_pdf())

    p = "Gortnagree"
    hidden = base64.b64encode(f'{{"url":"/files/{name_of}"}}'.encode()).decode()
    add("viewer-plugin", p, "PDF hidden in code by a viewer plug-in (PDF Embedder)",
        {"/newsletter": ok(f"<h1>Newsletter</h1><a href='#' class='pdfemb-viewer' data-pdfemb-data='x'></a><iframe src='/?pdfemb-data={hidden}'></iframe>"),
         "/files/" + name_of: ok(pdf(good(p)), PDF)}, get_pdf())

    p = "Inchabeg"
    add("script-built-link", p, "The link only appears after the page's own script runs",
        {"/newsletter": ok(f"<h1>Newsletter</h1><div id='here'></div><script>setTimeout(function(){{var a=document.createElement('a');a.href='/fi'+'les/{name_of}';a.textContent='Newsletter';document.getElementById('here').appendChild(a)}},800)</script>"),
         "/files/" + name_of: ok(pdf(good(p)), PDF)}, get_pdf())

    p = "Kilnacarrig"
    add("very-slow", p, "Each page takes 70 seconds to arrive", {"/newsletter": (200, HTML, page(link("/files/" + name_of, f"Newsletter {day(SUNDAY)}")), {}, 70),
        "/files/" + name_of: ok(pdf(good(p)), PDF)}, get_pdf())

    p = "Lisnagower"
    add("broken-certificate", p, "Secure site with a certificate that is not valid", {"/newsletter": ok(link("/files/" + name_of, f"Newsletter {day(SUNDAY)}")),
        "/files/" + name_of: ok(pdf(good(p)), PDF)}, get_pdf(), https=True)

    p = "Mullaghroe"
    add("wrong-date-in-name", p, "File name has last week's date, paper inside is this week's", {"/newsletter": ok(link("/files/" + old_name, "This week's newsletter")),
        "/files/" + old_name: ok(pdf(good(p)), PDF)}, get_pdf())

    p = "Nurneybeg"
    add("old-paper-on-top", p, "Last week's left at the top, this week's underneath",
        {"/newsletter": ok(link("/files/" + old_name, "Latest newsletter") + link("/files/" + name_of, f"Newsletter {day(SUNDAY)}")),
         "/files/" + old_name: ok(pdf(old(p)), PDF), "/files/" + name_of: ok(pdf(good(p)), PDF)}, get_pdf())

    p = "Oughterbeg"
    add("only-last-week", p, "Nothing new: only last week's paper is there", {"/newsletter": ok(link("/files/" + old_name, f"Newsletter {day(LAST)}")),
        "/files/" + old_name: ok(pdf(old(p)), PDF)}, get_pdf(), want="nothing")

    p = "Portavarna"
    first, second = date(2026, 12, 27), date(2027, 1, 3)
    add("christmas-two-weeks", p, "One Christmas issue for two Sundays, asked on the second",
        {"/newsletter": ok("<h1>Newsletter</h1>" + link(f"/files/christmas-newsletter-{first:%d-%m-%Y}.pdf", "Christmas newsletter, 27 December and 3 January")),
         f"/files/christmas-newsletter-{first:%d-%m-%Y}.pdf": ok(pdf(lines(p, first, GOOD, also=second)), PDF)}, get_pdf(), target=second)

    p = "Quignashee"
    side = f"<nav><ul>{''.join(f'<li><a href=#>{MENU} menu {i}</a></li>' for i in range(12))}</ul></nav>"
    aside = f"<aside class='sidebar'><h3>Recent posts</h3><p>{MENU} Lotto results. {MENU} Old notice from Sunday {day(LAST)}.</p></aside><footer>{MENU} footer, cookie policy</footer>"
    add("side-menus", p, "Typed newsletter with menus, sidebar and footer around it", {"/newsletter": ok(f"<header>{side}</header><main>{typed(good(p))}</main>{aside}")}, printed())

    p = "Rathfeigh"
    plain = typed(good(p)).replace("<article class='entry-content'>", "<div class='c2'>").replace("</article>", "</div>")
    add("side-menus-plain-boxes", p, "The same, built from unnamed boxes (no menu or sidebar labels)",
        {"/newsletter": ok(f"<div class='c1'>{''.join(f'<a href=#>{MENU} menu {i}</a> ' for i in range(12))}</div>{plain}<div class='c3'>{MENU} Lotto results and shop hours.</div>")}, printed())

    p = "Scartaglin"
    robot = page("<p>Verify you are a human</p><form action='/.well-known/sgcaptcha/'><input type='checkbox'> I'm not a robot</form>", "Just a moment...")
    add("prove-you-are-human", p, "A 'prove you are human' page: must be left alone", {}, get_pdf(), want="nothing", catch_all=(202, HTML, robot))

    p = "Tullaghan"
    add("refused-403", p, "The website refuses us: must be respected", {}, get_pdf(), want="nothing", catch_all=(403, HTML, page("<h1>403 Forbidden</h1>")))

    # Imagined
    p = "Urlingford Glebe"
    add("every-address-answers", p, "Missing files answer with the front page instead of 'not found'",
        {"/newsletter": ok(link("/files/" + name_of, f"Newsletter {day(SUNDAY)}")), "/files/" + name_of: ok(pdf(good(p)), PDF)},
        get_pdf(), catch_all=(200, HTML, page("<h1>Welcome to our parish</h1><p>Mass times on Sunday.</p>")))

    p = "Ballinure"
    add("neighbours-paper-first", p, "A shared site lists the next parish's newsletter first",
        {"/newsletter": ok(link(f"/files/Killeshin-{name_of}", f"Killeshin newsletter {day(SUNDAY)}") + link(f"/files/{p}-{name_of}", f"{p} newsletter {day(SUNDAY)}")),
         f"/files/Killeshin-{name_of}": ok(pdf(lines("Killeshin", SUNDAY, OTHER)), PDF), f"/files/{p}-{name_of}": ok(pdf(good(p)), PDF)}, get_pdf())

    p = "Clonbullogue Beg"
    add("poster-above-newsletter", p, "A dated concert poster sits above the newsletter",
        {"/newsletter": ok(link(f"/files/concert-{SUNDAY:%d-%m-%Y}.pdf", f"Christmas concert {day(SUNDAY)}") + link("/files/" + name_of, "Parish newsletter")),
         f"/files/concert-{SUNDAY:%d-%m-%Y}.pdf": ok(pdf([f"{p.upper()} CHRISTMAS CONCERT", f"Sunday {day(SUNDAY)} at 8pm", f"All welcome. {OTHER}."]), PDF),
         "/files/" + name_of: ok(pdf(good(p)), PDF)}, get_pdf())

    p = "Derrynaseer"
    sheet = good(p)
    add("two-photos-two-pages", p, "Newsletter is two photos, page 1 and page 2",
        {"/newsletter": ok("<h1>Newsletter</h1><img src='/uploads/news-page1.jpg' width='800'><img src='/uploads/news-page2.jpg' width='800'>"),
         "/uploads/news-page1.jpg": ok(picture(sheet[:17]), "image/jpeg"),
         "/uploads/news-page2.jpg": ok(picture(["Page two", f"Reference Gannet. Week of {day(SUNDAY)}."] + sheet[17:]), "image/jpeg")},
        [{"action": "goto", "url": "{start}"}, {"action": "image_stack", "count": 2}], must=["Gannet"])

    p = "Emlaghroe"
    add("download-without-pdf-name", p, "Download button with no file name in the address",
        {"/newsletter": ok(link("/download.php?id=881", "Download this week's newsletter")),
         "/download.php": (200, PDF, pdf(good(p)), {"Content-Disposition": "attachment; filename=news.pdf"}, 0)}, click("Download this week"))

    p = "Foherbeg"
    add("same-address-every-week", p, "One address, replaced each week, but not replaced this week",
        {"/newsletter": ok(link("/files/latest.pdf", "Latest newsletter")), "/files/latest.pdf": ok(pdf(old(p)), PDF)}, get_pdf(), want="nothing")

    p = "Glanawillin"
    add("members-only", p, "Newsletter moved behind a sign-in", {"/newsletter": (302, HTML, "", {"Location": "/login"}, 0),
        "/login": ok("<h1>Members sign in</h1><form><input name='user'><input type='password' name='pass'><button>Sign in</button></form>")}, get_pdf(), want="nothing")

    p = "Inishbeg Lower"
    add("moved-to-new-page", p, "Site redesigned: the trained page is gone, the front page links the new one",
        {"/": ok("<a href='/news-2'>Parish Newsletter</a>"), "/news-2": ok(link("/media/" + name_of, f"Newsletter {day(SUNDAY)}")),
         "/media/" + name_of: ok(pdf(good(p)), PDF)}, get_pdf())
    for site in out:  # every real parish website has a front page that names its newsletter page
        if site.start != "/" and not site.catch_all:
            site.routes.setdefault("/", ok(f"<h1>{site.parish} Parish</h1>" + link(site.start, "Parish Newsletter")))
    return out
