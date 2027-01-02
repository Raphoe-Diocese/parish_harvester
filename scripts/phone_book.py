"""Parish Phone Book: /phone-book/, built at deploy time (Frank, 01/01/2027).

Newsletter contacts come from parishes/contact_newsletters.json; researched organisation
cards from parishes/phone_book_extra.json and
parishes/phone_book_local.json. Where a newsletter gives none, the office
contacts from diocese and parish websites, then parishes/phone_book_picks.json. Usage: python3 scripts/phone_book.py _site
"""
import collections
import functools
import html
import json
import re
import sys
from pathlib import Path

R = Path(__file__).resolve().parents[1]


def load(name):
    return json.loads((R / "parishes" / name).read_text(encoding="utf-8"))


E=html.escape
load_once = functools.lru_cache(maxsize=None)(load)
role=re.compile(r"\b(fr\.?|father|very rev|rev\.?|p\.?p\.?|c\.?c\.?|priest|administrator|moderator|deacon|parish (office|centre|secretary|house)|sacristan|sacristy|presbytery|parochial|safeguard\w*)\b",re.I)
svp=re.compile(r"vincent de paul|\bsvp\b|\bs\.v\.p\b",re.I)
other=re.compile(r"samaritan|\bAA\b|alcoholic|lifeline|\bpips\b|pieta|women.?s aid|\baware\b|childline|crisis|tusla|\bhse\b|garda|police|gambl|narcotic",re.I)
def foreign(line,v):
    i=line.find(v)
    if i<0: return False
    before=line[:i]
    o=[m.end() for m in other.finditer(before)]
    if not o: return False
    own=[m.end() for m in re.finditer(r"vincent de paul|\bsvp\b|parish|priest|\bfr\b|office",before,re.I)]
    return not own or max(o)>max(own)
club=re.compile(r"men.?s shed|women.?s shed|active retirement|coffee morning|day cent(re|er)|meals on wheels|bereavement",re.I)
# not a way to reach the parish
no=re.compile(r"\bR\.?I\.?P\b|anniversar|month.?s mind|draw\b|lotto|ticket|for sale|to let|classes|pilgrimage|lourdes|retreat|vocation|mary.?s meals|trocaire|thenet|editor@|hotel|travel|priesthood",re.I)
def cards(p):
    out={'parish':[],'svp':[],'club':[]}; seen=set()
    for r in p.get('rows',[]):
        line=(r.get('line') or '').strip(); lab=(r.get('label') or '').strip(); v=str(r['value']).strip()
        if not line or r.get('how')!='text' or foreign(line,v): continue
        near=lab+' '+line
        if re.search(r"Fr\.? Vincent",line): k="parish"
        elif svp.search(near): k="svp"
        elif club.search(near): k='club'
        elif no.search(near): continue
        elif role.search(near) or (r['kind']=='email' and 'parish' in v.lower()): k='parish'
        else: continue
        key=re.sub(r'\W','',v.lower())
        if key in seen: continue
        seen.add(key)
        if k=='svp': title='St Vincent de Paul'
        elif k=='club': title=club.search(near)[0].capitalize()
        else:
            ok=role.search(lab) and len(lab)<=60 and not lab.lower().startswith(('number','email','for ','contact','please','you ','if '))
            title=lab.rstrip(' :,.-') if ok else 'Parish contact'
        out[k].append((title,r['kind'],v,line))
    return out
def btn(kind,v):
    if kind=='email' or '@' in v: return f'<a class="btn alt" href="mailto:{E(v)}">Email {E(v)}</a>'
    d=re.sub(r'[^0-9+]','',v.replace('(0)',''))
    return f'<a class="btn" href="tel:{d}">{E(v)}</a>' if len(d)>=7 else ''
def render(rows,src):
    g=collections.OrderedDict()
    for title,kind,v,line in rows:
        k=(title,line) if title=='Parish contact' else (title,'')
        g.setdefault(k,[line,[]])[1].append(btn(kind,v))
    o=''
    for (title,_),(line,b) in g.items():
        b=''.join(b)
        if not b: continue
        q=line if len(line)<=120 else line[:117].rsplit(' ',1)[0]+'…'
        o+=f'<div class="card"><h3>{E(title)}</h3><p class="who">{E(q)}</p>{b}<p class="src">From {src}</p></div>'
    return o
