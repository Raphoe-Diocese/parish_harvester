#!/usr/bin/env python3
"""Write docs/404.html, the branded "page not found" page (site fix 3, 15/12/2026).

GitHub Pages serves /404.html for any address that does not exist. The deploy
steps add the site header (site_header.py) and the footer CSS to it like every
other page. Every link is absolute because the page is served from any depth.
The diocese list comes from scripts/site_header.py so it never drifts.

Usage: python3 scripts/build_404.py [docs/404.html]
"""
from __future__ import annotations

import html
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from harvester.site_chrome import FOOTER_CSS, site_footer_html  # noqa: E402
from site_header import GROUPS  # noqa: E402

CSS = """
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif;color:#1a1a2e;background:#f7faf9;margin:0;line-height:1.6}
main{max-width:760px;margin:0 auto;padding:28px 18px 40px}
h1{font-family:Georgia,"Times New Roman",serif;font-weight:normal;color:#166678;margin:.2em 0 .3em}
p.lead{font-size:1.08rem}
.nf-actions{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0 26px}
.nf-actions a,.nf-actions button{font:inherit;font-weight:700;display:inline-block;padding:10px 18px;border-radius:8px;border:2px solid #166678;background:#166678;color:#fff;text-decoration:none;cursor:pointer}
.nf-actions a.nf-alt,.nf-actions button{background:#fff;color:#166678}
h2{font-family:Georgia,"Times New Roman",serif;font-weight:normal;color:#166678;font-size:1.3rem}
ul.nf-dioceses{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:6px 18px}
ul.nf-dioceses a{color:#1a6b6b}
""".strip()

SEARCH_JS = """
(function(){
 var b=document.getElementById('nf-search'); if(!b) return;
 b.hidden=false;
 b.addEventListener('click',function(){
  var top=document.querySelector('#pp-site-header .pp-top');
  var input=document.getElementById('pp-find-in');
  if(top && top.getAttribute('aria-expanded')!=='true') top.click();
  if(input){ input.focus(); window.scrollTo(0,0); }
 });
})();
""".strip()


def build() -> str:
    items = []
    for _, _, dioceses in GROUPS:
        for slug, name in dioceses:
            items.append(f'<li><a href="/dioceses/{slug}/">{html.escape(name)}</a></li>')
    return f"""<!DOCTYPE html>
<html lang="en-IE">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Page not found | Parish Press</title>
<meta name="robots" content="noindex, follow">
<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" href="/favicon.png">
<style>
{CSS}
{FOOTER_CSS}</style>
<script src="/assets/season.js" defer></script>
</head>
<body>
<main>
<h1>We couldn&#x27;t find that page</h1>
<p class="lead">The address may have changed, or the newsletter may no longer be online. Try one of these.</p>
<div class="nf-actions">
<a href="/">Go to the home page</a>
<a class="nf-alt" href="#dioceses">See the list of dioceses</a>
<button type="button" id="nf-search" hidden>Search for your parish</button>
</div>
<h2 id="dioceses">All dioceses</h2>
<ul class="nf-dioceses">
{chr(10).join(items)}
</ul>
</main>
{site_footer_html()}
<script>
{SEARCH_JS}
</script>
</body>
</html>
"""


def main(argv: list[str]) -> int:
    out = Path(argv[1]) if len(argv) > 1 else ROOT / "docs" / "404.html"
    out.write_text(build(), encoding="utf-8")
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
