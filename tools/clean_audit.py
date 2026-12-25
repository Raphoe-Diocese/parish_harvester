"""What does the cleaning do to the words? python3 clean_audit.py REPO  (all newsletters of last Sunday: typed lines and the saved reads of pictures)"""
import sys,re,glob,json,time,pickle,os
from collections import Counter,defaultdict
repo=sys.argv[1]; sys.path.insert(0,repo); os.chdir(repo)
from ocr.convert_bulletin import collapse_ocr_spacing as clean
import pymupdf
CACHE='/tmp/raw_lines.pkl'
if os.path.exists(CACHE): lines=pickle.load(open(CACHE,'rb'))
else:
    from ocr.text_extract import extract_all_page_lines
    lines=[]
    for f in sorted(glob.glob('/home/claude/work/xmas/docs/mega_pdf/*_mega_bulletin.pdf')):
        d=os.path.basename(f)[:-18]
        for n,page in enumerate(extract_all_page_lines(f)):
            lines+= [(d,n,l) for l in page or [] if l and l.strip()]
    for k,e in json.load(open('/home/claude/work/xmas/Bulletins/ocr_vision_cache.json')).items():
        lines+=[('pic:'+e['reader'][:12],k[:6],l) for l in e['lines'] if l and l.strip()]
    pickle.dump(lines,open(CACHE,'wb'))
key=lambda t: re.sub(r'[\W_]+','',t.lower())
joins,splits,gone,extra=Counter(),Counter(),Counter(),Counter(); where={}
t=time.time()
sys.path.insert(0,'/home/claude/work/text')
from ocr.keep_words import plain_math as pm, mend_small_capitals as ms
from ocr.convert_bulletin import _normalize_ocr_glyphs as ng
import functools
@functools.lru_cache(maxsize=None)
def base(l): return ng(ms(pm(l)))
for d,n,l in lines:
    l=base(l); a=l.split(); c=clean(l); b=c.split()
    ka=[key(x) for x in a]; kb=[key(x) for x in b]
    sa,sb=set(ka),set(kb)
    used=set()
    for w in kb:
        if not w or w in sa: continue
        for i in range(len(ka)):
            s='';j=i
            while j<len(ka) and len(s)<len(w): s+=ka[j]; j+=1
            if s==w and j-i>1 and ka[i]:
                p=' '.join(a[i:j]); joins[p]+=1; where.setdefault(('j',p),(d,n,l[:160])); used|=set(range(i,j)); break
    for i,w in enumerate(ka):
        if not w or w in sb or i in used: continue
        for x in range(len(kb)):
            s='';j=x
            while j<len(kb) and len(s)<len(w): s+=kb[j]; j+=1
            if s==w and j-x>1 and kb[x]:
                p=a[i]+' -> '+' '.join(b[x:j]); splits[p]+=1; where.setdefault(('s',p),(d,n,l[:160])); break
        else:
            gone[a[i]]+=1; where.setdefault(('g',a[i]),(d,n,l[:160],c[:160]))
pickle.dump((joins,splits,gone,where),open(sys.argv[2] if len(sys.argv)>2 else '/tmp/audit.pkl','wb'))
print(len(lines),'lines',round(time.time()-t),'s; joined',sum(joins.values()),'places',len(joins),'kinds; split',sum(splits.values()),len(splits),'; gone or changed',sum(gone.values()),len(gone))