def C(title,num,who,url,src,mail=None):
    d=re.sub(r'[^0-9+]','',num)
    return (f'<div class="card"><h3>{title}</h3><p class="who">{who}</p><a class="btn" href="tel:{d}">{num}</a>'+(f'<a class="btn alt" href="mailto:{mail}">Email</a>' if mail else '')
      +f'<p class="src">From <a href="{url}" target="_blank" rel="noopener">{src}</a></p></div>')
NI_U='https://www.nidirect.gov.uk/contacts/utility-suppliers-emergency-contacts'
sam=C('Samaritans','116 123','Free, day or night','https://www.samaritans.org/','samaritans.org')
em=C('Emergency','999','Police or Garda, ambulance, fire. 112 also works.','https://www.nidirect.gov.uk/articles/energy-power-supply-and-utilities','nidirect.gov.uk')
roi_svp=C('St Vincent de Paul, National Office','01 884 8200','Republic of Ireland. Monday to Friday, 9am to 5pm. Confidential help with food, heating and bills.','https://www.svp.ie/what-we-do/local-offices/','svp.ie','info@svp.ie')
ni_svp=C('St Vincent de Paul, North Region','028 9035 1561','Northern Ireland. Confidential help with food, heating and bills.','https://www.svp.ie/northern-ireland/','svp.ie','info@svpni.co.uk')
derry_svp=C('St Vincent de Paul, Derry','028 7126 5489','For help in Derry','https://www.svp.ie/northern-ireland/','svp.ie')
roi_money=C('MABS: free money and debt advice','0818 07 2000','Monday to Friday, 9am to 8pm','https://mabs.ie/en/contact-us/','mabs.ie')
roi_rep=(C('Electricity: ESB Networks','1800 372 999','Republic of Ireland, day or night','https://www.esbnetworks.ie/','ESB Networks')
 +C('Water: Uisce Éireann','1800 278 278','Republic of Ireland, day or night','https://www.water.ie/','water.ie')
 +C('Gas leak: Gas Networks Ireland','1800 205 050','Republic of Ireland, day or night','https://www.gasnetworks.ie/','Gas Networks Ireland'))
ni_rep=(C('Electricity: NIE Networks','03457 643 643','Northern Ireland, day or night',NI_U,'nidirect.gov.uk')
 +C('Water: NI Water','03457 440 088','Northern Ireland','https://nidirect.gov.uk/node/17531','nidirect.gov.uk')
 +C('Gas emergency','0800 002 001','Northern Ireland, day or night',NI_U,'nidirect.gov.uk'))
# Pro-life help (Frank, 02/01/2027). Numbers as printed on each organisation's own site.
pregnancy=(C('Gianna Care pregnancy helpline','1800 111 141','Republic of Ireland. Free, day or night. Pregnancy support and help after abortion.','https://giannacare.ie/contact-gianna-care/','giannacare.ie','info@giannacare.ie')
 +C('Stanton Healthcare, Belfast','028 9033 2882','Northern Ireland. Free pregnancy support. 134 Great Victoria Street.','https://stantonbelfast.org/contact','stantonbelfast.org','office@stantonbelfast.org')
 +C('Every Life Counts','01 873 3819','24 hours. For parents told their baby may not live, or who have lost a baby.','https://www.everylifecounts.ie/help/','everylifecounts.ie','info@everylifecounts.ie')
 +'<div class="card"><h3>Rachel\u2019s Vineyard</h3><p class="who">Healing after abortion</p><a class="btn alt" href="https://www.rachelsvineyard.ie/" target="_blank" rel="noopener">Open their website</a></div>')
