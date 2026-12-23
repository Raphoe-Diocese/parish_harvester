"""TEST COPY ONLY: what do the pages of the parishes that are still missed show to a plain request in our own name?"""
import os, sys, time
sys.path.insert(0, os.getcwd())
from datetime import date
from harvester import last_look as L
P = {"stamullen": ["https://sjparish.ie/newsletter/"], "slane": ["https://www.slaneparish.ie/newsletters/"], "kilskyre": ["https://kilskyreparish.ie/parish-bulletin/"], "malahide": ["https://www.malahideparish.ie/", "https://www.malahideparish.ie/newsletters"],
     "clonskeagh": ["https://www.clonskeaghparish.ie/"], "ballyfermotstmatthews": ["https://stmatthewsballyfermot.com/", "https://stmatthewsballyfermot.com/parish-notes/"], "edenderry": ["https://www.edenderryparish.ie/newsletter/"],
     "killannin": ["https://www.killanninparish.ie/"], "cityquay": ["https://cityquayparish.com/newsletter"], "lucan": ["http://www.lucannewsletter.ie/parish.html"], "rivermount": ["https://greaterfinglasparish.ie/newsletters/", "https://greaterfinglasparish.ie/"],
     "magheracloone": ["https://magheraclooneparish.com/bulletins/"], "terryglass": ["https://www.terryglasskilbarron.com/"], "creggan": ["https://www.stmarysparishcreggan.com/bulletins"], "wexford": ["https://wexfordparish.com/", "https://wexfordparish.com/wp-json/wp/v2/media?per_page=30&orderby=date&order=desc&_fields=source_url,title,date"],
     "kimmagemanor": ["https://www.kimmagemanorparish.org/"], "dalkey": ["https://www.dalkeyparish.ie/"], "ballyfermotassumption": ["https://www.assumptionballyfermot.ie/", "https://assumptionballyfermot.ie/newsletter/"]}
for k, us in P.items():
    for u in us:
        try: s, kind, b, f = L.plain_get(u)
        except Exception as e: print("EYE", k, u, type(e).__name__, str(e)[:120]); continue
        t = b.decode("utf-8", "ignore"); ls = L.links_on(t, f)
        print("EYE", k, s, kind[:30], len(b), "links", len(ls), f)
        if s != 200: continue
        if "json" in kind: print("EYE   ", t[:1500]); continue
        hot = [(w[:60], x[-110:]) for x, w in ls if L._NEWS.search(w + x) or L._FILE.search(x) or L.day_named(w, date(2026, 12, 27), x)]
        for h in hot[:16]: print("EYE    ", h)
        for o in L.offers_on(ls, date(2026, 12, 27), set(), True)[:3]: print("EYE     27/12 offer", o.score, o.kind, o.words[:50], o.url[-90:])
        for o in L.offers_on(ls, date(2026, 12, 20), set(), True)[:3]: print("EYE     20/12 offer", o.score, o.kind, o.words[:50], o.url[-90:])
        time.sleep(1)
