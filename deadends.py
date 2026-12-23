"""For every parish: can a reader find it by name, and what does the page he lands on offer? (private build or a copy of the live site)"""
import json,re,html,os,sys,unicodedata,collections
sys.path.insert(0,'/home/claude/work/raphoe2')
from scripts import enrich_site as es
B=(sys.argv[1] if len(sys.argv)>1 else '/home/claude/work/prev/nd/_site').rstrip('/')
S=json.load(open('/home/claude/work/raphoe2/parishes/parish_status.json'))['parishes']; find=json.load(open(B+'/assets/parish-find.json'))
def norm(s):
    s=''.join(c for c in unicodedata.normalize('NFD',str(s).lower()) if not unicodedata.combining(c)); return ' '+re.sub(r'\s+',' ',re.sub(r'[^a-z0-9 ]+',' ',s)).strip()+' '
by=collections.defaultdict(list)
for r in find:
    m=re.match(r'/parishes/([^/]+)/',r[2]); 
    if m: by[m[1]].append((norm(r[0]+' '+(r[3] or '')),r))
c=collections.Counter(); ex=collections.defaultdict(list)
for k,r in S.items():
    f=es._status_diocese_folder(r); own=f'/parishes/{f}/{k}.html'; nm=norm(re.sub(r'\s*\(.*','',html.unescape(r.get('display_name') or k)))
    row=next((x for n,x in by[f] if x[2]==own),None) or next((x for n,x in by[f] if nm in n),None) or next((x for n,x in by[f] if nm.strip() in n),None)
    if not row: c['not found by name']+=1; ex['not found by name'].append(f+'/'+k); continue
    p=B+row[2].split('#')[0]; t=open(p,encoding='utf-8',errors='ignore').read() if os.path.isfile(p) else ''
    if not t: what='page missing'
    elif 'pp-holding-page' in t:
        g=re.search(r'class="pp-go" data-kind="(\w+)"',t); what='no newsletter, but a button: '+g[1] if g else ('no newsletter, a link in the text' if re.search(r'<main class="holding">.*?<a href="http',t,re.S) else 'no newsletter, no link')
    elif 'class="stale-note"' in t or 'data-no-bulletin' in t: what='older one, and where to look' if 'class="pp-go"' in t else 'older one only'
    else: what='this week'+(' with the original' if 'class="pp-own"' in t and 'original newsletter' in t else '')
    c[what]+=1; ex[what].append(f+'/'+k)
for a,b in c.most_common(): print(b,a)
for a in ('not found by name','page missing','no newsletter, no link','older one only'): print(a,ex[a][:40])
