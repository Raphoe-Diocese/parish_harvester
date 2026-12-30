#!/usr/bin/env python3
"""One slim site header (logo, wordmark, menu) on every public page.

Usage: site_header.py <site dir>

Deploy step (runs after the other page steps, before enrich_site, which
builds its own pages with a matching top strip that this script also
removes).  Idempotent: its block carries id="pp-site-header" and is replaced
when present.  Also removes the older thin top strips ("Parish newsletters
from across Ireland", "Parish Press · Irish Catholic Bulletins", the bare
brand-link <header> on /email/ and /upload/) so only one bar is left, and
writes assets/parish-find.json for the "Find your parish" box.
Standard library only.
"""
from __future__ import annotations

import html
import json
import re
import sys
from functools import lru_cache
from datetime import date
from pathlib import Path
from urllib.parse import urljoin

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

# (region, province line, [(slug, name)])
GROUPS = [
    ("North", "Province of Armagh", [
        ("armagh", "Armagh"), ("ardagh-and-clonmacnoise", "Ardagh & Clonmacnoise"),
        ("clogher", "Clogher"), ("derry", "Derry"), ("down-and-connor", "Down & Connor"),
        ("dromore", "Dromore"), ("kilmore", "Kilmore"), ("meath", "Meath"), ("raphoe", "Raphoe")]),
    ("East", "Province of Dublin", [
        ("dublin", "Dublin"), ("ferns", "Ferns"), ("kildare-and-leighlin", "Kildare & Leighlin"),
        ("ossory", "Ossory")]),
    ("South", "Province of Cashel", [
        ("cashel-and-emly", "Cashel & Emly"), ("cloyne", "Cloyne"), ("cork-and-ross", "Cork & Ross"),
        ("kerry", "Kerry"), ("killaloe", "Killaloe"), ("limerick", "Limerick"),
        ("waterford-and-lismore", "Waterford & Lismore")]),
    ("West", "Province of Tuam", [
        ("tuam", "Tuam"), ("achonry", "Achonry"), ("clonfert", "Clonfert"), ("elphin", "Elphin"),
        ("galway-kilmacduagh-and-kilfenora", "Galway, Kilmacduagh & Kilfenora"),
        ("killala", "Killala")]),
]
SLUGS = {s for _, _, items in GROUPS for s, _ in items}

ID = "pp-site-header"
FONT_ID = "pp-site-header-font"
FONT_HREF = ("https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@600"
             "&display=swap")

BLOCK_RE = re.compile(r'<div id="pp-site-header".*?<!-- /pp-site-header -->\n?', re.S)
FONT_RE = re.compile(r'<link id="pp-site-header-font"[^>]*>\n?')
# Older top strips to remove.
STRIP_RES = [
    re.compile(r'<div class="topbar">\s*<div class="topbar-inner">.*?</p>\s*</div>\s*</div>\s*', re.S),
    re.compile(r'<div class="topbar"><a href="/">Parish Press</a>[^<]*</div>\s*'),
    re.compile(r'<header>\s*<div class="(?:em|up)-wrap"[^>]*>\s*<a href="/"[^>]*>Parish Press</a>\s*</div>\s*</header>\s*'),
]