def area(d,p):
    if d in('down_and_connor','dromore'): return 'ni'
    if d not in('armagh','derry','clogher','kilmore'): return 'roi'
    t=' '.join(str(r['value']).replace(' ','').replace('(','').replace(')','') for r in p.get('rows',[]))
    ni=bool(re.search(r'(^| )(028|\+4428)',t)); roi=bool(re.search(r'(^| )(\+353|041|042|043|047|049|071|074)',t))
    return 'ni' if ni and not roi else 'roi' if roi and not ni else 'both'
def sec(t,body,intro=''): return f'<details><summary>{t}</summary>{intro}{body}</details>' if body else ''
intro='<p class="who pad">For baptisms, weddings, funerals and Mass offerings, please contact a priest or the parish office. If someone has died, we are very sorry for your loss.</p>'
LAY = re.compile(r"organist|sacristan|sacristy|vincent|safeguard|sacrist|school|principal|chair|secretary:|lotto", re.I)
PRIEST = re.compile(r"\b(fr|rev|p\.?p|c\.?c|priest)\b", re.I)
NOT_OURS = ("18536777", "1800677777", "018535163", "116123")


def office_cards(contacts):
    """Cards from the parish's diocese page or own website; lay people's own numbers are left out."""
    out, count = "", collections.Counter()
    for x in contacts:
        label, v, kind = (x.get("label") or "").strip(), x["value"], x["kind"]
        words = f"{label} {x.get('context', '')}"
        person = re.fullmatch(r"[A-Z][\w’'.]+(?: (?:Mc|Mac|O’|O')?[A-Z][\w’'.]+){1,2}", label)
        office = re.search(r"parish|parochial|office|emergency|priest", label, re.I)
        if LAY.search(words) or re.sub(r"\D", "", v) in NOT_OURS or (person and not office and not PRIEST.search(words)):
            continue
        if count[kind] >= (3 if kind == "phone" else 2):
            continue
        count[kind] += 1
        title = "Parish office" if re.search("office", label, re.I) else "Priest" if PRIEST.search(label) else "Parish contact"
        who = label if PRIEST.search(label) else ""
        site = x.get("source", "")
        src = f'<a href="{E(site)}" target="_blank" rel="noopener">parish or diocese website</a>' if site else "parish or diocese website"
        out += f'<div class="card"><h3>{title}</h3><p class="who">{E(who)}</p>{btn(kind, v)}<p class="src">From the {src}</p></div>'
    return out


def picked_cards(p, values, date):
    """Hand-picked from the numbers already read from that parish's newsletter."""
    seen = {str(r["value"]).strip() for r in p.get("rows", [])}
    found = [v for v in values if v in seen]
    if not found:
        return ""
    local = {"9384037": "074 938 4037"}
    buttons = "".join(btn("email" if "@" in v else "phone", local.get(v, v)) for v in found)
    return (f'<div class="card"><h3>Parish contact</h3><p class="who">Printed in the parish newsletter</p>{buttons}'
            f'<p class="src">From the parish newsletter, {E(date)}</p></div>')


def page(d,slug,p):
    a=area(d,p); c=cards(p)
    src=f'the parish newsletter, {E(p.get("date",""))}'
    own=render(c['parish'],src)
    if not own:
        office = load_once("parish_office_contacts.json")["dioceses"].get(d, {}).get(slug, {})
        own = office_cards(office.get("contacts", []))
    if not own:
        own = picked_cards(p, load_once("phone_book_picks.json").get(f"{d}/{slug}", []), p.get("date", ""))
    if not own: own=f'<p class="who pad">We do not have a contact from this parish’s newsletter yet. <a href="/dioceses/{d.replace("_","-")}/" target="_blank" rel="noopener">See the diocese page</a>.</p>'
    s=render(c['svp'],src)+{'roi':roi_svp,'ni':ni_svp+(derry_svp if d=='derry' else ''),'both':roi_svp+ni_svp}[a]
    return (sec('Contact the Parish',own,intro)+sec('St Vincent de Paul and Help with Food',s)+sec('Pregnancy Help (Pro-Life)',pregnancy)+sec('Bereavement and Listening Support',sam)
      +sec('Clubs, Groups and Local Support',render(c['club'],src))+sec('Money and Rights Advice',roi_money if a!='ni' else '')
      +sec('Emergencies and Repairs',em+{'roi':roi_rep,'ni':ni_rep,'both':roi_rep+ni_rep}[a]))

