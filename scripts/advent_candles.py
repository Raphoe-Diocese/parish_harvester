"""Advent wreath on the purple Christmas bars, plus phone fixes (Frank, 07/12/2026).

* Every page with <div id="christmas-banner"> gets a small inline SVG wreath (4 candles: purple,
  purple, rose, purple, and a white Christ candle in the middle) just left of the text.
* One style block and one script per page (idempotent ids). The browser counts the Advent
  Sundays reached from today's date and lights that many candles; flames flicker gently
  (no animation under prefers-reduced-motion). From 24 Dec to 6 Jan all four are lit and the
  white Christ candle too. Outside Advent/Christmas the wreath is hidden.
* The home bar gets a short phone text and stays on ONE line; the slideshow's Pause button
  keeps its text inside the button on phones.

Safe to run again. Usage: python scripts/advent_candles.py _site
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

CSS_ID = "pp-advent-css"
JS_ID = "pp-advent-js"
WREATH_MARK = 'class="pp-advent"'

PURPLE, ROSE = "#6b3fa0", "#e58fb6"
_XS = (6, 17, 39, 50)
_COL = (PURPLE, PURPLE, ROSE, PURPLE)


def wreath_svg() -> str:
    parts = ['<svg class="pp-advent" viewBox="0 0 64 36" role="img" aria-label="Advent wreath" focusable="false">']
    parts.append('<ellipse cx="32" cy="30" rx="30" ry="5.5" fill="#2f7a4c"/>'
                 '<ellipse cx="32" cy="29" rx="26" ry="3.6" fill="#3f9461"/>'
                 '<circle cx="14" cy="31" r="1.3" fill="#c0392b"/><circle cx="50" cy="31" r="1.3" fill="#c0392b"/>')
    for i, (x, col) in enumerate(zip(_XS, _COL), start=1):
        parts.append(
            f'<g class="pp-cd" data-n="{i}"><rect x="{x}" y="13" width="7" height="16" rx="1" fill="{col}"/>'
            f'<ellipse class="pp-fl" cx="{x + 3.5}" cy="8.5" rx="2.3" ry="3.8" fill="#ffc933"/>'
            f'<ellipse class="pp-fl" cx="{x + 3.5}" cy="9.5" rx="1.1" ry="2" fill="#fff4c2"/></g>'
        )
    parts.append(
        '<g class="pp-cd pp-christ" data-n="5"><rect x="27.5" y="9" width="8" height="20" rx="1" fill="#fbfbf6"/>'
        '<ellipse class="pp-fl" cx="31.5" cy="4.5" rx="2.3" ry="3.8" fill="#ffc933"/>'
        '<ellipse class="pp-fl" cx="31.5" cy="5.5" rx="1.1" ry="2" fill="#fff4c2"/></g>'
    )
    parts.append("</svg>")
    return "".join(parts)


CSS = f"""<style id="{CSS_ID}">
#christmas-banner{{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
#christmas-banner .pp-short{{display:none}}
#christmas-banner svg.pp-advent{{display:inline-block;height:22px;width:auto;vertical-align:middle;margin:-4px 8px 0 0;overflow:visible}}
#christmas-banner svg.pp-advent[hidden]{{display:none}}
svg.pp-advent .pp-fl{{display:none;transform-box:fill-box;transform-origin:50% 100%}}
svg.pp-advent .pp-cd.pp-on .pp-fl{{display:inline;animation:pp-flick 1.7s ease-in-out infinite alternate}}
svg.pp-advent .pp-cd:nth-of-type(2).pp-on .pp-fl{{animation-delay:-.4s}}
svg.pp-advent .pp-cd:nth-of-type(3).pp-on .pp-fl{{animation-delay:-.9s}}
svg.pp-advent .pp-cd:nth-of-type(4).pp-on .pp-fl{{animation-delay:-1.3s}}
@keyframes pp-flick{{0%{{opacity:.8;transform:scale(.92,.9)}}50%{{opacity:1;transform:scale(1.04,1.08)}}100%{{opacity:.88;transform:scale(.96,1)}}}}
@media (prefers-reduced-motion:reduce){{svg.pp-advent .pp-cd.pp-on .pp-fl{{animation:none}}}}
@media (max-width:700px){{
#christmas-banner .pp-long{{display:none}}
#christmas-banner .pp-short{{display:inline}}
.pp-home-xmas{{font-size:.76rem !important;padding:9px 8px !important}}
#christmas-banner svg.pp-advent{{height:20px;margin-right:6px}}
}}
@media (max-width:339px){{#christmas-banner svg.pp-advent{{display:none}}}}
.hero-nav.hero-rotation{{width:auto;height:auto;min-width:0;white-space:nowrap;line-height:1.2;padding:7px 12px;font-size:.78rem}}
@media (max-width:640px){{.hero-nav.hero-rotation{{width:auto;height:auto;padding:6px 10px;font-size:.72rem}}}}
</style>
"""

JS = f"""<script id="{JS_ID}">
(function(){{
  var svgs=document.querySelectorAll('svg.pp-advent'); if(!svgs.length) return;
  var q=new URLSearchParams(location.search).get('ppdate'), t=q?new Date(q+'T12:00:00'):new Date();
  var day=new Date(t.getFullYear(),t.getMonth(),t.getDate());
  function adv4(y){{var c=new Date(y,11,25); return new Date(y,11,25-(c.getDay()||7));}}
  function lit(d){{
    var y=d.getFullYear(), christ=new Date(y,11,24);
    if(d.getMonth()===0&&d.getDate()<=6) return {{n:4,christ:true}};
    if(d>=christ) return {{n:4,christ:true}};
    var f=adv4(y), first=new Date(f.getFullYear(),f.getMonth(),f.getDate()-21);
    if(d<first) return {{n:0,christ:false}};
    return {{n:Math.min(4,Math.floor((d-first)/6048e5+0.5/7)+1),christ:false}};
  }}
  var r=lit(day);
  Array.prototype.forEach.call(svgs,function(s){{
    if(!r.n){{s.setAttribute('hidden','');return;}}
    Array.prototype.forEach.call(s.querySelectorAll('.pp-cd'),function(g){{
      var n=+g.getAttribute('data-n');
      if(n<=r.n||(n===5&&r.christ)) g.classList.add('pp-on');
    }});
    s.setAttribute('aria-label',r.christ?'Advent wreath, all candles lit':'Advent wreath, '+r.n+' of 4 candles lit');
  }});
}})();
</script>
"""

BANNER_RE = re.compile(r'(<div id="christmas-banner"[^>]*>)(.*?)(</div>)', re.S)
LONG_RE = re.compile(r"Christmas (\d{4}): Mass times &amp; events from (\d+) parish(es)?")


def _short(inner: str) -> str:
    if "pp-short" in inner:
        return inner
    def rep(m):
        n = m.group(2)
        word = "parishes" if m.group(3) else "parish"
        return (f'<span class="pp-long">{m.group(0)}</span>'
                f'<span class="pp-short">Christmas {m.group(1)} times &amp; events: {n} {word}</span>')
    return LONG_RE.sub(rep, inner, count=1)


def tidy(page: str) -> str:
    if 'id="christmas-banner"' not in page:
        return page
    if WREATH_MARK not in page:
        def put(m):
            inner = m.group(2)
            if "<a " in inner and inner.rstrip().endswith("</a>"):
                inner = _short(inner)
            return m.group(1) + wreath_svg() + inner + m.group(3)
        page = BANNER_RE.sub(put, page, count=1)
    if CSS_ID not in page and "</head>" in page:
        page = page.replace("</head>", CSS + "</head>", 1)
    if JS_ID not in page and "</body>" in page:
        page = page.replace("</body>", JS + "</body>", 1)
    return page


def main(site_dir: str) -> int:
    site = Path(site_dir)
    changed = 0
    for f in site.rglob("*.html"):
        if "_files" in f.parts:
            continue
        page = f.read_text(encoding="utf-8", errors="ignore")
        if 'id="christmas-banner"' not in page:
            continue
        new = tidy(page)
        if new != page:
            f.write_text(new, encoding="utf-8")
            changed += 1
    print(f"Advent wreath on {changed} pages.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "_site"))