CSS = """
#pp-site-header{position:relative;z-index:1000;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif;line-height:1.3;text-align:left}
#pp-site-header *{box-sizing:border-box}
#pp-site-header .pp-bar{background:#166678;color:#fbf6e9;height:56px}
#pp-site-header .pp-in{max-width:1100px;margin:0 auto;height:56px;padding:0 18px;display:flex;align-items:center;justify-content:space-between;gap:12px}
#pp-site-header .pp-brand{display:flex;align-items:center;gap:10px;color:#fbf6e9;text-decoration:none;min-width:0}
#pp-site-header .pp-brand img{width:29px;height:34px;display:block;flex:none}
#pp-site-header .pp-word{font-family:"Cormorant Garamond",Georgia,"Times New Roman",serif;font-weight:600;font-size:1.55rem;letter-spacing:.035em;white-space:nowrap}
#pp-site-header ul{list-style:none;margin:0;padding:0}
#pp-site-header .pp-menu{display:flex;align-items:center;gap:4px}
#pp-site-header .pp-menu>li>a,#pp-site-header .pp-menu>li>button{font:inherit;font-size:.92rem;color:#e7f1ef;background:none;border:0;border-radius:6px;padding:8px 12px;text-decoration:none;cursor:pointer;display:inline-block}
#pp-site-header .pp-menu>li>a:hover,#pp-site-header .pp-menu>li>button:hover,#pp-site-header [aria-expanded=true].pp-top{color:#fff;background:rgba(255,255,255,.1)}
#pp-site-header a:focus-visible,#pp-site-header button:focus-visible,#pp-site-header input:focus-visible{outline:2px solid #d9a441;outline-offset:2px}
#pp-site-header .pp-caret{font-size:.7em;margin-left:4px}
#pp-site-header .pp-burger{display:none;font:inherit;font-size:1.5rem;line-height:1;color:#fbf6e9;background:none;border:1px solid rgba(255,255,255,.3);border-radius:6px;width:42px;height:38px;cursor:pointer}
#pp-site-header .pp-dio{display:none;position:absolute;left:0;right:0;top:56px;background:#fff;color:#16202a;border-bottom:3px solid #166678;box-shadow:0 14px 30px rgba(0,0,0,.18)}
#pp-site-header .pp-dio.pp-open{display:block}
#pp-site-header .pp-dio-in{max-width:1100px;margin:0 auto;padding:18px 18px 22px}
#pp-site-header .pp-find{position:relative;max-width:520px;margin:0 0 16px}
#pp-site-header .pp-find label{display:block;font-weight:700;font-size:.85rem;color:#166678;margin:0 0 5px}
#pp-site-header .pp-find input{width:100%;font:inherit;font-size:1rem;padding:10px 12px;border:1px solid #b9cfcc;border-radius:8px;background:#f7faf9;color:#16202a}
#pp-site-header .pp-res{margin:6px 0 0;background:#fff;border:1px solid #d6e3e1;border-radius:8px;overflow:hidden}
#pp-site-header .pp-res[hidden]{display:none}
#pp-site-header .pp-res a{display:flex;justify-content:space-between;gap:10px;padding:9px 12px;color:#166678;text-decoration:none;font-size:.95rem;border-top:1px solid #eef3f2}
#pp-site-header .pp-res li:first-child a{border-top:0}
#pp-site-header .pp-res a:hover,#pp-site-header .pp-res a:focus{background:#eef8f7}
#pp-site-header .pp-res small{color:#45595b;white-space:normal;text-align:right;font-size:.85rem}
#pp-site-header .pp-res a{align-items:center;overflow-wrap:anywhere;line-height:1.35}
#pp-site-header .pp-res .pp-availability{display:block;color:#664809;font-weight:600}
#pp-site-header .pp-res .pp-current{color:#116551}
@media(max-width:600px){#pp-site-header .pp-res a{display:block}#pp-site-header .pp-res small{display:block;text-align:left}}
#pp-site-header .pp-none{padding:9px 12px;color:#6b7a78;font-size:.92rem}
#pp-site-header .pp-groups{display:grid;grid-template-columns:repeat(4,1fr);gap:8px 28px}
#pp-site-header .pp-gh{display:block;width:100%;text-align:left;font:inherit;background:none;border:0;padding:0 0 8px;cursor:default;pointer-events:none;color:#16202a}
#pp-site-header .pp-gh b{display:block;font-family:"Cormorant Garamond",Georgia,serif;font-size:1.3rem;letter-spacing:.03em;color:#166678}
#pp-site-header .pp-gh small{display:block;color:#7a8785;font-size:.78rem}
#pp-site-header .pp-gh i{display:none}
#pp-site-header .pp-list a{display:block;padding:4px 0;color:#16202a;text-decoration:none;font-size:.93rem}
#pp-site-header .pp-list a:hover{color:#1a6b6b;text-decoration:underline}
@media (min-width:760px){
 #pp-site-header .pp-in{justify-content:flex-start;gap:clamp(12px,calc(10vw - 72px),32px)}
}
@media (max-width:759px){
 #pp-site-header .pp-in{padding-inline:16px;padding-left:max(16px,env(safe-area-inset-left));padding-right:max(16px,env(safe-area-inset-right))}
 #pp-site-header .pp-in>nav{position:absolute;inset-inline:0;top:56px}
 #pp-site-header .pp-word{font-size:1.45rem}
 #pp-site-header .pp-burger{display:grid;place-items:center;flex:0 0 44px;width:44px;height:44px;margin-inline-start:auto;padding:0}
 #pp-site-header .pp-menu{display:none;position:absolute;left:0;right:0;top:0;flex-direction:column;align-items:stretch;gap:0;background:#166678;padding:6px 10px 12px;box-shadow:0 14px 30px rgba(0,0,0,.25);max-height:calc(100vh - 56px);overflow-y:auto}
 #pp-site-header .pp-menu.pp-open{display:flex}
 #pp-site-header .pp-menu>li>a,#pp-site-header .pp-menu>li>button{display:block;width:100%;text-align:left;padding:13px 10px;font-size:1rem;border-radius:0;border-bottom:1px solid rgba(255,255,255,.1)}
 #pp-site-header .pp-dio{position:static;box-shadow:none;border-bottom:0;border-radius:8px;margin:6px 0}
 #pp-site-header .pp-dio-in{padding:14px 14px 10px}
 #pp-site-header .pp-groups{display:block}
 #pp-site-header .pp-grp{border-top:1px solid #e3ecea}
 #pp-site-header .pp-gh{padding:12px 0;cursor:pointer;pointer-events:auto;display:flex;align-items:center;justify-content:space-between}
 #pp-site-header .pp-gh i{display:inline;font-style:normal;color:#166678;font-size:1.1rem}
 #pp-site-header .pp-list{display:none;padding:0 0 10px}
 #pp-site-header .pp-grp.pp-open .pp-list{display:block}
 #pp-site-header .pp-list a{padding:9px 0}
}
@media print{#pp-site-header{display:none}}
"""

