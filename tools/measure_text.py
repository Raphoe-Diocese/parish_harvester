"""measure_text.py HTML_ROOT : what of the PDFs' own words stands on the readers' pages. Typed newsletters of last Sunday."""
import sys,os,re,glob,pickle,collections,statistics as st
sys.path.insert(0,'/home/claude/work/ocrcheck')
os.chdir('/home/claude/work/ocrcheck')
import load
HTML=sys.argv[1]; OUT=sys.argv[2]
from bs4 import BeautifulSoup
def paras(h):
    s=BeautifulSoup(open(h).read(),'lxml'); b=s.select_one('div.ocr-body') or s.select_one('#ocr-panel') or s.select_one('#ocr-text')
    if b is None: return None
    for x in b.select('header,p.page-label,p.stale-note,p.ocr-parish-date,h2.ocr-parish-name,script,style,.ocr-failed-banner'): x.decompose()
    for br in b.find_all('br'): br.replace_with(' ')
    out=[]
    for e in b.find_all(['p','h1','h2','h3','h4','li','td','th','div']):
        if e.find(['p','h1','h2','h3','h4','li','td','th','div']): continue
        t=' '.join(e.get_text().split())
        if t: out.append((e.name,t))
    return out
res=pickle.load(open('data2.pkl','rb'))
import typed
GL=typed.GL
P=lambda s: typed.norm(s)
tim=re.compile(r'(?<![\d.:/])(\d{1,2})[.:](\d{2})(?![\d/])|(?<![\d.:])(\d{1,2})\s*(?=(?:am|pm|a\.m|p\.m|noon)\b)',re.I)
pho=re.compile(r'(?<!\d)\+?\d[\d ()/-]{6,16}\d(?!\d)')
def times(s): return collections.Counter(f"{int(m[1] or m[3])}:{m[2] or '00'}" for m in tim.finditer(s))
def phones(s): return collections.Counter(re.sub(r'\D','',m) for m in pho.findall(s) if 7<=len(re.sub(r'\D','',m))<=14)
def urls(s): return collections.Counter(x.lower().rstrip('.,/)') for x in re.findall(r'(?:https?://|www\.)[^\s<>()]+|[\w.+-]+@[\w-]+\.[\w.]+',s))
tot=collections.Counter(); rec=[]; lostwords=collections.Counter(); worst=[]; ex=collections.defaultdict(list); cuts=[]
for r in res:
    if r['kind']!='typed' or r.get('spaced'): continue
    h=f"{HTML}/{r['diocese']}/{r['parish']}-ocr.html"
    if not os.path.exists(h): tot['no page']+=1; continue
    p=paras(h)
    if p is None: tot['no text']+=1; continue
    r2=dict(r,paras=p); pdf,page,miss,extra=typed.compare(r2)
    if not pdf: continue
    q=1-sum(miss.values())/len(pdf); rec.append(q); worst.append((round(q,4),r['parish'])); tot['newsletters']+=1; tot['words']+=len(pdf); tot['missing']+=sum(miss.values())
    lostwords.update(miss)
    # by lines, as the PDF reads
    raw=' \n '.join(' '.join(w[4] for w in pg['words']) for pg in r['pages']); txt=' \n '.join(t for _,t in p)
    for name,f in (('times',times),('phones',phones),('addresses',urls)):
        a,b=f(P(raw)),f(P(txt)); m=a-b
        tot[name]+=sum(a.values()); tot[name+' lost']+=sum(m.values())
        if m: ex[name].append((r['parish'],list(m)[:4]))
    n=[t for _,t in p]
    c=sum(1 for x,y in zip(n,n[1:]) if y[:1].islower() and not re.search(r'[.!?:]$',x))
    tot['cut sentences']+=c; cuts.append(c); tot['paragraphs']+=len(n)
print(dict(tot)); print('median share',round(st.median(rec),4),'below 98%:',sum(q<0.98 for q in rec),'below 95%:',sum(q<0.95 for q in rec),'complete:',sum(q>=0.9995 for q in rec)); print('worst',sorted(worst)[:14])
print('lost most often',lostwords.most_common(60))
for k in ex: print(k,ex[k][:14])
pickle.dump((tot,rec,worst,lostwords,dict(ex)),open(OUT,'wb'))