TEL = re.compile(r'href="tel:([^"]+)"')


def merge(body, topics):
    """Add researched cards under their topic, skipping numbers the page already has."""
    have = {t[-7:] for t in TEL.findall(body)}
    for heading, found in topics.items():
        new = [c for c in found if not (TEL.findall(c) and all(t[-7:] in have for t in TEL.findall(c)))]
        if not new:
            continue
        have |= {t[-7:] for c in new for t in TEL.findall(c)}
        mark = f"<summary>{E(heading, quote=False)}</summary>"
        add = "".join(new)
        if mark in body:
            end = body.index("</details>", body.index(mark))
            body = body[:end] + add + body[end:]
            body = re.sub(r'<p class="who pad">We do not have a contact.*?</p>', "", body)
        else:
            body += f"<details>{mark}{add}</details>"
    return body


def book_data():
    data = load("contact_newsletters.json")["dioceses"]
    names = {d["key"]: d["display_name"].replace(" Diocese", "") for d in load("dioceses.json")["dioceses"]}
    extra = load("phone_book_extra.json")
    book = {}
    for d, parishes in data.items():
        entries = {slug: [p.get("name") or slug, page(d, slug, p)] for slug, p in parishes.items()}
        if d == "cashel_and_emly":
            for slug, e in extra.items():
                body = entries[slug][1] if slug in entries else page(d, slug, {})
                entries[slug] = [e["name"], merge(body, e["topics"])]
        for slug, topics in load("phone_book_local.json").get(d, {}).items():
            if slug in entries:
                entries[slug][1] = merge(entries[slug][1], topics)
        book[d] = {"name": names.get(d, d), "p": dict(sorted(entries.items(), key=lambda x: x[1][0].lower()))}
    return dict(sorted(book.items(), key=lambda x: x[1]["name"]))


CSS = """
*{box-sizing:border-box}body{margin:0;font:17px/1.5 "Segoe UI",system-ui,-apple-system,sans-serif;background:#f4f6f6;color:#16202a}
header{background:#0f2f2f;color:#eafaf7;padding:12px 16px;display:flex;gap:12px;align-items:center}header img{height:40px;width:40px;object-fit:contain;background:#fff;border-radius:8px;padding:3px}
h1{margin:0;font:700 1.25rem Georgia,serif}header p{margin:0;font-size:.82rem;color:#b9dfd9}
main{max-width:640px;margin:auto;padding:16px}h2{font:700 1.3rem Georgia,serif;color:#166678;margin:20px 0 8px}
.note{margin:0 0 8px;color:#4a5a62;font-size:.95rem}
.big,summary{display:flex;justify-content:space-between;align-items:center;gap:10px;width:100%;min-height:54px;padding:13px 16px;font:600 1.05rem "Segoe UI",system-ui,sans-serif;color:#14524f;background:#fff;border:1px solid #d5e0df;border-radius:8px;margin:0 0 8px;cursor:pointer;text-align:left}
.big::after,summary::after{content:"›";font-size:1.4rem;line-height:1;color:#166678}.big:disabled{opacity:.45;cursor:default}
summary{list-style:none}summary::-webkit-details-marker{display:none}details[open] summary{background:#166678;color:#fff;border-color:#166678;margin:0;border-radius:8px 8px 0 0}
details[open] summary::after{content:"⌄";color:#fff}details{margin:0 0 8px}details>.card{margin:0;border-radius:0;border-width:0 1px 1px}
.card{background:#fff;border:1px solid #d5e0df;border-radius:8px;padding:14px 16px;margin:0 0 8px}
h3{margin:0;font-size:1.02rem;font-weight:700}.hrs{margin:4px 0 8px;font-weight:600;color:#0f2f2f}.hrs small{font-weight:400;color:#4a5a62}.who{margin:1px 0 6px;color:#4a5a62;font-size:.95rem}
.btn{display:inline-block;margin:4px 8px 0 0;padding:9px 16px;min-height:44px;border:1px solid #166678;border-radius:6px;color:#166678;background:#fff;text-decoration:none;font-weight:600}
.btn[href^="tel:"]{background:#166678;color:#fff;font-size:1.08rem;letter-spacing:.02em}
.src{margin:8px 0 0;font-size:.76rem;color:#7a8785}.src a,a{color:#166678}[hidden]{display:none}
[onclick="show('home')"]::after{content:none}
.pad{padding:12px 14px 0}.btn{overflow-wrap:anywhere}#q{width:100%;box-sizing:border-box;font:inherit;padding:14px;margin:0 0 12px;border:1px solid #9bb;border-radius:8px}a.big.back::after{content:none}a.big{display:block;box-sizing:border-box;text-decoration:none;margin:0 0 8px}"""