JS = r"""
(function(){
 var root=document.getElementById('pp-site-header'); if(!root) return;
 var burger=root.querySelector('.pp-burger'), menu=root.querySelector('.pp-menu');
 var dioBtn=root.querySelector('.pp-top'), dio=root.querySelector('.pp-dio');
 var mq=window.matchMedia('(max-width:759px)');
 function setDio(open){dio.classList.toggle('pp-open',open);dioBtn.setAttribute('aria-expanded',open?'true':'false');}
 function setMenu(open){menu.classList.toggle('pp-open',open);burger.setAttribute('aria-expanded',open?'true':'false');
  burger.setAttribute('aria-label',open?'Close menu':'Open menu'); if(open&&mq.matches)setDio(true); if(!open&&mq.matches)setDio(false);}
 burger.addEventListener('click',function(){setMenu(!menu.classList.contains('pp-open'));});
 dioBtn.addEventListener('click',function(){setDio(!dio.classList.contains('pp-open'));});
 document.addEventListener('click',function(e){var a=e.target.closest&&e.target.closest('[data-pp-find]');if(!a)return;e.preventDefault();if(mq.matches)setMenu(true);setDio(true);window.scrollTo(0,0);var i=root.querySelector('.pp-find input');if(i)i.focus();});
 root.querySelectorAll('.pp-gh').forEach(function(h){h.addEventListener('click',function(){
  var g=h.parentNode,o=!g.classList.contains('pp-open');g.classList.toggle('pp-open',o);h.setAttribute('aria-expanded',o?'true':'false');});});
 menu.addEventListener('click',function(e){if(e.target.closest('a[href]'))closeAll();});
 function closeAll(){setDio(false);if(mq.matches)setMenu(false);}
 document.addEventListener('keydown',function(e){if(e.key==='Escape'){var was=dio.classList.contains('pp-open')||menu.classList.contains('pp-open');closeAll();if(was)(mq.matches?burger:dioBtn).focus();}});
 document.addEventListener('click',function(e){if(!root.contains(e.target)&&!mq.matches&&!(e.target.closest&&e.target.closest('[data-pp-find]')))setDio(false);});
 var fn=function(){if(!mq.matches){menu.classList.remove('pp-open');burger.setAttribute('aria-expanded','false');setDio(false);}};
 if(mq.addEventListener)mq.addEventListener('change',fn);
 // Find your parish
 var inp=root.querySelector('.pp-find input'), res=root.querySelector('.pp-res'), list=null, loading=false, waiting=[];
 function norm(s){s=String(s).toLowerCase();try{s=s.normalize('NFD').replace(/[\u0300-\u036f]/g,'');}catch(x){}return s.replace(/[^a-z0-9 ]+/g,' ').replace(/\s+/g,' ').trim();}
 function load(cb){if(list)return cb();waiting.push(cb);if(loading)return;loading=true;
  fetch('/assets/parish-find.json', {cache:'no-cache'}).then(function(r){return r.json();}).then(function(j){list=j.map(function(r){return{n:r[0],d:r[1],u:r[2],status:r[4],k:norm(r[0]+" "+(r[3]||""))};});waiting.forEach(function(f){f();});waiting=[];}).catch(function(){loading=false;waiting=[];});}
 function show(){var q=norm(inp.value);res.textContent='';if(q.length<2){res.hidden=true;return;}
  var a=[],b=[];list.forEach(function(p){var i=p.k.indexOf(q);if(i===0)a.push(p);else if(i>0)b.push(p);});
  var hits=a.concat(b).slice(0,8);res.hidden=false;
  if(!hits.length){var li=document.createElement('li');li.className='pp-none';li.textContent='No parish found. Try the first few letters.';res.appendChild(li);return;}
  hits.forEach(function(p){var li=document.createElement('li'),x=document.createElement('a'),s=document.createElement('small');
   x.href=p.u;x.textContent=p.n;s.textContent=p.d;
   var note=document.createElement('span');note.className='pp-availability';
   note.textContent=p.status==='current'?'Available this week':p.status==='missing'?'Not found this week':p.status==='never'?'No newsletter here':'Availability unconfirmed';
   if(p.status==='current')note.classList.add('pp-current');
   s.appendChild(note);x.appendChild(s);li.appendChild(x);res.appendChild(li);});}
 inp.addEventListener('input',function(){load(show);});
 inp.addEventListener('focus',function(){load(function(){});});
 inp.addEventListener('keydown',function(e){if(e.key==='Enter'){var a=res.querySelector('a');if(a&&res.children.length===1){e.preventDefault();location.href=a.href;}}
  if(e.key==='ArrowDown'){var f=res.querySelector('a');if(f){e.preventDefault();f.focus();}}});
 res.addEventListener('keydown',function(e){var t=e.target;if(e.key==='ArrowDown'&&t.parentNode.nextSibling){e.preventDefault();t.parentNode.nextSibling.querySelector('a').focus();}
  if(e.key==='ArrowUp'){e.preventDefault();var p=t.parentNode.previousSibling;(p?p.querySelector('a'):inp).focus();}});
})();
"""


