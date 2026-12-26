"""Weekly-email sign-up box on diocese pages (07/12/2026) and parish pages (16/12/2026).

Only dioceses in SIGNUP_DIOCESES get the box; it must match READER_DIOCESES in
uploader/apps_script/Readers.gs. The box posts to the Parish Press web app,
which sends a confirmation email (double opt-in); nothing is added to the
list until the reader clicks it. Safe to run again. One form per page; the behaviour (typo check, after-submit panel,
slide-in bar, funnel counts) is docs/assets/signup.js.

Usage: python scripts/inject_signup_box.py _site
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from harvester.hero_slides import HERO_SLIDES  # noqa: E402

# Every diocese with a page (Frank 07/12/2026); must match READER_DIOCESES in Readers.gs.
SIGNUP_DIOCESES = {s.diocese_key: s.eyebrow.removesuffix(" Diocese") for s in HERO_SLIDES}
MARK = 'id="pp-signup"'
ASSET = Path(__file__).resolve().parent.parent / "docs" / "assets" / "signup.js"

# The site's menu-header teal (#166678, scripts/site_header.py), never the darker teals. 44px+ tap targets.
BOX = """<style>
#pp-signup{{background:#eef8f7;border:1px solid #cfe8e6;border-radius:10px;padding:18px 18px 14px;margin:0 0 26px;text-align:center}}
#pp-signup h2{{margin:0 0 6px;font-family:Georgia,'Times New Roman',serif;font-weight:normal;color:#166678;font-size:1.3rem}}
#pp-signup p{{margin:0 0 12px;color:#3a4a48}}
#pp-signup .pp-su-two{{color:#166678;font-weight:600}}
#pp-signup form{{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;max-width:520px;margin:0 auto}}
#pp-signup input[type=email]{{flex:1 1 240px;min-height:48px;padding:8px 12px;border:2px solid #166678;border-radius:6px;font-size:1rem}}
#pp-signup button{{min-height:48px;min-width:44px;padding:10px 22px;border:0;border-radius:6px;background:#166678;color:#fff;font:inherit;font-weight:700;font-size:1.05rem;cursor:pointer}}
#pp-signup button.pp-su-quiet{{background:#fff;color:#166678;border:2px solid #166678;min-height:44px;padding:8px 16px;font-size:1rem}}
#pp-signup button.pp-su-link{{background:none;color:#166678;border:0;min-height:44px;text-decoration:underline;font-weight:600;padding:8px 12px}}
#pp-signup button:focus-visible,#pp-signup input:focus-visible{{outline:3px solid #d9a441;outline-offset:2px}}
#pp-signup .pp-su-btn{{animation:pp-pulse 1.6s ease-in-out 1s 3}}
#pp-signup form#pp-signup-form{{display:none}}
#pp-signup.pp-su-js form#pp-signup-form{{display:flex}}
#pp-signup.pp-su-js .pp-su-fallback{{display:none}}
#pp-signup [hidden]{{display:none!important}}
#pp-signup .pp-su-box{{max-width:520px;margin:10px auto 0;padding:12px;background:#fff;border:2px solid #166678;border-radius:8px}}
#pp-signup .pp-su-note{{margin:8px 0 0;color:#5a6a68;font-size:.8rem}}
@keyframes pp-pulse{{0%,100%{{transform:scale(1)}}50%{{transform:scale(1.05)}}}}
@media (prefers-reduced-motion:reduce){{#pp-signup .pp-su-btn{{animation:none}}}}
</style>
<section id="pp-signup" data-diocese-name="{name}"{parish_attr}>
  <h2>{heading}</h2>
  <p>{intro}</p>
  <p id="pp-signup-season" class="pp-su-two" hidden>Includes New Year and Epiphany Mass times.</p>
  <p class="pp-su-two">Two steps: after you sign up we will email you a link. Tap it to confirm, or you will not get the newsletter.</p>
  <form id="pp-signup-form" method="post" action="/email/" novalidate>
{chooser}    <label for="pp-signup-email" style="position:absolute;left:-9999px">Email address</label>
    <input id="pp-signup-email" type="email" required autocomplete="email" inputmode="email" autocapitalize="none" spellcheck="false" placeholder="Your email address">
    <input id="pp-signup-hp" type="text" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px">
    <button type="submit" class="pp-su-btn">Sign up &rarr;</button>
  </form>
  <p class="pp-su-fallback pp-su-two">{fallback}</p>
  <noscript><p class="pp-su-two">To get the email, please turn on JavaScript, or sign up on our <a href="/email/">email page</a>.</p></noscript>
  <div id="pp-signup-typo" class="pp-su-box" role="alert" hidden>
    <p style="margin:0 0 8px">Did you mean <strong id="pp-signup-typo-addr"></strong>?</p>
    <button type="button" id="pp-signup-typo-yes"></button>
    <button type="button" id="pp-signup-typo-no" class="pp-su-quiet">No, keep what I typed</button>
  </div>
  <div id="pp-signup-done" class="pp-su-box" role="status" hidden>
    <p style="margin:0 0 8px"><strong>Nearly done:</strong> we've sent a confirm link to <strong id="pp-signup-done-addr"></strong>. Please check your inbox and your junk or spam folder.</p>
    <p id="pp-signup-done-note" style="margin:0 0 8px;font-size:.95rem"></p>
    <button type="button" id="pp-signup-resend" class="pp-su-quiet">Send it again</button>
    <button type="button" id="pp-signup-edit" class="pp-su-link">Wrong address?</button>
  </div>
  <p id="pp-signup-msg" role="status" style="margin:10px 0 0;color:#166678;font-weight:600"></p>
  <p class="pp-su-note">We use your email address only to send this weekly email.</p>
</section>
<script src="/upload/config.js"></script>
<script>window.PP_SIGNUP = {{ action: "signup", diocese: {key_js}{parish_js}{chooser_js} }};</script>
<script src="/assets/signup.js?v={version}" defer></script>
"""


BUTTON_MARK = 'class="hero-signup"'
BUTTON = (
    '<a class="hero-signup" href="{href}" style="display:inline-block;margin:12px 0 0;padding:10px 20px;'
    'border-radius:6px;background:#f5c542;color:#166678;font-weight:700;text-decoration:none">'
    '&#9993; Get the {name} newsletters by email every Sunday</a>'
)


def add_hero_button(page: str, href: str, name: str) -> str:
    """A sign-up button on the photo at the top of the page (07/12/2026, Frank)."""
    if BUTTON_MARK in page:
        return page
    start = page.find('<header class="header has-hero"')
    if start < 0:
        return page
    end = page.find("</header>", start)
    if end < 0:
        return page
    button = BUTTON.format(href=html.escape(href, quote=True), name=html.escape(name))
    return page[:end] + "  " + button + "\n    " + page[end:]


def _js(value: str) -> str:
    """A JavaScript string literal that is safe inside <script> (no </script>, no <!--)."""
    return json.dumps(value).replace("<", "\\u003c")


def _version() -> str:
    try:
        return hashlib.sha1(ASSET.read_bytes()).hexdigest()[:8]   # phones fetch the new script, not a cached one
    except OSError:
        return "1"


DIOCESE_INTRO = "One short email every Sunday evening with a link to the parish newsletters we have found this week. Unsubscribe with one tap at any time."
# Parish readers get only their own parish's newsletter, as soon as it is available (Frank 15/12/2026).
PARISH_INTRO = "One short email every Sunday evening, or as soon as it is available, with a link to {parish}'s newsletter. Nothing else. Unsubscribe with one tap at any time."
FALLBACK = 'Sign up on our <a href="/email/">email page</a>.'
EMAIL_FALLBACK = "If the form doesn't appear, please try again later or use the sign-up box on your diocese page."


def diocese_choices() -> list[tuple[str, str]]:
    """(key, display name) for every diocese, with "and" spelled out (never "&")."""
    return [(k, n.replace("&", "and")) for k, n in SIGNUP_DIOCESES.items()]


def chooser_html() -> str:
    opts = "".join(f'<option value="{html.escape(k, quote=True)}">{html.escape(n)}</option>' for k, n in sorted(diocese_choices(), key=lambda x: x[1]))
    return ('    <label for="pp-signup-diocese" style="position:absolute;left:-9999px">Diocese</label>\n'
            '    <select id="pp-signup-diocese" required style="flex:1 1 100%;min-height:48px;padding:8px 12px;border:2px solid #166678;border-radius:6px;font-size:1rem;background:#fff">'
            '<option value="">Choose your diocese</option>' + opts + '</select>\n')


def email_page_box() -> str:
    """The box for /email/ (no page context): same component and signup.js, with a diocese chooser."""
    return BOX.format(name="", heading="Get the parish newsletters by email", intro=DIOCESE_INTRO, parish_attr="", key_js=_js(""), parish_js="", chooser_js=", chooser: true",
                      chooser=chooser_html(), fallback=EMAIL_FALLBACK, version=_version())


def parish_display_name(h1_html: str) -> str:
    """The parish's own name from its page heading: "Annagry Parish Newsletter - 13/12/2026" -> "Annagry"."""
    name = html.unescape(re.sub(r"<[^>]+>", "", h1_html)).strip()
    full = name
    name = re.sub(r"\s+[\u2013\u2014-]\s+[^\u2013\u2014]*\d[^\u2013\u2014]*$", "", name).strip()  # a dash then a date
    name = re.sub(r"\s+(Parish\s+)?(Bulletin|Newsletter)s?$", "", name, flags=re.I).strip()
    return name if name and name.lower() != "parish" else full


def add_box(page: str, key: str, name: str, parish: tuple[str, str] | None = None) -> str:
    """parish = (page path "<folder>/<file>", parish name) on a parish page; None on a diocese page."""
    if MARK in page or "</header>" not in page:
        return page
    if parish and ' data-never="1"' in page:  # we never had its newsletter: "it's pointless signing up" (Frank, 25/12/2026)
        return page
    if parish:
        pn = html.escape(parish[1], quote=False)
        # The email goes out only once the parish's page has this week's newsletter, so a page without one promises no Sunday.
        waiting = 'class="holding"' in page
        heading = f"Get {pn}'s newsletter by email " + ("when it is here" if waiting else "every Sunday")
        intro = PARISH_INTRO.format(parish=pn)
        parish_attr = f' data-parish-name="{html.escape(parish[1], quote=True)}"'
        parish_js = f", parish: {_js(parish[0])}, parish_name: {_js(parish[1])}"
    else:
        heading = f"Get the {html.escape(name)} newsletters by email"
        intro = DIOCESE_INTRO
        parish_attr = ""
        parish_js = ""
    box = BOX.format(name=html.escape(name, quote=True), heading=heading, intro=intro, parish_attr=parish_attr, key_js=_js(key), parish_js=parish_js, chooser_js="", chooser="", fallback=FALLBACK, version=_version())
    # A page without a newsletter first says where to look; the form comes after that.
    after = "</main>" if 'class="holding"' in page and "</main>" in page else "</header>"
    return page.replace(after, after + "\n" + box, 1)


def _diocese_key(folder: str) -> str:
    """docs/parishes/<folder> uses underscores and short names (ardagh, galway): map to the diocese key."""
    k = folder.replace("_", "-")
    if k in SIGNUP_DIOCESES:
        return k
    found = [d for d in SIGNUP_DIOCESES if d.startswith(k + "-")]
    return found[0] if len(found) == 1 else ""


def run(site: Path) -> int:
    done = 0
    for key, name in SIGNUP_DIOCESES.items():
        index = site / "dioceses" / key / "index.html"
        if not index.is_file():
            continue
        page = index.read_text(encoding="utf-8")
        new = add_box(page, key, name)   # no button on the photo (Frank: the box below is enough)
        if new != page:
            index.write_text(new, encoding="utf-8")
            done += 1
    for path in sorted((site / "parishes").glob("*/*.html")):
        if path.name.endswith(("-ocr.html", "-pdf.html")):
            continue                      # the plain text and PDF views: no header, no box
        key = _diocese_key(path.parent.name)
        text = path.read_text(encoding="utf-8")
        h1 = re.search(r"<h1>(.*?)</h1>", text, re.S)
        if not key or not h1:
            continue
        pname = parish_display_name(h1.group(1))
        if not pname:
            continue
        new = add_box(text, key, SIGNUP_DIOCESES[key], (f"{path.parent.name}/{path.stem}", pname))
        if new != text:
            path.write_text(new, encoding="utf-8")
            done += 1
    return done


if __name__ == "__main__":
    print(f"Sign-up box added to {run(Path(sys.argv[1] if len(sys.argv) > 1 else '_site'))} diocese and parish page(s)")
