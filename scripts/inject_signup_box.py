"""Weekly-email sign-up box on diocese pages (07/12/2026, Raphoe first).

Only dioceses in SIGNUP_DIOCESES get the box; it must match READER_DIOCESES in
uploader/apps_script/Readers.gs. The box posts to the Parish Press web app,
which sends a confirmation email (double opt-in); nothing is added to the
list until the reader clicks it. Safe to run again.

Usage: python scripts/inject_signup_box.py _site
"""
from __future__ import annotations

import html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from harvester.hero_slides import HERO_SLIDES  # noqa: E402

# Every diocese with a page (Frank 07/12/2026); must match READER_DIOCESES in Readers.gs.
SIGNUP_DIOCESES = {s.diocese_key: s.eyebrow.removesuffix(" Diocese") for s in HERO_SLIDES}
MARK = 'id="pp-signup"'

BOX = """<style>
.pp-signup-btn{{animation:pp-glow 2s ease-in-out 1s 3}}
@keyframes pp-glow{{0%,100%{{box-shadow:0 2px 6px rgba(20,82,79,.35),0 0 0 0 rgba(26,107,107,.45)}}50%{{box-shadow:0 2px 6px rgba(20,82,79,.35),0 0 14px 6px rgba(26,107,107,.4)}}}}
@media (prefers-reduced-motion:reduce){{.pp-signup-btn{{animation:none}}}}
</style>
<section id="pp-signup" style="background:#eef8f7;border:1px solid #cfe8e6;border-radius:10px;padding:18px 18px 14px;margin:0 0 26px;text-align:center">
  <h2 style="margin:0 0 6px;font-family:Georgia,'Times New Roman',serif;font-weight:normal;color:#14524f;font-size:1.3rem">Get the {name} newsletters by email</h2>
  <p style="margin:0 0 12px;color:#3a4a48">One short email every Sunday evening with a link to all this week's parish newsletters. Unsubscribe with one tap at any time.</p>
  <p style="margin:0 0 12px;color:#14524f;font-weight:600">Two steps: after you sign up we will email you a link. Tap it to confirm, or you will not get the newsletter.</p>
  <form id="pp-signup-form" style="display:flex;flex-wrap:wrap;gap:8px;justify-content:center;max-width:520px;margin:0 auto">
    <label for="pp-signup-email" style="position:absolute;left:-9999px">Email address</label>
    <input id="pp-signup-email" type="email" required autocomplete="email" placeholder="Your email address" style="flex:1 1 240px;min-height:48px;padding:8px 12px;border:2px solid #1a6b6b;border-radius:6px;font-size:1rem">
    <input id="pp-signup-hp" type="text" tabindex="-1" autocomplete="off" aria-hidden="true" style="position:absolute;left:-9999px">
    <button type="submit" class="pp-signup-btn" style="min-height:48px;padding:10px 26px;border:0;border-radius:6px;background:#14524f;color:#fff;font-weight:700;font-size:1.1rem;cursor:pointer;box-shadow:0 2px 6px rgba(20,82,79,.35)">Sign up &rarr;</button>
  </form>
  <p id="pp-signup-msg" role="status" style="margin:10px 0 0;color:#14524f;font-weight:600"></p>
  <p style="margin:8px 0 0;color:#5a6a68;font-size:.8rem">We use your email address only to send this weekly email.</p>
</section>
<script src="/upload/config.js"></script>
<script>
(function () {{
  var f = document.getElementById("pp-signup-form"), m = document.getElementById("pp-signup-msg");
  if (!f) return;
  f.addEventListener("submit", function (ev) {{
    ev.preventDefault();
    var email = document.getElementById("pp-signup-email").value.trim();
    var url = window.PP_UPLOAD_ENDPOINT;
    if (!url) {{ m.textContent = "Sign-up is not available just now. Please try again later."; return; }}
    m.textContent = "Sending…";
    fetch(url, {{ method: "POST", headers: {{ "Content-Type": "text/plain;charset=utf-8" }},
      body: JSON.stringify({{ action: "signup", diocese: "{key}", email: email, hp: document.getElementById("pp-signup-hp").value }}) }})
      .then(function (r) {{ return r.json(); }})
      .then(function (res) {{
        m.style.fontSize = "1.05rem";
        if (res.status !== "success") m.textContent = res.message || "Please check the email address.";
        else if (res.result === "already") m.textContent = "You are already signed up. Thank you!";
        else if (res.result === "pending") {{
          f.style.display = "none";
          m.textContent = "You are not signed up yet. We emailed you a link a few minutes ago. Tap it to finish (check your spam or promotions folder).";
        }}
        else {{
          f.style.display = "none";
          m.textContent = "Almost done! We have sent an email to " + email + ". Tap the link in it to confirm, or you will not get the newsletter. Can't see it? Check your spam or promotions folder.";
        }}
      }})
      .catch(function () {{ m.textContent = "Sign-up is not available just now. Please try again later."; }});
  }});
}})();
</script>
"""


BUTTON_MARK = 'class="hero-signup"'
BUTTON = (
    '<a class="hero-signup" href="{href}" style="display:inline-block;margin:12px 0 0;padding:10px 20px;'
    'border-radius:6px;background:#f5c542;color:#14524f;font-weight:700;text-decoration:none">'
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


def add_box(page: str, key: str, name: str) -> str:
    if MARK in page or "</header>" not in page:
        return page
    box = BOX.format(name=html.escape(name), key=key)
    return page.replace("</header>", "</header>\n" + box, 1)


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
    return done


if __name__ == "__main__":
    print(f"Sign-up box added to {run(Path(sys.argv[1] if len(sys.argv) > 1 else '_site'))} diocese page(s)")