def diocese_for(rel: str, text: str) -> str:
    parts = rel.split("/")
    if len(parts) >= 2 and parts[0] in ("dioceses", "events", "christmas", "directory") and parts[1] in SLUGS:
        return parts[1]
    if parts[0] in ("parishes", "bulletins"):
        m = re.search(r'href="(?:\.\./)*(?:/)?dioceses/([a-z0-9-]+)/', text)
        if m and m.group(1) in SLUGS:
            return m.group(1)
    return ""


@lru_cache(maxsize=2)
def _until_six(weeks_on: int = 0) -> str:
    """The Sunday of the last harvest until six, for the find box: "Not in yet" (scripts/not_in_yet.py)."""
    from scripts.not_in_yet import next_week, until_six

    try:
        week = json.loads((REPO / "parishes" / "parish_status.json").read_text(encoding="utf-8")).get("target_date")
    except (OSError, ValueError):
        return ""
    return "/".join(until_six(next_week(week) if weeks_on else week) or ())


def _season_links(today: date) -> str:
    """Christmas until the day is over, then New Year until the Epiphany. Decided when the site is built, because not every page
    loads season.js (the Directory pages showed "Christmas" on 30/12/2026)."""
    if date(today.year, 11, 22) <= today <= date(today.year, 12, 25):
        return (f'<li data-until="{today.year}-12-25"><a href="/christmas/">Christmas</a></li>'  # both, so season.js can switch on the day
                f'<li data-from="{today.year}-12-26" data-until="{today.year + 1}-01-06" hidden><a href="/new-year/">New Year</a></li>')
    year = today.year if today.month == 12 else today.year - 1
    if date(year, 12, 26) <= today <= date(year + 1, 1, 6):
        return f'<li data-until="{year + 1}-01-06"><a href="/new-year/">New Year</a></li>'
    return ""