JS = r"""const B=JSON.parse(document.getElementById('d').textContent),M=document.getElementById('m');
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
function big(x,h){const a=el('a',x[0]=='‹'?'big back':'big',x);a.href=h;return a}
function draw(){const[d,p]=decodeURIComponent(location.hash.slice(1)).split('/');M.innerHTML='';
 if(d&&B[d]&&p&&B[d].p[p]){M.append(big('‹ Back to '+B[d].name,'#'+d),el('h2',0,B[d].p[p][0]),el('p',0,'Choose a topic.'));const s=el('div');s.innerHTML=B[d].p[p][1];M.append(s)}
 else if(d&&B[d]){M.append(big('‹ Back to all dioceses','#'),el('h2',0,B[d].name),el('p',0,'Choose your parish.'));for(const[k,v]of Object.entries(B[d].p))M.append(big(v[0],'#'+d+'/'+k))}
 else{M.append(el('h2',0,'Find your parish'));const q=el('input');q.id='q';q.placeholder='Type your parish name';q.setAttribute('aria-label','Type your parish name');const r=el('div'),l=el('div');M.append(q,r,el('p',0,'Or choose your diocese.'),l);
  for(const[k,v]of Object.entries(B))l.append(big(v.name,'#'+k));
  q.oninput=()=>{r.innerHTML='';const t=q.value.trim().toLowerCase();if(t.length<3)return;for(const[k,v]of Object.entries(B))for(const[s,x]of Object.entries(v.p))if(x[0].toLowerCase().includes(t))r.append(big(x[0]+' ('+v.name+')','#'+k+'/'+s));if(!r.children.length)r.append(el('p',0,'No parish by that name.'))}}
 scrollTo(0,0)}
addEventListener('hashchange',draw);draw();"""


def render_page(book):
    blob = json.dumps(book, ensure_ascii=False).replace("</", "<\\/")
    return (
        '<!DOCTYPE html><html lang="en-IE"><head><meta charset="utf-8"><meta name="robots" content="noindex, nofollow, noarchive, noai, noimageai">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>Parish Phone Book | Parish Press</title><style>{CSS}</style></head><body>"
        '<header><img src="/assets/logo-mark.png" alt="" width="48" height="48"><div><h1>Parish Phone Book</h1>'
        '<p><a href="/" style="color:#fff">Parish Press</a> · <a href="/directory/" style="color:#fff">Full directory</a></p></div></header>'
        '<main><div id="m"><noscript>Please see the <a href="/directory/">Parish Press directory</a>.</noscript></div>'
        '<p class="src">Numbers come from parish newsletters and the sources named. They have not all been telephoned. '
        "Please tell us if one is wrong.</p></main>"
        f'<script type="application/json" id="d">{blob}</script><script>{JS}</script></body></html>'
    )


def main(site):
    out = Path(site) / "phone-book"
    out.mkdir(parents=True, exist_ok=True)
    book = book_data()
    (out / "index.html").write_text(render_page(book), encoding="utf-8")
    print("phone book:", sum(len(d["p"]) for d in book.values()), "parishes")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "_site")
