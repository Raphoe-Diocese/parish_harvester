"""Write the easy-to-say short links: parishpress.ie/donegal, /derry, /mayo ...

Each is a tiny page docs/<county>/index.html. GoatCounter (added to every HTML
page at deploy by inject_site_stats.py) counts the visit, so a radio mention of
"parishpress.ie/donegal" shows up as hits on /donegal. A county with one
diocese redirects to its diocese page; a county spanning several shows a small
chooser instead. Pages are noindex and are not in the sitemap.

Usage: python scripts/build_short_links.py [docs-folder]   (re-run after editing COUNTIES)
"""
from __future__ import annotations

import html
import sys
from pathlib import Path

DIOCESES = {
    "achonry": "Achonry", "ardagh-and-clonmacnoise": "Ardagh and Clonmacnoise",
    "armagh": "Armagh", "cashel-and-emly": "Cashel and Emly", "clogher": "Clogher",
    "clonfert": "Clonfert", "cloyne": "Cloyne", "cork-and-ross": "Cork and Ross",
    "derry": "Derry", "down-and-connor": "Down and Connor", "dromore": "Dromore",
    "dublin": "Dublin", "elphin": "Elphin", "ferns": "Ferns",
    "galway-kilmacduagh-and-kilfenora": "Galway, Kilmacduagh and Kilfenora",
    "kerry": "Kerry", "kildare-and-leighlin": "Kildare and Leighlin",
    "killala": "Killala", "killaloe": "Killaloe", "kilmore": "Kilmore",
    "limerick": "Limerick", "meath": "Meath", "ossory": "Ossory", "raphoe": "Raphoe",
    "tuam": "Tuam", "waterford-and-lismore": "Waterford and Lismore",
}

# short link -> (display name, dioceses covering it, main one first)
COUNTIES = {
    "donegal": ("Donegal", ["raphoe", "derry"]),
    "derry": ("Derry", ["derry"]),
    "mayo": ("Mayo", ["killala", "tuam", "achonry"]),
    "sligo": ("Sligo", ["elphin", "achonry", "killala"]),
    "galway": ("Galway", ["galway-kilmacduagh-and-kilfenora", "tuam", "clonfert"]),
    "kerry": ("Kerry", ["kerry"]),
    "clare": ("Clare", ["killaloe", "galway-kilmacduagh-and-kilfenora"]),
    "tipperary": ("Tipperary", ["cashel-and-emly", "killaloe", "ossory"]),
    "waterford": ("Waterford", ["waterford-and-lismore"]),
    "kilkenny": ("Kilkenny", ["ossory"]),
    "cork": ("Cork", ["cork-and-ross", "cloyne"]),
    "limerick": ("Limerick", ["limerick"]),
    "dublin": ("Dublin", ["dublin"]),
    "belfast": ("Belfast", ["down-and-connor"]),
    "tyrone": ("Tyrone", ["armagh", "clogher", "derry"]),
    "armagh": ("Armagh", ["armagh"]),
    "cavan": ("Cavan", ["kilmore"]),
    "meath": ("Meath", ["meath"]),
    "louth": ("Louth", ["armagh"]),
    "wexford": ("Wexford", ["ferns"]),
    "kildare": ("Kildare", ["kildare-and-leighlin"]),
    "longford": ("Longford", ["ardagh-and-clonmacnoise"]),
    "roscommon": ("Roscommon", ["elphin", "ardagh-and-clonmacnoise", "tuam"]),
    "offaly": ("Offaly", ["ardagh-and-clonmacnoise", "kildare-and-leighlin"]),
    "laois": ("Laois", ["kildare-and-leighlin", "ossory"]),
    "down": ("Down", ["down-and-connor", "dromore", "armagh"]),
    "antrim": ("Antrim", ["down-and-connor"]),
    "fermanagh": ("Fermanagh", ["clogher"]),
    "leitrim": ("Leitrim", ["kilmore", "elphin", "ardagh-and-clonmacnoise"]),
    "westmeath": ("Westmeath", ["meath", "ardagh-and-clonmacnoise"]),
    "carlow": ("Carlow", ["kildare-and-leighlin"]),
    "monaghan": ("Monaghan", ["clogher"]),
    "wicklow": ("Wicklow", ["dublin", "kildare-and-leighlin", "ferns"]),
}

_STYLE = ("body{font-family:system-ui,Arial,sans-serif;max-width:34rem;margin:3rem auto;padding:0 1rem;"
          "line-height:1.5;color:#222}a{color:#1a4e8a}li{margin:.5rem 0;font-size:1.1rem}")


def page(slug: str, name: str, dioceses: list[str]) -> str:
    head = ('<!DOCTYPE html>\n<html lang="en-IE"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<meta name="robots" content="noindex, follow">\n'
            '<link rel="icon" href="/favicon.ico" sizes="any">\n')
    if len(dioceses) == 1:
        url = f"/dioceses/{dioceses[0]}/"
        dname = DIOCESES[dioceses[0]]
        return (head
                + f'<title>Parish newsletters for {html.escape(name)} - Parish Press</title>\n'
                + f'<link rel="canonical" href="https://www.parishpress.ie{url}">\n'
                # 3-second refresh is the no-JavaScript fallback; the script counts the visit first.
                + f'<meta http-equiv="refresh" content="3;url={url}">\n'
                + f'<style>{_STYLE}</style></head><body>\n'
                + f'<h1>Parish Press</h1>\n<p>Taking you to the <a href="{url}">{html.escape(dname)} parish newsletters</a>...</p>\n'
                + f'<script>(function(){{var n=0,t=setInterval(function(){{n++;if(window.goatcounter||n>=20){{clearInterval(t);location.replace("{url}");}}}},50);}})();</script>\n'

                + '</body></html>\n')
    items = "\n".join(f'<li><a href="/dioceses/{d}/">{html.escape(DIOCESES[d])}</a></li>' for d in dioceses)
    return (head
            + f'<title>Parish newsletters for {html.escape(name)} - Parish Press</title>\n'
            + f'<style>{_STYLE}</style></head><body>\n'
            + f'<h1>Parish Press: {html.escape(name)}</h1>\n'
            + f'<p>{html.escape(name)} is covered by more than one diocese. Choose yours:</p>\n<ul>\n{items}\n</ul>\n'
            + '<p><a href="/">All parishes in Ireland</a></p>\n</body></html>\n')


def build(docs: Path) -> int:
    for slug, (name, dioceses) in COUNTIES.items():
        for d in dioceses:
            if d not in DIOCESES:
                raise SystemExit(f"{slug}: unknown diocese {d}")
            if not (docs / "dioceses" / d / "index.html").exists():
                raise SystemExit(f"{slug}: no page for diocese {d}")
        (docs / slug).mkdir(exist_ok=True)
        (docs / slug / "index.html").write_text(page(slug, name, dioceses), encoding="utf-8")
    return len(COUNTIES)


if __name__ == "__main__":
    print(f"{build(Path(sys.argv[1] if len(sys.argv) > 1 else 'docs'))} short links written.")