def header_html(slug: str, today: date | None = None) -> str:
    esc = html.escape
    groups = []
    for region, province, items in GROUPS:
        links = "".join(f'<li><a href="/dioceses/{s}/">{esc(n, quote=False)}</a></li>' for s, n in items)
        groups.append(
            f'<div class="pp-grp"><button type="button" class="pp-gh" aria-expanded="false">'
            f'<span><b>{region}</b><small>{province}</small></span><i aria-hidden="true">+</i></button>'
            f'<ul class="pp-list">{links}</ul></div>')
    if slug:
        mail = f'<a href="/dioceses/{slug}/#pp-signup">Weekly email</a>'
    else:
        mail = '<a href="/email/">Weekly email</a>'
    return (
        f'<div id="{ID}" role="banner" data-yet="{_until_six()}" data-yet-next="{_until_six(1)}">\n<style>{CSS}</style>\n'
        '<div class="pp-bar"><div class="pp-in">'
        '<a class="pp-brand" href="/"><img src="/assets/logo-mark.png" width="29" height="34" alt="">'
        '<span class="pp-word">Parish Press</span></a>'
        '<button type="button" class="pp-burger" aria-expanded="false" aria-controls="pp-menu" aria-label="Open menu">&#9776;</button>'
        '<nav aria-label="Main"><ul class="pp-menu" id="pp-menu">'
        '<li><a href="/">Home</a></li>'
        '<li><button type="button" class="pp-top" aria-expanded="false" aria-controls="pp-dio">Dioceses<span class="pp-caret" aria-hidden="true">&#9662;</span></button>'
        '<div class="pp-dio" id="pp-dio"><div class="pp-dio-in">'
        '<div class="pp-find"><label for="pp-find-in">Find your parish</label>'
        '<input id="pp-find-in" type="search" autocomplete="off" placeholder="Start typing a parish name" aria-controls="pp-res">'
        '<ul class="pp-res" id="pp-res" aria-live="polite" hidden></ul></div>'
        f'<div class="pp-groups">{"".join(groups)}</div></div></div></li>'
        '<li><a href="/events/">What&#8217;s on</a></li>'
        + _season_links(today or date.today())
        + (f'<li><a href="/directory/{slug}/">Directory</a></li>' if slug else '<li><a href="/directory/">Directory</a></li>') +
        f'<li>{mail}</li>'
        '</ul></nav></div></div>\n'
        f'<script>{JS}</script>\n</div><!-- /pp-site-header -->\n')


def wanted(rel: str) -> bool:
    if not rel.endswith(".html"):
        return False
    if rel in ("sitemap.html", "embed-examples.html") or rel.startswith(("badges/", "googlec")):
        return False
    if rel.endswith("-pdf.html"):
        return False
    return True


BACK_HOME_RE = re.compile(r'\s*<a class="back-link"[^>]*>\s*&larr; Back to home\s*</a>|\s*<a class="back-link"[^>]*>\s*\u2190 Back to home\s*</a>')
HOME_BANNER_RE = re.compile(r'<div id="christmas-banner" style="[^"]*">(.*?)</div>\s*', re.S)
PURPLE = "#5b2a86"
WELCOME = '<div class="intro pp-welcome pp-intro-v2">\n      <h1>This week&#39;s parish newsletters from all over Ireland</h1>\n      <p class="pp-welcome-lead">Parish newsletters we have found, with their Mass times and notices, from the dioceses of Ireland.</p>\n      <p class="pp-welcome-find"><a class="pp-find-btn" href="#" data-pp-find><svg class="pp-find-ico" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false"><circle cx="10.5" cy="10.5" r="6.5" fill="none" stroke="currentColor" stroke-width="2.6"/><line x1="15.4" y1="15.4" x2="21" y2="21" stroke="currentColor" stroke-width="2.8" stroke-linecap="round"/></svg>Find your parish</a></p>\n      <p class="pp-welcome-or">Or choose your diocese:</p>\n      <ul class="pp-dio-list"><li><a href="/dioceses/achonry/">Achonry</a></li><li><a href="/dioceses/ardagh-and-clonmacnoise/">Ardagh &amp; Clonmacnoise</a></li><li><a href="/dioceses/armagh/">Armagh</a></li><li><a href="/dioceses/cashel-and-emly/">Cashel &amp; Emly</a></li><li><a href="/dioceses/clogher/">Clogher</a></li><li><a href="/dioceses/clonfert/">Clonfert</a></li><li><a href="/dioceses/cloyne/">Cloyne</a></li><li><a href="/dioceses/cork-and-ross/">Cork &amp; Ross</a></li><li><a href="/dioceses/derry/">Derry</a></li><li><a href="/dioceses/down-and-connor/">Down &amp; Connor</a></li><li><a href="/dioceses/dromore/">Dromore</a></li><li><a href="/dioceses/dublin/">Dublin</a></li><li><a href="/dioceses/elphin/">Elphin</a></li><li><a href="/dioceses/ferns/">Ferns</a></li><li><a href="/dioceses/galway-kilmacduagh-and-kilfenora/">Galway</a></li><li><a href="/dioceses/kerry/">Kerry</a></li><li><a href="/dioceses/kildare-and-leighlin/">Kildare &amp; Leighlin</a></li><li><a href="/dioceses/killala/">Killala</a></li><li><a href="/dioceses/killaloe/">Killaloe</a></li><li><a href="/dioceses/kilmore/">Kilmore</a></li><li><a href="/dioceses/limerick/">Limerick</a></li><li><a href="/dioceses/meath/">Meath</a></li><li><a href="/dioceses/ossory/">Ossory</a></li><li><a href="/dioceses/raphoe/">Raphoe</a></li><li><a href="/dioceses/tuam/">Tuam</a></li><li><a href="/dioceses/waterford-and-lismore/">Waterford &amp; Lismore</a></li></ul>\n      <p class="pp-welcome-small">Times are copied from each parish&#39;s own newsletter, so please check the newsletter or the parish before travelling. Parish Press is a free volunteer project and still growing.</p>\n      <p class="pp-welcome-note">Parish office? Email your newsletter to <a href="mailto:bulletins@parishpress.ie">bulletins@parishpress.ie</a> and it will appear here when we find it.</p>\n    </div>'
WELCOME_CSS = '<style id="pp-welcome-css">\n    .intro { padding: 22px 20px 4px; text-align: left; }\n    .intro h1 { margin: 0 0 10px; max-width: none; font-size: clamp(1.4rem, 4vw, 1.9rem); line-height: 1.2; color: #166678; }\n    .intro p { margin: 0 0 12px; max-width: none; color: #34464f; font-size: 1.02rem; line-height: 1.55; }\n    .intro .pp-find-btn { display: block; box-sizing: border-box; width: 100%; max-width: 420px; padding: 16px 22px; background: #166678; color: #fff; font-size: 1.25rem; font-weight: 700; text-align: center; text-decoration: none; border-radius: 12px; box-shadow: 0 3px 10px rgba(22, 102, 120, .3); }\n    .intro .pp-find-btn:hover, .intro .pp-find-btn:focus { background: #0f4f5e; color: #fff; }\n    .intro .pp-find-btn .pp-find-ico { width: 1.15em; height: 1.15em; vertical-align: -0.2em; margin-right: .5em; }\n    .intro .pp-welcome-or { margin: 18px 0 8px; font-weight: 700; color: #166678; }\n    .intro .pp-dio-list { list-style: none; margin: 0 0 14px; padding: 0; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 4px 12px; }\n    .intro .pp-dio-list a { display: block; padding: 7px 0; color: #166678; font-size: 1rem; text-decoration: underline; }\n    .intro .pp-welcome-small { font-size: .9rem; color: #5a6a68; }\n    .intro .pp-welcome-note { font-size: .93rem; color: #34464f; }\n    @media (min-width: 760px) { .intro { padding: 28px 32px 6px; } .intro .pp-find-btn { display: inline-block; width: auto; min-width: 280px; } .intro .pp-dio-list { display: flex; flex-wrap: wrap; gap: 4px 0; } .intro .pp-dio-list li { margin-right: 22px; } .intro .pp-dio-list a { display: inline; padding: 0; } }\n  </style>\n'
INTRO_RE = re.compile(r'<div class="intro[^"]*">.*?</div>\s*', re.S)  # intro blocks hold no nested <div>



def move_home_banner(text: str) -> str:
    """Home page: the purple Christmas line goes to the foot of the hero slideshow, full width."""
    if "pp-home-xmas" in text:
        return text
    m = HOME_BANNER_RE.search(text)
    end = text.find("</section>", text.find('data-hero-slider'))
    if not m or end < 0 or m.start() > end:
        return text
    bar = (f'<div id="christmas-banner" class="pp-home-xmas" style="background:{PURPLE};color:#fff;'
           f'padding:11px 14px;text-align:center;font-size:.95rem;">{m.group(1)}</div>\n')
    text = text[:m.start()] + text[m.end():]
    end = text.find("</section>", text.find('data-hero-slider')) + len("</section>")
    return text[:end] + "\n" + bar + text[end:]


def apply(text: str, rel: str) -> str:
    if "<body" not in text or 'http-equiv="refresh"' in text:
        return text
    text = BLOCK_RE.sub("", text)
    text = FONT_RE.sub("", text)
    for rx in STRIP_RES:
        text = rx.sub("", text, count=1)
    if rel.startswith("dioceses/") and "has-hero" in text:
        text = BACK_HOME_RE.sub("", text)  # Home is in the menu now
    if rel == "index.html":
        text = move_home_banner(text)
        if "pp-intro-v2" not in text and INTRO_RE.search(text):  # older intro text
            text = INTRO_RE.sub(lambda m: WELCOME + "\n    ", text, count=1)
            text = text.replace("</head>", WELCOME_CSS + "</head>", 1)
    slug = diocese_for(rel, text)
    block = header_html(slug)
    if rel.startswith(("dioceses/", "parishes/")) and 'id="pp-signup"' in text:
        block = block.replace(f'href="/dioceses/{slug}/#pp-signup"' if slug else 'href="/email/"', 'href="#pp-signup"')
    text, n = re.subn(r"(<body[^>]*>\s*)", lambda m: m.group(1) + block, text, count=1)
    if n and "</head>" in text:
        font = (f'<link id="{FONT_ID}" rel="stylesheet" href="{FONT_HREF}">\n')
        text = text.replace("</head>", font + "</head>", 1)
    return text


def _listed(site: Path) -> list[tuple[str, str, str, str]]:
    """(page, name, "current" or "missing", own page) for every parish on the staged diocese lists, after the publication holds.

    The own page is given for a parish whose news is in a neighbour's newsletter: the page is then the neighbour's."""
    result = []
    for index in (site / "dioceses").glob("*/index.html"):
        page = index.read_text(encoding="utf-8")
        for block, status in (("bottom", "missing"), ("top", "current")):
            start = f"<!--pp-dl:{block}-->"
            end = f"<!--/pp-dl:{block}-->"
            if start not in page or end not in page:
                continue
            section = page.split(start, 1)[1].split(end, 1)[0]
            at = "/" + index.relative_to(site).as_posix()
            for href, own, name in re.findall(r'<a class="pp-dl-n" href="([^"]+)"(?: data-own="([^"]+)")?[^>]*>(.*?)</a>', section, re.S):
                name = re.sub(r"\s*<small>(.*?)</small>", r" (\1)", name)
                result.append((urljoin(at, html.unescape(href)), html.unescape(re.sub(r"<[^>]+>", "", name)), status,
                               urljoin(at, html.unescape(own)) if own else ""))
    return result


def published_status(site: Path) -> dict[str, str]:
    """Use the staged lists after publication holds, keyed by full parish path."""
    return {page: status for page, _, status, _ in _listed(site)}


def add_other_names(site: Path, rows: list[list[str]], statuses: dict[str, str]) -> int:
    """Every parish can be found by its own name, and lands on the page that has its news.

    73 could not on 23/12/2026: Kinsealy is in the Portmarnock newsletter, Clonakilty in OneFaith's, and St John's in
    Waterford has a page under another file name. Typing the name said "No parish found".
    """
    from harvester import parish_links
    from scripts.diocese_links import _words
    from scripts.enrich_site import _status_diocese_folder

    status = json.loads((REPO / "parishes" / "parish_status.json").read_text(encoding="utf-8")).get("parishes") or {}
    known: dict[str, list[tuple[str, str]]] = {}
    diocese: dict[str, str] = {}
    for name, dio, page, *_ in rows:
        if m := re.match(r"/parishes/([^/]+)/", page):
            known.setdefault(m[1], []).append((_words(re.sub(r"\(in the .*? newsletter\)", "", name)), page))
            diocese.setdefault(m[1], dio)
    listed: dict[str, list[tuple[str, str]]] = {}  # folder -> (name, page)
    shares = {}
    for page, name, _, theirs in _listed(site):
        listed.setdefault(page.split("/")[2], []).append((name, page))
        if theirs:
            shares[theirs] = (name, page)
    for row in rows:  # "Bohola (in the Straide newsletter)" goes straight to that newsletter
        if row[2] in shares and row[2] != shares[row[2]][1]:
            row[0], row[2] = shares[row[2]]

    def own_name(name: str) -> str:  # "Bohola (in the Straide newsletter)" does not say where Straide is
        return _words(re.sub(r"\(in the .*? newsletter\)", "", name))

    def short(key: str) -> str:
        return re.sub(r"\s*\(.*", "", html.unescape(str((status.get(key) or {}).get("display_name") or key)))

    added = 0
    for key, row in status.items():
        folder = _status_diocese_folder(row) if row.get("diocese") else ""
        name = short(key)
        own = f"/parishes/{folder}/{key}.html"
        here = known.get(folder)
        if not here or any(page == own or _words(name) in words for words, page in here):
            continue
        other = parish_links.newsletter_with(folder, key, html.unescape(str(row.get("display_name") or key)), site / "parishes")
        page = f"/parishes/{folder}/{other}.html"
        if statuses.get(own) == "current":
            page = own
        elif other and statuses.get(page) == "current":
            name = f"{name} (in the {short(other)} newsletter)"
        else:
            page = next((p for n, p in listed.get(folder, []) if _words(name) in own_name(n)), own if (site / own.lstrip("/")).is_file() else page)
            if not (site / page.lstrip("/")).is_file():
                continue
        rows.append([name, diocese[folder], page])
        here.append((own_name(name), page))
        added += 1
    for folder, entries in listed.items():  # a parish that only the diocese's own list names (Glenswilly, Killymard)
        for name, page in entries:
            if folder in diocese and not any(own_name(name) in words for words, _ in known[folder]):
                rows.append([name, diocese[folder], page])
                known[folder].append((own_name(name), page))
                added += 1
    return added


def align_group_results(rows, statuses):
    from scripts.diocese_links import GROUP_PAGES

    aliases = {f"/parishes/{folder}/{key}.html": f"/parishes/{folder}/{slug}.html"
               for (folder, slug), key in GROUP_PAGES.items()}
    for row in rows:
        other = aliases.get(row[2])
        if row[2] not in statuses and other in statuses:
            row[2] = other


# Search aliases only: do not infer parish identity or publication status from a name.
PARISH_SEARCH_ALIASES = {
    "/parishes/raphoe/naomhfionan.html": "An Fál Carrach Fál Carrach Naomh Fionán",
    # https://www.logainm.ie/en/4478/ and the parish’s own bulletin heading.
    "/parishes/raphoe/stranorlarparish.html": "Stranorlar",
    "/parishes/derry/culmoreparish.html": "Culmore",
    "/parishes/raphoe/gort-a-choirce.html": "Gort an Choirce Gort a’ Choirce Gort a Choirce Gortachurk",
}


def _town(page: str) -> str:
    """The town of a parish whose name does not say it ("St Eunans Cathedral" -> "Letterkenny"), so the find box knows it."""
    m = re.fullmatch(r"/parishes/([^/]+)/([^/]+)\.html", page.split("#", 1)[0])
    if not m:
        return ""
    towns = json.loads((REPO / "parishes" / "parish_towns.json").read_text(encoding="utf-8"))["dioceses"]
    return (towns.get(m[1]) or {}).get(m[2], "")


def _state(site: Path, page: str) -> str:
    """The state of a parish page that no diocese list leads to (Long Tower in Derry), from the page itself."""
    from scripts.diocese_links import HERE, classify

    path = site / page.split("#", 1)[0].lstrip("/")
    if not path.is_file():
        return "unknown"
    return "current" if classify(path, "", {}).kind in HERE else "missing"


def _never_here(site: Path, page: str) -> bool:
    path = site / page.split("#", 1)[0].lstrip("/")
    return path.is_file() and ' data-never="1"' in path.read_text(encoding="utf-8", errors="ignore")


def write_find_list(site: Path) -> int:
    from build_upload_parish_list import build  # type: ignore

    payload = build(site, REPO / "parishes" / "parish_status.json", REPO / "parishes" / "dioceses.json")
    rows = [[r["name"], re.sub(r" Diocese$", "", r["diocese_name"]), r["page"]]
            for r in payload["parishes"] if r["page"]]
    raphoe = site / "dioceses" / "raphoe" / "index.html"
    if raphoe.is_file() and not any("gweedore" in r[0].lower() or "gaoth dobhair" in r[0].lower() for r in rows):
        intro = raphoe.read_text(encoding="utf-8")
        if re.search(r'<li(?: id="pp-gweedore")?>Gaoth Dobhair \(Gweedore\)</li>', intro):
            rows.append(["Gaoth Dobhair (Gweedore)", "Raphoe",
                         "/dioceses/raphoe/#pp-gweedore"])
            raphoe.write_text(intro.replace('<li>Gaoth Dobhair (Gweedore)</li>',
                                            '<li id="pp-gweedore">Gaoth Dobhair (Gweedore)</li>', 1), encoding="utf-8")
    statuses = published_status(site)
    align_group_results(rows, statuses)
    add_other_names(site, rows, statuses)
    statuses["/dioceses/raphoe/#pp-gweedore"] = "missing"
    for row in rows:
        row.append(" ".join(x for x in (PARISH_SEARCH_ALIASES.get(row[2], ""), _town(row[2])) if x))
        state = statuses.get(row[2]) or _state(site, row[2])
        row.append("never" if state == "missing" and _never_here(site, row[2]) else state)
    out = site / "assets" / "parish-find.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return len(rows)


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    site = Path(argv[1])
    changed = 0
    for path in sorted(site.rglob("*.html")):
        rel = path.relative_to(site).as_posix()
        if not wanted(rel):
            continue
        old = path.read_text(encoding="utf-8")
        new = apply(old, rel)
        if new != old:
            path.write_text(new, encoding="utf-8")
            changed += 1
    try:
        n = write_find_list(site)
    except Exception as exc:  # the header still works; only the parish box stays empty
        print(f"::warning::parish-find.json not written: {exc}")
        n = 0
    print(f"Site header on {changed} pages; {n} parishes in the find box.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
